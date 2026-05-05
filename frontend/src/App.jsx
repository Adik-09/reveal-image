import { useGame } from './context/GameContext';
import { useGameSocket } from './hooks/useGameSocket';
import HomePage from './components/HomePage';
import Lobby from './components/Lobby';
import Game from './components/Game';
import GameEnd from './components/GameEnd';

export default function App() {
  const { state, dispatch } = useGame();
  const { sendMessage } = useGameSocket(state.roomCode, state.playerId, dispatch);

  const phase = state.phase;

  if (phase === 'home' || !state.roomCode) {
    return <HomePage />;
  }

  if (phase === 'lobby') {
    return <Lobby sendMessage={sendMessage} />;
  }

  if (phase === 'game_end') {
    return <GameEnd />;
  }

  // All game phases: reveal, results, marketplace, apply
  return <Game sendMessage={sendMessage} />;
}
