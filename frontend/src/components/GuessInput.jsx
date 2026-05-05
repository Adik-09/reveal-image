import { useState } from 'react';
import { useGame } from '../context/GameContext';

export default function GuessInput({ sendMessage }) {
  const { state } = useGame();
  const [text, setText] = useState('');
  const isTimeFaster = state.activeEffects?.includes('time_faster');
  const personalTimeLeft = isTimeFaster ? Math.max(0, state.timerRemaining - 35) : state.timerRemaining;
  const disabled = state.hasGuessed || state.guessDisabled || state.phase !== 'reveal' || personalTimeLeft <= 0;

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!text.trim() || disabled) return;
    sendMessage({ type: 'guess', text: text.trim() });
    setText('');
  };

  return (
    <form onSubmit={handleSubmit} className="flex gap-2 items-center">
      <input
        id="input-guess"
        className="input-field flex-1"
        type="text"
        placeholder={disabled ? (state.hasGuessed ? '✅ You got it!' : 'Guessing disabled') : 'Type your answer...'}
        value={text}
        onChange={e => setText(e.target.value)}
        disabled={disabled}
        autoComplete="off"
        style={{ minWidth: 0 }}
      />
      <button 
        id="btn-submit-guess" 
        className="btn-secondary px-6" 
        type="submit" 
        disabled={disabled || !text.trim()}
        style={{ width: 'auto', minWidth: '100px', flexShrink: 0 }}
      >
        Guess
      </button>
    </form>
  );
}
