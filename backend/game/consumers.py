"""
GameConsumer — Single WebSocket consumer handling ALL real-time game logic.
Phases: lobby → reveal → results → marketplace → apply → (repeat or game_end)
"""
import asyncio
import base64
import functools
import json
import logging
import math
import random
import time

from channels.generic.websocket import AsyncJsonWebsocketConsumer
from channels.db import database_sync_to_async

from . import redis_manager as rm

logger = logging.getLogger(__name__)


class GameConsumer(AsyncJsonWebsocketConsumer):
    """Handles all WebSocket messages for a game room."""

    async def connect(self):
        self.room_code = self.scope['url_route']['kwargs']['room_code'].upper()
        self.group_name = f'room_{self.room_code}'
        self.player_id = self.scope['query_string'].decode().split('player_id=')[-1].split('&')[0] if b'player_id=' in self.scope['query_string'] else ''

        if not self.player_id:
            await self.close(code=4001)
            return

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

        # Mark connected
        rm.set_connected(self.room_code, self.player_id, True)

        # If game is in progress, send reconnection state
        state = rm.get_room_state(self.room_code)
        if state and state['phase'] != 'lobby':
            await self.send_reconnect_state(state)

        # Broadcast updated player list
        await self.broadcast_player_list()

    async def disconnect(self, close_code):
        rm.set_connected(self.room_code, self.player_id, False)
        await self.channel_layer.group_discard(self.group_name, self.channel_name)
        await self.broadcast_player_list()

    async def receive_json(self, content):
        msg_type = content.get('type', '')
        handler = {
            'start_game': self.handle_start_game,
            'guess': self.handle_guess,
            'show_tile': self.handle_show_tile,
            'buy_powerup': self.handle_buy_powerup,
            'apply_powerup': self.handle_apply_powerup,
        }.get(msg_type)

        if handler:
            await handler(content)

    # ------------------------------------------------------------------
    # Lobby
    # ------------------------------------------------------------------

    async def handle_start_game(self, content):
        host_id = rm.get_host_id(self.room_code)
        if self.player_id != host_id:
            await self.send_json({'type': 'error', 'message': 'Only the host can start.'})
            return

        player_ids = rm.get_player_ids(self.room_code)
        if len(player_ids) < 2:
            await self.send_json({'type': 'error', 'message': 'Need at least 2 players.'})
            return

        rm.set_round(self.room_code, 0)
        await self.start_next_round()

    # ------------------------------------------------------------------
    # Round lifecycle
    # ------------------------------------------------------------------

    async def start_next_round(self):
        code = self.room_code
        current_round = rm.get_round(code) + 1
        total_rounds = rm.get_total_rounds(code)

        if current_round > total_rounds:
            await self.end_game()
            return

        rm.set_round(code, current_round)

        # Pick an image
        image = await self.pick_image()
        if not image:
            await self.group_send('error_message', {'message': 'No images available.'})
            return

        rm.set_current_image(code, image['id'])

        # PRE-ROUND phase (5 seconds)
        timer_end = rm.set_phase(code, 'pre_round', 5)
        await self.channel_layer.group_send(self.group_name, {
            'type': 'pre_round.start',
            'round': current_round,
            'timer_end': timer_end,
        })

        # Cache tiles in the background
        tile_urls = image['tile_urls']
        fetch_task = asyncio.create_task(self.cache_tiles(current_round, tile_urls))

        asyncio.ensure_future(self.run_timer('pre_round', 5, functools.partial(self.on_pre_round_end, current_round, image, fetch_task)))

    async def on_pre_round_end(self, current_round, image, fetch_task):
        code = self.room_code
        
        # Ensure caching is finished
        await fetch_task

        # Pick 5 random tiles to reveal globally
        all_indices = list(range(25))
        initial_reveals = random.sample(all_indices, 5)
        rm.set_initial_reveals(code, current_round, initial_reveals)

        # Build initial tile data (only the 5 revealed)
        initial_tiles = rm.get_tiles_data(code, current_round, initial_reveals)

        # Get active effects for each player
        player_ids = rm.get_player_ids(code)
        player_effects = {}
        for pid in player_ids:
            effects = rm.get_active_effects(code, current_round, pid)
            if effects:
                player_effects[pid] = list(effects)

        # Calculate per-player timer
        timer_end = rm.set_phase(code, 'reveal', 70)

        # Build answer hint template
        answer = image['answer']
        hint_template = ' '.join('_' if c != ' ' else ' ' for c in answer)

        # Broadcast round start
        await self.channel_layer.group_send(self.group_name, {
            'type': 'round.start',
            'round': current_round,
            'total_rounds': rm.get_total_rounds(code),
            'initial_tiles': initial_tiles,
            'timer_end': timer_end,
            'hint': hint_template,
            'answer_length': len(answer),
            'player_effects': player_effects,
        })

        # Start timer loop
        asyncio.ensure_future(self.run_timer('reveal', 70, self.on_reveal_end))

    @database_sync_to_async
    def pick_image(self):
        from .models import GameImage
        used = rm.get_used_images(self.room_code)
        qs = GameImage.objects.filter(is_active=True).exclude(id__in=used)
        if not qs.exists():
            # Reset used images if all used
            rm.r().delete(f'room:{self.room_code}:used_images')
            qs = GameImage.objects.filter(is_active=True)
        image = qs.order_by('?').first()
        if image:
            rm.add_used_image(self.room_code, image.id)
            return {'id': image.id, 'answer': image.answer, 'tile_urls': image.tile_urls}
        return None

    async def cache_tiles(self, round_num, tile_urls):
        """Download tile images and cache as base64 in Redis concurrently."""
        import aiohttp
        try:
            async with aiohttp.ClientSession() as session:
                async def fetch_tile(idx, url):
                    try:
                        async with session.get(url) as resp:
                            if resp.status == 200:
                                data = await resp.read()
                                b64 = base64.b64encode(data).decode('utf-8')
                                rm.cache_tile_data(self.room_code, round_num, idx, b64, ttl=120)
                    except Exception as e:
                        logger.error(f'Failed to cache tile {idx}: {e}')
                
                tasks = [fetch_tile(idx, url) for idx, url in enumerate(tile_urls)]
                await asyncio.gather(*tasks)
        except ImportError:
            # Fallback: store URLs directly if aiohttp not available
            for idx, url in enumerate(tile_urls):
                rm.cache_tile_data(self.room_code, round_num, idx, url, ttl=120)

    # ------------------------------------------------------------------
    # Phase 1: Reveal Phase
    # ------------------------------------------------------------------

    async def handle_guess(self, content):
        code = self.room_code
        phase = rm.get_phase(code)
        if phase != 'reveal':
            return

        round_num = rm.get_round(code)
        text = content.get('text', '').strip()
        if not text:
            return

        # Check if already guessed correctly
        if rm.has_guessed_correctly(code, round_num, self.player_id):
            return

        # One Chance effect: check guess count
        effects = rm.get_active_effects(code, round_num, self.player_id)
        if 'one_chance' in effects:
            count = rm.increment_guess_count(code, round_num, self.player_id)
            if count > 1:
                await self.send_json({'type': 'guess_disabled', 'reason': 'one_chance'})
                return

        # Get correct answer
        answer = await self.get_current_answer()
        if not answer:
            return

        # Check time_faster expiration
        timer_end = rm.get_timer_end(code)
        if 'time_faster' in effects:
            timer_start = timer_end - 70
            their_timer_end = timer_start + 35
            if time.time() > their_timer_end:
                await self.send_json({'type': 'guess_disabled', 'reason': 'time_faster_expired'})
                return

        # Get player name
        state = rm.get_room_state(code)
        player_name = state['players'].get(self.player_id, {}).get('name', 'Unknown')

        # Check guess
        if text.lower().strip() == answer.lower().strip():
            # Correct!
            rm.record_correct_guess(code, round_num, self.player_id)

            # Calculate score
            show_tile_count = rm.get_show_tile_count(code, round_num, self.player_id)
            if 'time_faster' in effects:
                timer_start = timer_end - 70
                their_timer_end = timer_start + 35
                seconds_left = max(0, their_timer_end - time.time())
                score = 100 + int(seconds_left * 2) - (show_tile_count * 20)
            else:
                seconds_left = max(0, timer_end - time.time())
                score = 100 + int(seconds_left) - (show_tile_count * 20)

            rm.set_round_score(code, round_num, self.player_id, score)
            rm.add_score(code, self.player_id, score)

            # Notify guesser
            await self.send_json({'type': 'guess_correct', 'score': score})

            # Broadcast to all (no answer revealed)
            await self.channel_layer.group_send(self.group_name, {
                'type': 'player.guessed',
                'player_id': self.player_id,
                'player_name': player_name,
            })

            # Check if all players guessed
            player_ids = rm.get_player_ids(code)
            state_room = rm.get_room_state(code)
            connected_players = [pid for pid in player_ids if state_room['players'].get(pid, {}).get('connected')]
            if all(rm.has_guessed_correctly(code, round_num, pid) for pid in connected_players):
                # Jump timer to 5 seconds if more than 5s remaining
                current_timer = rm.get_timer_end(code)
                if current_timer - time.time() > 5:
                    rm.update_timer_end(code, time.time() + 5)
        else:
            # Wrong guess — broadcast to all
            # For one_chance, also disable input after wrong guess
            if 'one_chance' in effects:
                await self.send_json({'type': 'guess_disabled', 'reason': 'one_chance_wrong'})

            await self.channel_layer.group_send(self.group_name, {
                'type': 'wrong.guess',
                'player_id': self.player_id,
                'player_name': player_name,
                'text': text,
            })

    async def handle_show_tile(self, content):
        code = self.room_code
        phase = rm.get_phase(code)
        if phase != 'reveal':
            return

        round_num = rm.get_round(code)

        # Check usage limit (5 per round)
        count = rm.get_show_tile_count(code, round_num, self.player_id)
        if count >= 5:
            await self.send_json({'type': 'error', 'message': 'No Show Tile uses left.'})
            return

        # Check total points constraint (Show Tile costs 20 points, checked at end of round)
        total_score = rm.get_player_score(code, self.player_id)
        if total_score - (count * 20) < 20:
            await self.send_json({'type': 'error', 'message': 'Not enough points for Show Tile.'})
            return

        # Increment count
        new_count = rm.increment_show_tile(code, round_num, self.player_id)

        # Find 3 hidden tiles for this player
        revealed = rm.get_player_reveals(code, round_num, self.player_id)
        hidden = [i for i in range(25) if i not in revealed]

        if len(hidden) == 0:
            await self.send_json({'type': 'error', 'message': 'All tiles already revealed.'})
            return

        new_tiles_count = min(3, len(hidden))
        new_tile_indices = random.sample(hidden, new_tiles_count)

        # Add to player's private reveals
        rm.add_private_reveals(code, round_num, self.player_id, new_tile_indices)

        # Get tile data
        new_tiles = rm.get_tiles_data(code, round_num, new_tile_indices)

        # Send tiles privately to this player
        await self.send_json({
            'type': 'tiles_revealed',
            'tiles': new_tiles,
            'show_tile_remaining': 5 - new_count,
        })

        # Hint character mechanic: reveal 1 char to all OTHER players
        answer = await self.get_current_answer()
        if answer:
            new_total = rm.try_reveal_hint_char(code, round_num, answer)
            if new_total is not None:
                # Pick a random unrevealed character position
                revealed_positions = rm.get_revealed_positions(code, round_num)
                answer_no_spaces = [(i, c) for i, c in enumerate(answer) if c != ' ']
                unrevealed = [(i, c) for i, c in answer_no_spaces if i not in revealed_positions]

                if unrevealed:
                    pos, char = random.choice(unrevealed)
                    rm.add_revealed_position(code, round_num, pos)

                    # Distribute only to OTHER players
                    player_ids = rm.get_player_ids(code)
                    for pid in player_ids:
                        if pid != self.player_id:
                            rm.add_player_revealed_position(code, round_num, pid, pos)

                    # Trigger the client to fetch their personal hint update
                    await self.channel_layer.group_send(self.group_name, {
                        'type': 'hint.update',
                        'exclude_player': self.player_id,
                        'revealer_name': rm.get_room_state(code)['players'].get(self.player_id, {}).get('name', ''),
                    })

    async def on_reveal_end(self):
        """Called when the reveal phase timer expires."""
        code = self.room_code
        round_num = rm.get_round(code)

        # Give 0 score to players who didn't guess
        player_ids = rm.get_player_ids(code)
        for pid in player_ids:
            if not rm.has_guessed_correctly(code, round_num, pid):
                show_tile_count = rm.get_show_tile_count(code, round_num, pid)
                score = -(show_tile_count * 20)
                rm.set_round_score(code, round_num, pid, score)
                rm.add_score(code, pid, score)

        await self.start_results_phase()

    # ------------------------------------------------------------------
    # Phase 2: Round Results (8 seconds)
    # ------------------------------------------------------------------

    async def start_results_phase(self):
        code = self.room_code
        round_num = rm.get_round(code)
        timer_end = rm.set_phase(code, 'results', 8)

        # Get all tile data for full reveal
        all_tiles = rm.get_tiles_data(code, round_num, list(range(25)))

        # Get answer
        answer = await self.get_current_answer()

        # Get round scores
        scores = rm.get_round_scores(code, round_num)
        state = rm.get_room_state(code)

        # Build player scores with names
        player_scores = []
        for pid, pdata in state['players'].items():
            player_scores.append({
                'player_id': pid,
                'name': pdata['name'],
                'round_score': int(scores.get(pid, 0)),
                'total_score': pdata['score'],
            })
        player_scores.sort(key=lambda x: x['total_score'], reverse=True)

        await self.channel_layer.group_send(self.group_name, {
            'type': 'round.results',
            'round': round_num,
            'all_tiles': all_tiles,
            'answer': answer,
            'player_scores': player_scores,
            'timer_end': timer_end,
        })

        asyncio.ensure_future(self.run_timer('results', 8, self.start_marketplace_phase))

    # ------------------------------------------------------------------
    # Phase 3: Marketplace (15 seconds)
    # ------------------------------------------------------------------

    async def start_marketplace_phase(self):
        code = self.room_code
        round_num = rm.get_round(code)
        total_rounds = rm.get_total_rounds(code)

        # Skip marketplace on last round
        if round_num >= total_rounds:
            await self.start_next_round()
            return

        timer_end = rm.set_phase(code, 'marketplace', 15)
        state = rm.get_room_state(code)

        # Send player balances and inventories
        player_balances = {pid: pdata['score'] for pid, pdata in state['players'].items()}
        player_inventories = {pid: rm.get_inventory(code, pid) for pid in state['players'].keys()}

        await self.channel_layer.group_send(self.group_name, {
            'type': 'marketplace.start',
            'round': round_num,
            'timer_end': timer_end,
            'player_balances': player_balances,
            'player_inventories': player_inventories,
            'powerup_prices': rm.POWERUP_PRICES,
        })

        asyncio.ensure_future(self.run_timer('marketplace', 15, self.start_apply_phase))

    async def handle_buy_powerup(self, content):
        code = self.room_code
        if rm.get_phase(code) != 'marketplace':
            return

        round_num = rm.get_round(code)
        powerup = content.get('powerup', '')
        result = rm.buy_powerup(code, round_num, self.player_id, powerup)

        if 'error' in result:
            await self.send_json({'type': 'buy_error', 'message': result['error']})
        else:
            new_score = rm.get_player_score(code, self.player_id)
            await self.send_json({
                'type': 'buy_success',
                'powerup': result['powerup'],
                'price': result['price'],
                'new_score': new_score,
            })

    # ------------------------------------------------------------------
    # Phase 4: Apply Phase (10 seconds)
    # ------------------------------------------------------------------

    async def start_apply_phase(self):
        code = self.room_code
        round_num = rm.get_round(code)
        timer_end = rm.set_phase(code, 'apply', 10)

        # Tell each player their inventory
        state = rm.get_room_state(code)
        player_inventories = {pid: rm.get_inventory(code, pid) for pid in state['players'].keys()}

        # Build opponent list for targeting
        opponents = []
        for pid, pdata in state['players'].items():
            opponents.append({
                'player_id': pid,
                'name': pdata['name'],
                'score': pdata['score'],
            })

        await self.channel_layer.group_send(self.group_name, {
            'type': 'apply.start',
            'round': round_num,
            'timer_end': timer_end,
            'player_inventories': player_inventories,
            'opponents': opponents,
        })

        asyncio.ensure_future(self.run_timer('apply', 10, self.on_apply_end))

    async def handle_apply_powerup(self, content):
        code = self.room_code
        if rm.get_phase(code) != 'apply':
            return

        round_num = rm.get_round(code)
        target_id = content.get('target_id', '')
        powerup = content.get('powerup', '')
        result = rm.apply_powerup(code, round_num, self.player_id, powerup, target_id)

        if 'error' in result:
            await self.send_json({'type': 'apply_error', 'message': result['error']})
        else:
            await self.send_json({'type': 'apply_success'})

    async def on_apply_end(self):
        """Resolve all power-ups and broadcast outcomes."""
        code = self.room_code
        round_num = rm.get_round(code)

        outcomes = rm.resolve_powerups(code, round_num)
        state = rm.get_room_state(code)

        # Map player IDs to names in outcomes
        for o in outcomes:
            o['actor_name'] = state['players'].get(o['actor'], {}).get('name', 'Unknown')
            o['target_name'] = state['players'].get(o['target'], {}).get('name', 'Unknown')

        await self.channel_layer.group_send(self.group_name, {
            'type': 'apply.results',
            'outcomes': outcomes,
        })

        # Pause to show results, then next round
        await asyncio.sleep(8)
        await self.start_next_round()

    # ------------------------------------------------------------------
    # Game End
    # ------------------------------------------------------------------

    async def end_game(self):
        code = self.room_code
        rm.set_phase(code, 'game_end', 0)

        state = rm.get_room_state(code)
        final_scores = []
        for pid, pdata in state['players'].items():
            final_scores.append({
                'player_id': pid,
                'name': pdata['name'],
                'score': pdata['score'],
            })
        final_scores.sort(key=lambda x: x['score'], reverse=True)

        # Build podium
        podium = {}
        for i, ps in enumerate(final_scores[:3]):
            podium[str(i + 1)] = ps

        await self.channel_layer.group_send(self.group_name, {
            'type': 'game.end',
            'final_scores': final_scores,
            'podium': podium,
            'host_id': state['host_id'],
        })

    # ------------------------------------------------------------------
    # Reconnection
    # ------------------------------------------------------------------

    async def send_reconnect_state(self, state):
        code = self.room_code
        round_num = state['round']
        phase = state['phase']

        recon = {
            'type': 'reconnect_state',
            'phase': phase,
            'round': round_num,
            'total_rounds': state['total_rounds'],
            'players': state['players'],
            'timer_end': state['timer_end'],
            'host_id': state['host_id'],
        }

        if phase == 'reveal':
            # Send revealed tiles
            revealed = rm.get_player_reveals(code, round_num, self.player_id)
            tiles = {}
            for idx in revealed:
                data = rm.get_cached_tile_data(code, round_num, idx)
                if data:
                    tiles[str(idx)] = data
            recon['tiles'] = tiles
            recon['show_tile_remaining'] = 5 - rm.get_show_tile_count(code, round_num, self.player_id)
            recon['has_guessed'] = rm.has_guessed_correctly(code, round_num, self.player_id)

            # Hint state
            player_revealed = rm.get_player_revealed_positions(code, round_num, self.player_id)
            answer = await self.get_current_answer()
            if answer:
                hint = ' '.join(
                    c.upper() if i in player_revealed else ('_' if c != ' ' else ' ')
                    for i, c in enumerate(answer)
                )
                recon['hint'] = hint

            # Active effects
            effects = rm.get_active_effects(code, round_num, self.player_id)
            recon['effects'] = list(effects)

        elif phase == 'results':
            scores = rm.get_round_scores(code, round_num)
            recon['round_scores'] = scores
            answer = await self.get_current_answer()
            recon['answer'] = answer
            # All tiles
            tiles = {}
            for idx in range(25):
                data = rm.get_cached_tile_data(code, round_num, idx)
                if data:
                    tiles[str(idx)] = data
            recon['tiles'] = tiles

        elif phase == 'marketplace':
            purchased = rm.get_purchased_powerup(code, round_num, self.player_id)
            recon['purchased_powerup'] = purchased
            recon['player_balances'] = {pid: pdata['score'] for pid, pdata in state['players'].items()}
            recon['player_inventories'] = {pid: rm.get_inventory(code, pid) for pid in state['players'].keys()}

        elif phase == 'apply':
            recon['player_inventories'] = {pid: rm.get_inventory(code, pid) for pid in state['players'].keys()}
            opponents = []
            for pid, pdata in state['players'].items():
                opponents.append({'player_id': pid, 'name': pdata['name'], 'score': pdata['score']})
            recon['opponents'] = opponents

        elif phase == 'game_end':
            final_scores = []
            for pid, pdata in state['players'].items():
                final_scores.append({'player_id': pid, 'name': pdata['name'], 'score': pdata['score']})
            final_scores.sort(key=lambda x: x['score'], reverse=True)
            recon['final_scores'] = final_scores

        await self.send_json(recon)

    # ------------------------------------------------------------------
    # Timer
    # ------------------------------------------------------------------

    async def run_timer(self, phase_name: str, duration: float, on_end):
        """Server-authoritative timer. Broadcasts sync every second."""
        code = self.room_code

        while True:
            await asyncio.sleep(1)

            current_phase = rm.get_phase(code)
            if current_phase != phase_name:
                return  # Phase changed externally

            timer_end = rm.get_timer_end(code)
            remaining = max(0, timer_end - time.time())

            await self.channel_layer.group_send(self.group_name, {
                'type': 'timer.sync',
                'remaining': round(remaining, 1),
                'phase': phase_name,
            })

            if remaining <= 0:
                break

        await on_end()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @database_sync_to_async
    def get_current_answer(self):
        from .models import GameImage
        image_id = rm.get_current_image_id(self.room_code)
        try:
            return GameImage.objects.get(id=image_id).answer
        except GameImage.DoesNotExist:
            return None

    async def broadcast_player_list(self):
        state = rm.get_room_state(self.room_code)
        if state:
            await self.channel_layer.group_send(self.group_name, {
                'type': 'player.list',
                'players': state['players'],
                'host_id': state['host_id'],
            })

    async def group_send(self, msg_type, data):
        data['type'] = msg_type
        await self.channel_layer.group_send(self.group_name, data)

    # ------------------------------------------------------------------
    # Channel layer event handlers (group_send dispatches to these)
    # ------------------------------------------------------------------

    async def pre_round_start(self, event):
        await self.send_json({**event, 'type': 'pre_round_start'})

    async def round_start(self, event):
        await self.send_json({**event, 'type': 'round_start'})

    async def round_results(self, event):
        await self.send_json({**event, 'type': 'round_results'})

    async def player_list(self, event):
        await self.send_json({**event, 'type': 'player_list'})

    async def player_guessed(self, event):
        await self.send_json({
            'type': 'player_guessed',
            'player_id': event['player_id'],
            'player_name': event['player_name'],
        })

    async def wrong_guess(self, event):
        await self.send_json({
            'type': 'wrong_guess',
            'player_id': event['player_id'],
            'player_name': event['player_name'],
            'text': event['text'],
        })

    async def hint_update(self, event):
        # Don't send to the player who used Show Tile
        if self.player_id != event.get('exclude_player'):
            player_revealed = rm.get_player_revealed_positions(self.room_code, rm.get_round(self.room_code), self.player_id)
            answer = await self.get_current_answer()
            if answer:
                hint = ' '.join(
                    c.upper() if i in player_revealed else ('_' if c != ' ' else ' ')
                    for i, c in enumerate(answer)
                )
                await self.send_json({
                    'type': 'hint_update',
                    'hint': hint,
                    'revealer_name': event.get('revealer_name', ''),
                })

    async def timer_sync(self, event):
        await self.send_json({
            'type': 'timer_sync',
            'remaining': event['remaining'],
            'phase': event['phase'],
        })

    async def marketplace_start(self, event):
        await self.send_json({**event, 'type': 'marketplace_start'})

    async def apply_start(self, event):
        await self.send_json({**event, 'type': 'apply_start'})

    async def apply_results(self, event):
        await self.send_json({**event, 'type': 'apply_results'})

    async def game_end(self, event):
        await self.send_json({**event, 'type': 'game_end'})

    async def error_message(self, event):
        await self.send_json({'type': 'error', 'message': event['message']})
