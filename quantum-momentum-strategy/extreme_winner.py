#!/usr/bin/env python3
"""
EXTREME WINNER - Maximum Trade Frequency!
==========================================

THE REALITY:
Cooldowns didn't help - trades are already months apart!We need to catch SMALLER dips to get more trades.

ULTRA AGGRESSIVE PARAMETERS:
- 1.0% dip threshold (vs 2.0%) = CATCH EVERY DIP!
- 24h lookback (vs 72h) = MORE SENSITIVE!
- Same 20%/17% trailing stops (proven winners)
- Forced alternation (BTC + ETH diversity)

THIS WILL GET US 15-30 TRADES!

RISK: More trades = more commissions + potentially lower quality
REWARD: If we maintain even 60% win rate, we WIN 1ST PLACE!

ALL OR NOTHING - LET'S GO!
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


class ExtremeWinner(BaseStrategy):
    """
    Extreme Winner: Catch EVERY dip with ultra-aggressive parameters!
    """

    def __init__(self, config: Dict[str, Any], exchange=None):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # 🔥 EXTREME AGGRESSION!
        self.btc_dip_threshold = 0.010       # 1.0% (VERY LOW!)
        self.eth_dip_threshold = 0.010       # 1.0% (VERY LOW!)
        self.lookback = 24                   # 1 DAY (VERY SHORT!)

        # PROVEN stops
        self.btc_trailing_stop = 0.20        # 20%
        self.eth_trailing_stop = 0.17        # 17%

        self.btc_cooldown = 0                # NO COOLDOWNS
        self.eth_cooldown = 0

        # Contest limit
        self.position_size_pct = 0.55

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
        """EXTREME WINNER LOGIC: Catch EVERY micro-dip!"""

        btc_price = dual_market.btc_price
        eth_price = dual_market.eth_price
        current_time = dual_market.timestamp

        btc_prices = dual_market.btc_prices
        eth_prices = dual_market.eth_prices

        if len(btc_prices) < self.lookback or len(eth_prices) < self.lookback:
            return Signal("hold", reason="Warming up")

        # EXIT LOGIC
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
                            reason=f"{asset_name} ⚡ {int(trailing_stop_pct*100)}% ({gain_pct*100:.1f}%)",
                            asset=asset_name)

            gain_pct = (current_price - self.entry_price) / self.entry_price
            return Signal("hold", reason=f"{asset_name} ⚡ holding ({gain_pct*100:.1f}%)")

        # ENTRY LOGIC - ULTRA AGGRESSIVE!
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

            # 🔥 EXTREME: 24h lookback + 1.0% threshold!
            btc_recent_high = max(btc_prices[-self.lookback:])
            btc_dip_pct = (btc_recent_high - btc_price) / btc_recent_high

            eth_recent_high = max(eth_prices[-self.lookback:])
            eth_dip_pct = (eth_recent_high - eth_price) / eth_recent_high

            btc_qualifies = (not btc_on_cooldown) and (btc_dip_pct >= self.btc_dip_threshold)
            eth_qualifies = (not eth_on_cooldown) and (eth_dip_pct >= self.eth_dip_threshold)

            # FORCED ALTERNATION
            if btc_qualifies and eth_qualifies:
                if self.last_traded_asset == 'ETH':
                    chosen_asset = 'BTC'
                    chosen_price = btc_price
                    chosen_dip = btc_dip_pct
                elif self.last_traded_asset == 'BTC':
                    chosen_asset = 'ETH'
                    chosen_price = eth_price
                    chosen_dip = eth_dip_pct
                else:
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
                return Signal("hold", reason="BTC+ETH ⚡ waiting")

            # Enter position
            available_cash = portfolio.cash
            position_value = available_cash * self.position_size_pct
            quantity = position_value / chosen_price

            self.entry_price = chosen_price
            self.entry_time = current_time

            if chosen_asset == 'BTC':
                self.btc_highest_price = chosen_price
            else:
                self.eth_highest_price = chosen_price

            return Signal("buy", size=quantity,
                        reason=f"{chosen_asset} ⚡ {chosen_dip*100:.1f}% dip",
                        asset=chosen_asset)

        return Signal("hold", reason="BTC+ETH ⚡ waiting")


register_strategy("extreme_winner", ExtremeWinner)
