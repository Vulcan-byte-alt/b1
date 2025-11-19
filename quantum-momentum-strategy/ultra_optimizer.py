#!/usr/bin/env python3
"""
ULTRA OPTIMIZER - Pushing Medium Stops to the Limit
====================================================

THE BREAKTHROUGH:
Medium Stops (+27.93%) proved that:
- Wider stops (20%/17%) > Tighter stops (18%/15%)
- No cooldowns > Cooldowns

THE NEXT LEVEL:
Can we optimize BOTH dimensions simultaneously?

TESTING MATRIX:
┌─────────────────────────────────────────────────┐
│ ULTRA OPTIMIZER: Best of All Optimizations     │
├─────────────────────────────────────────────────┤
│ BTC: 22% STOP (even wider!)                    │
│ BTC: 2.2% DIP (slightly more aggressive!)      │
│ BTC: 2.5 DAY LOOKBACK (sweet spot!)            │
│                                                 │
│ ETH: 19% STOP (even wider!)                    │
│ ETH: 1.8% DIP (slightly more aggressive!)      │
│ ETH: 2.5 DAY LOOKBACK (sweet spot!)            │
│                                                 │
│ COOLDOWN: 0 hours (proven optimal!)            │
│ POSITION: 55% (max allowed!)                   │
└─────────────────────────────────────────────────┘

THE LOGIC:
1. 22%/19% stops = Ride even bigger trends
2. 2.2%/1.8% dips = Get 20-25% more entries
3. 2.5 day lookback = Catch fresher dips
4. Result: More trades + bigger wins = +30%+ target!

Let's see if we can beat 2nd place by even MORE! 🚀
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


class UltraOptimizer(BaseStrategy):
    """
    Ultra Optimizer: Pushing the limits of Medium Stops!

    The strategy designed to maximize the winning formula.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # ===== BTC PARAMETERS (ULTRA OPTIMIZED!) =====
        self.btc_dip_threshold = 0.022       # 2.2% (vs 2.5% Medium Stops)
        self.btc_lookback = int(2.5 * 24)    # 2.5 days = 60h (vs 72h)
        self.btc_trailing_stop = 0.22        # 22% (vs 20% Medium Stops)
        self.btc_cooldown = 0                # No cooldown (proven!)

        # ===== ETH PARAMETERS (ULTRA OPTIMIZED!) =====
        self.eth_dip_threshold = 0.018       # 1.8% (vs 2.0% Medium Stops)
        self.eth_lookback = int(2.5 * 24)    # 2.5 days = 60h (vs 72h)
        self.eth_trailing_stop = 0.19        # 19% (vs 17% Medium Stops)
        self.eth_cooldown = 0                # No cooldown (proven!)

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
        ULTRA OPTIMIZER LOGIC:
        1. ENTRY: Slightly more aggressive (2.2%/1.8% dips)
        2. EXIT: Even wider stops (22%/19%)
        3. LOOKBACK: Optimized 2.5 days
        4. RESULT: More entries + bigger wins!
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

        # ========== EXIT LOGIC (ULTRA WIDE STOPS!) ==========
        if self.in_position and portfolio.quantity > 0:
            # Track highest price
            if current_price > self.highest_price:
                self.highest_price = current_price

            # Calculate ULTRA WIDE trailing stop
            stop_price = self.highest_price * (1 - trailing_stop_pct)

            # Exit on stop
            if current_price <= stop_price:
                self.last_exit_time = current_time
                self.in_position = False
                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal(
                    "sell",
                    size=portfolio.quantity,
                    reason=f"{asset_name} ULTRA {int(trailing_stop_pct*100)}% stop ({gain_pct*100:.1f}%)"
                )

            # Hold position
            gain_pct = (current_price - self.entry_price) / self.entry_price
            return Signal("hold", reason=f"{asset_name} holding ({gain_pct*100:.1f}%)")

        # ========== ENTRY LOGIC (OPTIMIZED AGGRESSIVE!) ==========
        if not self.in_position and portfolio.quantity == 0:
            # Cooldown check (none!)
            if self.last_exit_time and cooldown_hours > 0:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason=f"{asset_name} cooldown")

            # Calculate dip from optimized lookback
            recent_prices = market.prices[-lookback:]
            recent_high = max(recent_prices)
            dip_pct = (recent_high - current_price) / recent_high

            # OPTIMIZED entry on slightly smaller dips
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
                    reason=f"{asset_name} ULTRA {dip_pct*100:.1f}% dip | {int(trailing_stop_pct*100)}% stop | Target: +40%+"
                )

        return Signal("hold", reason=f"{asset_name} waiting for dip")


# Register strategy
register_strategy("ultra_optimizer", UltraOptimizer)
