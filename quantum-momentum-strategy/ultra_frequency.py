#!/usr/bin/env python3
"""
ULTRA FREQUENCY - The REAL Secret to 68 Trades
===============================================

REVELATION: The issue isn't thresholds - it's LOOKBACK PERIOD!

Looking at 3-day highs means we only trade when price hits a 3-day high.
That's why we get only 14 trades!

The leader with 68 trades must be using MUCH shorter lookbacks:
- 12-24 hour lookbacks = way more dip opportunities
- This creates MORE entry signals without sacrificing quality

PARAMETERS:
- Ultra-short lookbacks: 12hr BTC, 8hr ETH
- Moderate thresholds: 1.8% BTC, 1.5% ETH
- Short cooldowns: 6hr BTC, 4hr ETH
- PROVEN exits: 18% BTC, 15% ETH

This should give us 50-70 trades!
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


class UltraFrequency(BaseStrategy):
    """
    Ultra-frequency strategy with SHORT lookback periods.

    The key insight: Looking at 12-24 hour highs instead of 3-day highs
    creates WAY more entry opportunities!
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Asset detection
        self.is_btc = True

        # BTC PARAMETERS (ultra-short lookback!)
        self.btc_dip_threshold = 0.018      # 1.8% (moderate)
        self.btc_lookback = 12              # 12 HOURS! (was 72)
        self.btc_trailing_stop = 0.18       # 18% (PROVEN!)
        self.btc_cooldown = 6               # 6 hours

        # ETH PARAMETERS (ultra-short lookback!)
        self.eth_dip_threshold = 0.015      # 1.5% (moderate)
        self.eth_lookback = 8               # 8 HOURS! (was 72)
        self.eth_trailing_stop = 0.15       # 15% (PROVEN!)
        self.eth_cooldown = 4               # 4 hours

        # Position sizing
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
        """ULTRA-FREQUENCY: Short lookbacks = more trades!"""

        current_price = market.current_price
        current_time = market.timestamp

        # Detect asset
        self._detect_asset(current_price)

        # Get asset-specific parameters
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

        # Warmup
        if len(market.prices) < lookback:
            return Signal("hold", reason="Warming up")

        prices = market.prices

        # EXIT LOGIC - PROVEN trailing stops
        if self.in_position and portfolio.quantity > 0:
            # Update highest price
            if current_price > self.highest_price:
                self.highest_price = current_price

            # Trailing stop
            stop_price = self.highest_price * (1 - trailing_stop_pct)

            if current_price <= stop_price:
                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} {int(trailing_stop_pct*100)}% stop +{gain_pct*100:.1f}%")

        # ENTRY LOGIC - Ultra-short lookback = more signals!
        if not self.in_position:
            # Short cooldown
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason=f"{cooldown_hours}hr cooldown")

            # Check for dip from RECENT high (12hr/8hr instead of 72hr!)
            recent_high = max(prices[-lookback:])
            dip_pct = (recent_high - current_price) / recent_high

            if dip_pct >= dip_threshold:
                size = (portfolio.cash * self.position_size_pct) / current_price

                if size > 0:
                    return Signal("buy", size=size,
                                reason=f"{asset_name} {lookback}hr dip {dip_pct*100:.1f}%")

        return Signal("hold", reason="Waiting")

    def on_trade(self, signal: Signal, execution_price: float, execution_size: float, timestamp: datetime) -> None:
        """Track state."""
        if signal.action == "buy":
            self.in_position = True
            self.entry_price = execution_price
            self.highest_price = execution_price
        elif signal.action == "sell":
            self.in_position = False
            self.entry_price = 0.0
            self.highest_price = 0.0
            self.last_exit_time = timestamp


# Register
register_strategy("ultra_frequency", lambda cfg, ex: UltraFrequency(cfg, ex))
