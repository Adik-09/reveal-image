"""
Redis State Manager — ALL game state lives here.
Django process is stateless; Redis is the single source of truth.
Uses atomic pipelines/transactions to prevent race conditions.
"""
import json
import math
import random
import string
import time
from typing import Optional

import redis
from django.conf import settings

_pool = None


def _get_pool():
    global _pool
    if _pool is None:
        _pool = redis.ConnectionPool.from_url(settings.REDIS_URL, decode_responses=True)
    return _pool


def r() -> redis.Redis:
    """Get a Redis client from the shared pool."""
    return redis.Redis(connection_pool=_get_pool())


# ---------------------------------------------------------------------------
# Room lifecycle
# ---------------------------------------------------------------------------

def generate_room_code() -> str:
    """Generate a unique 6-char alphanumeric room code."""
    client = r()
    while True:
        code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
        if not client.exists(f'room:{code}:state'):
            return code


def create_room(host_id: str, host_name: str, total_rounds: int = 5) -> str:
    """Create a new room in Redis. Returns the room code."""
    code = generate_room_code()
    client = r()
    pipe = client.pipeline(transaction=True)

    state = {
        'phase': 'lobby',
        'round': 0,
        'total_rounds': min(total_rounds, 10),
        'timer_end': 0,
        'current_image_id': 0,
        'host_id': host_id,
    }
    pipe.hset(f'room:{code}:state', mapping={k: str(v) for k, v in state.items()})

    player = {
        'name': host_name,
        'score': 100,
        'connected': 1,
    }
    pipe.hset(f'room:{code}:players:{host_id}', mapping={k: str(v) for k, v in player.items()})
    pipe.sadd(f'room:{code}:player_ids', host_id)

    # Room expires after 3 hours if abandoned
    pipe.expire(f'room:{code}:state', 10800)
    pipe.expire(f'room:{code}:players:{host_id}', 10800)
    pipe.expire(f'room:{code}:player_ids', 10800)

    pipe.execute()
    return code


def join_room(code: str, player_id: str, player_name: str) -> Optional[dict]:
    """Add a player to the room. Returns room state or None if room not found."""
    client = r()

    if not client.exists(f'room:{code}:state'):
        return None

    player_count = client.scard(f'room:{code}:player_ids')
    if player_count >= 5:
        return {'error': 'Room is full (max 5 players).'}

    pipe = client.pipeline(transaction=True)
    player = {'name': player_name, 'score': 100, 'connected': 1}
    pipe.hset(f'room:{code}:players:{player_id}', mapping={k: str(v) for k, v in player.items()})
    pipe.sadd(f'room:{code}:player_ids', player_id)
    pipe.expire(f'room:{code}:players:{player_id}', 10800)
    pipe.execute()

    return get_room_state(code)


def get_room_state(code: str) -> Optional[dict]:
    """Get full room state including all players."""
    client = r()
    state_raw = client.hgetall(f'room:{code}:state')
    if not state_raw:
        return None

    player_ids = client.smembers(f'room:{code}:player_ids')
    players = {}
    for pid in player_ids:
        pdata = client.hgetall(f'room:{code}:players:{pid}')
        if pdata:
            players[pid] = {
                'name': pdata.get('name', ''),
                'score': int(pdata.get('score', 0)),
                'connected': pdata.get('connected', '1') == '1',
            }

    return {
        'phase': state_raw.get('phase', 'lobby'),
        'round': int(state_raw.get('round', 0)),
        'total_rounds': int(state_raw.get('total_rounds', 5)),
        'timer_end': float(state_raw.get('timer_end', 0)),
        'current_image_id': int(state_raw.get('current_image_id', 0)),
        'host_id': state_raw.get('host_id', ''),
        'players': players,
    }


def get_player_ids(code: str) -> set:
    return r().smembers(f'room:{code}:player_ids')


def get_host_id(code: str) -> str:
    return r().hget(f'room:{code}:state', 'host_id') or ''


def set_connected(code: str, player_id: str, connected: bool):
    r().hset(f'room:{code}:players:{player_id}', 'connected', '1' if connected else '0')


def remove_player(code: str, player_id: str):
    client = r()
    pipe = client.pipeline()
    pipe.srem(f'room:{code}:player_ids', player_id)
    pipe.delete(f'room:{code}:players:{player_id}')
    pipe.execute()


# ---------------------------------------------------------------------------
# Phase & timer
# ---------------------------------------------------------------------------

