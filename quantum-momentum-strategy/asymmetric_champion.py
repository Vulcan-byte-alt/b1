#!/usr/bin/env python3
"""
ASYMMETRIC CHAMPION - Asset-Specific Optimization!
===================================================

BREAKTHROUGH INSIGHT: BTC and ETH need DIFFERENT parameters!

BTC (smoother trend):
- Needs WIDER stops to capture +50% moves
- Can tolerate bigger dips
- Less frequent but BIGGER wins

ETH (more volatile):
- Tighter parameters work better
- More frequent opportunities
- Good at +30-40% moves

This asymmetric approach should push us over +27%!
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


class AsymmetricChampion(BaseStrategy):
    """
    Asset-specific optimization for maximum performance!

    Auto-detects asset type and uses optimal parameters.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Try to detect asset from config or exchange
        self.is_btc = True  # Default, will be set on first signal

        # BTC Parameters (optimized for smooth trends)
        self.btc_dip_threshold = 0.025  # 2.5%
        self.btc_lookback = 3 * 24
        self.btc_trailing_stop = 0.19   # 19% - let BTC trends run!
        self.btc_cooldown = 24

        # ETH Parameters (optimized for volatility)
        self.eth_dip_threshold = 0.023  # 2.3% - tighter for more trades
        self.eth_lookback = 2 * 24      # Shorter lookback
        self.eth_trailing_stop = 0.17   # 17% - tighter for vol
        self.eth_cooldown = 12          # Faster re-entry

        # Position sizing
        self.position_size_pct = 0.55

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.highest_price = 0.0
        self.last_exit_time = None

    def _detect_asset(self, current_price: float):
        """Auto-detect if this is BTC or ETH based on price level."""
        if current_price > 10000:  # BTC is > $10k
            self.is_btc = True
        else:  # ETH is < $10k
            self.is_btc = False

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Asset-specific trading logic."""

        current_price = market.current_price
        current_time = market.timestamp

        # Auto-detect asset type
        self._detect_asset(current_price)

        # Get asset-specific parameters
        if self.is_btc:
            dip_threshold = self.btc_dip_threshold
            lookback = self.btc_lookback
            trailing_stop_pct = self.btc_trailing_stop
            cooldown_hours = self.btc_cooldown
        else:  # ETH
            dip_threshold = self.eth_dip_threshold
            lookback = self.eth_lookback
            trailing_stop_pct = self.eth_trailing_stop
            cooldown_hours = self.eth_cooldown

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
                asset_name = "BTC" if self.is_btc else "ETH"
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} trail stop +{gain_pct*100:.1f}%")

        # ENTRY LOGIC
        if not self.in_position:
            # Cooldown check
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
                    asset_name = "BTC" if self.is_btc else "ETH"
                    return Signal("buy", size=size,
                                reason=f"{asset_name} dip ({dip_pct*100:.1f}%)")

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
register_strategy("asymmetric_champion", lambda cfg, ex: AsymmetricChampion(cfg, ex))
