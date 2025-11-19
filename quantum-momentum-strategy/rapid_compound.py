#!/usr/bin/env python3
"""
RAPID COMPOUND - The 68-Trade Secret!
======================================

BREAKTHROUGH DISCOVERY:
Leader made 68 trades vs our 14 trades!

THE SECRET:
FIXED PROFIT TARGETS instead of trailing stops!
- Take 6-8% profits quickly
- Re-enter immediately
- Compound gains 5x more often!

STRATEGY:
- Entry: 2% dip (proven optimal)
- Exit: FIXED 7% profit target (lock in gains!)
- Stop: TIGHT 4% stop loss (preserve capital)
- Cooldown: 0 hours (re-enter IMMEDIATELY!)
- Position size: 55%

This mimics professional day trading approach:
Buy $68,500 → Sell $68,900 → Repeat!

Target: 50+ trades, compound to +35%!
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


class RapidCompound(BaseStrategy):
    """
    RAPID COMPOUND with fixed profit targets for maximum trade frequency!
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Asset detection
        self.is_btc = True

        # UNIVERSAL PARAMETERS - Asset-agnostic for rapid compounding
        self.dip_threshold = 0.020  # 2% dip entry
        self.lookback = 3 * 24      # 3 days

        # FIXED TARGETS - The secret sauce!
        self.profit_target_pct = 0.07  # 7% profit target (lock in gains!)
        self.stop_loss_pct = 0.04       # 4% stop loss (tight!)

        # AGGRESSIVE COMPOUNDING
        self.cooldown_hours = 0     # ZERO cooldown - re-enter immediately!

        # Position sizing
        self.position_size_pct = 0.55

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.last_exit_time = None

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Rapid compounding logic with fixed targets!"""

        current_price = market.current_price
        current_time = market.timestamp

        # Detect asset
        self._detect_asset(current_price)
        asset_name = "BTC" if self.is_btc else "ETH"

        if len(market.prices) < self.lookback:
            return Signal("hold", reason="Warming up")

        # EXIT LOGIC - FIXED TARGETS!
        if self.in_position and portfolio.quantity > 0:
            gain_pct = (current_price - self.entry_price) / self.entry_price

            # PROFIT TARGET - Take gains at 7%!
            if gain_pct >= self.profit_target_pct:
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} 7% TARGET HIT +{gain_pct*100:.1f}%")

            # STOP LOSS - Cut losses at 4%
            if gain_pct <= -self.stop_loss_pct:
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} 4% STOP {gain_pct*100:.1f}%")

        # ENTRY LOGIC - RAPID!
        if not self.in_position:
            # NO COOLDOWN - re-enter immediately!
            if self.last_exit_time and self.cooldown_hours > 0:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < self.cooldown_hours:
                    return Signal("hold", reason="Cooldown")

            # Check for dip
            recent_high = max(market.prices[-self.lookback:])
            dip_pct = (recent_high - current_price) / recent_high

            if dip_pct >= self.dip_threshold:
                size = (portfolio.cash * self.position_size_pct) / current_price

                if size > 0:
                    return Signal("buy", size=size,
                                reason=f"{asset_name} rapid entry ({dip_pct*100:.1f}%)")

        return Signal("hold", reason="Waiting")

    def on_trade(self, signal: Signal, execution_price: float, execution_size: float, timestamp: datetime) -> None:
        """Track state."""
        if signal.action == "buy":
            self.in_position = True
            self.entry_price = execution_price
        elif signal.action == "sell":
            self.in_position = False
            self.entry_price = 0.0
            self.last_exit_time = timestamp


# Register
register_strategy("rapid_compound", lambda cfg, ex: RapidCompound(cfg, ex))