def set_phase(code: str, phase: str, timer_seconds: float = 0):
    """Update phase and set timer_end as Unix timestamp."""
    client = r()
    timer_end = time.time() + timer_seconds if timer_seconds > 0 else 0
    pipe = client.pipeline(transaction=True)
    pipe.hset(f'room:{code}:state', 'phase', phase)
    pipe.hset(f'room:{code}:state', 'timer_end', str(timer_end))
    pipe.execute()
    return timer_end


def get_phase(code: str) -> str:
    return r().hget(f'room:{code}:state', 'phase') or 'lobby'


def get_timer_end(code: str) -> float:
    val = r().hget(f'room:{code}:state', 'timer_end')
    return float(val) if val else 0

def update_timer_end(code: str, timer_end: float):
    r().hset(f'room:{code}:state', 'timer_end', str(timer_end))


def set_round(code: str, round_num: int):
    r().hset(f'room:{code}:state', 'round', str(round_num))


def get_round(code: str) -> int:
    val = r().hget(f'room:{code}:state', 'round')
    return int(val) if val else 0


def get_total_rounds(code: str) -> int:
    val = r().hget(f'room:{code}:state', 'total_rounds')
    return int(val) if val else 5


def set_current_image(code: str, image_id: int):
    r().hset(f'room:{code}:state', 'current_image_id', str(image_id))


def get_current_image_id(code: str) -> int:
    val = r().hget(f'room:{code}:state', 'current_image_id')
    return int(val) if val else 0


# ---------------------------------------------------------------------------
# Tile reveals (per-player per-round)
# ---------------------------------------------------------------------------

def set_initial_reveals(code: str, round_num: int, tile_indices: list[int]):
    """Set the 5 globally revealed tiles for all players."""
    client = r()
    key = f'room:{code}:round:{round_num}:global_reveals'
    pipe = client.pipeline()
    pipe.delete(key)
    pipe.sadd(key, *[str(i) for i in tile_indices])
    pipe.expire(key, 3600)
    pipe.execute()


def get_global_reveals(code: str, round_num: int) -> set[int]:
    vals = r().smembers(f'room:{code}:round:{round_num}:global_reveals')
    return {int(v) for v in vals}


def get_player_reveals(code: str, round_num: int, player_id: str) -> set[int]:
    """Get all revealed tile indices for a player (global + private)."""
    client = r()
    global_key = f'room:{code}:round:{round_num}:global_reveals'
    private_key = f'room:{code}:round:{round_num}:reveals:{player_id}'
    global_set = client.smembers(global_key)
    private_set = client.smembers(private_key)
    return {int(v) for v in global_set | private_set}


def add_private_reveals(code: str, round_num: int, player_id: str, tile_indices: list[int]):
    """Add privately revealed tiles for a player."""
    key = f'room:{code}:round:{round_num}:reveals:{player_id}'
    client = r()
    pipe = client.pipeline()
    pipe.sadd(key, *[str(i) for i in tile_indices])
    pipe.expire(key, 3600)
    pipe.execute()


# ---------------------------------------------------------------------------
# Show Tile counter
# ---------------------------------------------------------------------------

def get_show_tile_count(code: str, round_num: int, player_id: str) -> int:
    val = r().get(f'room:{code}:round:{round_num}:show_tile_count:{player_id}')
    return int(val) if val else 0


def increment_show_tile(code: str, round_num: int, player_id: str) -> int:
    """Increment and return the new count. Uses INCR for atomicity."""
    key = f'room:{code}:round:{round_num}:show_tile_count:{player_id}'
    client = r()
    val = client.incr(key)
    client.expire(key, 3600)
    return val


# ---------------------------------------------------------------------------
# Guessing
# ---------------------------------------------------------------------------

def record_correct_guess(code: str, round_num: int, player_id: str) -> float:
    """Record that a player guessed correctly. Returns the timestamp."""
    key = f'room:{code}:round:{round_num}:guessed:{player_id}'
    ts = time.time()
    client = r()
    client.set(key, str(ts), ex=3600)
    return ts


def has_guessed_correctly(code: str, round_num: int, player_id: str) -> bool:
    return r().exists(f'room:{code}:round:{round_num}:guessed:{player_id}') > 0


def get_guess_timestamp(code: str, round_num: int, player_id: str) -> Optional[float]:
    val = r().get(f'room:{code}:round:{round_num}:guessed:{player_id}')
    return float(val) if val else None


