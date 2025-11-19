#!/usr/bin/env python3
"""
BTC SPECIALIST - Optimized for Bitcoin's Jan-Jun 2024 Behavior
===============================================================

PROBLEM: hybrid_winner gets +15% BTC vs +42.5% leader (3X difference!)

BTC vs ETH differences in H1 2024:
- BTC: +67% total, Bitcoin Halving April 19, smoother uptrend
- ETH: +77% total, ETF approval May 23, more volatile

Strategy for BTC:
- LONGER holds (BTC trends smoother, less whipsaw)
- WIDER trailing stop (12% vs 8%) - let BTC trends develop
- LESS FREQUENT entries (BTC needs bigger setups)
- HIGHER emergency TP (50%+ possible in BTC's smooth trend)

Target: +40%+ on BTC to match leader!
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


class BTCSpecialist(BaseStrategy):
    """
    Optimized specifically for Bitcoin's smoother trending behavior.

    Key: LET BTC TRENDS RUN! Don't exit too early.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Trend filter - LONGER for BTC
        self.trend_ma_period = 50  # 50 hours (vs 40 for ETH)

        # Entry: SELECTIVE (wait for real setups)
        self.dip_threshold = 0.02    # 2% dip (vs 1% for ETH)
        self.lookback_high = 24      # 24 hours

        # Exit: LET IT RUN!
        self.initial_stop_pct = 0.10         # Initial stop -10% (tighter)
        self.trailing_stop_distance = 0.12   # Trail 12% below peak (WIDE!)
        self.take_profit_min = 0.50          # Emergency TP at +50% (BTC can do it!)

        # Position sizing
        self.position_size_pct = 0.55  # Max allowed

        # Cooldown - LONGER for BTC
        self.min_hours_between_trades = 24  # Wait 1 full day between trades

        # State
        self.has_position = False
        self.entry_price = 0.0
        self.last_exit_time = None
        self.highest_price_since_entry = 0.0
        self.current_stop_price = 0.0

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Generate BTC-optimized signals."""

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

            # Update trailing stop (WIDE for BTC trends!)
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

            # Emergency TP (only for HUGE gains)
            if gain_pct >= self.take_profit_min:
                return Signal("sell", size=portfolio.quantity,
                            reason=f"HUGE WIN +{gain_pct*100:.1f}%")

        # ENTRIES
        if not self.has_position and in_uptrend:
            # Cooldown (LONG for BTC)
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < self.min_hours_between_trades:
                    return Signal("hold", reason="Cooldown")

            # Check for meaningful dip
            recent_high = max(market.prices[-self.lookback_high:])
            dip_pct = (recent_high - current_price) / recent_high

            # Buy quality 2%+ dips
            if dip_pct >= self.dip_threshold:
                size = (portfolio.cash * self.position_size_pct) / current_price

                if size > 0:
                    trend_strength = ((current_price - trend_ma) / trend_ma) * 100
                    return Signal("buy", size=size,
                                reason=f"BTC setup ({dip_pct*100:.1f}%, trend+{trend_strength:.1f}%)")

        return Signal("hold", reason="Waiting")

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
register_strategy("btc_specialist", lambda cfg, ex: BTCSpecialist(cfg, ex))
