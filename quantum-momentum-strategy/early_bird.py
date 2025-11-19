#!/usr/bin/env python3
"""
EARLY BIRD - Catch Trends EARLIER!
===================================

HYPOTHESIS:
Leader caught more of the trend by entering EARLIER with lower thresholds!

Research shows:
- 5-day lookback had 145% CAGR (best!)
- Shorter periods catch trends faster
- 2024 ETF flows created smooth uptrends

NEW APPROACH:
BTC: 1.5% entry (vs 2.5%) - SUPER AGGRESSIVE!
BTC: 20% stop - Wide but not too wide
BTC: 2-day lookback (vs 3-day) - FASTER SIGNAL!
BTC: 6hr cooldown - RAPID RE-ENTRY!

ETH: 1.5% entry (more aggressive)
ETH: 15% stop (keep optimal)
ETH: 2-day lookback
ETH: 6hr cooldown

Catch trends EARLY, exit with discipline!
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


class EarlyBird(BaseStrategy):
    """
    Catch trends EARLY with aggressive entries and shorter lookback!
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Asset detection
        self.is_btc = True

        # BTC PARAMETERS - EARLY ENTRY!
        self.btc_dip_threshold = 0.015  # 1.5% (SUPER AGGRESSIVE!)
        self.btc_lookback = 2 * 24      # 2 DAYS (FASTER!)
        self.btc_trailing_stop = 0.20   # 20% (wide but not too wide)
        self.btc_cooldown = 6           # 6 HOURS (RAPID!)

        # ETH PARAMETERS - EARLY ENTRY!
        self.eth_dip_threshold = 0.015  # 1.5% (AGGRESSIVE!)
        self.eth_lookback = 2 * 24      # 2 DAYS
        self.eth_trailing_stop = 0.15   # 15% (optimal)
        self.eth_cooldown = 6           # 6 HOURS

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
        """Early bird catches the trend!"""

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

        # EXIT LOGIC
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

        # ENTRY LOGIC - EARLY!
        if not self.in_position:
            # Rapid cooldown
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason="Cooldown")

            # Check for dip with SHORT lookback
            recent_high = max(market.prices[-lookback:])
            dip_pct = (recent_high - current_price) / recent_high

            if dip_pct >= dip_threshold:
                size = (portfolio.cash * self.position_size_pct) / current_price

                if size > 0:
                    return Signal("buy", size=size,
                                reason=f"{asset_name} early entry ({dip_pct*100:.1f}%)")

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
register_strategy("early_bird", lambda cfg, ex: EarlyBird(cfg, ex))
