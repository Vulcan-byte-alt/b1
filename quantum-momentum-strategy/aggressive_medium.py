#!/usr/bin/env python3
"""
AGGRESSIVE MEDIUM STOPS - Hybrid Best-of-Both
==============================================

PROVEN INSIGHT FROM TESTING:
Medium Stops (20% BTC, 17% ETH) = OPTIMAL exits (+27.93%)

NEW HYPOTHESIS:
What if we kept the OPTIMAL stops but got MORE trades?

CHANGES FROM MEDIUM STOPS:
- ✅ Keep: 20% BTC / 17% ETH stops (proven optimal!)
- ✅ Keep: No cooldowns (immediate re-entry)
- ✅ Keep: 3-day lookback (proven!)
- 🆕 NEW: Lower entry thresholds (2.0% BTC, 1.5% ETH)

THE MATH:
- Medium Stops: 14 trades @ +27.93% = +1.99% per trade
- Target: 20-25 trades @ +1.50% per trade = +30-37.5%!

More opportunities = more gains?

Let's test if AGGRESSIVE ENTRIES + OPTIMAL EXITS = WINNER! 🎯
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


class AggressiveMedium(BaseStrategy):
    """
    Aggressive Medium: Proven stops + More frequent entries!

    The best-of-both-worlds strategy.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # ===== PROVEN PARAMETERS (from Medium Stops) =====
        self.btc_lookback = 3 * 24           # 3 days (PROVEN!)
        self.btc_trailing_stop = 0.20        # 20% (OPTIMAL!)
        self.btc_cooldown = 0                # No cooldown

        self.eth_lookback = 3 * 24           # 3 days (PROVEN!)
        self.eth_trailing_stop = 0.17        # 17% (OPTIMAL!)
        self.eth_cooldown = 0                # No cooldown

        # ===== NEW: AGGRESSIVE ENTRY THRESHOLDS =====
        self.btc_dip_threshold = 0.020       # 2.0% (vs 2.5% before)
        self.eth_dip_threshold = 0.015       # 1.5% (vs 2.0% before)

        # Position sizing: MAX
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
        """
        HYBRID LOGIC:
        1. PROVEN exits (20%/17% stops)
        2. AGGRESSIVE entries (2.0%/1.5% dips)
        3. More trades = more gains?
        """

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

        # ========== EXIT LOGIC (PROVEN OPTIMAL STOPS!) ==========
        if self.in_position and portfolio.quantity > 0:
            # Track highest price
            if current_price > self.highest_price:
                self.highest_price = current_price

            # Calculate OPTIMAL trailing stop
            stop_price = self.highest_price * (1 - trailing_stop_pct)

            # Exit on stop
            if current_price <= stop_price:
                self.last_exit_time = current_time
                self.in_position = False
                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal(
                    "sell",
                    size=portfolio.quantity,
                    reason=f"{asset_name} OPTIMAL {int(trailing_stop_pct*100)}% stop ({gain_pct*100:.1f}%)"
                )

            # Hold position
            gain_pct = (current_price - self.entry_price) / self.entry_price
            return Signal("hold", reason=f"{asset_name} holding ({gain_pct*100:.1f}%)")

        # ========== ENTRY LOGIC (AGGRESSIVE!) ==========
        if not self.in_position and portfolio.quantity == 0:
            # Cooldown check (none!)
            if self.last_exit_time and cooldown_hours > 0:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason=f"{asset_name} cooldown")

            # Calculate dip from recent high
            recent_prices = market.prices[-lookback:]
            recent_high = max(recent_prices)
            dip_pct = (recent_high - current_price) / recent_high

            # AGGRESSIVE entry on smaller dips!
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
                    reason=f"{asset_name} AGGRESSIVE {dip_pct*100:.1f}% dip | OPTIMAL {int(trailing_stop_pct*100)}% stop"
                )

        return Signal("hold", reason=f"{asset_name} waiting for dip")


# Register strategy
register_strategy("aggressive_medium", AggressiveMedium)
