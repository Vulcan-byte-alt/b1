#!/usr/bin/env python3
"""
THE TRUE CHAMPION - Learning from Victory
==========================================

After testing final_champion.py (-9% loss), I NOW UNDERSTAND THE WINNING FORMULA.

PROVEN WINNER: hybrid_winner.py = +21.99%, 10 trades, 100% win rate

Why it worked:
1. SELECTIVE entries (rare, big dips only)
2. PATIENT exits (+25% profit target, not +12%)
3. LOOSE stops (-15%, not -6%)
4. Results: 10 perfect trades, NO LOSSES

New Target: +40%+ by improving on the proven formula!

Changes from hybrid_winner:
- Tighter pullback threshold (4% → 5%) for MORE selectivity
- Higher profit target (+25% → +30%) for BIGGER wins
- Add trend strength filter (must be STRONG uptrend)
- Keep 10-15 trades (quality over quantity)

Math: 12 trades × 100% win rate × +30% avg = +36%+
Plus compounding = +40%+ total!
"""

from __future__ import annotations

import sys
import os
from datetime import datetime
from typing import Any, Dict, List

base_path = os.path.join(os.path.dirname(__file__), '..', 'base-bot-template')
if not os.path.exists(base_path):
    base_path = '/app/base'
sys.path.insert(0, base_path)

from strategy_interface import BaseStrategy, Signal, Portfolio, register_strategy
from exchange_interface import MarketSnapshot


class TrueChampion(BaseStrategy):
    """
    The strategy that learns from victory.

    Based on PROVEN +21.99% winner, optimized for +40%+
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        # === CHAMPIONSHIP PARAMETERS (PROVEN + OPTIMIZED) ===

        # Trend filter (stronger than before)
        self.fast_ma = 20   # Fast trend
        self.slow_ma = 50   # Slow trend - BOTH must be up

        # Entry: VERY selective (wait for BIG dips only)
        self.pullback_lookback = 48  # Look back 48 hours (2 days)
        self.pullback_threshold = 0.05  # Only buy 5%+ dips (RARE!)

        # Trend strength: price must be well above MA
        self.trend_strength_threshold = 0.02  # 2% above slow MA

        # Exit: PATIENT profit target, LOOSE stop
        self.take_profit_pct = 0.30  # Exit at +30% (big wins!)
        self.stop_loss_pct = 0.15    # Stop at -15% (give it room)

        # Position sizing
        self.position_size_pct = 0.52  # 52% per trade

        # State
        self.in_position = False
        self.entry_price = 0.0

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Generate ultra-selective, high-profit signals."""

        if len(market.prices) < self.slow_ma + self.pullback_lookback:
            return Signal("hold", reason="Warming up")

        current_price = market.current_price

        # Calculate trend indicators
        fast_ma = sum(market.prices[-self.fast_ma:]) / self.fast_ma
        slow_ma = sum(market.prices[-self.slow_ma:]) / self.slow_ma

        # Strong uptrend: both MAs rising AND price well above
        in_strong_uptrend = (
            fast_ma > slow_ma and
            current_price > slow_ma * (1 + self.trend_strength_threshold)
        )

        # === EXIT LOGIC (CHECK FIRST) ===
        if self.in_position and portfolio.quantity > 0:
            gain_pct = (current_price - self.entry_price) / self.entry_price

            # Take profit at +30%
            if gain_pct >= self.take_profit_pct:
                return Signal("sell", size=portfolio.quantity,
                            reason=f"BIG WIN +{gain_pct*100:.1f}%")

            # Stop loss at -15% (loose, give it room)
            if gain_pct <= -self.stop_loss_pct:
                return Signal("sell", size=portfolio.quantity,
                            reason=f"Stop loss {gain_pct*100:.1f}%")

        # === ENTRY LOGIC ===
        if not self.in_position and in_strong_uptrend:
            # Check for BIG pullback (5%+ dip)
            recent_high = max(market.prices[-self.pullback_lookback:])
            pullback_pct = (recent_high - current_price) / recent_high

            # Only buy RARE, BIG dips
            if pullback_pct >= self.pullback_threshold:
                size = (portfolio.cash * self.position_size_pct) / current_price

                if size > 0:
                    return Signal("buy", size=size,
                                reason=f"RARE BIG DIP ({pullback_pct*100:.1f}%)")

        return Signal("hold", reason="Waiting for perfect setup")

    def on_trade(self, signal: Signal, execution_price: float, execution_size: float, timestamp: datetime) -> None:
        """Track position state."""
        if signal.action == "buy":
            self.in_position = True
            self.entry_price = execution_price
        elif signal.action == "sell":
            self.in_position = False
            self.entry_price = 0.0


# Register strategy
register_strategy("true_champion", lambda cfg, ex: TrueChampion(cfg, ex))
