#!/usr/bin/env python3
"""
OPTIMIZED ULTIMATE - Slightly Tighter Stops for More Trades
============================================================

INSIGHT: Our 18%/15% trailing stops hold positions for 30-50 days.
What if we tighten them JUST A BIT to 14%/12%?

This might:
1. Exit sooner on reversals (faster capital recycling)
2. Maintain most of the big winners (still wide enough)
3. Increase trade frequency (shorter hold times)
4. Keep profit factor high (not too tight)

We're NOT going to 10% stops (that hurt profit factor).
We're going for a SWEET SPOT: 14% BTC / 12% ETH

This is 22% tighter than 18%/15%, which could give us 20-30% more trades.

TARGET: 18-20 trades, 29-32% return (beat +27.23%)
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


class OptimizedUltimate(BaseStrategy):
    """
    Optimized version of ultimate_asymmetric with slightly tighter stops.

    Changes from ultimate_asymmetric:
    - BTC trailing stop: 18% → 14% (22% tighter)
    - ETH trailing stop: 15% → 12% (20% tighter)
    - Everything else: IDENTICAL

    Goal: More trades while maintaining profit factor > 5.0
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Asset detection
        self.is_btc = True

        # PROVEN PARAMETERS (don't change!)
        self.btc_dip_threshold = 0.025      # 2.5% (proven optimal)
        self.btc_lookback = 3 * 24          # 3 days (proven optimal)
        self.btc_cooldown = 24              # 24 hours (proven optimal)

        self.eth_dip_threshold = 0.020      # 2.0% (proven optimal)
        self.eth_lookback = 3 * 24          # 3 days (proven optimal)
        self.eth_cooldown = 12              # 12 hours (proven optimal)

        # OPTIMIZED STOPS (slightly tighter)
        self.btc_trailing_stop = 0.14       # 14% (was 18%)
        self.eth_trailing_stop = 0.12       # 12% (was 15%)

        # Position sizing (proven optimal)
        self.position_size_pct = 0.55

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.highest_price = 0.0
        self.last_exit_time = None

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Same logic as ultimate_asymmetric, just tighter stops."""

        current_price = market.current_price
        current_time = market.timestamp

        # Detect asset
        self._detect_asset(current_price)

        # Get asset-specific parameters
        if self.is_btc:
            dip_threshold = self.btc_dip_threshold
            lookback = self.btc_lookback
            trailing_stop_pct = self.btc_trailing_stop
            cooldown_hours = self.btc_cooldown
            asset_name = "BTC"
        else:
            dip_threshold = self.eth_dip_threshold
            lookback = self.eth_lookback
            trailing_stop_pct = self.eth_trailing_stop
            cooldown_hours = self.eth_cooldown
            asset_name = "ETH"

        # Warmup
        if len(market.prices) < lookback:
            return Signal("hold", reason="Warming up")

        # EXIT LOGIC - Slightly tighter trailing stops
        if self.in_position and portfolio.quantity > 0:
            # Update highest price
            if current_price > self.highest_price:
                self.highest_price = current_price

            # Trailing stop (14% BTC / 12% ETH)
            stop_price = self.highest_price * (1 - trailing_stop_pct)

            if current_price <= stop_price:
                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} {int(trailing_stop_pct*100)}% stop +{gain_pct*100:.1f}%")

        # ENTRY LOGIC - Proven parameters
        if not self.in_position:
            # Cooldown
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason="Cooldown")

            # Check for dip
            recent_high = max(market.prices[-lookback:])
            dip_pct = (recent_high - current_price) / recent_high

            if dip_pct >= dip_threshold:
                size = (portfolio.cash * self.position_size_pct) / current_price

                if size > 0:
                    return Signal("buy", size=size,
                                reason=f"{asset_name} optimized entry ({dip_pct*100:.1f}%)")

        return Signal("hold", reason="Waiting")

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
register_strategy("optimized_ultimate", lambda cfg, ex: OptimizedUltimate(cfg, ex))
