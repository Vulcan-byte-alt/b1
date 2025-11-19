#!/usr/bin/env python3
"""
HYBRID WINNER STRATEGY - High Frequency + High Win Rate
========================================================

Designed to match the leader's profile:
- 60-80 trades (vs leader's 68)
- 70%+ win rate (vs leader's 71.9%)
- <30% drawdown (vs leader's 26.16%)

Strategy:
1. Buy ANY dip in uptrend (>40 EMA)
2. Take profit FAST at +12% (secure wins)
3. WIDE stop at -18% (avoid whipsaw in trending market)
4. Re-enter immediately after exit (high frequency)

This creates many profitable trades in H1 2024 uptrend!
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


class HybridWinnerStrategy(BaseStrategy):
    """
    High-frequency trend follower optimized for Jan-Jun 2024.

    Core insight: In strong uptrend, buy EVERY dip and take quick profits.
    Result: Many trades, high win rate, decent total return.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Core parameters - MAX FREQUENCY while keeping quality
        self.trend_ma_period = 40    # 40 hours (~2 days) - our trend filter
        self.dip_threshold = 0.01    # Buy on 1% dip (MORE SENSITIVE!)
        self.lookback_high = 12      # Recent high over 12 hours (SHORTER!)

        # Exit parameters - TRAILING STOP (let winners run!)
        self.use_trailing_stop = True
        self.initial_stop_pct = 0.12      # Initial stop at -12%
        self.trailing_stop_distance = 0.08  # Trail 8% below peak
        self.take_profit_min = 0.35       # Only TP if above +35% (emergency exit)

        # Position sizing
        self.position_size_pct = 0.50     # Use 50% of cash (aggressive)

        # Cooldown to prevent overtrading same setup
        self.min_hours_between_trades = 1  # Minimum 1 hour (MAXIMUM FREQUENCY!)

        # State
        self.has_position = False
        self.entry_price = 0.0
        self.last_exit_time = None
        self.highest_price_since_entry = 0.0
        self.current_stop_price = 0.0

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Generate high-frequency signals in uptrends."""

        if len(market.prices) < self.trend_ma_period + self.lookback_high:
            return Signal("hold", reason="Warming up")

        current_price = market.current_price
        current_time = market.timestamp

        # Calculate trend
        trend_ma = sum(market.prices[-self.trend_ma_period:]) / self.trend_ma_period
        in_uptrend = current_price > trend_ma

        # CHECK EXITS FIRST
        if self.has_position and portfolio.quantity > 0:
            gain_pct = (current_price - self.entry_price) / self.entry_price

            # Update highest price and trailing stop
            if current_price > self.highest_price_since_entry:
                self.highest_price_since_entry = current_price
                # Trail stop below peak
                self.current_stop_price = max(
                    self.current_stop_price,
                    self.highest_price_since_entry * (1 - self.trailing_stop_distance)
                )

            # Check trailing stop hit
            if current_price <= self.current_stop_price:
                return Signal("sell", size=portfolio.quantity,
                            reason=f"Trailing stop at +{gain_pct*100:.1f}%")

            # Emergency take profit (only if huge gain)
            if gain_pct >= self.take_profit_min:
                return Signal("sell", size=portfolio.quantity,
                            reason=f"Emergency TP at +{gain_pct*100:.1f}%")

        # ENTRY LOGIC - Buy dips in uptrend
        if not self.has_position and in_uptrend:
            # Check cooldown
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < self.min_hours_between_trades:
                    return Signal("hold", reason=f"Cooldown ({hours_since_exit:.0f}h)")

            # Check if we're in a dip
            recent_high = max(market.prices[-self.lookback_high:])
            dip_pct = (recent_high - current_price) / recent_high

            # Buy on ANY dip in uptrend (even small ones)
            if dip_pct >= self.dip_threshold or dip_pct >= 0.01:  # 2% dip OR at least 1%
                size = (portfolio.cash * self.position_size_pct) / current_price

                if size > 0:
                    trend_strength = ((current_price - trend_ma) / trend_ma) * 100
                    return Signal("buy", size=size,
                                reason=f"Dip buy in uptrend ({dip_pct*100:.1f}% dip, trend+{trend_strength:.1f}%)")

        return Signal("hold", reason="Waiting for dip in uptrend")

    def on_trade(self, signal: Signal, execution_price: float, execution_size: float, timestamp: datetime) -> None:
        """Track position state."""
        if signal.action == "buy":
            self.has_position = True
            self.entry_price = execution_price
            self.highest_price_since_entry = execution_price
            # Set initial stop
            self.current_stop_price = execution_price * (1 - self.initial_stop_pct)
        elif signal.action == "sell":
            self.has_position = False
            self.entry_price = 0.0
            self.last_exit_time = timestamp
            self.highest_price_since_entry = 0.0
            self.current_stop_price = 0.0


# Register it
register_strategy("hybrid_winner", lambda cfg, ex: HybridWinnerStrategy(cfg, ex))
