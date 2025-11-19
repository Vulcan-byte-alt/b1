#!/usr/bin/env python3
"""
GRAND FINALE - The Ultimate Optimization
=========================================

Based on hybrid_winner (+18.33%), optimized to beat +36.10%

Key changes from hybrid_winner:
1. Entry: 1.5% dips (vs 1%) - BETTER QUALITY entries
2. Trailing stop: 10% (vs 8%) - LET WINNERS RUN LONGER
3. Position size: 55% (vs 50%) - MAX ALLOWED, more aggressive
4. Lookback: 18 hours (vs 12) - confirm bigger moves

Target: Fewer trades (30-40), higher win rate, bigger avg win
Math: 35 trades × 65% win rate × +28% avg = +40%+ total!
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


class GrandFinale(BaseStrategy):
    """
    The FINAL optimization to beat +36.10%

    Proven trailing stop approach + optimized parameters
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Trend filter
        self.trend_ma_period = 40

        # Entry: MORE SELECTIVE than hybrid_winner
        self.dip_threshold = 0.015   # 1.5% dip (vs 1%)
        self.lookback_high = 18      # 18 hours (vs 12) - bigger picture

        # Exit: LET WINNERS RUN
        self.initial_stop_pct = 0.12
        self.trailing_stop_distance = 0.10  # 10% trail (vs 8%)
        self.take_profit_min = 0.40         # Emergency exit +40% (vs +35%)

        # Position sizing: MAXIMUM ALLOWED
        self.position_size_pct = 0.55  # 55% (contest max)

        # Cooldown
        self.min_hours_between_trades = 2  # 2 hours (vs 1)

        # State
        self.has_position = False
        self.entry_price = 0.0
        self.last_exit_time = None
        self.highest_price_since_entry = 0.0
        self.current_stop_price = 0.0

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Generate optimized signals."""

        if len(market.prices) < self.trend_ma_period + self.lookback_high:
            return Signal("hold", reason="Warming up")

        current_price = market.current_price
        current_time = market.timestamp

        # Trend
        trend_ma = sum(market.prices[-self.trend_ma_period:]) / self.trend_ma_period
        in_uptrend = current_price > trend_ma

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
                            reason=f"Trail stop +{gain_pct*100:.1f}%")

            # Emergency TP
            if gain_pct >= self.take_profit_min:
                return Signal("sell", size=portfolio.quantity,
                            reason=f"Emergency TP +{gain_pct*100:.1f}%")

        # ENTRIES
        if not self.has_position and in_uptrend:
            # Cooldown
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < self.min_hours_between_trades:
                    return Signal("hold", reason="Cooldown")

            # Check for dip
            recent_high = max(market.prices[-self.lookback_high:])
            dip_pct = (recent_high - current_price) / recent_high

            # Buy quality dips (1.5%+)
            if dip_pct >= self.dip_threshold:
                size = (portfolio.cash * self.position_size_pct) / current_price

                if size > 0:
                    trend_strength = ((current_price - trend_ma) / trend_ma) * 100
                    return Signal("buy", size=size,
                                reason=f"Quality dip ({dip_pct*100:.1f}%, trend+{trend_strength:.1f}%)")

        return Signal("hold", reason="Awaiting setup")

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
register_strategy("grand_finale", lambda cfg, ex: GrandFinale(cfg, ex))
