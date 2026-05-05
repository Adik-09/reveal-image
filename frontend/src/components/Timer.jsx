import { useGame } from '../context/GameContext';
import '../CSS/Timer.css';

export default function Timer() {
  const { state } = useGame();
  const isTimeFaster = state.activeEffects?.includes('time_faster');
  const actualRemaining = isTimeFaster ? Math.max(0, state.timerRemaining - 35) : state.timerRemaining;
  const remaining = Math.ceil(actualRemaining);

  let colorClass = 'green';
  if (remaining <= 20) colorClass = 'red';
  else if (remaining <= 40) colorClass = 'yellow';

  const isPulsing = remaining <= 10 && remaining > 0;
  const minutes = Math.floor(remaining / 60);
  const seconds = remaining % 60;

  return (
    <div id="game-timer" className={`timer ${colorClass} ${isPulsing ? 'pulsing' : ''}`}>
      {minutes > 0 ? `${minutes}:${String(seconds).padStart(2, '0')}` : `00:${String(Math.max(0, seconds)).padStart(2, '0')}`}
    </div>
  );
}
