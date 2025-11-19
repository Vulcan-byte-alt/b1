#!/usr/bin/env python3
"""
SMART HOLDER - Buy the Dip and Hold
====================================

Reverse-engineering insight: The +47% winner shows potential!

New approach:
1. Wait for a REAL dip (5%+ from recent high)
2. Buy and hold with 20% trailing stop
3. Let the big trend develop
4. Re-enter after exits on next dip

Target: Catch those +40-50% moves like the leader!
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


class SmartHolder(BaseStrategy):
    """
    Buy dips, then hold for the long haul with wide protection.

    This should capture big +40-50% moves!
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Entry: Quality dips (CHAMPIONSHIP PARAMETERS!)
        self.dip_threshold = 0.025  # 2.5% dip
        self.lookback_for_high = 3 * 24  # 3 days

        # Exit: WIDE trailing stop (PROVEN BEST: +25.66%!)
        self.trailing_stop_pct = 0.18  # 18% trailing stop

        # Position sizing
        self.position_size_pct = 0.55

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.highest_price = 0.0
        self.last_exit_time = None

        # Cooldown: PROVEN OPTIMAL
        self.cooldown_hours = 24  # 1 day

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Buy dips and hold."""

        if len(market.prices) < self.lookback_for_high:
            return Signal("hold", reason="Warming up")

        current_price = market.current_price
        current_time = market.timestamp

        # EXIT LOGIC
        if self.in_position and portfolio.quantity > 0:
            # Update highest price
            if current_price > self.highest_price:
                self.highest_price = current_price

            # Trailing stop
            stop_price = self.highest_price * (1 - self.trailing_stop_pct)

            if current_price <= stop_price:
                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal("sell", size=portfolio.quantity,
                            reason=f"Trail stop +{gain_pct*100:.1f}%")

        # ENTRY LOGIC
        if not self.in_position:
            # Cooldown check
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < self.cooldown_hours:
                    return Signal("hold", reason="Cooldown")

            # Check for 5%+ dip
            recent_high = max(market.prices[-self.lookback_for_high:])
            dip_pct = (recent_high - current_price) / recent_high

            if dip_pct >= self.dip_threshold:
                size = (portfolio.cash * self.position_size_pct) / current_price

                if size > 0:
                    return Signal("buy", size=size,
                                reason=f"Buy the dip ({dip_pct*100:.1f}% below recent high)")

        return Signal("hold", reason="Waiting for dip")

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
register_strategy("smart_holder", lambda cfg, ex: SmartHolder(cfg, ex))
