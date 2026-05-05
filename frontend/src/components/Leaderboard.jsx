import { useGame } from '../context/GameContext';
import '../CSS/Leaderboard.css';

const RANK_META = [
  { cls: 'r-1', label: '🥇' },
  { cls: 'r-2', label: '🥈' },
  { cls: 'r-3', label: '🥉' },
];
const ROW_CLS = ['lb-gold', 'lb-silver', 'lb-bronze'];

export default function Leaderboard({ open, onClose }) {
  const { state } = useGame();
  const { players, playerId } = state;

  const sorted = Object.entries(players)
    .map(([pid, p]) => ({ pid, ...p }))
    .sort((a, b) => b.score - a.score);

  return (
    <>
      <div className={`leaderboard-overlay ${open ? 'open' : ''}`} onClick={onClose} />

      {/* Drawer */}
      <div className={`leaderboard-drawer ${open ? 'open' : ''}`}>

        {/* Header */}
        <div className="flex items-center justify-between mb-4">
          <h2 className="title-stamp" style={{ fontSize: '1.6rem', lineHeight: 1 }}>
            BOARD
          </h2>
          <button className="lb-close" onClick={onClose} aria-label="Close">✕</button>
        </div>

        {/* Divider */}
        <div className="divider-label mb-3">🏆 Rankings</div>

        {/* Rows */}
        <div className="lb-inner">
          {sorted.map((p, i) => {
            const isTop3 = i < 3;
            const isMe = p.pid === playerId;
            const rankMeta = RANK_META[i];

            return (
              <div
                key={p.pid}
                className={[
                  'lb-row',
                  isTop3 ? ROW_CLS[i] : '',
                  isMe ? 'lb-me' : '',
                ].join(' ')}
              >
                {/* Left: rank + name */}
                <div className="flex items-center gap-2 min-w-0">
                  <div className={`lb-rank ${rankMeta ? rankMeta.cls : 'r-n'}`}>
                    {rankMeta ? rankMeta.label : i + 1}
                  </div>
                  <span className="font-black text-sm truncate" style={{ color: 'var(--color-text)' }}>
                    {p.name}
                  </span>
                  {isMe && <span className="lb-you">you</span>}
                </div>

                {/* Right: score */}
                <div className="lb-score">
                  {p.score.toLocaleString()}
                  <span className="lb-score-unit">pts</span>
                </div>
              </div>
            );
          })}
        </div>

      </div>
    </>
  );
}