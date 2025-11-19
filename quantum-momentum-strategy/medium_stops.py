#!/usr/bin/env python3
"""
MEDIUM STOPS STRATEGY - Submission #2 (Final Attempt)
======================================================

FINDING THE SWEET SPOT:

Original (18% BTC, 15% ETH):     +27.23% ✅ (but maybe exits too early?)
Hold Maximizer (25% BTC, 22% ETH): +24.96% ❌ (too wide, only 6 trades!)

GOLDILOCKS ZONE: 20% BTC, 17% ETH
- Wide enough to catch bigger trends
- Not so wide that we never exit
- Should generate 10-20 trades (meets minimum)

CHANGES FROM ORIGINAL:
✓ BTC: 18% → 20% stop (ride trends 11% longer)
✓ ETH: 15% → 17% stop (ride trends 13% longer)
✓ Remove cooldowns (immediate re-entry)
✓ Keep proven entry thresholds (2.5% BTC, 2.0% ETH)

TARGET: +30-35% (beat original and approach 1st place)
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


class MediumStops(BaseStrategy):
    """
    Medium Stops: Not too tight, not too wide - just right!

    The Goldilocks approach to trailing stops.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # ===== BTC PARAMETERS =====
        self.btc_dip_threshold = 0.025       # 2.5% (PROVEN!)
        self.btc_lookback = 3 * 24           # 3 days (PROVEN!)
        self.btc_trailing_stop = 0.20        # 20% (sweet spot!)
        self.btc_cooldown = 0                # No cooldown

        # ===== ETH PARAMETERS =====
        self.eth_dip_threshold = 0.020       # 2.0% (PROVEN!)
        self.eth_lookback = 3 * 24           # 3 days (PROVEN!)
        self.eth_trailing_stop = 0.17        # 17% (sweet spot!)
        self.eth_cooldown = 0                # No cooldown

        # Position sizing
        self.position_size_pct = 0.55        # 55% max

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.highest_price = 0.0
        self.last_exit_time = None

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Medium stops logic - the Goldilocks approach."""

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

        # ========== EXIT LOGIC (MEDIUM STOPS) ==========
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
                    reason=f"{asset_name} {int(trailing_stop_pct*100)}% trailing stop hit (+{gain_pct*100:.1f}%)"
                )

            return Signal("hold", reason=f"{asset_name} holding position")

        # ========== ENTRY LOGIC (PROVEN DIP-BUYING) ==========
        if not self.in_position and portfolio.quantity == 0:
            # Cooldown check (0 hours = no cooldown)
            if self.last_exit_time and cooldown_hours > 0:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason=f"{asset_name} cooldown active")

            # Calculate dip
            recent_prices = market.prices[-lookback:]
            recent_high = max(recent_prices)
            dip_pct = (recent_high - current_price) / recent_high

            # Enter on dip
            if dip_pct >= dip_threshold:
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
register_strategy("medium_stops", MediumStops)
