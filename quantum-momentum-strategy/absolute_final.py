#!/usr/bin/env python3
"""
ABSOLUTE FINAL - The Winning Formula Revealed!
===============================================

CRITICAL DISCOVERY:
- BTC HODL: +23.77%
- Leader BTC: +42.5% (+18.7 points MORE through COMPOUNDING!)

The secret: AGGRESSIVE RE-ENTRY after wins to compound gains!

NEW STRATEGY:
1. Buy quality dips (2.5%)
2. WIDE stops (18%) to capture +50% moves
3. NO COOLDOWN after WINS - re-enter immediately!
4. LONGER cooldown after LOSSES - avoid bad markets
5. Be MORE SELECTIVE to avoid losses (add trend filter!)

This should push us to +30%+!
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


class AbsoluteFinal(BaseStrategy):
    """
    The FINAL winning strategy based on compounding insight!
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Entry: Quality dips + trend confirmation
        self.dip_threshold = 0.025  # 2.5% dip
        self.lookback_for_high = 3 * 24  # 3 days
        self.trend_ma = 50  # Trend filter

        # Exit: PROVEN OPTIMAL
        self.trailing_stop_pct = 0.18  # 18%

        # Position sizing
        self.position_size_pct = 0.55

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.highest_price = 0.0
        self.last_exit_time = None
        self.last_trade_was_win = None

        # AGGRESSIVE COMPOUNDING: No cooldown after wins!
        self.cooldown_after_win = 0      # ZERO! Re-enter immediately!
        self.cooldown_after_loss = 48    # 2 days after loss

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Compound aggressively by re-entering after wins!"""

        if len(market.prices) < max(self.lookback_for_high, self.trend_ma):
            return Signal("hold", reason="Warming up")

        current_price = market.current_price
        current_time = market.timestamp

        # Calculate trend
        ma = sum(market.prices[-self.trend_ma:]) / self.trend_ma
        in_uptrend = current_price > ma

        # EXIT LOGIC
        if self.in_position and portfolio.quantity > 0:
            # Update highest price
            if current_price > self.highest_price:
                self.highest_price = current_price

            # Trailing stop
            stop_price = self.highest_price * (1 - self.trailing_stop_pct)

            if current_price <= stop_price:
                gain_pct = (current_price - self.entry_price) / self.entry_price

                # Track win/loss for smart cooldown
                self.last_trade_was_win = gain_pct > 0

                return Signal("sell", size=portfolio.quantity,
                            reason=f"Trail stop +{gain_pct*100:.1f}%")

        # ENTRY LOGIC - Only in uptrend!
        if not self.in_position and in_uptrend:
            # SMART cooldown based on last trade result
            if self.last_exit_time and self.last_trade_was_win is not None:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                required_cooldown = self.cooldown_after_win if self.last_trade_was_win else self.cooldown_after_loss

                if hours_since_exit < required_cooldown:
                    return Signal("hold", reason="Cooldown")

            # Check for dip
            recent_high = max(market.prices[-self.lookback_for_high:])
            dip_pct = (recent_high - current_price) / recent_high

            if dip_pct >= self.dip_threshold:
                size = (portfolio.cash * self.position_size_pct) / current_price

                if size > 0:
                    trend_str = ((current_price - ma) / ma) * 100
                    return Signal("buy", size=size,
                                reason=f"Dip in uptrend ({dip_pct*100:.1f}%, trend+{trend_str:.1f}%)")

        return Signal("hold", reason="Waiting for uptrend dip")

    def on_trade(self, signal: Signal, execution_price: float, execution_size: float, timestamp: datetime) -> None:
        """Track state."""
        if signal.action == "buy":
            self.in_position = True
            self.entry_price = execution_price
            self.highest_price = execution_price
        elif signal.action == "sell":
            self.in_position = False
            self.entry_price = 0.0
            self.highest_price = 0.0
            self.last_exit_time = timestamp


# Register
register_strategy("absolute_final", lambda cfg, ex: AbsoluteFinal(cfg, ex))
