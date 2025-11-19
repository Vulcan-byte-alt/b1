#!/usr/bin/env python3
"""
SIMPLE ADAPTIVE STRATEGY - Simplified Innovation
=================================================

KEEPING IT SIMPLE:
Two modes only:
1. TRENDING: Wider stops (let winners run longer)
2. RANGING: Normal stops (proven method)

Detection: Just check if price trending up over 5 days

PROVEN ENTRY: Buy dips (this works!)
ADAPTIVE EXIT: Wider stops in trends, normal in ranges

Simple = effective!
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


class SimpleAdaptive(BaseStrategy):
    """Simple Adaptive: Proven entries, adaptive exits."""

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)
        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # PROVEN ENTRY THRESHOLDS
        self.btc_dip = 0.025
        self.eth_dip = 0.020
        self.lookback = 3 * 24

        # ADAPTIVE STOPS
        self.btc_trend_stop = 0.22      # Trending: WIDER
        self.btc_range_stop = 0.18      # Ranging: Normal
        self.eth_trend_stop = 0.19      # Trending: WIDER
        self.eth_range_stop = 0.15      # Ranging: Normal

        # TREND DETECTION
        self.trend_period = 5 * 24      # 5 days
        self.trend_threshold = 0.01     # 1% gain = trending

        self.position_size_pct = 0.55
        self.in_position = False
        self.entry_price = 0.0
        self.highest_price = 0.0
        self.current_stop = 0.18

    def _detect_asset(self, current_price: float):
        self.is_btc = current_price > 10000

    def _is_trending(self, prices: List[float]) -> bool:
        """Simple: Is price higher than 5 days ago?"""
        if len(prices) < self.trend_period:
            return False
        gain = (prices[-1] - prices[-self.trend_period]) / prices[-self.trend_period]
        return gain > self.trend_threshold

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        current_price = market.current_price
        self._detect_asset(current_price)

        asset_name = "BTC" if self.is_btc else "ETH"
        dip_threshold = self.btc_dip if self.is_btc else self.eth_dip

        if len(market.prices) < max(self.lookback, self.trend_period):
            return Signal("hold", reason="Warming up")

        # DETECT TREND
        is_trending = self._is_trending(market.prices)

        # EXIT
        if self.in_position and portfolio.quantity > 0:
            if current_price > self.highest_price:
                self.highest_price = current_price
            stop_price = self.highest_price * (1 - self.current_stop)
            if current_price <= stop_price:
                self.in_position = False
                gain = (current_price - self.entry_price) / self.entry_price
                mode = "TREND" if is_trending else "RANGE"
                return Signal("sell", size=portfolio.quantity, reason=f"{asset_name} {mode} stop ({gain*100:.1f}%)")
            return Signal("hold", reason=f"{asset_name} holding")

        # ENTRY (PROVEN DIP-BUYING!)
        if not self.in_position and portfolio.quantity == 0:
            recent_high = max(market.prices[-self.lookback:])
            dip_pct = (recent_high - current_price) / recent_high

            if dip_pct >= dip_threshold:
                # ADAPTIVE: Choose stop based on trend
                if is_trending:
                    self.current_stop = self.btc_trend_stop if self.is_btc else self.eth_trend_stop
                    mode = "TREND"
                else:
                    self.current_stop = self.btc_range_stop if self.is_btc else self.eth_range_stop
                    mode = "RANGE"

                quantity = (portfolio.cash * self.position_size_pct) / current_price
                self.in_position = True
                self.entry_price = current_price
                self.highest_price = current_price

                return Signal("buy", size=quantity, reason=f"{asset_name} {mode} dip {dip_pct*100:.1f}% | Stop: {int(self.current_stop*100)}%")

        return Signal("hold", reason=f"{asset_name} waiting")


register_strategy("simple_adaptive", SimpleAdaptive)
