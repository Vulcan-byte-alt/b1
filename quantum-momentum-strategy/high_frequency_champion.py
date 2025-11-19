#!/usr/bin/env python3
"""
HIGH FREQUENCY CHAMPION - Qingle's Secret Weapon
=================================================

THE DISCOVERY:
- Qinglei: 68 trades, +36.10%
- Our Medium Stops: 14 trades, +27.93%
- Ratio: 4.86x more trades needed!

QINGLEI'S SECRET:
- SMALLER dip thresholds = MORE trading opportunities!
- Instead of 2.5%/2.0%, use 1.5%/1.2% dips
- Same proven stops (20%/17%)
- Result: 4-5x more trades, higher returns!

TARGET: Beat +36.10% with 60-70 trades!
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


class HighFrequencyChampion(BaseStrategy):
    """
    High Frequency Champion: Qinglei's aggressive dip-buying approach!
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # HIGH FREQUENCY: SMALLER dip thresholds + SHORTER lookback!
        self.btc_dip_threshold = 0.015       # 1.5% (vs 2.5% Medium)
        self.eth_dip_threshold = 0.012       # 1.2% (vs 2.0% Medium)
        self.lookback = 24                   # 1 DAY (vs 72h/3 days)!

        # PROVEN stops from Medium Stops
        self.btc_trailing_stop = 0.20        # 20%
        self.eth_trailing_stop = 0.17        # 17%

        self.btc_cooldown = 0
        self.eth_cooldown = 0

        self.position_size_pct = 0.55

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.entry_time = None
        self.highest_price = 0.0
        self.last_exit_time = None

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """HIGH FREQUENCY LOGIC: Buy small dips frequently!"""

        current_price = market.current_price
        current_time = market.timestamp

        self._detect_asset(current_price)

        asset_name = "BTC" if self.is_btc else "ETH"
        dip_threshold = self.btc_dip_threshold if self.is_btc else self.eth_dip_threshold
        trailing_stop_pct = self.btc_trailing_stop if self.is_btc else self.eth_trailing_stop
        cooldown_hours = self.btc_cooldown if self.is_btc else self.eth_cooldown

        if len(market.prices) < self.lookback:
            return Signal("hold", reason="Warming up")

        # EXIT LOGIC
        if self.in_position and portfolio.quantity > 0:
            if current_price > self.highest_price:
                self.highest_price = current_price

            stop_price = self.highest_price * (1 - trailing_stop_pct)

            if current_price <= stop_price:
                self.last_exit_time = current_time
                self.in_position = False
                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} 🚀 {int(trailing_stop_pct*100)}% ({gain_pct*100:.1f}%)")

            gain_pct = (current_price - self.entry_price) / self.entry_price
            return Signal("hold", reason=f"{asset_name} 🚀 holding ({gain_pct*100:.1f}%)")

        # ENTRY LOGIC - AGGRESSIVE!
        if not self.in_position and portfolio.quantity == 0:
            if self.last_exit_time and cooldown_hours > 0:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason=f"{asset_name} cooldown")

            recent_high = max(market.prices[-self.lookback:])
            dip_pct = (recent_high - current_price) / recent_high

            if dip_pct >= dip_threshold:
                available_cash = portfolio.cash
                position_value = available_cash * self.position_size_pct
                quantity = position_value / current_price

                self.in_position = True
                self.entry_price = current_price
                self.entry_time = current_time
                self.highest_price = current_price

                return Signal("buy", size=quantity,
                            reason=f"{asset_name} 🚀 {dip_pct*100:.1f}% dip")

        return Signal("hold", reason=f"{asset_name} 🚀 waiting")


register_strategy("high_frequency_champion", HighFrequencyChampion)
