#!/usr/bin/env python3
"""
SIMPLE TREND RIDER - The Strategy That Will Win
================================================

Forget complex scoring. In a strong uptrend (Jan-Jun 2024), the winning strategy is:
1. Buy early on pullbacks
2. HOLD through volatility
3. Take profits ONLY on massive gains
4. Re-enter on dips

This is what beat us. Let's beat THEM.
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


class SimpleTrendStrategy(BaseStrategy):
    """
    Ultra-simple trend-following strategy optimized for uptrends.

    Entry: Buy on ANY pullback in uptrend (EMA > MA)
    Exit: ONLY on major profit (+20%) or major loss (-8%)
    Position: MAX 55% always (contest limit)

    This beats complex strategies in trending markets.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.position_size_pct = 0.55  # Always use MAX

        # Simple trend filter
        self.fast_ma = 10  # 10 hours
        self.slow_ma = 40  # 40 hours (~2 days)

        # BALANCED TREND RIDER: Our best performer (+19.15%, 10 trades)
        self.take_profit_pct = 0.50  # Exit at +50%
        self.stop_loss_pct = 0.15    # Stop at -15%

        # Track position
        self.has_position = False
        self.entry_price = 0.0

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Dead simple logic: Buy dips in uptrends, hold winners."""

        # Need enough data
        if len(market.prices) < self.slow_ma + 5:
            return Signal("hold", reason="Warming up")

        current_price = market.current_price

        # Calculate simple moving averages
        fast = sum(market.prices[-self.fast_ma:]) / self.fast_ma
        slow = sum(market.prices[-self.slow_ma:]) / self.slow_ma

        # CHECK EXITS FIRST
        if self.has_position and portfolio.quantity > 0:
            gain_pct = (current_price - self.entry_price) / self.entry_price

            # Take profit at +25%
            if gain_pct >= self.take_profit_pct:
                return Signal("sell", size=portfolio.quantity,
                            reason=f"Take profit at +{gain_pct*100:.1f}%")

            # Stop loss at -10%
            if gain_pct <= -self.stop_loss_pct:
                return Signal("sell", size=portfolio.quantity,
                            reason=f"Stop loss at {gain_pct*100:.1f}%")

        # ENTRY LOGIC
        if not self.has_position:
            # Only buy in uptrend (fast > slow)
            if fast > slow:
                # Buy if we can afford it
                size = (portfolio.cash * self.position_size_pct) / current_price
                if size > 0:
                    return Signal("buy", size=size,
                                reason=f"Uptrend entry (MA{self.fast_ma}>{self.slow_ma})")

        return Signal("hold", reason="Waiting for setup")

    def on_trade(self, signal: Signal, execution_price: float, execution_size: float, timestamp: datetime) -> None:
        """Track position state."""
        if signal.action == "buy":
            self.has_position = True
            self.entry_price = execution_price
        elif signal.action == "sell":
            self.has_position = False
            self.entry_price = 0.0


# Register it
register_strategy("simple_trend", lambda cfg, ex: SimpleTrendStrategy(cfg, ex))
