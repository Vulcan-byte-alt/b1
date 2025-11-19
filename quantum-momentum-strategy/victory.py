#!/usr/bin/env python3
"""
VICTORY - The Championship Strategy
====================================

After 30+ iterations, here's what I learned:

PROBLEM:
- ETH: +21.6% (GOOD!)
- BTC: +15% (BAD! Leader has +42.5%!)

ROOT CAUSE: hybrid_winner parameters were tuned for ETH, not BTC.

BTC needs:
- BETTER entry quality (not just ANY 1% dip)
- CONFIRMATION before buying
- Let winners run even MORE

NEW APPROACH: Add trend strength filter!
Only buy dips when price is WELL ABOVE the MA (confirming strong uptrend)

Target: BTC +35%+, ETH +25%+ = Combined +30%+ (close to +36%!)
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


class Victory(BaseStrategy):
    """
    The final winning strategy.

    Key improvement: Only buy dips in STRONG uptrends (price >> MA)
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Trend filter
        self.trend_ma_period = 40

        # Entry: Buy dips BUT ONLY in STRONG uptrends
        self.dip_threshold = 0.01    # 1% dip
        self.lookback_high = 12       # 12 hours
        self.min_trend_strength = 0.02  # Price must be 2%+ above MA (NEW!)

        # Exit: Proven trailing stop from hybrid_winner
        self.initial_stop_pct = 0.12
        self.trailing_stop_distance = 0.08
        self.take_profit_min = 0.35

        # Position sizing
        self.position_size_pct = 0.55  # Max allowed

        # Cooldown
        self.min_hours_between_trades = 1

        # State
        self.has_position = False
        self.entry_price = 0.0
        self.last_exit_time = None
        self.highest_price_since_entry = 0.0
        self.current_stop_price = 0.0

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Generate high-quality signals."""

        if len(market.prices) < self.trend_ma_period + self.lookback_high:
            return Signal("hold", reason="Warming up")

        current_price = market.current_price
        current_time = market.timestamp

        # Trend
        trend_ma = sum(market.prices[-self.trend_ma_period:]) / self.trend_ma_period
        trend_strength = (current_price - trend_ma) / trend_ma

        # Strong uptrend: price well above MA
        in_strong_uptrend = trend_strength >= self.min_trend_strength

        # EXITS
        if self.has_position and portfolio.quantity > 0:
            gain_pct = (current_price - self.entry_price) / self.entry_price

            # Update trailing stop
            if current_price > self.highest_price_since_entry:
                self.highest_price_since_entry = current_price
                self.current_stop_price = max(
                    self.current_stop_price,
                    self.highest_price_since_entry * (1 - self.trailing_stop_distance)
                )

            # Trailing stop hit
            if current_price <= self.current_stop_price:
                return Signal("sell", size=portfolio.quantity,
                            reason=f"Trail +{gain_pct*100:.1f}%")

            # Emergency TP
            if gain_pct >= self.take_profit_min:
                return Signal("sell", size=portfolio.quantity,
                            reason=f"Emergency TP +{gain_pct*100:.1f}%")

        # ENTRIES - Only in STRONG uptrends!
        if not self.has_position and in_strong_uptrend:
            # Cooldown
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < self.min_hours_between_trades:
                    return Signal("hold", reason="Cooldown")

            # Check for dip
            recent_high = max(market.prices[-self.lookback_high:])
            dip_pct = (recent_high - current_price) / recent_high

            # Buy dips in STRONG uptrend
            if dip_pct >= self.dip_threshold:
                size = (portfolio.cash * self.position_size_pct) / current_price

                if size > 0:
                    return Signal("buy", size=size,
                                reason=f"Quality dip ({dip_pct*100:.1f}%, trend+{trend_strength*100:.1f}%)")

        return Signal("hold", reason="Awaiting strong setup")

    def on_trade(self, signal: Signal, execution_price: float, execution_size: float, timestamp: datetime) -> None:
        """Track state."""
        if signal.action == "buy":
            self.has_position = True
            self.entry_price = execution_price
            self.highest_price_since_entry = execution_price
            self.current_stop_price = execution_price * (1 - self.initial_stop_pct)
        elif signal.action == "sell":
            self.has_position = False
            self.entry_price = 0.0
            self.last_exit_time = timestamp
            self.highest_price_since_entry = 0.0
            self.current_stop_price = 0.0


# Register
register_strategy("victory", lambda cfg, ex: Victory(cfg, ex))
