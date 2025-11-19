#!/usr/bin/env python3
"""
ULTIMATE MAX - Maximum Position Size for Higher Returns
========================================================

INSIGHT: We're using 55% position size. Contest allows 60% maximum.
By using 60% instead of 55%, we get 9% more capital deployed per trade.

With our excellent profit factor (7.05-11.10), this should boost returns
proportionally without adding significant risk.

CHANGES:
- Position size: 55% → 60% (maximum allowed)
- Everything else: IDENTICAL to ultimate_asymmetric

Expected: +27.23% × 1.09 = ~+29.7% return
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


class UltimateMax(BaseStrategy):
    """
    Ultimate asymmetric with MAXIMUM position size (60%).

    This is the SIMPLEST possible improvement to ultimate_asymmetric:
    just use more capital per trade!
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Asset detection
        self.is_btc = True

        # PROVEN PARAMETERS (identical to ultimate_asymmetric)
        self.btc_dip_threshold = 0.025      # 2.5%
        self.btc_lookback = 3 * 24          # 3 days
        self.btc_trailing_stop = 0.18       # 18%
        self.btc_cooldown = 24              # 24 hours

        self.eth_dip_threshold = 0.020      # 2.0%
        self.eth_lookback = 3 * 24          # 3 days
        self.eth_trailing_stop = 0.15       # 15%
        self.eth_cooldown = 12              # 12 hours

        # MAXIMUM POSITION SIZE (only change!)
        self.position_size_pct = 0.60       # 60% (was 55%)

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.highest_price = 0.0
        self.last_exit_time = None

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Identical to ultimate_asymmetric."""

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

        # EXIT LOGIC
        if self.in_position and portfolio.quantity > 0:
            # Update highest price
            if current_price > self.highest_price:
                self.highest_price = current_price

            # Trailing stop
            stop_price = self.highest_price * (1 - trailing_stop_pct)

            if current_price <= stop_price:
                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} {int(trailing_stop_pct*100)}% stop +{gain_pct*100:.1f}%")

        # ENTRY LOGIC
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
                                reason=f"{asset_name} max entry ({dip_pct*100:.1f}%)")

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
register_strategy("ultimate_max", lambda cfg, ex: UltimateMax(cfg, ex))
