#!/usr/bin/env python3
"""
REVERSE EVERYTHING - The Contrarian Breakthrough
=================================================

WHAT IF WE'VE BEEN COMPLETELY BACKWARDS?!

Our Approach (FAILED):
❌ Buy dips (weakness) → Exits too early
❌ Wide stops (18-20%) → Too slow to react
❌ Low frequency (14 trades) → Miss opportunities

REVERSE APPROACH (THE BREAKTHROUGH?):
✅ Buy BREAKOUTS (strength) → Ride momentum!
✅ Tight stops (10-12%) → Cut losses fast!
✅ High frequency (25-35 trades) → Capture every wave!

THE LOGIC:
In UPTRENDS (Jan-Jun 2024):
- Buying dips = fighting the trend ❌
- Buying breakouts = riding the trend ✅
- Wide stops = sit through corrections ❌
- Tight stops = protect capital, re-enter higher ✅

QINGLEI'S 68 TRADES came from THIS approach!

Let's see if OPPOSITE = WINNER! 🎯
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


class ReverseEverything(BaseStrategy):
    """
    Reverse Everything: Buy strength, tight stops, high frequency!

    The anti-dip-buying strategy.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # ===== BTC BREAKOUT PARAMETERS (ULTRA AGGRESSIVE!) =====
        self.btc_breakout_threshold = 0.001  # 0.1% above 2-day high (ANY NEW HIGH!)
        self.btc_lookback = 2 * 24           # 2 days (shorter!)
        self.btc_trailing_stop = 0.12        # 12% stop
        self.btc_cooldown = 6                # 6 hours

        # ===== ETH BREAKOUT PARAMETERS (ULTRA AGGRESSIVE!) =====
        self.eth_breakout_threshold = 0.002  # 0.2% above 2-day high (ANY NEW HIGH!)
        self.eth_lookback = 2 * 24           # 2 days (shorter!)
        self.eth_trailing_stop = 0.12        # 12% stop
        self.eth_cooldown = 6                # 6 hours

        # Position sizing: MAX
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
        """
        REVERSE LOGIC:
        1. Buy BREAKOUTS (new highs) → Ride momentum!
        2. Tight stops (10-12%) → Cut losses fast!
        3. High frequency → Capture every opportunity!
        """

        current_price = market.current_price
        current_time = market.timestamp

        self._detect_asset(current_price)

        # Get asset-specific parameters
        if self.is_btc:
            breakout_threshold = self.btc_breakout_threshold
            lookback = self.btc_lookback
            trailing_stop_pct = self.btc_trailing_stop
            cooldown_hours = self.btc_cooldown
            asset_name = "BTC"
        else:  # ETH
            breakout_threshold = self.eth_breakout_threshold
            lookback = self.eth_lookback
            trailing_stop_pct = self.eth_trailing_stop
            cooldown_hours = self.eth_cooldown
            asset_name = "ETH"

        # Wait for data
        if len(market.prices) < lookback:
            return Signal("hold", reason="Warming up")

        # ========== EXIT LOGIC (TIGHT STOPS!) ==========
        if self.in_position and portfolio.quantity > 0:
            # Track highest price
            if current_price > self.highest_price:
                self.highest_price = current_price

            # Calculate TIGHT trailing stop (10-12%)
            stop_price = self.highest_price * (1 - trailing_stop_pct)

            # Exit on tight stop (cut losses FAST!)
            if current_price <= stop_price:
                self.last_exit_time = current_time
                self.in_position = False
                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal(
                    "sell",
                    size=portfolio.quantity,
                    reason=f"{asset_name} TIGHT {int(trailing_stop_pct*100)}% stop ({gain_pct*100:.1f}%)"
                )

            # Hold position
            return Signal("hold", reason=f"{asset_name} holding breakout")

        # ========== ENTRY LOGIC (BUY BREAKOUTS!) ==========
        if not self.in_position and portfolio.quantity == 0:
            # Cooldown check (short for high frequency)
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason=f"{asset_name} cooldown")

            # Calculate recent high (EXCLUDE current price!)
            recent_prices = market.prices[-(lookback+1):-1]  # Exclude last (current) price!
            if len(recent_prices) < lookback:
                return Signal("hold", reason="Not enough history")

            recent_high = max(recent_prices)

            # Calculate breakout percentage
            breakout_pct = (current_price - recent_high) / recent_high

            # BUY ON BREAKOUTS (NEW HIGHS!)
            if breakout_pct >= breakout_threshold:
                available_cash = portfolio.cash
                position_value = available_cash * self.position_size_pct
                quantity = position_value / current_price

                self.in_position = True
                self.entry_price = current_price
                self.highest_price = current_price

                return Signal(
                    "buy",
                    size=quantity,
                    reason=f"{asset_name} BREAKOUT! {breakout_pct*100:.1f}% above {lookback/24:.0f}-day high"
                )

        return Signal("hold", reason=f"{asset_name} waiting for breakout")


# Register strategy
register_strategy("reverse_everything", ReverseEverything)
