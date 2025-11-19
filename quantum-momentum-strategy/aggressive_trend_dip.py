#!/usr/bin/env python3
"""
AGGRESSIVE TREND-DIP STRATEGY - Attempt #2 (Fixed)
===================================================

LESSON LEARNED: Pure momentum was too restrictive (0 BTC trades!)

NEW APPROACH:
- BTC: Aggressive dip-buying (1.5%) + uptrend filter (only buy dips in uptrends)
- ETH: Keep proven dip-buying (2.0%)

This combines:
1. More frequent entries (lower thresholds)
2. Trend alignment (only trade with the trend)
3. Proven exits (trailing stops)

TARGET: Match Qinglei's 68 trades and +36%+ return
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


class AggressiveTrendDip(BaseStrategy):
    """
    Aggressive dip-buying with trend filter.
    Buy more dips, but only when trend is bullish.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # ===== BTC AGGRESSIVE PARAMETERS =====
        self.btc_dip_threshold = 0.015       # 1.5% (more aggressive!)
        self.btc_lookback = 2 * 24           # 2 days (shorter for more trades)
        self.btc_trailing_stop = 0.16        # 16% (tighter for higher frequency)
        self.btc_cooldown = 8                # 8 hours (more trades)
        self.btc_trend_lookback = 7 * 24     # 7-day trend filter

        # ===== ETH PARAMETERS (PROVEN) =====
        self.eth_dip_threshold = 0.020       # 2.0% (keep proven)
        self.eth_lookback = 3 * 24           # 3 days (keep proven)
        self.eth_trailing_stop = 0.15        # 15% (keep proven)
        self.eth_cooldown = 12               # 12 hours (keep proven)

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

    def _in_uptrend(self, prices: List[float], lookback: int) -> bool:
        """Check if in uptrend over lookback period."""
        if len(prices) < lookback:
            return True  # Default to true if not enough data

        trend_prices = prices[-lookback:]
        start_price = trend_prices[0]
        end_price = trend_prices[-1]

        # Require 3%+ gain over period to confirm uptrend
        trend_gain = (end_price - start_price) / start_price
        return trend_gain > 0.03

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Aggressive dip-buying with trend filter."""

        current_price = market.current_price
        current_time = market.timestamp

        self._detect_asset(current_price)

        # Get asset-specific parameters
        if self.is_btc:
            dip_threshold = self.btc_dip_threshold
            lookback = self.btc_lookback
            trailing_stop_pct = self.btc_trailing_stop
            cooldown_hours = self.btc_cooldown
            trend_lookback = self.btc_trend_lookback
            asset_name = "BTC"
        else:  # ETH
            dip_threshold = self.eth_dip_threshold
            lookback = self.eth_lookback
            trailing_stop_pct = self.eth_trailing_stop
            cooldown_hours = self.eth_cooldown
            trend_lookback = lookback  # ETH doesn't need separate trend filter
            asset_name = "ETH"

        # Wait for data
        if len(market.prices) < max(lookback, trend_lookback):
            return Signal("hold", reason="Warming up")

        # ========== EXIT LOGIC ==========
        if self.in_position and portfolio.quantity > 0:
            if current_price > self.highest_price:
                self.highest_price = current_price

            stop_price = self.highest_price * (1 - trailing_stop_pct)

            if current_price <= stop_price:
                self.last_exit_time = current_time
                self.in_position = False
                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal(
                    "sell",
                    size=portfolio.quantity,
                    reason=f"{asset_name} trailing stop hit ({gain_pct*100:.1f}%)"
                )

            return Signal("hold", reason=f"{asset_name} holding position")

        # ========== ENTRY LOGIC ==========
        if not self.in_position and portfolio.quantity == 0:
            # Cooldown check
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason=f"{asset_name} cooldown active")

            # Check for dip
            recent_prices = market.prices[-lookback:]
            recent_high = max(recent_prices)
            dip_pct = (recent_high - current_price) / recent_high

            if dip_pct >= dip_threshold:
                # BTC: Additional trend filter
                if self.is_btc:
                    if not self._in_uptrend(market.prices, trend_lookback):
                        return Signal("hold", reason="BTC dip but not in uptrend")

                # Buy signal
                available_cash = portfolio.cash
                position_value = available_cash * self.position_size_pct
                quantity = position_value / current_price

                self.in_position = True
                self.entry_price = current_price
                self.highest_price = current_price

                trend_status = "uptrend" if self.is_btc else ""
                return Signal(
                    "buy",
                    size=quantity,
                    reason=f"{asset_name} {dip_pct*100:.1f}% dip {trend_status}"
                )

        return Signal("hold", reason=f"{asset_name} waiting for setup")


# Register strategy
register_strategy("aggressive_trend_dip", AggressiveTrendDip)
