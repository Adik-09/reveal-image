import { useState } from 'react';
import { useGame } from '../context/GameContext';
import { API_URL, MAX_NAME_LENGTH, MAX_ROUNDS } from '../utils/constants';
import '../CSS/HomePage.css';

const TILES = ['R', 'E', 'V', 'E', 'A', 'L'];
const TAGS = ['⚡ Legendary', '🏎️ Fast-Paced', '👥 Multiplayer'];

export default function HomePage() {
  const { dispatch } = useGame();
  const [view, setView] = useState('main'); // main | create | join
  const [name, setName] = useState('');
  const [code, setCode] = useState('');
  const [rounds, setRounds] = useState(5);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleCreate = async () => {
    if (!name.trim() || name.length > MAX_NAME_LENGTH) {
      setError(`Name must be 1-${MAX_NAME_LENGTH} characters.`);
      return;
    }
    setLoading(true);
    setError('');
    try {
      const res = await fetch(`${API_URL}/api/rooms/create/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ player_name: name.trim(), total_rounds: rounds }),
      });
      const data = await res.json();
      if (!res.ok) { setError(data.error || 'Failed to create room.'); return; }
      dispatch({ type: 'SET_ROOM', code: data.code, playerId: data.player_id, playerName: data.player_name });
      dispatch({ type: 'SET_ROOM_STATE', state: { phase: 'lobby', round: 0, total_rounds: data.total_rounds, host_id: data.player_id, players: {} } });
    } catch {
      setError('Network error. Is the server running?');
    } finally {
      setLoading(false);
    }
  };

  const handleJoin = async () => {
    if (!name.trim() || name.length > MAX_NAME_LENGTH) {
      setError(`Name must be 1-${MAX_NAME_LENGTH} characters.`);
      return;
    }
    if (!code.trim() || code.length !== 6) {
      setError('Enter a valid 6-character room code.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const res = await fetch(`${API_URL}/api/rooms/join/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ player_name: name.trim(), code: code.trim().toUpperCase() }),
      });
      const data = await res.json();
      if (!res.ok) { setError(data.error || 'Failed to join room.'); return; }
      dispatch({ type: 'SET_ROOM', code: data.code, playerId: data.player_id, playerName: data.player_name });
      dispatch({ type: 'SET_ROOM_STATE', state: data.room_state });
    } catch {
      setError('Network error. Is the server running?');
    } finally {
      setLoading(false);
    }
  };

  /* ── MAIN ─────────────────────────────────────────────── */
  if (view === 'main') {
    return (
      <div className="pg-home">
        <div className="w-full max-w-xs flex flex-col items-center gap-5 animate-fade-in">

          {/* Mascot */}
          <div className="mascot-ring">
            <span className="text-5xl select-none">🤖</span>
            <span className="ring-star">★</span>
            <span className="ring-star ring-star--br">★</span>
          </div>

          {/* Title */}
          <div className="text-center">
            <h1 className="title-stamp">REVEAL<br />BATTLE</h1>
            <p className="subtitle-tag">Prepare for handcrafted chaos</p>
          </div>

          {/* Letter Tiles */}
          <div className="flex gap-1.5">
            {TILES.map((l, i) => (
              <div key={i} className="atile" style={{ animationDelay: `${i * 55}ms` }}>
                {l}
              </div>
            ))}
          </div>

          {/* Badges */}
          <div className="flex gap-2 flex-wrap justify-center">
            {TAGS.map(t => (
              <span key={t} className="rbadge">{t}</span>
            ))}
          </div>

          {/* CTA */}
          <div className="battle-card w-full flex flex-col gap-3">
            <div className="divider-label">⚔️ Enter Battlezone</div>
            <button id="btn-create-room" className="btn-primary w-full" onClick={() => setView('create')}>
              ✦ Create Room
            </button>
            <button id="btn-join-room" className="btn-secondary w-full" onClick={() => setView('join')}>
              🔑 Join Room
            </button>
          </div>

        </div>
      </div>
    );
  }

  /* ── CREATE ───────────────────────────────────────────── */
  if (view === 'create') {
    return (
      <div className="pg-home">
        <div className="w-full max-w-xs flex flex-col gap-4 animate-fade-in">

          <button className="btn-ghost self-start text-sm" onClick={() => { setView('main'); setError(''); }}>
            ← Back
          </button>

          <div className="battle-card flex flex-col gap-4">
            <h2 className="text-xl font-black uppercase tracking-tight text-center"
              style={{ color: 'var(--color-primary-dark)' }}>
              🏗️ Create Room
            </h2>

            <div>
              <label className="flabel">Your Name</label>
              <input
                id="input-create-name"
                className="input-field"
                type="text"
                placeholder="Enter display name..."
                maxLength={MAX_NAME_LENGTH}
                value={name}
                onChange={e => setName(e.target.value)}
              />
            </div>

            <div>
              <label className="flabel">Rounds</label>
              <div className="rounds-ctrl">
                <button className="btn-ghost" onClick={() => setRounds(r => Math.max(1, r - 1))}>−</button>
                <span className="rounds-num">{rounds}</span>
                <button className="btn-ghost" onClick={() => setRounds(r => Math.min(MAX_ROUNDS, r + 1))}>+</button>
              </div>
            </div>

            {error && (
              <p className="text-sm font-semibold text-center" style={{ color: 'var(--color-danger)' }}>
                {error}
              </p>
            )}

            <button
              id="btn-create-submit"
              className="btn-primary w-full"
              onClick={handleCreate}
              disabled={loading}
            >
              {loading ? '⏳ Creating...' : '🚀 Create Room'}
            </button>
          </div>

        </div>
      </div>
    );
  }

  /* ── JOIN ─────────────────────────────────────────────── */
  return (
    <div className="pg-home">
      <div className="w-full max-w-xs flex flex-col gap-4 animate-fade-in">

        <button className="btn-ghost self-start text-sm" onClick={() => { setView('main'); setError(''); }}>
          ← Back
        </button>

        <div className="battle-card flex flex-col gap-4">
          <h2 className="text-xl font-black uppercase tracking-tight text-center"
            style={{ color: 'var(--color-primary-dark)' }}>
            🔑 Join Room
          </h2>

          <div>
            <label className="flabel">Your Name</label>
            <input
              id="input-join-name"
              className="input-field"
              type="text"
              placeholder="Enter display name..."
              maxLength={MAX_NAME_LENGTH}
              value={name}
              onChange={e => setName(e.target.value)}
            />
          </div>

          <div>
            <label className="flabel">Room Code</label>
            <input
              id="input-join-code"
              className="input-field code-input"
              type="text"
              placeholder="ABC123"
              maxLength={6}
              value={code}
              onChange={e => setCode(e.target.value.toUpperCase())}
            />
          </div>

          {error && (
            <p className="text-sm font-semibold text-center" style={{ color: 'var(--color-danger)' }}>
              {error}
            </p>
          )}

          <button
            id="btn-join-submit"
            className="btn-secondary w-full"
            onClick={handleJoin}
            disabled={loading}
          >
            {loading ? '⏳ Joining...' : '🔑 Join Room'}
          </button>
        </div>

      </div>
    </div>
  );
}