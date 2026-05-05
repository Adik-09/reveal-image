import { useGame } from '../context/GameContext';
import '../CSS/GameEnd.css';

export default function GameEnd() {
  const { state, dispatch } = useGame();
  const { finalScores, podium, playerId, hostId } = state;
  const isHost = playerId === hostId;

  const handleLeave = () => dispatch({ type: 'RESET' });

  return (
    <div className="flex flex-col items-center justify-center min-h-dvh px-4 py-8">
      <div className="w-full max-w-sm flex flex-col gap-6 animate-fade-in">
        <h1 className="text-3xl font-black uppercase tracking-tight text-center" style={{ color: 'var(--color-primary-dark)' }}>
          🏆 Game Over!
        </h1>

        {/* Podium */}
        <div className="podium">
          {/* 2nd place */}
          {podium['2'] && (
            <div className="podium-place podium-2 animate-slide-up delay-2">
              <div className="podium-name">{podium['2'].name}</div>
              <div className="podium-bar">🥈</div>
              <div className="podium-score">{podium['2'].score?.toLocaleString()}</div>
            </div>
          )}
          {/* 1st place */}
          {podium['1'] && (
            <div className="podium-place podium-1 animate-slide-up delay-1">
              <div className="podium-name">{podium['1'].name}</div>
              <div className="podium-bar">🥇</div>
              <div className="podium-score">{podium['1'].score?.toLocaleString()}</div>
            </div>
          )}
          {/* 3rd place */}
          {podium['3'] && (
            <div className="podium-place podium-3 animate-slide-up delay-3">
              <div className="podium-name">{podium['3'].name}</div>
              <div className="podium-bar">🥉</div>
              <div className="podium-score">{podium['3'].score?.toLocaleString()}</div>
            </div>
          )}
        </div>

        {/* Full standings */}
        <div className="paper-card flex flex-col gap-2">
          <p className="text-xs font-bold uppercase tracking-wider mb-1" style={{ color: 'var(--color-text-muted)' }}>
            Final Standings
          </p>
          {finalScores.map((ps, i) => (
            <div key={ps.player_id}
              className="flex items-center justify-between px-3 py-2.5 rounded-xl"
              style={{
                background: ps.player_id === playerId ? 'var(--color-primary-light)' : 'var(--color-cream-50)',
              }}>
              <div className="flex items-center gap-2">
                <span className="text-lg">
                  {i === 0 ? '🥇' : i === 1 ? '🥈' : i === 2 ? '🥉' : `#${i + 1}`}
                </span>
                <span className="font-bold text-sm">{ps.name}</span>
              </div>
              <span className="font-black" style={{ color: 'var(--color-primary)' }}>
                {ps.score?.toLocaleString()}
              </span>
            </div>
          ))}
        </div>

        {/* Actions */}
        <div className="flex flex-col gap-2">
          {isHost && (
            <button className="btn-primary w-full" onClick={() => window.location.reload()}>
              🔄 Play Again
            </button>
          )}
          <button className="btn-secondary w-full" onClick={handleLeave}>
            🚪 Leave
          </button>
        </div>
      </div>
    </div>
  );
}
