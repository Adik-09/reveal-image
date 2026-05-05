import { useEffect, useRef } from 'react';
import { useGame } from '../context/GameContext';
import '../CSS/LiveGuesses.css';

const TYPE_CLS = {
  wrong: 'fg-wrong',
  correct: 'fg-correct',
  hint: 'fg-hint',
  sabotage: 'fg-sabotage',
};

export default function LiveGuesses() {
  const { state } = useGame();
  const feedRef = useRef(null);

  useEffect(() => {
    if (feedRef.current)
      feedRef.current.scrollTop = feedRef.current.scrollHeight;
  }, [state.feedMessages]);

  if (state.feedMessages.length === 0) return null;

  return (
    <div className="live-feed-card">

      {/* Header */}
      <div className="live-feed-header">
        <span className="live-dot" />
        <span className="live-feed-label">Live Guesses</span>
      </div>

      {/* Scrollable feed */}
      <div className="live-feed-scroll" ref={feedRef}>
        {state.feedMessages.map(msg => (
          <div key={msg.id} className={`fg-row ${TYPE_CLS[msg.type] || ''}`}>
            {msg.type === 'wrong' && (
              <><span className="fg-name">{msg.playerName}:</span>{msg.text}</>
            )}
            {msg.type === 'correct' && (
              <><span className="fg-name">{msg.playerName}</span>got it! 🎉</>
            )}
            {msg.type === 'hint' && (
              <>🔍 <span className="fg-name">{msg.playerName}</span>revealed a hint!</>
            )}
            {msg.type === 'sabotage' && (
              <>⚡ {msg.text}</>
            )}
          </div>
        ))}
      </div>

    </div>
  );
}