#!/usr/bin/env python3
"""
ULTIMATE MAX V4 - Fine-tune BTC Only
=====================================

INSIGHT: Maybe we can squeeze more from BTC without touching ETH.
ETH is already crushing it (+33.29% vs BTC's +26.00%).

BTC CHANGES:
- Threshold: 2.5% → 2.3% (catch slightly more dips)
- Cooldown: 24hr → 18hr (middle ground)
- Stop: 18% (keep proven)
- Position: 60% (keep max)

ETH: NO CHANGES (already optimal)

Target: Boost BTC from +26% to +28%, keep ETH at +33% = ~+30.5% combined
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


class UltimateMaxV4(BaseStrategy):
    """Optimize BTC only, keep ETH unchanged."""

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)
        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # BTC - SLIGHTLY OPTIMIZED
        self.btc_dip_threshold = 0.023      # 2.3% (was 2.5%)
        self.btc_lookback = 3 * 24
        self.btc_trailing_stop = 0.18       # Keep proven 18%
        self.btc_cooldown = 18              # 18hr (middle: was 24hr)

        # ETH - UNCHANGED (already optimal)
        self.eth_dip_threshold = 0.020      # 2.0% (same)
        self.eth_lookback = 3 * 24
        self.eth_trailing_stop = 0.15       # Keep proven 15%
        self.eth_cooldown = 12              # Keep 12hr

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
                    return Signal("buy", size=size, reason=f"{asset_name} v4 entry ({dip_pct*100:.1f}%)")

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

register_strategy("ultimate_max_v4", lambda cfg, ex: UltimateMaxV4(cfg, ex))
