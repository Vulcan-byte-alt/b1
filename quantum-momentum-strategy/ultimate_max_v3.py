#!/usr/bin/env python3
"""
ULTIMATE MAX V3 - Slightly Lower Thresholds
============================================

CHANGE: Lower entry thresholds slightly
- BTC: 2.5% → 2.2% (12% lower)
- ETH: 2.0% → 1.7% (15% lower)
- Position size: 60% (max)
- Everything else: same

Goal: Catch more dips without sacrificing quality
"""

from __future__ import annotations
import sys, os
from datetime import datetime
from typing import Any, Dict, List

base_path = os.path.join(os.path.dirname(__file__), '..', 'base-bot-template')
if not os.path.exists(base_path):
    base_path = '/app/base'
sys.path.insert(0, base_path)

from strategy_interface import BaseStrategy, Signal, Portfolio, register_strategy
from exchange_interface import MarketSnapshot


class UltimateMaxV3(BaseStrategy):
    """Ultimate max with SLIGHTLY LOWER thresholds."""

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)
        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # LOWER THRESHOLDS
        self.btc_dip_threshold = 0.022      # 2.2% (was 2.5%)
        self.eth_dip_threshold = 0.017      # 1.7% (was 2.0%)

        # SAME
        self.btc_lookback = 3 * 24
        self.btc_trailing_stop = 0.18
        self.btc_cooldown = 24
        self.eth_lookback = 3 * 24
        self.eth_trailing_stop = 0.15
        self.eth_cooldown = 12
        self.position_size_pct = 0.60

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

        if self.in_position and portfolio.quantity > 0:
            if current_price > self.highest_price:
                self.highest_price = current_price
            stop_price = self.highest_price * (1 - trailing_stop_pct)
            if current_price <= stop_price:
                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} {int(trailing_stop_pct*100)}% stop +{gain_pct*100:.1f}%")

        if not self.in_position:
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason=f"{cooldown_hours}hr cooldown")
            recent_high = max(market.prices[-lookback:])
            dip_pct = (recent_high - current_price) / recent_high
            if dip_pct >= dip_threshold:
                size = (portfolio.cash * self.position_size_pct) / current_price
                if size > 0:
                    return Signal("buy", size=size, reason=f"{asset_name} v3 entry ({dip_pct*100:.1f}%)")

        return Signal("hold", reason="Waiting")

    def on_trade(self, signal: Signal, execution_price: float, execution_size: float, timestamp: datetime) -> None:
        if signal.action == "buy":
            self.in_position = True
            self.entry_price = execution_price
            self.highest_price = execution_price
        elif signal.action == "sell":
            self.in_position = False
            self.entry_price = 0.0
            self.highest_price = 0.0
            self.last_exit_time = timestamp

register_strategy("ultimate_max_v3", lambda cfg, ex: UltimateMaxV3(cfg, ex))
