import { useState, useCallback } from 'react';
import { useGame } from '../context/GameContext';
import '../CSS/Game.css';
import TileGrid from './TileGrid';
import Timer from './Timer';
import GuessInput from './GuessInput';
import HintDisplay from './HintDisplay';
import ShowTileButton from './ShowTileButton';
import LiveGuesses from './LiveGuesses';
import Leaderboard from './Leaderboard';
import Marketplace from './Marketplace';
import ApplyPhase from './ApplyPhase';
import RoundResults from './RoundResults';

export default function Game({ sendMessage }) {
  const { state } = useGame();
  const { phase, round, totalRounds } = state;
  const [leaderboardOpen, setLeaderboardOpen] = useState(false);
  const closeLb = useCallback(() => setLeaderboardOpen(false), []);
  const openLb = useCallback(() => setLeaderboardOpen(true), []);

  return (
    <div className="flex flex-col min-h-dvh" style={{ background: 'var(--color-cream-100)' }}>

      {/* ── Top Bar ─────────────────────────────────── */}
      <header className="game-header">
        {/* Round badge */}
        <div className="round-pill">
          ⚔️ Round
          <span className="round-pill-num">{round}</span>
          <span style={{ opacity: 0.55 }}>/ {totalRounds}</span>
        </div>

        {/* Right: timer + leaderboard */}
        <div className="flex items-center gap-2">
          {(phase === 'reveal' || phase === 'results') && <Timer />}
          <button
            id="btn-leaderboard"
            className="lb-trigger"
            onClick={openLb}
            title="Leaderboard"
          >
            🏆
          </button>
        </div>
      </header>

      {/* ── Main content by phase ────────────────────── */}
      <main className="flex-1 flex flex-col px-4 py-5 gap-6 overflow-y-auto" style={{ paddingBottom: "max(2rem, env(safe-area-inset-bottom))" }}>
        <div key={phase} className="flex-1 flex flex-col gap-6 animate-fade-in">
          {phase === 'pre_round' && <PreRoundPhase />}
          {phase === 'reveal' && <RevealPhase sendMessage={sendMessage} />}
          {phase === 'results' && <RoundResults />}
          {phase === 'marketplace' && <Marketplace sendMessage={sendMessage} />}
          {phase === 'apply' && <ApplyPhase sendMessage={sendMessage} />}
        </div>
      </main>

      {/* ── Leaderboard drawer ───────────────────────── */}
      <Leaderboard open={leaderboardOpen} onClose={closeLb} />
    </div>
  );
}

/* ─────────────────────────────────────────────────────────
   PRE-ROUND countdown screen
───────────────────────────────────────────────────────── */
function PreRoundPhase() {
  const { state } = useGame();
  const { round, totalRounds, timerRemaining } = state;

  return (
    <div className="pre-round-wrap">

      {/* Dot-grid strip label */}
      <span className="pre-round-label">Get ready for</span>

      {/* Big stamp title */}
      <h2 className="pre-round-title">
        ROUND<br />{round}
      </h2>

      {/* Letter tiles progress — shows how many rounds done */}
      <div className="flex gap-1.5">
        {Array.from({ length: totalRounds }, (_, i) => (
          <div
            key={i}
            className="atile"
            style={{
              animationDelay: `${i * 55}ms`,
              background: i < round ? 'var(--color-primary)' : '#fff',
              color: i < round ? '#fff' : 'var(--color-primary-dark)',
              borderColor: i < round ? 'var(--color-primary-dark)' : 'var(--color-primary)',
            }}
          >
            {i + 1}
          </div>
        ))}
      </div>

      {/* Countdown ring */}
      <div className="countdown-ring">
        <span className="countdown-num">{Math.ceil(timerRemaining)}</span>
      </div>

      <span className="pre-round-sub">⚡ Battle starts soon ⚡</span>
    </div>
  );
}

/* ─────────────────────────────────────────────────────────
   REVEAL PHASE — main game board
───────────────────────────────────────────────────────── */
function RevealPhase({ sendMessage }) {
  return (
    <>
      {/* 1. The Image Grid */}
      <TileGrid />

      {/* 2. Word Display */}
      <div className="hint-card">
        <div className="hint-card-label">🔤 Mystery Word</div>
        <HintDisplay />
      </div>

      {/* 3. Guessing Area & Power Action */}
      <div className="flex flex-col gap-4 mt-auto mb-2">
        {/* ShowTileButton centered above input */}
        <div className="flex justify-center">
          <ShowTileButton sendMessage={sendMessage} />
        </div>

        <GuessInput sendMessage={sendMessage} />
        <LiveGuesses />
      </div>
    </>
  );
}