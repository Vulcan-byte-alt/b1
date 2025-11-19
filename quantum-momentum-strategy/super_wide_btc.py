#!/usr/bin/env python3
"""
SUPER WIDE BTC - Capture FULL Trends!
======================================

HYPOTHESIS:
Leader got +42.5% on BTC by using WIDER stops to ride full trends!

2024 was unique:
- ETF inflows = smoother trends
- BTC hit ATH before halving
- Institutional demand = less volatility

NEW PARAMETERS:
BTC: 22% stop (vs our 18%) - RIDE THE FULL TREND!
BTC: 2% entry (vs 2.5%) - GET IN EARLIER!
BTC: 12hr cooldown (vs 24hr) - COMPOUND FASTER!

ETH: Keep 15% stop (already optimal)
ETH: Keep 2% entry
ETH: Keep 12hr cooldown

Target: Capture that missing +18 points on BTC!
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


class SuperWideBTC(BaseStrategy):
    """
    SUPER WIDE stops for BTC to capture full 2024 ETF-driven trends!
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Asset detection
        self.is_btc = True

        # BTC PARAMETERS - SUPER WIDE!
        self.btc_dip_threshold = 0.020  # 2.0% (MORE AGGRESSIVE!)
        self.btc_lookback = 3 * 24
        self.btc_trailing_stop = 0.22   # 22% (SUPER WIDE!)
        self.btc_cooldown = 12          # 12 hours (FAST!)

        # ETH PARAMETERS (keep optimal)
        self.eth_dip_threshold = 0.020
        self.eth_lookback = 3 * 24
        self.eth_trailing_stop = 0.15
        self.eth_cooldown = 12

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
        """Super wide BTC logic!"""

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

        if len(market.prices) < lookback:
            return Signal("hold", reason="Warming up")

        # EXIT LOGIC - Super wide stops!
        if self.in_position and portfolio.quantity > 0:
            # Update highest price
            if current_price > self.highest_price:
                self.highest_price = current_price

            # Asset-specific trailing stop
            stop_price = self.highest_price * (1 - trailing_stop_pct)

            if current_price <= stop_price:
                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} {int(trailing_stop_pct*100)}% +{gain_pct*100:.1f}%")

        # ENTRY LOGIC
        if not self.in_position:
            # Fast cooldown
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason="Cooldown")

            # Check for dip
            recent_high = max(market.prices[-lookback:])
            dip_pct = (recent_high - current_price) / recent_high

            if dip_pct >= dip_threshold:
                size = (portfolio.cash * self.position_size_pct) / current_price

                if size > 0:
                    return Signal("buy", size=size,
                                reason=f"{asset_name} super wide ({dip_pct*100:.1f}%)")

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
register_strategy("super_wide_btc", lambda cfg, ex: SuperWideBTC(cfg, ex))
