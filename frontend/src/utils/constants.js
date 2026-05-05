export const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
export const WS_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:8000';

export const PHASES = {
  LOBBY: 'lobby',
  REVEAL: 'reveal',
  RESULTS: 'results',
  MARKETPLACE: 'marketplace',
  APPLY: 'apply',
  GAME_END: 'game_end',
};

export const POWERUPS = {
  shield:      { name: 'Shield',      desc: 'Blocks Sabotage', price: 100, icon: '🛡️', color: '#E0E7FF' },
  block:       { name: 'Block',       desc: 'Cancel Action',   price: 100, icon: '🚫', color: '#FCE7F3' },
  rotate_tile: { name: 'Rotate',      desc: 'Scrambles View',  price: 200, icon: '🔄', color: '#FEF9C3' },
  blur_image:  { name: 'Blur',        desc: 'Blurs Vision',    price: 200, icon: '🌫️', color: '#F3E8FF' },
  time_faster: { name: 'Flash',       desc: 'Double Speed',    price: 300, icon: '⚡', color: '#FFEDD5' },
  one_chance:  { name: '1 Chance',    desc: 'Limits Guesses',  price: 300, icon: '🎯', color: '#FEE2E2' },
};

export const MAX_ROUNDS = 10;
export const MAX_PLAYERS = 5;
export const MAX_NAME_LENGTH = 12;
export const SHOW_TILE_LIMIT = 5;
