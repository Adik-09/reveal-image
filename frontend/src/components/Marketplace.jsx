import { useState } from 'react';
import { useGame } from '../context/GameContext';
import { POWERUPS } from '../utils/constants';
import Timer from './Timer';
import '../CSS/Marketplace.css';

export default function Marketplace({ sendMessage }) {
  const { state } = useGame();
  const { purchasedPowerup, playerId } = state;
  const myScore = state.playerBalances?.[playerId] || 0;
  const myInventory = state.playerInventories?.[playerId] || [];
  const [error, setError] = useState('');

  const handleBuy = (key) => {
    if (purchasedPowerup) return;
    setError('');
    sendMessage({ type: 'buy_powerup', powerup: key });
  };

  return (
    <div className="flex flex-col gap-4 animate-fade-in">

      {/* ── Shop Header bar (matches mockup top strip) ── */}
      <div className="shop-topbar">
        <div className="shop-topbar-balance">
          <span className="shop-topbar-label">Your Balance</span>
          <span className="shop-topbar-num">{myScore.toLocaleString()} PTS</span>
        </div>
        <Timer />
      </div>

      {/* ── Title block ───────────────────────────────── */}
      <div className="shop-title-block">
        <h2 className="shop-title">POWER-UP SHOP</h2>
        <div className="shop-title-line" />
        <p className="shop-subtitle">Spend your points to crush 'em!</p>
      </div>

      {/* ── Inventory strip (compact) ─────────────────── */}
      {myInventory.length > 0 && (
        <div className="shop-inv-strip">
          <span className="flabel" style={{ marginBottom: 0 }}>🎒 Bag:</span>
          <div className="flex gap-1.5 flex-wrap">
            {myInventory.map((pu, i) => (
              <div key={i} className="inv-slot" title={POWERUPS[pu]?.name}>
                {POWERUPS[pu]?.icon}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── Power-up Grid ─────────────────────────────── */}
      <div className="grid grid-cols-2 gap-3">
        {Object.entries(POWERUPS).map(([key, pu]) => {
          const canAfford = myScore >= pu.price;
          const alreadyBought = !!purchasedPowerup;
          const isThisOne = purchasedPowerup === key;
          const disabled = (!canAfford || alreadyBought) && !isThisOne;

          return (
            <div
              key={key}
              id={`powerup-${key}`}
              className={`mkt-card ${isThisOne ? 'mkt-bought' : ''} ${disabled ? 'mkt-disabled' : ''}`}
              onClick={() => !disabled && !isThisOne && handleBuy(key)}
            >
              {/* Bought stamp */}
              {isThisOne && <div className="mkt-bought-badge">✓</div>}

              {/* Icon circle */}
              <div className="mkt-icon" style={{ background: pu.color + '33' }}>
                <span style={{ fontSize: '1.6rem' }}>{pu.icon}</span>
              </div>

              {/* Info */}
              <div className="mkt-name">{pu.name}</div>
              <div className="mkt-desc">{pu.desc}</div>

              {/* Price button */}
              <div className={`mkt-price-btn ${isThisOne ? 'mkt-price-bought' : ''} ${!canAfford && !isThisOne ? 'mkt-price-broke' : ''}`}>
                {isThisOne ? '✓ BOUGHT' : `${pu.price} PTS`}
              </div>
            </div>
          );
        })}
      </div>

      {/* ── Teaser strip (matches mockup bottom dashed oval) ── */}
      <div className="shop-teaser">
        🌟 New items arrive Sunday! Unlock the <em>Mystery Tile!</em>
      </div>

      {/* ── Status / Error ────────────────────────────── */}
      {purchasedPowerup && (
        <div className="applied-banner">
          ✅ You bought {POWERUPS[purchasedPowerup]?.icon} {POWERUPS[purchasedPowerup]?.name}!
        </div>
      )}
      {error && (
        <p className="text-sm font-bold text-center" style={{ color: 'var(--color-danger)' }}>
          {error}
        </p>
      )}

    </div>
  );
}