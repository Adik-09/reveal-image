import { useGame } from '../context/GameContext';
import '../CSS/HintDisplay.css';

export default function HintDisplay() {
  const { state } = useGame();
  const hint = state.hint || '';

  // Parse hint: characters separated by spaces. '_' = blank, letters = revealed, ' ' = word gap
  const chars = hint.split(' ');

  return (
    <div className="hint-display">
      {chars.map((ch, i) => {
        if (ch === '') {
          // Double space = word separator
          return <div key={i} className="hint-char space" />;
        }
        const isRevealed = ch !== '_';
        return (
          <div key={i} className={`hint-char ${isRevealed ? 'revealed' : 'blank'}`}>
            {isRevealed ? ch : '_'}
          </div>
        );
      })}
    </div>
  );
}
