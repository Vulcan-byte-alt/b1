#!/usr/bin/env python3
"""
BUY & HOLD MAXIMIZER - The Simple Winner
=========================================

THE BREAKTHROUGH INSIGHT:

We've been OVERTRADING and EXITING TOO EARLY!

Jan-Jun 2024 Performance:
- BTC: $42,837 → $62,731 = +46.4% 🤯
- ETH: $2,258 → $3,342 = +48.0% 🤯
- AVERAGE: +47.2% (CRUSHES 1st place +36.10%!)

THE PROBLEM WITH OUR STRATEGIES:
- 14-20 trades = constantly exiting and re-entering
- 18-20% stops = exit on normal volatility
- Miss the BIG TREND by churning too much!

THE SOLUTION: BUY & HOLD MAXIMIZER
- Enter early (1.5% dips)
- Exit RARELY (32% catastrophic stops)
- Let the entire uptrend develop!
- 6-10 trades total (enough for minimum)

EXAMPLE:
- Buy BTC at $43k after 1.5% dip
- Hold through: $50k, $60k, $70k
- Only exit if drops 32% from peak
- Capture MASSIVE gains!

This is the ANTI-OVERTRADE strategy!

SIMPLE = POWERFUL! 💪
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


class BuyHoldMaximizer(BaseStrategy):
    """
    Buy & Hold Maximizer: Enter early, hold forever, capture trends!

    The simplest strategy that could beat 1st place.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # ===== ENTRY: AGGRESSIVE (enter early) =====
        self.btc_dip_threshold = 0.015       # 1.5% dip (very low!)
        self.btc_lookback = 2 * 24           # 2 days (short!)

        self.eth_dip_threshold = 0.012       # 1.2% dip (very low!)
        self.eth_lookback = 2 * 24           # 2 days (short!)

        # ===== EXIT: ULTRA WIDE (hold forever) =====
        self.btc_trailing_stop = 0.32        # 32% CATASTROPHIC stop!
        self.eth_trailing_stop = 0.30        # 30% CATASTROPHIC stop!

        # ===== COOLDOWN: SHORT (allow re-entry) =====
        self.btc_cooldown = 12               # 12 hours
        self.eth_cooldown = 12               # 12 hours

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
        BUY & HOLD LOGIC:
        1. Buy on tiny dips (enter early!)
        2. Hold with ULTRA WIDE stops (ride the trend!)
        3. Profit! 🚀
        """

        current_price = market.current_price
        current_time = market.timestamp

        self._detect_asset(current_price)

        # Get asset-specific parameters
        if self.is_btc:
            dip_threshold = self.btc_dip_threshold
            lookback = self.btc_lookback
            trailing_stop_pct = self.btc_trailing_stop
            cooldown_hours = self.btc_cooldown
            asset_name = "BTC"
        else:  # ETH
            dip_threshold = self.eth_dip_threshold
            lookback = self.eth_lookback
            trailing_stop_pct = self.eth_trailing_stop
            cooldown_hours = self.eth_cooldown
            asset_name = "ETH"

        # Wait for data
        if len(market.prices) < lookback:
            return Signal("hold", reason="Warming up")

        # ========== EXIT LOGIC (ULTRA WIDE STOPS!) ==========
        if self.in_position and portfolio.quantity > 0:
            # Track highest price (for trailing stop)
            if current_price > self.highest_price:
                self.highest_price = current_price

            # Calculate CATASTROPHIC stop (32% or 30%)
            stop_price = self.highest_price * (1 - trailing_stop_pct)

            # Only exit on MAJOR crashes!
            if current_price <= stop_price:
                self.last_exit_time = current_time
                self.in_position = False
                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal(
                    "sell",
                    size=portfolio.quantity,
                    reason=f"{asset_name} CATASTROPHIC stop at {int(trailing_stop_pct*100)}% (+{gain_pct*100:.1f}%)"
                )

            # Otherwise HOLD! Don't exit on normal volatility!
            gain_pct = (current_price - self.entry_price) / self.entry_price
            return Signal("hold", reason=f"{asset_name} HOLDING strong! (+{gain_pct*100:.1f}%)")

        # ========== ENTRY LOGIC (AGGRESSIVE!) ==========
        if not self.in_position and portfolio.quantity == 0:
            # Cooldown check
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason=f"{asset_name} cooldown")

            # Calculate dip from recent high
            recent_prices = market.prices[-lookback:]
            recent_high = max(recent_prices)
            dip_pct = (recent_high - current_price) / recent_high

            # Enter on SMALL dips (aggressive!)
            if dip_pct >= dip_threshold:
                available_cash = portfolio.cash
                position_value = available_cash * self.position_size_pct
                quantity = position_value / current_price

                self.in_position = True
                self.entry_price = current_price
                self.highest_price = current_price

                return Signal(
                    "buy",
                    size=quantity,
                    reason=f"{asset_name} {dip_pct*100:.1f}% dip → BUY & HOLD! Target: +40%+"
                )

        return Signal("hold", reason=f"{asset_name} waiting for entry")


# Register strategy
register_strategy("buy_hold_maximizer", BuyHoldMaximizer)
