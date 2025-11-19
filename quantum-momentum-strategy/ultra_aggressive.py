#!/usr/bin/env python3
"""
ULTRA AGGRESSIVE STRATEGY - Attempt #2 (v3)
============================================

PROBLEM: Trend filters are too restrictive (0 BTC trades!)

SOLUTION: Go ULTRA AGGRESSIVE
- BTC: 1.2% dips, 1-day lookback, 4hr cooldown, 14% stops
- ETH: Keep proven 2.0% dips

TARGET: Match Qinglei's 68 trades through HIGH FREQUENCY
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


class UltraAggressive(BaseStrategy):
    """
    Ultra aggressive dip-buying for high trade frequency.
    No complex filters - just buy dips aggressively.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # ===== BTC ULTRA AGGRESSIVE =====
        self.btc_dip_threshold = 0.012       # 1.2% (VERY aggressive!)
        self.btc_lookback = 1 * 24           # 1 day (short for frequency)
        self.btc_trailing_stop = 0.14        # 14% (tight for quick exits)
        self.btc_cooldown = 4                # 4 hours (HIGH frequency!)

        # ===== ETH PROVEN PARAMETERS =====
        self.eth_dip_threshold = 0.020       # 2.0% (keep proven)
        self.eth_lookback = 3 * 24           # 3 days
        self.eth_trailing_stop = 0.15        # 15%
        self.eth_cooldown = 12               # 12 hours

        # Position sizing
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
        """Ultra aggressive dip-buying - no filters!"""

        current_price = market.current_price
        current_time = market.timestamp

        self._detect_asset(current_price)

        # Get asset-specific parameters
        if self.is_btc:
            dip_threshold = self.btc_dip_threshold
            lookback = self.btc_lookback
            trailing_stop_pct = self.btc_trailing_stop
            cooldown_hours = self.btc_cooldown
            asset_name = "BTC"
        else:  # ETH
            dip_threshold = self.eth_dip_threshold
            lookback = self.eth_lookback
            trailing_stop_pct = self.eth_trailing_stop
            cooldown_hours = self.eth_cooldown
            asset_name = "ETH"

        # Wait for data
        if len(market.prices) < lookback:
            return Signal("hold", reason="Warming up")

        # ========== EXIT LOGIC ==========
        if self.in_position and portfolio.quantity > 0:
            if current_price > self.highest_price:
                self.highest_price = current_price

            stop_price = self.highest_price * (1 - trailing_stop_pct)

            if current_price <= stop_price:
                self.last_exit_time = current_time
                self.in_position = False
                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal(
                    "sell",
                    size=portfolio.quantity,
                    reason=f"{asset_name} trailing stop hit ({gain_pct*100:.1f}%)"
                )

            return Signal("hold", reason=f"{asset_name} holding position")

        # ========== ENTRY LOGIC ==========
        if not self.in_position and portfolio.quantity == 0:
            # Cooldown check
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason=f"{asset_name} cooldown active")

            # Check for dip
            recent_prices = market.prices[-lookback:]
            recent_high = max(recent_prices)
            dip_pct = (recent_high - current_price) / recent_high

            if dip_pct >= dip_threshold:
                # Buy immediately - no filters!
                available_cash = portfolio.cash
                position_value = available_cash * self.position_size_pct
                quantity = position_value / current_price

                self.in_position = True
                self.entry_price = current_price
                self.highest_price = current_price

                return Signal(
                    "buy",
                    size=quantity,
                    reason=f"{asset_name} {dip_pct*100:.1f}% dip from {lookback/24:.0f}-day high"
                )

        return Signal("hold", reason=f"{asset_name} waiting for dip")


# Register strategy
register_strategy("ultra_aggressive", UltraAggressive)