# ---------------------------------------------------------------------------
# Hints (hangman-style, 80% cap)
# ---------------------------------------------------------------------------

def get_hint_chars_revealed(code: str, round_num: int) -> int:
    """Global count of hint characters revealed across all players."""
    val = r().get(f'room:{code}:round:{round_num}:hint_chars_revealed')
    return int(val) if val else 0


def try_reveal_hint_char(code: str, round_num: int, answer: str) -> Optional[int]:
    """
    Atomically try to reveal one more hint character.
    Returns the new total if under the 80% cap, or None if cap reached.
    """
    max_chars = math.floor(len(answer.replace(' ', '')) * 0.8)
    key = f'room:{code}:round:{round_num}:hint_chars_revealed'
    client = r()

    # Use WATCH for optimistic locking
    with client.pipeline() as pipe:
        while True:
            try:
                pipe.watch(key)
                current = int(pipe.get(key) or 0)
                if current >= max_chars:
                    pipe.unwatch()
                    return None
                pipe.multi()
                pipe.incr(key)
                pipe.expire(key, 3600)
                pipe.execute()
                return current + 1
            except redis.WatchError:
                continue


def get_player_hint(code: str, round_num: int, player_id: str) -> str:
    """Get the current hint string for a player."""
    val = r().get(f'room:{code}:round:{round_num}:hint:{player_id}')
    return val or ''


def set_player_hint(code: str, round_num: int, player_id: str, hint: str):
    key = f'room:{code}:round:{round_num}:hint:{player_id}'
    r().set(key, hint, ex=3600)


def get_revealed_positions(code: str, round_num: int) -> set[int]:
    """Get the set of character positions that have been revealed as hints."""
    val = r().get(f'room:{code}:round:{round_num}:hint_positions')
    if not val:
        return set()
    return set(json.loads(val))


def add_revealed_position(code: str, round_num: int, position: int):
    """Add a revealed position to the global set."""
    key = f'room:{code}:round:{round_num}:hint_positions'
    client = r()
    current = client.get(key)
    positions = set(json.loads(current)) if current else set()
    positions.add(position)
    client.set(key, json.dumps(list(positions)), ex=3600)


def get_player_revealed_positions(code: str, round_num: int, player_id: str) -> set[int]:
    """Get the set of character positions revealed to a SPECIFIC player."""
    val = r().get(f'room:{code}:round:{round_num}:hint_positions:{player_id}')
    if not val:
        return set()
    return set(json.loads(val))


def add_player_revealed_position(code: str, round_num: int, player_id: str, position: int):
    """Add a revealed position to a player's specific set."""
    key = f'room:{code}:round:{round_num}:hint_positions:{player_id}'
    client = r()
    current = client.get(key)
    positions = set(json.loads(current)) if current else set()
    positions.add(position)
    client.set(key, json.dumps(list(positions)), ex=3600)


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

def add_score(code: str, player_id: str, points: int):
    """Add points to a player's total score, floor at 0."""
    client = r()
    key = f'room:{code}:players:{player_id}'
    current = int(client.hget(key, 'score') or 0)
    new_score = max(0, current + points)
    client.hset(key, 'score', str(new_score))


def get_player_score(code: str, player_id: str) -> int:
    val = r().hget(f'room:{code}:players:{player_id}', 'score')
    return int(val) if val else 0


def set_round_score(code: str, round_num: int, player_id: str, points: int):
    """Store per-round score for display."""
    r().hset(f'room:{code}:round:{round_num}:scores', player_id, str(points))


def get_round_scores(code: str, round_num: int) -> dict:
    raw = r().hgetall(f'room:{code}:round:{round_num}:scores')
    return {k: int(v) for k, v in raw.items()}


# ---------------------------------------------------------------------------
# Power-ups: Marketplace (Phase 3)
# ---------------------------------------------------------------------------

POWERUP_PRICES = {
    'shield': 100,
    'block': 100,
    'rotate_tile': 200,
    'blur_image': 200,
    'time_faster': 300,
    'one_chance': 300,
}

SABOTAGE_POWERUPS = {'rotate_tile', 'blur_image', 'time_faster', 'one_chance'}


