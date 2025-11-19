#!/usr/bin/env python3
"""
COMPOUND MAXIMIZER - Final Quick Experiment
============================================

LAST ATTEMPT AT QUICK WINS:

Combine what worked:
- Medium stops: 20% BTC / 17% ETH (proven +27.93%)
- Lower thresholds: 1.8% BTC, 1.5% ETH (more trades)
- No cooldowns: Immediate re-entry
- Max position: 55%

GOAL: More trades + better exits = compound gains faster

This is it!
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


class CompoundMax(BaseStrategy):
    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)
        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        self.btc_dip_threshold = 0.018
        self.btc_lookback = 2 * 24
        self.btc_trailing_stop = 0.20
        self.btc_cooldown = 0

        self.eth_dip_threshold = 0.015
        self.eth_lookback = 2 * 24
        self.eth_trailing_stop = 0.17
        self.eth_cooldown = 0

        self.position_size_pct = 0.55

        self.in_position = False
        self.entry_price = 0.0
        self.highest_price = 0.0
        self.last_exit_time = None

    def _detect_asset(self, current_price: float):
        self.is_btc = current_price > 10000

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        current_price = market.current_price
        current_time = market.timestamp
        self._detect_asset(current_price)

        if self.is_btc:
            dip_threshold = self.btc_dip_threshold
            lookback = self.btc_lookback
            trailing_stop_pct = self.btc_trailing_stop
            asset_name = "BTC"
        else:
            dip_threshold = self.eth_dip_threshold
            lookback = self.eth_lookback
            trailing_stop_pct = self.eth_trailing_stop
            asset_name = "ETH"

        if len(market.prices) < lookback:
            return Signal("hold", reason="Warming up")

        if self.in_position and portfolio.quantity > 0:
            if current_price > self.highest_price:
                self.highest_price = current_price
            stop_price = self.highest_price * (1 - trailing_stop_pct)
            if current_price <= stop_price:
                self.in_position = False
                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal("sell", size=portfolio.quantity, reason=f"{asset_name} stop ({gain_pct*100:.1f}%)")
            return Signal("hold", reason=f"{asset_name} holding")

        if not self.in_position and portfolio.quantity == 0:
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
                return Signal("buy", size=quantity, reason=f"{asset_name} {dip_pct*100:.1f}% dip")

        return Signal("hold", reason=f"{asset_name} waiting")


register_strategy("compound_max", CompoundMax)
