import { useGame } from '../context/GameContext';
import { SHOW_TILE_LIMIT } from '../utils/constants';

export default function ShowTileButton({ sendMessage }) {
  const { state } = useGame();
  const remaining = state.showTileRemaining;
  const disabled = remaining <= 0 || state.phase !== 'reveal';

  const handleClick = () => {
    if (disabled) return;
    sendMessage({ type: 'show_tile' });
  };

  return (
    <button id="btn-show-tile" className="btn-primary" onClick={handleClick} disabled={disabled} style={{ width: 'auto', padding: '0.6rem 1.25rem' }}>
      👁️ Show Tile
      <span className="text-xs font-semibold opacity-80 ml-1">
        ({remaining}/{SHOW_TILE_LIMIT} left · −20 pts)
      </span>
    </button>
  );
}
