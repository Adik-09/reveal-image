import { useGame } from '../context/GameContext';
import '../CSS/Lobby.css';

export default function Lobby({ sendMessage }) {
  const { state } = useGame();
  const { roomCode, playerId, hostId, players, totalRounds } = state;

  const isHost = playerId === hostId;
  const playerList = Object.entries(players);
  const canStart = isHost && playerList.length >= 2;
  const needed = Math.max(0, 2 - playerList.length);

  const handleStart = () => sendMessage({ type: 'start_game' });

  return (
    <div className="pg-lobby">
      <div className="w-full max-w-xs flex flex-col gap-5 animate-fade-in">

        {/* ── Title ──────────────────────────────────────── */}
        <div className="text-center">
          <h1 className="title-stamp" style={{ fontSize: 'clamp(2.2rem,9vw,2.8rem)' }}>
            BATTLE<br />LOBBY
          </h1>
          <p className="subtitle-tag">Waiting for players<span className="waiting-dots" /></p>
        </div>

        {/* ── Room Code ──────────────────────────────────── */}
        <div className="battle-card flex flex-col items-center gap-3">
          <div className="divider-label w-full">🎟️ Room Code</div>

          {/* Code as individual tiles */}
          <div className="flex gap-1.5">
            {roomCode.split('').map((ch, i) => (
              <div key={i} className="code-tile" style={{ animationDelay: `${i * 50}ms` }}>
                {ch}
              </div>
            ))}
          </div>

          {/* Meta pills */}
          <div className="flex gap-2 flex-wrap justify-center">
            <span className="slot-pill">
              🎮 <strong>{playerList.length}</strong>/5 players
            </span>
            <span className="slot-pill">
              🔄 <strong>{totalRounds}</strong> round{totalRounds > 1 ? 's' : ''}
            </span>
          </div>
        </div>

        {/* ── Player List ────────────────────────────────── */}
        <div className="battle-card flex flex-col gap-2">
          <div className="divider-label w-full mb-1">👥 Players</div>

          {playerList.length === 0 && (
            <p className="text-sm text-center py-3 font-semibold"
              style={{ color: 'var(--color-text-light)' }}>
              Connecting<span className="waiting-dots" />
            </p>
          )}

          {playerList.map(([pid, p], i) => (
            <div
              key={pid}
              className={`player-row animate-scale-in ${pid === hostId ? 'is-host' : ''} ${pid === playerId ? 'is-me' : ''}`}
              style={{ animationDelay: `${i * 60}ms` }}
            >
              {/* Left: rank + name */}
              <div className="flex items-center gap-2">
                <div className="rank-bubble">{i + 1}</div>
                <span className="font-black text-sm" style={{ color: 'var(--color-text)' }}>
                  {p.name}
                </span>
                {pid === playerId && (
                  <span className="text-[0.6rem] font-bold uppercase tracking-wide"
                    style={{ color: 'var(--color-primary)' }}>you</span>
                )}
              </div>

              {/* Right: host badge + conn dot */}
              <div className="flex items-center gap-2">
                {pid === hostId && <span className="host-crown">👑 Host</span>}
                <span className={`conn-dot ${p.connected ? 'online' : 'offline'}`} />
              </div>
            </div>
          ))}
        </div>

        {/* ── Action Area ────────────────────────────────── */}
        {isHost ? (
          <button
            id="btn-start-game"
            className="btn-start"
            onClick={handleStart}
            disabled={!canStart}
          >
            {canStart
              ? '⚔️ Start Game'
              : `Need ${needed} more player${needed > 1 ? 's' : ''}`}
          </button>
        ) : (
          <div className="battle-card text-center py-3">
            <p className="text-sm font-black uppercase tracking-wider"
              style={{ color: 'var(--color-text-muted)' }}>
              Waiting for host<span className="waiting-dots" />
            </p>
          </div>
        )}

      </div>
    </div>
  );
}