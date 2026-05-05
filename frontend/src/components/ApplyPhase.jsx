import { useState, useEffect } from 'react';
import { useGame } from '../context/GameContext';
import { POWERUPS } from '../utils/constants';
import Timer from './Timer';
import '../CSS/ApplyPhase.css';

export default function ApplyPhase({ sendMessage }) {
  const { state } = useGame();
  const { playerId, opponents, applyOutcomes } = state;
  const myInventory = state.playerInventories?.[playerId] || [];
  
  const [selectedIndex, setSelectedIndex] = useState(null);
  const selectedPowerup = selectedIndex !== null ? myInventory[selectedIndex] : null;
  const [selectedTarget, setSelectedTarget] = useState(null);
  const [applied, setApplied] = useState(false);

  const needsTarget = selectedPowerup && selectedPowerup !== 'shield';
  const puInfo = selectedPowerup ? POWERUPS[selectedPowerup] : null;

  // Reset local state when entering a new apply phase (new round)
  useEffect(() => {
    setSelectedIndex(null);
    setSelectedTarget(null);
    setApplied(false);
  }, [state.round]);

  const handleApply = () => {
    if (!selectedPowerup || applied) return;

    if (selectedPowerup === 'shield') {
      sendMessage({ type: 'apply_powerup', powerup: selectedPowerup, target_id: playerId });
      setApplied(true);
      return;
    }

    if (!selectedTarget) return;
    sendMessage({ type: 'apply_powerup', powerup: selectedPowerup, target_id: selectedTarget });
    setApplied(true);
  };

  // Show outcomes if available
  if (applyOutcomes.length > 0) {
    return (
      <div className="flex flex-col gap-4 animate-fade-in">
        <h2 className="text-xl font-black uppercase tracking-tight text-center" style={{ color: 'var(--color-primary-dark)' }}>
          ⚡ Round Results
        </h2>
        <div className="paper-card-solid flex flex-col gap-2">
          {applyOutcomes.map((o, i) => (
            <div key={i} className={`outcome-row ${o.result === 'applied' ? 'outcome-applied' : 'outcome-blocked'}`}>
              <span className="outcome-actor">{o.actor_name}</span>
              {' used '}
              <span className="outcome-pu">{POWERUPS[o.type]?.icon} {POWERUPS[o.type]?.name || o.type}</span>
              {' on '}
              <span className="outcome-target">{o.target_name}</span>
              {' → '}
              <span className="outcome-result">{o.result.replace(/_/g, ' ')}</span>
            </div>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-5 animate-fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-black uppercase tracking-tight" style={{ color: 'var(--color-primary-dark)' }}>
          Apply Phase
        </h2>
        <Timer />
      </div>

      {/* Inventory */}
      <div className="flex flex-col gap-2">
        <p className="flabel">🎒 Select Power-up</p>
        {myInventory.length === 0 ? (
          <div className="empty-inv">
            <span style={{ fontSize: '1.5rem' }}>📦</span>
            <p className="text-sm font-semibold" style={{ color: 'var(--color-text-light)' }}>
              Inventory empty — just wait for others.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-2 gap-2">
            {myInventory.map((pu, i) => {
              const info = POWERUPS[pu];
              return (
                <div key={i} 
                     className={`pu-card ${selectedIndex === i ? 'pu-selected' : ''} ${applied ? 'pu-disabled' : ''}`}
                     onClick={() => !applied && setSelectedIndex(i)}>
                  <div className="pu-icon-wrap" style={{ background: (info?.color || '#ddd') + '33' }}>
                    {info?.icon}
                  </div>
                  <div className="pu-name">{info?.name}</div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Target selection */}
      {needsTarget && !applied && (
        <div className="flex flex-col gap-2">
          <p className="flabel" style={{ color: 'var(--color-rose)' }}>🎯 Select Target</p>
          {opponents
            .filter(o => o.player_id !== playerId)
            .map(o => (
              <div
                key={o.player_id}
                className={`target-row ${selectedTarget === o.player_id ? 'target-selected' : ''}`}
                onClick={() => setSelectedTarget(o.player_id)}
              >
                <div>
                  <div className="font-bold text-sm">{o.name}</div>
                  <div className="target-score">
                    Score: {o.score?.toLocaleString()}
                  </div>
                </div>
                <span className="target-btn">
                  Target
                </span>
              </div>
            ))}
        </div>
      )}

      {/* Apply button */}
      {selectedPowerup && !applied && (
        <button
          className="btn-primary w-full"
          onClick={handleApply}
          disabled={needsTarget && !selectedTarget}
        >
          {selectedPowerup === 'shield' ? '🛡️ Activate Shield' : `⚡ Apply ${puInfo?.name}`}
        </button>
      )}

      {applied && (
        <div className="applied-banner">
          ✅ Power-up applied! Waiting for others...
        </div>
      )}
    </div>
  );
}
