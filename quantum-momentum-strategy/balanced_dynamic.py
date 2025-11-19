#!/usr/bin/env python3
"""
BALANCED DYNAMIC - Equal Opportunity for BTC and ETH!
======================================================

THE FIX:
Dynamic Switcher got +31.92% but ONLY traded ETH (0 BTC trades).
Problem: BTC threshold (2.5%) was harder to hit than ETH (2.0%).

SOLUTION:
Make thresholds EQUAL so both assets get fair chances!

CHANGES:
- BTC: 2.5% → 2.0% (same as ETH!)
- ETH: 2.0% (unchanged)
- Same proven 20%/17% trailing stops
- Same 72h lookback

EXPECTED RESULT:
- Trade BOTH BTC and ETH
- More trading opportunities
- Better diversification
- Target: +35%+ to beat Qinglei!

This is the optimization that could win it!
"""

from __future__ import annotations

import sys
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

base_path = os.path.join(os.path.dirname(__file__), '..', 'base-bot-template')
if not os.path.exists(base_path):
    base_path = '/app/base'
sys.path.insert(0, base_path)

from strategy_interface import BaseStrategy, Signal, Portfolio, register_strategy


class BalancedDynamic(BaseStrategy):
    """
    Balanced Dynamic: Equal thresholds for BTC and ETH!
    """

    def __init__(self, config: Dict[str, Any], exchange=None):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # BALANCED THRESHOLDS - Both 2.0%!
        self.btc_dip_threshold = 0.020       # 2.0% (WAS 2.5%)
        self.eth_dip_threshold = 0.020       # 2.0% (unchanged)
        self.lookback = 72                   # 3 days

        # PROVEN stops
        self.btc_trailing_stop = 0.20        # 20%
        self.eth_trailing_stop = 0.17        # 17%

        self.btc_cooldown = 0
        self.eth_cooldown = 0

        # Contest limit
        self.position_size_pct = 0.55

        # Track BOTH assets independently
        self.btc_highest_price = 0.0
        self.btc_last_exit_time = None

        self.eth_highest_price = 0.0
        self.eth_last_exit_time = None

        # Current position (tracked externally by backtest)
        self.entry_price = 0.0
        self.entry_time = None

    def generate_signal(self, dual_market, portfolio: Portfolio, current_asset: Optional[str]) -> Signal:
        """
        BALANCED DYNAMIC LOGIC:
        Equal thresholds ensure BOTH assets get fair chances!
        """

        btc_price = dual_market.btc_price
        eth_price = dual_market.eth_price
        current_time = dual_market.timestamp

        btc_prices = dual_market.btc_prices
        eth_prices = dual_market.eth_prices

        # Need enough history
        if len(btc_prices) < self.lookback or len(eth_prices) < self.lookback:
            return Signal("hold", reason="Warming up")

        # ======================
        # EXIT LOGIC
        # ======================
        if current_asset is not None:
            asset_name = current_asset

            # Select parameters
            if current_asset == 'BTC':
                current_price = btc_price
                trailing_stop_pct = self.btc_trailing_stop
                highest_price = self.btc_highest_price

                # Update highest
                if current_price > self.btc_highest_price:
                    self.btc_highest_price = current_price
                    highest_price = current_price

            else:  # ETH
                current_price = eth_price
                trailing_stop_pct = self.eth_trailing_stop
                highest_price = self.eth_highest_price

                # Update highest
                if current_price > self.eth_highest_price:
                    self.eth_highest_price = current_price
                    highest_price = current_price

            # Check trailing stop
            stop_price = highest_price * (1 - trailing_stop_pct)

            if current_price <= stop_price:
                # Exit position
                if current_asset == 'BTC':
                    self.btc_last_exit_time = current_time
                else:
                    self.eth_last_exit_time = current_time

                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} ⚖️ {int(trailing_stop_pct*100)}% ({gain_pct*100:.1f}%)",
                            asset=asset_name)

            # Holding
            gain_pct = (current_price - self.entry_price) / self.entry_price
            return Signal("hold",
                        reason=f"{asset_name} ⚖️ holding ({gain_pct*100:.1f}%)")

        # ======================
        # ENTRY LOGIC - BALANCED!
        # ======================
        if current_asset is None:
            # Cooldown checks
            btc_on_cooldown = False
            eth_on_cooldown = False

            if self.btc_last_exit_time and self.btc_cooldown > 0:
                hours_since = (current_time - self.btc_last_exit_time).total_seconds() / 3600
                if hours_since < self.btc_cooldown:
                    btc_on_cooldown = True

            if self.eth_last_exit_time and self.eth_cooldown > 0:
                hours_since = (current_time - self.eth_last_exit_time).total_seconds() / 3600
                if hours_since < self.eth_cooldown:
                    eth_on_cooldown = True

            # Calculate dips for BOTH assets
            btc_recent_high = max(btc_prices[-self.lookback:])
            btc_dip_pct = (btc_recent_high - btc_price) / btc_recent_high

            eth_recent_high = max(eth_prices[-self.lookback:])
            eth_dip_pct = (eth_recent_high - eth_price) / eth_recent_high

            # Check if either qualifies (BOTH have same 2.0% threshold now!)
            btc_qualifies = (not btc_on_cooldown) and (btc_dip_pct >= self.btc_dip_threshold)
            eth_qualifies = (not eth_on_cooldown) and (eth_dip_pct >= self.eth_dip_threshold)

            # Choose best opportunity (larger dip %)
            if btc_qualifies and eth_qualifies:
                # Both qualify - choose larger dip!
                if btc_dip_pct > eth_dip_pct:
                    chosen_asset = 'BTC'
                    chosen_price = btc_price
                    chosen_dip = btc_dip_pct
                else:
                    chosen_asset = 'ETH'
                    chosen_price = eth_price
                    chosen_dip = eth_dip_pct

            elif btc_qualifies:
                chosen_asset = 'BTC'
                chosen_price = btc_price
                chosen_dip = btc_dip_pct

            elif eth_qualifies:
                chosen_asset = 'ETH'
                chosen_price = eth_price
                chosen_dip = eth_dip_pct

            else:
                # No opportunities
                return Signal("hold", reason="BTC+ETH ⚖️ waiting")

            # Enter position
            available_cash = portfolio.cash
            position_value = available_cash * self.position_size_pct
            quantity = position_value / chosen_price

            # Update state
            self.entry_price = chosen_price
            self.entry_time = current_time

            if chosen_asset == 'BTC':
                self.btc_highest_price = chosen_price
            else:
                self.eth_highest_price = chosen_price

            return Signal("buy", size=quantity,
                        reason=f"{chosen_asset} ⚖️ {chosen_dip*100:.1f}% dip",
                        asset=chosen_asset)

        return Signal("hold", reason="BTC+ETH ⚖️ waiting")


register_strategy("balanced_dynamic", BalancedDynamic)
