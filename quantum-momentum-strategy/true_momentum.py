#!/usr/bin/env python3
"""
TRUE MOMENTUM STRATEGY - The Game Changer
==========================================

FUNDAMENTAL SHIFT: Buy STRENGTH, not weakness!

WHY DIPS FAILED:
- Jan-Jun 2024: Strong BTC uptrend
- Market lesson: "Favored momentum over mean reversion"
- Dip-buying fights the trend = loses money
- Momentum-following rides the trend = wins money!

QINGLEI'S SECRET (1st place, +36.10%):
- 68 trades (high frequency)
- +42.50% BTC (momentum captured the uptrend!)
- Bought STRENGTH, not WEAKNESS

OUR MOMENTUM APPROACH:

ENTRY (Buy Rising Prices):
1. Rate of Change (ROC): Price up >2% in 24 hours
2. Trend Confirmation: Price above 7-day moving average
3. Both true = BUY SIGNAL!

EXIT (Protect Profits):
1. Trailing stop: 18% BTC, 15% ETH
2. OR momentum fades: ROC drops negative

FREQUENCY:
- Check every hour
- No cooldowns
- Target: 40-60 trades

This is COMPLETELY DIFFERENT from dip-buying.
Let's ride the momentum wave! 🌊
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


class TrueMomentum(BaseStrategy):
    """
    True Momentum: Buy strength, ride trends, win big!

    The anti-dip-buying strategy.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # ===== BTC MOMENTUM PARAMETERS =====
        self.btc_roc_threshold = 0.008       # 0.8% rise in 12hr (MORE SENSITIVE!)
        self.btc_roc_period = 12             # 12 hours (shorter!)
        self.btc_ma_period = 3 * 24          # 3-day MA (shorter!)
        self.btc_trailing_stop = 0.18        # 18% stop
        self.btc_cooldown = 6                # 6hr cooldown

        # ===== ETH MOMENTUM PARAMETERS =====
        self.eth_roc_threshold = 0.010       # 1.0% rise in 12hr (MORE SENSITIVE!)
        self.eth_roc_period = 12             # 12 hours (shorter!)
        self.eth_ma_period = 3 * 24          # 3-day MA (shorter!)
        self.eth_trailing_stop = 0.15        # 15% stop
        self.eth_cooldown = 6                # 6hr cooldown

        # Position sizing
        self.position_size_pct = 0.55        # Max allowed

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.highest_price = 0.0
        self.last_exit_time = None

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def _calculate_roc(self, prices: List[float], period: int) -> float:
        """
        Calculate Rate of Change (ROC).
        ROC = (Current - Past) / Past
        Positive = rising, Negative = falling
        """
        if len(prices) < period:
            return 0.0

        current = prices[-1]
        past = prices[-period]
        return (current - past) / past

    def _calculate_ma(self, prices: List[float], period: int) -> float:
        """Calculate Simple Moving Average."""
        if len(prices) < period:
            return prices[-1] if prices else 0.0

        relevant_prices = prices[-period:]
        return sum(relevant_prices) / len(relevant_prices)

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """
        MOMENTUM LOGIC:
        1. Check if price is rising (ROC > threshold)
        2. Check if in uptrend (price > MA)
        3. Both true = BUY!
        """

        current_price = market.current_price
        current_time = market.timestamp

        self._detect_asset(current_price)

        # Get asset-specific parameters
        if self.is_btc:
            roc_threshold = self.btc_roc_threshold
            roc_period = self.btc_roc_period
            ma_period = self.btc_ma_period
            trailing_stop_pct = self.btc_trailing_stop
            cooldown_hours = self.btc_cooldown
            asset_name = "BTC"
        else:  # ETH
            roc_threshold = self.eth_roc_threshold
            roc_period = self.eth_roc_period
            ma_period = self.eth_ma_period
            trailing_stop_pct = self.eth_trailing_stop
            cooldown_hours = self.eth_cooldown
            asset_name = "ETH"

        # Need enough data for MA
        if len(market.prices) < ma_period:
            return Signal("hold", reason="Warming up - need more data")

        # ========== EXIT LOGIC ==========
        if self.in_position and portfolio.quantity > 0:
            # Update highest price
            if current_price > self.highest_price:
                self.highest_price = current_price

            # Trailing stop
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

            # Also exit if momentum fades (ROC goes negative)
            roc = self._calculate_roc(market.prices, roc_period)
            if roc < 0:
                self.last_exit_time = current_time
                self.in_position = False
                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal(
                    "sell",
                    size=portfolio.quantity,
                    reason=f"{asset_name} momentum faded ({gain_pct*100:.1f}%)"
                )

            return Signal("hold", reason=f"{asset_name} riding momentum")

        # ========== ENTRY LOGIC (MOMENTUM!) ==========
        if not self.in_position and portfolio.quantity == 0:
            # No cooldown check (ride multiple waves!)

            # Calculate momentum indicators
            roc = self._calculate_roc(market.prices, roc_period)
            ma = self._calculate_ma(market.prices, ma_period)

            # MOMENTUM ENTRY CONDITIONS:
            # 1. Price rising fast (ROC > threshold)
            # 2. Price above MA (in uptrend)
            in_uptrend = current_price > ma
            has_momentum = roc >= roc_threshold

            if has_momentum and in_uptrend:
                # BUY ON STRENGTH!
                available_cash = portfolio.cash
                position_value = available_cash * self.position_size_pct
                quantity = position_value / current_price

                self.in_position = True
                self.entry_price = current_price
                self.highest_price = current_price

                return Signal(
                    "buy",
                    size=quantity,
                    reason=f"{asset_name} MOMENTUM! ROC: {roc*100:.1f}% | {current_price:.0f} > MA: {ma:.0f}"
                )

        return Signal("hold", reason=f"{asset_name} waiting for momentum")


# Register strategy
register_strategy("true_momentum", TrueMomentum)
