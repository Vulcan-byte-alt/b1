#!/usr/bin/env python3
"""
BUY-AND-HOLD TESTER - Reverse Engineering the Leader
=====================================================

Testing hypothesis: Leader uses near buy-and-hold approach.

Variations to test:
1. Pure buy-and-hold (baseline)
2. Buy early, sell near peak, rebuy dip
3. Buy-and-hold with trailing stop
4. Buy-and-hold with profit protection

Target: Understand how to get +42.5% on BTC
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


class BuyHoldTester(BaseStrategy):
    """
    Testing buy-and-hold variations to understand leader's approach.

    Version 1: Buy early, hold with WIDE trailing stop (15%)
    This should capture most of the +67% rally while avoiding the June crash.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Strategy: Buy early, hold long with WIDE protection
        self.bought = False
        self.entry_price = 0.0
        self.highest_price = 0.0

        # VERY WIDE trailing stop to let big trends develop
        self.trailing_stop_pct = 0.20  # 20% below peak (VERY WIDE!)

        # Buy conditions (wait for initial shake-out)
        self.min_data_points = 24 * 14  # Wait 2 weeks before first buy

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Buy early and hold with trailing stop."""

        if len(market.prices) < self.min_data_points:
            return Signal("hold", reason="Waiting for data")

        current_price = market.current_price

        # BUY LOGIC: Buy as soon as we have enough data
        if not self.bought and portfolio.cash > 100:
            # Use 55% of capital (max allowed)
            size = (portfolio.cash * 0.55) / current_price
            return Signal("buy", size=size, reason="Early buy-and-hold entry")

        # EXIT LOGIC: Only exit if trailing stop hit
        if self.bought and portfolio.quantity > 0:
            # Update highest price
            if current_price > self.highest_price:
                self.highest_price = current_price

            # Calculate trailing stop level
            stop_price = self.highest_price * (1 - self.trailing_stop_pct)

            # Check if stop hit
            if current_price <= stop_price:
                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal("sell", size=portfolio.quantity,
                            reason=f"Trailing stop hit at +{gain_pct*100:.1f}%")

        return Signal("hold", reason="Holding long-term position")

    def on_trade(self, signal: Signal, execution_price: float, execution_size: float, timestamp: datetime) -> None:
        """Track state."""
        if signal.action == "buy":
            self.bought = True
            self.entry_price = execution_price
            self.highest_price = execution_price
        elif signal.action == "sell":
            self.bought = False
            # Don't rebuy - test single long hold


# Register
register_strategy("buy_hold_tester", lambda cfg, ex: BuyHoldTester(cfg, ex))
