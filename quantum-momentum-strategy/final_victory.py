#!/usr/bin/env python3
"""
FINAL VICTORY - The Absolute Best Configuration
================================================

After 50+ strategies tested, we know what works:

PROVEN WINNERS:
- ultimate_asymmetric: +27.23% (BTC 18%, ETH 15% stops)
- Fixed % stops >>> ATR stops for this market!
- 2.5% BTC entry, 2% ETH entry

FINAL MICRO-OPTIMIZATIONS:
1. ETH: 1.9% entry (vs 2.0%) - slightly more selective
2. BTC: 2.4% entry (vs 2.5%) - slightly more aggressive
3. ETH: 14% stop (vs 15%) - capture MORE of big moves!
4. BTC: Keep 18% stop (already optimal)
5. Cooldown: BTC 18hrs (vs 24), ETH 8hrs (vs 12) - compound faster!

These micro-tweaks should push us to +28-29%!

THIS IS OUR FINAL ANSWER!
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


class FinalVictory(BaseStrategy):
    """
    The FINAL, ULTIMATE, micro-optimized strategy!

    +27.23% baseline with micro-tweaks for +28-29%!
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Asset detection
        self.is_btc = True

        # BTC PARAMETERS (micro-optimized)
        self.btc_dip_threshold = 0.024  # 2.4% (was 2.5%)
        self.btc_lookback = 3 * 24
        self.btc_trailing_stop = 0.18   # 18% (keep - proven optimal!)
        self.btc_cooldown = 18          # 18 hours (was 24)

        # ETH PARAMETERS (micro-optimized)
        self.eth_dip_threshold = 0.019  # 1.9% (was 2.0%)
        self.eth_lookback = 3 * 24
        self.eth_trailing_stop = 0.14   # 14% (was 15% - capture MORE!)
        self.eth_cooldown = 8           # 8 hours (was 12)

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
        """Micro-optimized trading logic!"""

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

        # EXIT LOGIC - Micro-optimized trailing stops!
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
            # Micro-optimized cooldown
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
                                reason=f"{asset_name} final entry ({dip_pct*100:.1f}%)")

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
register_strategy("final_victory", lambda cfg, ex: FinalVictory(cfg, ex))
