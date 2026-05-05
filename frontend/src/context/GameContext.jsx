import { createContext, useContext, useReducer } from 'react';

const GameContext = createContext(null);

const MAX_FEED = 50; // Cap feed messages to prevent unbounded growth

const initialState = {
  // Connection
  roomCode: null,
  playerId: null,
  playerName: null,

  // Room
  phase: 'home', // home | lobby | reveal | results | marketplace | apply | game_end
  round: 0,
  totalRounds: 5,
  hostId: null,
  players: {},

  // Reveal phase
  tiles: {},          // index -> base64 data
  hint: '',
  showTileRemaining: 5,
  hasGuessed: false,
  guessDisabled: false,
  timerRemaining: 0,

  // Effects
  activeEffects: [],
  blurActive: false,

  // Live feed
  feedMessages: [],

  // Marketplace
  purchasedPowerup: null,
  playerBalances: {},
  playerInventories: {},

  // Apply
  opponents: [],
  applyOutcomes: [],

  // Results
  roundScores: [],
  answer: null,
  allTiles: {},

  // Game end
  finalScores: [],
  podium: {},
};

function gameReducer(state, action) {
  switch (action.type) {
    // -- Connection --
    case 'SET_ROOM':
      return { ...state, roomCode: action.code, playerId: action.playerId, playerName: action.playerName };

    case 'SET_ROOM_STATE':
      return {
        ...state,
        phase: action.state.phase === 'lobby' ? 'lobby' : action.state.phase,
        round: action.state.round,
        totalRounds: action.state.total_rounds,
        hostId: action.state.host_id,
        players: action.state.players || {},
      };

    // -- Errors --
    case 'error':
      alert(action.message);
      return state;

    // -- Lobby --
    case 'player_list':
      return { ...state, players: action.players, hostId: action.host_id };

    // -- Round start --
    case 'pre_round_start':
      return {
        ...state,
        phase: 'pre_round',
        round: action.round,
        timerRemaining: 5,
        feedMessages: [],
        purchasedPowerup: null,
      };

    case 'round_start':
      return {
        ...state,
        phase: 'reveal',
        round: action.round,
        totalRounds: action.total_rounds,
        tiles: action.initial_tiles || {},
        hint: action.hint || '',
        showTileRemaining: 5,
        hasGuessed: false,
        guessDisabled: false,
        feedMessages: [],
        purchasedPowerup: null,
        answer: null,
        allTiles: {},
        applyOutcomes: [],
        activeEffects: (action.player_effects && action.player_effects[state.playerId]) || [],
        blurActive: (action.player_effects && action.player_effects[state.playerId] || []).includes('blur_image'),
      };

    // -- Timer --
    case 'timer_sync':
      return { ...state, timerRemaining: action.remaining };

    // -- Guessing --
    case 'wrong_guess':
      return {
        ...state,
        feedMessages: [...state.feedMessages, {
          id: Date.now() + Math.random(),
          type: 'wrong',
          playerName: action.player_name,
          text: action.text,
        }].slice(-MAX_FEED),
      };

    case 'player_guessed':
      return {
        ...state,
        feedMessages: [...state.feedMessages, {
          id: Date.now() + Math.random(),
          type: 'correct',
          playerName: action.player_name,
        }].slice(-MAX_FEED),
      };

    case 'guess_correct':
      return { ...state, hasGuessed: true };

    case 'guess_disabled':
      return { ...state, guessDisabled: true };

    // -- Show Tile --
    case 'tiles_revealed':
      return {
        ...state,
        tiles: { ...state.tiles, ...action.tiles },
        showTileRemaining: action.show_tile_remaining,
      };

    // -- Hints --
    case 'hint_update':
      return {
        ...state,
        hint: action.hint,
        feedMessages: [...state.feedMessages, {
          id: Date.now() + Math.random(),
          type: 'hint',
          playerName: action.revealer_name,
        }].slice(-MAX_FEED),
      };

    // -- Results --
    case 'round_results':
      return {
        ...state,
        phase: 'results',
        allTiles: action.all_tiles || {},
        answer: action.answer,
        roundScores: action.player_scores || [],
        blurActive: false,
      };

    // -- Marketplace --
    case 'marketplace_start':
      return {
        ...state,
        phase: 'marketplace',
        playerBalances: action.player_balances || {},
        playerInventories: action.player_inventories || {},
        purchasedPowerup: null,
      };

    case 'buy_success': {
      const prevInv = state.playerInventories?.[state.playerId] || [];
      return { 
        ...state, 
        purchasedPowerup: action.powerup,
        playerBalances: { ...state.playerBalances, [state.playerId]: action.new_score },
        playerInventories: {
          ...state.playerInventories,
          [state.playerId]: [...prevInv, action.powerup],
        }
      };
    }

    case 'buy_error':
      return state; // Handled by component toast

    // -- Apply --
    case 'apply_start':
      return {
        ...state,
        phase: 'apply',
        playerInventories: action.player_inventories || {},
        opponents: action.opponents || [],
        applyOutcomes: [],
      };

    case 'apply_success':
      return state;

    case 'apply_results':
      return {
        ...state,
        applyOutcomes: action.outcomes || [],
        feedMessages: [
          ...state.feedMessages,
          ...(action.outcomes || [])
            .filter(o => o.result === 'applied')
            .map(o => ({
              id: Date.now() + Math.random(),
              type: 'sabotage',
              text: `${o.actor_name} used ${o.type} on ${o.target_name}`,
            })),
        ],
      };

    // -- Game End --
    case 'game_end':
      return {
        ...state,
        phase: 'game_end',
        finalScores: action.final_scores || [],
        podium: action.podium || {},
        hostId: action.host_id,
      };

    // -- Reconnection --
    case 'reconnect_state':
      return {
        ...state,
        phase: action.phase,
        round: action.round,
        totalRounds: action.total_rounds,
        players: action.players || state.players,
        hostId: action.host_id || state.hostId,
        tiles: action.tiles || state.tiles,
        hint: action.hint || state.hint,
        showTileRemaining: action.show_tile_remaining ?? state.showTileRemaining,
        hasGuessed: action.has_guessed || false,
        activeEffects: action.effects || [],
        answer: action.answer || null,
        allTiles: action.tiles || {},
        roundScores: action.round_scores ? Object.entries(action.round_scores).map(([k, v]) => ({ player_id: k, round_score: v })) : [],
        finalScores: action.final_scores || [],
        playerBalances: action.player_balances || state.playerBalances,
        playerInventories: action.player_inventories || state.playerInventories,
      };

    // -- Blur fade --
    case 'CLEAR_BLUR':
      return { ...state, blurActive: false };

    // -- Reset --
    case 'RESET':
      return { ...initialState };

    default:
      return state;
  }
}

export function GameProvider({ children }) {
  const [state, dispatch] = useReducer(gameReducer, initialState);
  return (
    <GameContext.Provider value={{ state, dispatch }}>
      {children}
    </GameContext.Provider>
  );
}

export function useGame() {
  const ctx = useContext(GameContext);
  if (!ctx) throw new Error('useGame must be used within GameProvider');
  return ctx;
}
