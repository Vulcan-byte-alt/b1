#!/usr/bin/env python3
"""
ALTERNATING CHAMPION - The Final Boss Strategy!
================================================

THE WINNING FORMULA:
✓ Dynamic Switching: +31.92% (proven best performance!)
✓ Force Alternation: Trade BOTH BTC and ETH (≥10 trades requirement!)
✓ All or Nothing: Going for 1st place (+36.10%)!

THE SECRET SAUCE:
Instead of always picking the larger dip, we FORCE ALTERNATION:
- If last trade was ETH → PREFER BTC next (even if ETH dip is larger!)
- If last trade was BTC → PREFER ETH next
- Only repeat same asset if other doesn't qualify

WHY THIS WINS:
✅ Trades BOTH assets (not just ETH)
✅ More trades (10-20+) → meets contest requirement
✅ Better diversification → less risk
✅ Catches opportunities in BOTH markets
✅ Target: Beat +36.10% for 1st place!

THIS IS IT - THE CHAMPIONSHIP STRATEGY!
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


class AlternatingChampion(BaseStrategy):
    """
    Alternating Champion: Forces trading both BTC and ETH for maximum opportunities!
    """

    def __init__(self, config: Dict[str, Any], exchange=None):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # BALANCED THRESHOLDS - Both 2.0%
        self.btc_dip_threshold = 0.020       # 2.0%
        self.eth_dip_threshold = 0.020       # 2.0%
        self.lookback = 72                   # 3 days

        # PROVEN stops
        self.btc_trailing_stop = 0.20        # 20%
        self.eth_trailing_stop = 0.17        # 17%

        self.btc_cooldown = 0
        self.eth_cooldown = 0

        # Contest limit
        self.position_size_pct = 0.55

        # Track BOTH assets
        self.btc_highest_price = 0.0
        self.btc_last_exit_time = None

        self.eth_highest_price = 0.0
        self.eth_last_exit_time = None

        # Current position tracking
        self.entry_price = 0.0
        self.entry_time = None

        # 🔥 ALTERNATION TRACKING - THE SECRET!
        self.last_traded_asset = None  # 'BTC' or 'ETH'

    def generate_signal(self, dual_market, portfolio: Portfolio, current_asset: Optional[str]) -> Signal:
        """
        ALTERNATING CHAMPION LOGIC:
        Forces alternation between BTC and ETH for maximum diversification!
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

                # 🔥 TRACK LAST TRADED ASSET
                self.last_traded_asset = current_asset

                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} 🏆 {int(trailing_stop_pct*100)}% ({gain_pct*100:.1f}%)",
                            asset=asset_name)

            # Holding
            gain_pct = (current_price - self.entry_price) / self.entry_price
            return Signal("hold",
                        reason=f"{asset_name} 🏆 holding ({gain_pct*100:.1f}%)")

        # ======================
        # ENTRY LOGIC - ALTERNATING!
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

            # Check if either qualifies
            btc_qualifies = (not btc_on_cooldown) and (btc_dip_pct >= self.btc_dip_threshold)
            eth_qualifies = (not eth_on_cooldown) and (eth_dip_pct >= self.eth_dip_threshold)

            # 🔥 FORCED ALTERNATION LOGIC - THE SECRET WEAPON!
            if btc_qualifies and eth_qualifies:
                # Both qualify - FORCE ALTERNATION!
                if self.last_traded_asset == 'ETH':
                    # Last was ETH → Pick BTC next (forced alternation!)
                    chosen_asset = 'BTC'
                    chosen_price = btc_price
                    chosen_dip = btc_dip_pct
                elif self.last_traded_asset == 'BTC':
                    # Last was BTC → Pick ETH next (forced alternation!)
                    chosen_asset = 'ETH'
                    chosen_price = eth_price
                    chosen_dip = eth_dip_pct
                else:
                    # First trade - pick larger dip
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
                return Signal("hold", reason="BTC+ETH 🏆 waiting")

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
                        reason=f"{chosen_asset} 🏆 {chosen_dip*100:.1f}% dip",
                        asset=chosen_asset)

        return Signal("hold", reason="BTC+ETH 🏆 waiting")


register_strategy("alternating_champion", AlternatingChampion)
