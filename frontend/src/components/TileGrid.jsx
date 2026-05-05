import { memo, useEffect, useMemo } from 'react';
import { useGame } from '../context/GameContext';
import '../CSS/TileGrid.css';

const Tile = memo(function Tile({ index, data, isRotated }) {
  const isRevealed = !!data;

  return (
    <div className={`tile ${isRevealed ? 'flipping' : 'hidden-tile'} ${isRotated ? 'rotated' : ''}`}
      style={{ animationDelay: `${index * 0.02}s` }}>
      {isRevealed && (
        <img
          src={data.startsWith('http') ? data : `data:image/jpeg;base64,${data}`}
          alt={`Tile ${index}`}
          loading="eager"
        />
      )}
    </div>
  );
});

export default function TileGrid() {
  const { state, dispatch } = useGame();
  const { tiles, activeEffects, blurActive } = state;

  // Memoize rotated tiles so Tile children don't re-render unnecessarily
  const hasRotateEffect = activeEffects.includes('rotate_tile');
  const tileKeys = Object.keys(tiles).sort().join(',');
  
  const rotatedTiles = useMemo(() => {
    const set = new Set();
    if (hasRotateEffect) {
      const sorted = Object.keys(tiles).map(Number).sort((a, b) => a - b);
      for (let i = 0; i < Math.min(8, sorted.length); i++) {
        set.add(sorted[i]);
      }
    }
    return set;
  }, [hasRotateEffect, tileKeys]);

  // Blur effect fades after 25 seconds
  useEffect(() => {
    if (blurActive) {
      const timer = setTimeout(() => dispatch({ type: 'CLEAR_BLUR' }), 25000);
      return () => clearTimeout(timer);
    }
  }, [blurActive, dispatch]);

  const gridClass = `tile-grid ${blurActive ? 'blurred' : ''} ${!blurActive && activeEffects.includes('blur_image') ? 'blur-fading' : ''}`;

  return (
    <div className={gridClass}>
      {Array.from({ length: 25 }, (_, i) => (
        <Tile
          key={i}
          index={i}
          data={tiles[String(i)] || null}
          isRotated={rotatedTiles.has(i)}
        />
      ))}
    </div>
  );
}
