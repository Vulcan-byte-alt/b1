#!/usr/bin/env python3
"""
AGGRESSIVE WINNER - High-Frequency Version of Our Working Strategy
===================================================================

INSIGHT: Take our WORKING +27.23% strategy and make it AGGRESSIVE:
- Lower entry thresholds (1.5% vs 2.5%)
- Shorter cooldowns (6hr vs 24hr)
- More trades = more compounding

TARGET: 60-70 trades, 35-40% return, BEAT 1ST PLACE!

This is NOT complex - it's our proven strategy, just MORE AGGRESSIVE.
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


class AggressiveWinner(BaseStrategy):
    """
    High-frequency aggressive version of ultimate_asymmetric.

    CHANGES FROM WORKING STRATEGY:
    - Entry threshold: 2.5% → 1.5% (catch more dips)
    - Cooldown: 24hr → 6hr (re-enter faster)
    - Position size: 55% → 60% (max allowed, more compounding)

    This should 4x our trade count: 14 → 56-70 trades
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Asset detection
        self.is_btc = True

        # AGGRESSIVE PARAMETERS
        # BTC
        self.btc_dip_threshold = 0.015      # 1.5% (was 2.5%)
        self.btc_lookback = 3 * 24          # 3 days
        self.btc_trailing_stop = 0.18       # 18% (proven optimal)
        self.btc_cooldown = 6               # 6 hours (was 24)

        # ETH
        self.eth_dip_threshold = 0.012      # 1.2% (was 2.0%)
        self.eth_lookback = 3 * 24          # 3 days
        self.eth_trailing_stop = 0.15       # 15% (proven optimal)
        self.eth_cooldown = 4               # 4 hours (was 12)

        # AGGRESSIVE POSITION SIZING
        self.position_size_pct = 0.60       # 60% (max allowed)

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.highest_price = 0.0
        self.last_exit_time = None

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """AGGRESSIVE dip-buying with proven exits."""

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

        # EXIT LOGIC - Proven trailing stops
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

        # ENTRY LOGIC - AGGRESSIVE dip buying
        if not self.in_position:
            # SHORT cooldown for high frequency
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason=f"{cooldown_hours}hr cooldown")

            # Check for dip from recent high
            recent_high = max(market.prices[-lookback:])
            dip_pct = (recent_high - current_price) / recent_high

            # LOWER threshold = MORE entries
            if dip_pct >= dip_threshold:
                # LARGER position size for compounding
                size = (portfolio.cash * self.position_size_pct) / current_price

                if size > 0:
                    return Signal("buy", size=size,
                                reason=f"{asset_name} AGGRESSIVE dip {dip_pct*100:.1f}%")

        return Signal("hold", reason="Waiting for dip")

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
register_strategy("aggressive_winner", lambda cfg, ex: AggressiveWinner(cfg, ex))