def buy_powerup(code: str, round_num: int, player_id: str, powerup: str) -> dict:
    """
    Attempt to buy a power-up. Returns {ok: True} or {error: "reason"}.
    Validates: valid name, affordable, one purchase per round.
    """
    if powerup not in POWERUP_PRICES:
        return {'error': f'Unknown power-up: {powerup}'}

    price = POWERUP_PRICES[powerup]
    client = r()

    # Check if already bought this round
    existing = client.hget(f'room:{code}:round:{round_num}:powerups_bought', player_id)
    if existing:
        return {'error': 'Already bought a power-up this round.'}

    # Check if player can afford
    score = get_player_score(code, player_id)
    if score < price:
        return {'error': f'Not enough points. Need {price}, have {score}.'}

    # Atomic: deduct and record
    pipe = client.pipeline(transaction=True)
    pipe.hincrby(f'room:{code}:players:{player_id}', 'score', -price)
    pipe.hset(f'room:{code}:round:{round_num}:powerups_bought', player_id, powerup)
    pipe.expire(f'room:{code}:round:{round_num}:powerups_bought', 3600)
    pipe.rpush(f'room:{code}:inventory:{player_id}', powerup)
    pipe.expire(f'room:{code}:inventory:{player_id}', 10800)
    pipe.execute()

    return {'ok': True, 'powerup': powerup, 'price': price}

def get_inventory(code: str, player_id: str) -> list[str]:
    return r().lrange(f'room:{code}:inventory:{player_id}', 0, -1)

def remove_from_inventory(code: str, player_id: str, powerup: str) -> bool:
    res = r().lrem(f'room:{code}:inventory:{player_id}', 1, powerup)
    return res > 0

def get_purchased_powerup(code: str, round_num: int, player_id: str) -> Optional[str]:
    return r().hget(f'room:{code}:round:{round_num}:powerups_bought', player_id)


def get_all_purchases(code: str, round_num: int) -> dict:
    return r().hgetall(f'room:{code}:round:{round_num}:powerups_bought') or {}


# ---------------------------------------------------------------------------
# Power-ups: Apply Phase (Phase 4)
# ---------------------------------------------------------------------------

def apply_powerup(code: str, round_num: int, actor_id: str, powerup: str, target_id: str) -> dict:
    """
    Record a power-up application. Validates inventory and max 2 sabotages per target.
    """
    client = r()

    inventory = get_inventory(code, actor_id)
    if powerup not in inventory:
        return {'error': 'You do not own this power-up.'}

    # Shield is auto-applied to self — no target needed
    if powerup == 'shield':
        target_id = actor_id

    # Block targets an opponent to cancel their purchase
    # Sabotages target an opponent

    if powerup != 'shield' and target_id == actor_id:
        return {'error': 'Cannot target yourself with this power-up.'}

    # Check max 2 sabotages per target
    if powerup in SABOTAGE_POWERUPS:
        count_key = f'room:{code}:round:{round_num}:sabotage_count:{target_id}'
        current = int(client.get(count_key) or 0)
        if current >= 2:
            return {'error': f'Target already has max sabotages (2).'}
        client.incr(count_key)
        client.expire(count_key, 3600)

    # Remove from inventory
    remove_from_inventory(code, actor_id, powerup)

    # Store the application
    action = json.dumps({'actor': actor_id, 'powerup': powerup, 'target': target_id})
    client.rpush(f'room:{code}:round:{round_num}:powerups_applied', action)
    client.expire(f'room:{code}:round:{round_num}:powerups_applied', 3600)

    return {'ok': True}


def get_all_applications(code: str, round_num: int) -> list[dict]:
    raw = r().lrange(f'room:{code}:round:{round_num}:powerups_applied', 0, -1)
    return [json.loads(a) for a in raw]


