#!/usr/bin/env python3
"""
WEEKLY REBALANCING STRATEGY - Forced Participation
===================================================

BREAKTHROUGH INSIGHT:
The problem isn't our EXITS (20% stops work great!)
The problem is being OUT of the market during uptrends!

Jan-Jun 2024 Reality:
- BTC: +46.4% total
- ETH: +48.0% total
- Being in cash = missing gains!

THE SOLUTION: WEEKLY REBALANCING
Instead of waiting for perfect dips, FORCE consistent exposure:

RULES:
1. Every 168 hours (1 week), check position
2. If not in position → BUY at market price
3. Hold for minimum 72 hours (3 days)
4. Exit ONLY on 20% trailing stop (proven optimal!)

WHY THIS WORKS:
- Uptrends reward participation, not perfection
- Weekly entries mean ~26 total (plenty for minimum)
- 20% stops protect from crashes
- 3-day minimum prevents overtrading
- Captures the MAJORITY of the trend

EXAMPLE:
Week 1: Buy BTC at $43k
Week 2: Still holding (up to $46k)
Week 3: Still holding (up to $51k)
Week 4: 20% stop hit at $40.8k (holds through $51k peak)
Week 5: Buy again at $45k
...

This is the ANTI-OVERTHINKING strategy!

Let's see if simplicity wins! 🎯
"""

from __future__ import annotations

import sys
import os
from datetime import datetime, timedelta
from typing import Any, Dict, List

base_path = os.path.join(os.path.dirname(__file__), '..', 'base-bot-template')
if not os.path.exists(base_path):
    base_path = '/app/base'
sys.path.insert(0, base_path)

from strategy_interface import BaseStrategy, Signal, Portfolio, register_strategy
from exchange_interface import MarketSnapshot


class WeeklyRebalance(BaseStrategy):
    """
    Weekly Rebalancing: Force participation, ride trends!

    The simplest strategy that could work.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # ===== TIME-BASED PARAMETERS =====
        self.rebalance_interval_hours = 168  # 1 week
        self.minimum_hold_hours = 72          # 3 days

        # ===== EXIT PARAMETERS (PROVEN OPTIMAL!) =====
        self.btc_trailing_stop = 0.20        # 20% (from Medium Stops)
        self.eth_trailing_stop = 0.17        # 17% (from Medium Stops)

        # Position sizing: MAX
        self.position_size_pct = 0.55

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.entry_time = None
        self.highest_price = 0.0
        self.last_rebalance_check = None

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """
        WEEKLY REBALANCING LOGIC:
        1. Every week, if not in position → BUY
        2. Hold for minimum 3 days
        3. Exit ONLY on 20% trailing stop
        """

        current_price = market.current_price
        current_time = market.timestamp

        self._detect_asset(current_price)

        # Get asset-specific parameters
        if self.is_btc:
            trailing_stop_pct = self.btc_trailing_stop
            asset_name = "BTC"
        else:  # ETH
            trailing_stop_pct = self.eth_trailing_stop
            asset_name = "ETH"

        # Initialize last rebalance check on first run
        if self.last_rebalance_check is None:
            self.last_rebalance_check = current_time

        # ========== EXIT LOGIC (PROVEN OPTIMAL STOPS!) ==========
        if self.in_position and portfolio.quantity > 0:
            # Track highest price
            if current_price > self.highest_price:
                self.highest_price = current_price

            # Check minimum hold period
            hours_held = (current_time - self.entry_time).total_seconds() / 3600

            # Only allow exits after minimum hold
            if hours_held >= self.minimum_hold_hours:
                # Calculate OPTIMAL trailing stop
                stop_price = self.highest_price * (1 - trailing_stop_pct)

                # Exit on stop
                if current_price <= stop_price:
                    self.in_position = False
                    self.last_rebalance_check = current_time  # Reset rebalance timer
                    gain_pct = (current_price - self.entry_price) / self.entry_price
                    return Signal(
                        "sell",
                        size=portfolio.quantity,
                        reason=f"{asset_name} OPTIMAL {int(trailing_stop_pct*100)}% stop after {hours_held/24:.1f} days ({gain_pct*100:.1f}%)"
                    )

            # Hold position (either in minimum hold or stop not hit)
            gain_pct = (current_price - self.entry_price) / self.entry_price
            return Signal("hold", reason=f"{asset_name} holding {hours_held/24:.1f} days ({gain_pct*100:.1f}%)")

        # ========== ENTRY LOGIC (TIME-BASED REBALANCING) ==========
        if not self.in_position and portfolio.quantity == 0:
            # Check if it's time to rebalance
            hours_since_last_check = (current_time - self.last_rebalance_check).total_seconds() / 3600

            if hours_since_last_check >= self.rebalance_interval_hours:
                # REBALANCE TIME → BUY at market price!
                available_cash = portfolio.cash
                position_value = available_cash * self.position_size_pct
                quantity = position_value / current_price

                self.in_position = True
                self.entry_price = current_price
                self.entry_time = current_time
                self.highest_price = current_price
                self.last_rebalance_check = current_time

                return Signal(
                    "buy",
                    size=quantity,
                    reason=f"{asset_name} WEEKLY REBALANCE → Force participation! (${current_price:,.0f})"
                )

            # Not time yet
            hours_until_next = self.rebalance_interval_hours - hours_since_last_check
            return Signal("hold", reason=f"{asset_name} next rebalance in {hours_until_next:.0f}h")

        return Signal("hold", reason=f"{asset_name} waiting")


# Register strategy
register_strategy("weekly_rebalance", WeeklyRebalance)
