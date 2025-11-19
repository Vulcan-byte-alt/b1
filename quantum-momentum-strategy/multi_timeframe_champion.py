#!/usr/bin/env python3
"""
MULTI-TIMEFRAME CHAMPION - The Secret to More Trades!
=====================================================

THE BREAKTHROUGH:
Why we only get 3 trades: We're ONLY looking for MAJOR dips!

THE SOLUTION:
Trade MULTIPLE timeframes simultaneously:
1. MAJOR dips (2.0%/72h) → 55% position → Big wins!
2. MICRO dips (1.2%/24h) → 30% position → More trades!

HOW IT WORKS:
- When major dip (2.0% from 72h high): BUY BIG (55%)
- When micro dip (1.2% from 24h high): BUY SMALL (30%)
- Alternate between BTC/ETH
- Each has own trailing stop (20%/17%)

TARGET:
- Major trades: 3-4 (proven +36.69% performance)
- Micro trades: 6-10 (smaller but frequent)
- TOTAL: 10-15 trades!

THIS IS IT - THE WINNING STRATEGY!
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


class MultiTimeframeChampion(BaseStrategy):
    """
    Multi-Timeframe Champion: Trade both MAJOR and MICRO dips!
    """

    def __init__(self, config: Dict[str, Any], exchange=None):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # 🔥 DUAL TIMEFRAME THRESHOLDS!
        # MAJOR dips (big positions)
        self.major_dip_threshold = 0.020     # 2.0%
        self.major_lookback = 72             # 3 days
        self.major_position_pct = 0.55       # 55% (big!)

        # MICRO dips (smaller positions for more trades!)
        self.micro_dip_threshold = 0.012     # 1.2%
        self.micro_lookback = 24             # 1 day
        self.micro_position_pct = 0.30       # 30% (smaller!)

        # PROVEN stops
        self.btc_trailing_stop = 0.20        # 20%
        self.eth_trailing_stop = 0.17        # 17%

        self.btc_cooldown = 0
        self.eth_cooldown = 0

        # Track assets
        self.btc_highest_price = 0.0
        self.btc_last_exit_time = None

        self.eth_highest_price = 0.0
        self.eth_last_exit_time = None

        self.entry_price = 0.0
        self.entry_time = None

        # Alternation tracking
        self.last_traded_asset = None

    def generate_signal(self, dual_market, portfolio: Portfolio, current_asset: Optional[str]) -> Signal:
        """MULTI-TIMEFRAME LOGIC: Trade BOTH major and micro dips!"""

        btc_price = dual_market.btc_price
        eth_price = dual_market.eth_price
        current_time = dual_market.timestamp

        btc_prices = dual_market.btc_prices
        eth_prices = dual_market.eth_prices

        if len(btc_prices) < self.major_lookback or len(eth_prices) < self.major_lookback:
            return Signal("hold", reason="Warming up")

        # EXIT LOGIC (same as before)
        if current_asset is not None:
            asset_name = current_asset

            if current_asset == 'BTC':
                current_price = btc_price
                trailing_stop_pct = self.btc_trailing_stop
                highest_price = self.btc_highest_price

                if current_price > self.btc_highest_price:
                    self.btc_highest_price = current_price
                    highest_price = current_price
            else:
                current_price = eth_price
                trailing_stop_pct = self.eth_trailing_stop
                highest_price = self.eth_highest_price

                if current_price > self.eth_highest_price:
                    self.eth_highest_price = current_price
                    highest_price = current_price

            stop_price = highest_price * (1 - trailing_stop_pct)

            if current_price <= stop_price:
                if current_asset == 'BTC':
                    self.btc_last_exit_time = current_time
                else:
                    self.eth_last_exit_time = current_time

                self.last_traded_asset = current_asset

                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} 🎯 {int(trailing_stop_pct*100)}% ({gain_pct*100:.1f}%)",
                            asset=asset_name)

            gain_pct = (current_price - self.entry_price) / self.entry_price
            return Signal("hold", reason=f"{asset_name} 🎯 holding ({gain_pct*100:.1f}%)")

        # 🔥 ENTRY LOGIC - DUAL TIMEFRAME!
        if current_asset is None:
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

            # 🔥 CHECK BOTH TIMEFRAMES!
            # MAJOR dips (72h lookback, 2.0% threshold)
            btc_major_high = max(btc_prices[-self.major_lookback:])
            btc_major_dip = (btc_major_high - btc_price) / btc_major_high

            eth_major_high = max(eth_prices[-self.major_lookback:])
            eth_major_dip = (eth_major_high - eth_price) / eth_major_high

            # MICRO dips (24h lookback, 1.2% threshold)
            btc_micro_high = max(btc_prices[-self.micro_lookback:]) if len(btc_prices) >= self.micro_lookback else btc_price
            btc_micro_dip = (btc_micro_high - btc_price) / btc_micro_high if btc_micro_high > 0 else 0

            eth_micro_high = max(eth_prices[-self.micro_lookback:]) if len(eth_prices) >= self.micro_lookback else eth_price
            eth_micro_dip = (eth_micro_high - eth_price) / eth_micro_high if eth_micro_high > 0 else 0

            # Check qualifications
            btc_major_qualifies = (not btc_on_cooldown) and (btc_major_dip >= self.major_dip_threshold)
            eth_major_qualifies = (not eth_on_cooldown) and (eth_major_dip >= self.major_dip_threshold)

            btc_micro_qualifies = (not btc_on_cooldown) and (btc_micro_dip >= self.micro_dip_threshold) and not btc_major_qualifies
            eth_micro_qualifies = (not eth_on_cooldown) and (eth_micro_dip >= self.micro_dip_threshold) and not eth_major_qualifies

            # Priority: MAJOR dips first, then MICRO dips
            chosen_asset = None
            chosen_price = 0
            chosen_dip = 0
            position_pct = 0.55
            trade_type = ""

            # Check MAJOR dips first
            if btc_major_qualifies or eth_major_qualifies:
                if btc_major_qualifies and eth_major_qualifies:
                    # Both major - use alternation
                    if self.last_traded_asset == 'ETH':
                        chosen_asset, chosen_price, chosen_dip = 'BTC', btc_price, btc_major_dip
                    elif self.last_traded_asset == 'BTC':
                        chosen_asset, chosen_price, chosen_dip = 'ETH', eth_price, eth_major_dip
                    else:
                        if btc_major_dip > eth_major_dip:
                            chosen_asset, chosen_price, chosen_dip = 'BTC', btc_price, btc_major_dip
                        else:
                            chosen_asset, chosen_price, chosen_dip = 'ETH', eth_price, eth_major_dip
                elif btc_major_qualifies:
                    chosen_asset, chosen_price, chosen_dip = 'BTC', btc_price, btc_major_dip
                else:
                    chosen_asset, chosen_price, chosen_dip = 'ETH', eth_price, eth_major_dip

                position_pct = self.major_position_pct
                trade_type = "MAJOR"

            # Check MICRO dips if no MAJOR
            elif btc_micro_qualifies or eth_micro_qualifies:
                if btc_micro_qualifies and eth_micro_qualifies:
                    # Both micro - use alternation
                    if self.last_traded_asset == 'ETH':
                        chosen_asset, chosen_price, chosen_dip = 'BTC', btc_price, btc_micro_dip
                    elif self.last_traded_asset == 'BTC':
                        chosen_asset, chosen_price, chosen_dip = 'ETH', eth_price, eth_micro_dip
                    else:
                        if btc_micro_dip > eth_micro_dip:
                            chosen_asset, chosen_price, chosen_dip = 'BTC', btc_price, btc_micro_dip
                        else:
                            chosen_asset, chosen_price, chosen_dip = 'ETH', eth_price, eth_micro_dip
                elif btc_micro_qualifies:
                    chosen_asset, chosen_price, chosen_dip = 'BTC', btc_price, btc_micro_dip
                else:
                    chosen_asset, chosen_price, chosen_dip = 'ETH', eth_price, eth_micro_dip

                position_pct = self.micro_position_pct
                trade_type = "micro"

            if chosen_asset:
                # Enter position
                available_cash = portfolio.cash
                position_value = available_cash * position_pct
                quantity = position_value / chosen_price

                self.entry_price = chosen_price
                self.entry_time = current_time

                if chosen_asset == 'BTC':
                    self.btc_highest_price = chosen_price
                else:
                    self.eth_highest_price = chosen_price

                return Signal("buy", size=quantity,
                            reason=f"{chosen_asset} 🎯 {trade_type} {chosen_dip*100:.1f}% dip",
                            asset=chosen_asset)

            return Signal("hold", reason="BTC+ETH 🎯 waiting")

        return Signal("hold", reason="BTC+ETH 🎯 waiting")


register_strategy("multi_timeframe_champion", MultiTimeframeChampion)
