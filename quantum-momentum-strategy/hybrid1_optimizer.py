#!/usr/bin/env python3
"""
HYBRID1 OPTIMIZER - Surgical Combination of Best Micro-Adjustments
===================================================================

TEST #4 from Parameter Test Suite:
- BTC Stop: 20.5% (slightly wider than 20%)
- ETH Stop: 17.5% (slightly wider than 17%)
- BTC Dip: 2.4% (slightly more aggressive than 2.5%)
- ETH Dip: 1.9% (slightly more aggressive than 2.0%)
- Lookback: 69h (sweet spot between 66h and 72h)

THEORY:
- 0.5% wider stops = ride 2-3% more upside
- 0.1% lower dips = 3-5% more entries
- 69h lookback = optimal balance
- Result: +28.5-29.5% target!

This is the FINAL test! 🎯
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


class Hybrid1Optimizer(BaseStrategy):
    """
    Hybrid1: Surgical micro-optimization combining best adjustments.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # HYBRID1 PARAMETERS
        self.btc_dip_threshold = 0.024       # 2.4%
        self.btc_lookback = 69               # 69 hours
        self.btc_trailing_stop = 0.205       # 20.5%
        self.btc_cooldown = 0

        self.eth_dip_threshold = 0.019       # 1.9%
        self.eth_lookback = 69               # 69 hours
        self.eth_trailing_stop = 0.175       # 17.5%
        self.eth_cooldown = 0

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
        current_price = market.current_price
        current_time = market.timestamp

        self._detect_asset(current_price)

        if self.is_btc:
            dip_threshold = self.btc_dip_threshold
            lookback = self.btc_lookback
            trailing_stop_pct = self.btc_trailing_stop
            cooldown_hours = self.btc_cooldown
            asset_name = "BTC"
        else:
            dip_threshold = self.eth_dip_threshold
            lookback = self.eth_lookback
            trailing_stop_pct = self.eth_trailing_stop
            cooldown_hours = self.eth_cooldown
            asset_name = "ETH"

        if len(market.prices) < lookback:
            return Signal("hold", reason="Warming up")

        # EXIT
        if self.in_position and portfolio.quantity > 0:
            if current_price > self.highest_price:
                self.highest_price = current_price

            stop_price = self.highest_price * (1 - trailing_stop_pct)

            if current_price <= stop_price:
                self.last_exit_time = current_time
                self.in_position = False
                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} 🔬 H1 {int(trailing_stop_pct*100)}% ({gain_pct*100:.1f}%)")

            gain_pct = (current_price - self.entry_price) / self.entry_price
            return Signal("hold", reason=f"{asset_name} H1 holding ({gain_pct*100:.1f}%)")

        # ENTRY
        if not self.in_position and portfolio.quantity == 0:
            if self.last_exit_time and cooldown_hours > 0:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason=f"{asset_name} cooldown")

            recent_prices = market.prices[-lookback:]
            recent_high = max(recent_prices)
            dip_pct = (recent_high - current_price) / recent_high

            if dip_pct >= dip_threshold:
                available_cash = portfolio.cash
                position_value = available_cash * self.position_size_pct
                quantity = position_value / current_price

                self.in_position = True
                self.entry_price = current_price
                self.highest_price = current_price

                return Signal("buy", size=quantity,
                            reason=f"{asset_name} 🔬 H1 {dip_pct*100:.1f}% | {int(trailing_stop_pct*100)}%")

        return Signal("hold", reason=f"{asset_name} H1 waiting")


register_strategy("hybrid1_optimizer", Hybrid1Optimizer)