def resolve_powerups(code: str, round_num: int) -> list[dict]:
    """
    Resolve all power-up applications in order:
    1. Blocks resolve first (nullify target's purchase)
    2. Shields resolve (absorb first incoming sabotage)
    3. Remaining sabotages apply → stored as active effects for next round

    Returns a list of outcome dicts for broadcast.
    """
    applications = get_all_applications(code, round_num)
    purchases = get_all_purchases(code, round_num)
    client = r()

    outcomes = []
    blocked_players = set()
    shielded_players = set()
    applied_sabotages = {}  # target_id -> list of sabotages

    # Step 1: Identify blocks, shields, sabotages
    blocks = [a for a in applications if a['powerup'] == 'block']
    shields = [a for a in applications if a['powerup'] == 'shield']
    sabotages = [a for a in applications if a['powerup'] in SABOTAGE_POWERUPS]

    shield_used = set()

    # 1. Resolve shields
    for s in shields:
        actor = s['actor']
        shielded_players.add(actor)
        outcomes.append({
            'type': 'shield',
            'actor': actor,
            'target': actor,
            'result': 'shielded',
        })

    # 2. Resolve blocks — nullify target's purchase
    for b in blocks:
        target = b['target']
        actor = b['actor']
        
        # Check if target has unused shield
        if target in shielded_players and target not in shield_used:
            shield_used.add(target)
            outcomes.append({
                'type': 'block',
                'actor': actor,
                'target': target,
                'result': 'absorbed_by_shield',
            })
            continue

        if target not in blocked_players:
            blocked_players.add(target)
            outcomes.append({
                'type': 'block',
                'actor': actor,
                'target': target,
                'result': 'blocked',
                'cancelled_powerup': purchases.get(target, 'none'),
            })

    # 3. Resolve sabotages (skip if actor was blocked)
    for sab in sabotages:
        actor = sab['actor']
        target = sab['target']

        if actor in blocked_players:
            outcomes.append({
                'type': sab['powerup'],
                'actor': actor,
                'target': target,
                'result': 'cancelled_by_block',
            })
            continue

        # Check if target has unused shield
        if target in shielded_players and target not in shield_used:
            shield_used.add(target)
            outcomes.append({
                'type': sab['powerup'],
                'actor': actor,
                'target': target,
                'result': 'absorbed_by_shield',
            })
            continue

        # Sabotage applies!
        outcomes.append({
            'type': sab['powerup'],
            'actor': actor,
            'target': target,
            'result': 'applied',
        })

        # Store as active effect for next round
        next_round = round_num + 1
        effect_key = f'room:{code}:round:{next_round}:active_effects:{target}'
        client.sadd(effect_key, sab['powerup'])
        client.expire(effect_key, 3600)

    # Mark unused shields
    for s in shields:
        actor = s['actor']
        if actor not in blocked_players and actor not in shield_used:
            # Shield was not needed
            for o in outcomes:
                if o.get('type') == 'shield' and o['actor'] == actor:
                    o['result'] = 'wasted'

    return outcomes


def get_active_effects(code: str, round_num: int, player_id: str) -> set[str]:
    """Get the active power-up effects for a player this round."""
    vals = r().smembers(f'room:{code}:round:{round_num}:active_effects:{player_id}')
    return vals or set()


# ---------------------------------------------------------------------------
# One Chance tracking
# ---------------------------------------------------------------------------

def get_guess_count(code: str, round_num: int, player_id: str) -> int:
    val = r().get(f'room:{code}:round:{round_num}:guess_count:{player_id}')
    return int(val) if val else 0


def increment_guess_count(code: str, round_num: int, player_id: str) -> int:
    key = f'room:{code}:round:{round_num}:guess_count:{player_id}'
    client = r()
    val = client.incr(key)
    client.expire(key, 3600)
    return val


# ---------------------------------------------------------------------------
# Used images tracking (prevent repeats)
# ---------------------------------------------------------------------------

def add_used_image(code: str, image_id: int):
    r().sadd(f'room:{code}:used_images', str(image_id))


def get_used_images(code: str) -> set[int]:
    vals = r().smembers(f'room:{code}:used_images')
    return {int(v) for v in vals}


# ---------------------------------------------------------------------------
# Tile Base64 caching
# ---------------------------------------------------------------------------

def cache_tile_data(code: str, round_num: int, tile_index: int, base64_data: str, ttl: int = 100):
    key = f'room:{code}:round:{round_num}:tile_data:{tile_index}'
    r().set(key, base64_data, ex=ttl)


def get_cached_tile_data(code: str, round_num: int, tile_index: int) -> Optional[str]:
    return r().get(f'room:{code}:round:{round_num}:tile_data:{tile_index}')


def get_tiles_data(code: str, round_num: int, indices: list[int]) -> dict:
    if not indices:
        return {}
    client = r()
    keys = [f'room:{code}:round:{round_num}:tile_data:{i}' for i in indices]
    vals = client.mget(keys)
    return {str(idx): val for idx, val in zip(indices, vals) if val}


# ---------------------------------------------------------------------------
# Cleanup
# ---------------------------------------------------------------------------

def cleanup_room(code: str):
    """Delete all Redis keys for a room."""
    client = r()
    cursor = 0
    while True:
        cursor, keys = client.scan(cursor, match=f'room:{code}:*', count=100)
        if keys:
            client.delete(*keys)
        if cursor == 0:
            break
