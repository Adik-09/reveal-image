import { useGame } from '../context/GameContext';
import '../CSS/RoundResults.css';

export default function RoundResults() {
  const { state } = useGame();
  const { allTiles, answer, roundScores } = state;

  // Split answer into chars, preserving spaces
  const answerChars = (answer || '').split('');

  return (
    <div className="flex flex-col gap-5 animate-fade-in">

      {/* ── Banner ────────────────────────────────────── */}
      <div className="round-banner">
        <div className="round-banner-title">ROUND<br />COMPLETE</div>
        <div className="round-banner-sub">⭐ Results are in ⭐</div>
      </div>

      {/* ── Full image reveal ─────────────────────────── */}
      <div className="tile-grid">
        {Array.from({ length: 25 }, (_, i) => {
          const data = allTiles[String(i)];
          return (
            <div key={i} className="tile flipping" style={{ animationDelay: `${i * 0.04}s` }}>
              {data && (
                <img
                  src={data.startsWith('http') ? data : `data:image/jpeg;base64,${data}`}
                  alt={`Tile ${i}`}
                />
              )}
            </div>
          );
        })}
      </div>

      {/* ── Answer as letter tiles ────────────────────── */}
      <div className="paper-card-solid flex flex-col items-center gap-3">
        <div className="divider-label w-full">🎯 The Answer</div>
        <div className="answer-tiles">
          {answerChars.map((ch, i) => (
            <div
              key={i}
              className={`answer-tile ${ch === ' ' ? 'tile-space' : ''}`}
              style={{ animationDelay: `${i * 60}ms` }}
            >
              {ch !== ' ' ? ch : null}
            </div>
          ))}
        </div>
      </div>

      {/* ── Round Scores ──────────────────────────────── */}
      <div className="paper-card-solid flex flex-col gap-2">
        <div className="divider-label w-full mb-1">📊 Round Scores</div>

        {roundScores.map((ps, i) => (
          <div
            key={ps.player_id || i}
            className={`rr-row animate-scale-in ${i === 0 ? 'rr-top' : ''}`}
            style={{ animationDelay: `${i * 60}ms` }}
          >
            {/* Left: rank + name */}
            <div className="flex items-center gap-2 min-w-0">
              <div className="rr-rank">
                {i === 0 ? '🥇' : i === 1 ? '🥈' : i === 2 ? '🥉' : i + 1}
              </div>
              <span className="font-black text-sm truncate" style={{ color: 'var(--color-text)' }}>
                {ps.name || 'Player'}
              </span>
            </div>

            {/* Right: delta + total */}
            <div className="flex flex-col items-end">
              <span className={`rr-delta ${ps.round_score > 0 ? 'positive' : 'zero'}`}>
                {ps.round_score > 0 ? '+' : ''}{ps.round_score}
              </span>
              <span className="rr-total">{ps.total_score?.toLocaleString()} total</span>
            </div>
          </div>
        ))}
      </div>

    </div>
  );
}