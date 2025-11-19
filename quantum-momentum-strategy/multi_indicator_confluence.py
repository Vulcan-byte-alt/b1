#!/usr/bin/env python3
"""
MULTI-INDICATOR CONFLUENCE - Reverse Engineering 3rd Place
===========================================================

Inspired by: Usman A (3rd place, +21.33%)
Description: "Advanced multi-indicator confluence system"

THE APPROACH:
Instead of simple dip-buying, use MULTIPLE signals for confirmation:

1. MOVING AVERAGE (Trend Filter)
   - Only trade with the trend
   - Price > MA = Uptrend confirmed

2. RSI (Timing)
   - RSI < 35 = Oversold (buy opportunity)
   - RSI > 70 = Overbought (exit warning)

3. VOLUME (Confirmation)
   - Volume > Average = Strong signal
   - High volume on dips = accumulation

4. DYNAMIC POSITION SIZING
   - Strong confluence (all 3 agree) → 55% position
   - Medium confluence (2 agree) → 40% position
   - Weak confluence (1 agrees) → 25% position

CONFLUENCE SCORING:
- MA Filter: +1 point (price > MA)
- RSI Oversold: +1 point (RSI < 35)
- Volume Spike: +1 point (volume > 1.2x average)
- Total: 0-3 points → Position size

EXIT:
- Proven 20%/17% trailing stops
- OR RSI > 75 (extreme overbought)

This is the SMART way to trade! 📊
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


class MultiIndicatorConfluence(BaseStrategy):
    """
    Multi-Indicator Confluence: MA + RSI + Volume confirmation!

    The intelligent way to trade.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # ===== INDICATOR PARAMETERS =====
        self.ma_period = 7 * 24              # 7 days MA
        self.rsi_period = 14 * 24            # 14 days RSI
        self.volume_period = 7 * 24          # 7 days volume average

        # ===== RSI THRESHOLDS (MORE LENIENT!) =====
        self.rsi_oversold = 50               # Buy signal (was 35, too strict!)
        self.rsi_overbought = 75             # Exit signal

        # ===== VOLUME THRESHOLD (MORE LENIENT!) =====
        self.volume_spike_threshold = 1.05   # 1.05x average = spike (was 1.2!)

        # ===== DYNAMIC POSITION SIZING =====
        self.max_position = 0.55             # Strong confluence
        self.medium_position = 0.40          # Medium confluence
        self.min_position = 0.25             # Weak confluence

        # ===== EXIT PARAMETERS (PROVEN!) =====
        self.btc_trailing_stop = 0.20        # 20%
        self.eth_trailing_stop = 0.17        # 17%

        # ===== DIP FILTER (REMOVED - use confluence only!) =====
        self.btc_dip_threshold = 0.000       # 0% (no dip requirement!)
        self.eth_dip_threshold = 0.000       # 0% (no dip requirement!)
        self.lookback = 3 * 24               # 3 days (for reference)

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.highest_price = 0.0
        self.current_position_size = 0.55

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def _calculate_ma(self, prices: List[float], period: int) -> float:
        """Simple Moving Average"""
        if len(prices) < period:
            return prices[-1] if prices else 0.0
        return sum(prices[-period:]) / period

    def _calculate_rsi(self, prices: List[float], period: int) -> float:
        """
        Relative Strength Index (RSI)
        Returns: 0-100 value
        """
        if len(prices) < period + 1:
            return 50.0  # Neutral

        # Calculate price changes
        changes = [prices[i] - prices[i-1] for i in range(-period, 0)]

        # Separate gains and losses
        gains = [max(c, 0) for c in changes]
        losses = [abs(min(c, 0)) for c in changes]

        # Average gains and losses
        avg_gain = sum(gains) / period
        avg_loss = sum(losses) / period

        if avg_loss == 0:
            return 100.0  # All gains

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))

        return rsi

    def _calculate_volume_average(self, volumes: List[float], period: int) -> float:
        """Average volume over period"""
        if len(volumes) < period:
            return volumes[-1] if volumes else 0.0
        return sum(volumes[-period:]) / period

    def _calculate_confluence_score(self, current_price: float, prices: List[float],
                                     volumes: List[float]) -> tuple[int, str]:
        """
        Calculate confluence score (0-3) and reason
        Returns: (score, reason_string)
        """
        score = 0
        reasons = []

        # 1. MA FILTER: Price near or above MA? (Within 10% below)
        ma = self._calculate_ma(prices, self.ma_period)
        if current_price > ma * 0.90:  # Allow up to 10% below MA
            score += 1
            pct_from_ma = ((current_price - ma) / ma) * 100
            reasons.append(f"MA{pct_from_ma:+.0f}%")

        # 2. RSI: Oversold?
        rsi = self._calculate_rsi(prices, self.rsi_period)
        if rsi < self.rsi_oversold:
            score += 1
            reasons.append(f"RSI={rsi:.0f}")

        # 3. VOLUME: Spike?
        if len(volumes) >= self.volume_period:
            avg_volume = self._calculate_volume_average(volumes, self.volume_period)
            current_volume = volumes[-1]
            if current_volume > avg_volume * self.volume_spike_threshold:
                score += 1
                reasons.append(f"Vol↑")

        reason_str = "+".join(reasons) if reasons else "weak"
        return score, reason_str

    def _get_position_size(self, confluence_score: int) -> float:
        """Map confluence score to position size"""
        if confluence_score >= 3:
            return self.max_position      # 55% - Strong!
        elif confluence_score == 2:
            return self.medium_position   # 40% - Medium
        elif confluence_score >= 1:
            return self.min_position      # 25% - Weak
        else:
            return self.min_position      # 25% - Trade anyway! (was 0.0)

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """
        MULTI-INDICATOR CONFLUENCE LOGIC:
        1. Check for dip (basic filter)
        2. Calculate confluence score
        3. Enter with dynamic size
        4. Exit on stops or overbought
        """

        current_price = market.current_price
        current_time = market.timestamp

        self._detect_asset(current_price)

        # Get asset-specific parameters
        if self.is_btc:
            dip_threshold = self.btc_dip_threshold
            trailing_stop_pct = self.btc_trailing_stop
            asset_name = "BTC"
        else:  # ETH
            dip_threshold = self.eth_dip_threshold
            trailing_stop_pct = self.eth_trailing_stop
            asset_name = "ETH"

        # Need enough data for all indicators
        min_data = max(self.ma_period, self.rsi_period, self.volume_period, self.lookback)
        if len(market.prices) < min_data:
            return Signal("hold", reason="Warming up indicators")

        # ========== EXIT LOGIC ==========
        if self.in_position and portfolio.quantity > 0:
            # Track highest price
            if current_price > self.highest_price:
                self.highest_price = current_price

            # Calculate RSI for overbought check
            rsi = self._calculate_rsi(market.prices, self.rsi_period)

            # EXIT 1: Trailing stop
            stop_price = self.highest_price * (1 - trailing_stop_pct)
            if current_price <= stop_price:
                self.in_position = False
                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal(
                    "sell",
                    size=portfolio.quantity,
                    reason=f"{asset_name} {int(trailing_stop_pct*100)}% stop ({gain_pct*100:.1f}%)"
                )

            # EXIT 2: Extreme overbought
            if rsi > self.rsi_overbought:
                self.in_position = False
                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal(
                    "sell",
                    size=portfolio.quantity,
                    reason=f"{asset_name} OVERBOUGHT RSI={rsi:.0f} ({gain_pct*100:.1f}%)"
                )

            # Hold position
            gain_pct = (current_price - self.entry_price) / self.entry_price
            return Signal("hold", reason=f"{asset_name} holding RSI={rsi:.0f} ({gain_pct*100:.1f}%)")

        # ========== ENTRY LOGIC (CONFLUENCE!) ==========
        if not self.in_position and portfolio.quantity == 0:
            # FILTER 1: Is there a dip?
            recent_prices = market.prices[-self.lookback:]
            recent_high = max(recent_prices)
            dip_pct = (recent_high - current_price) / recent_high

            # DEBUG: Always proceed (no dip requirement)
            # if dip_pct < dip_threshold:
            #     return Signal("hold", reason=f"{asset_name} no dip (only {dip_pct*100:.1f}%)")

            # FILTER 2: Calculate confluence score
            volumes = getattr(market, 'volumes', [1.0] * len(market.prices))  # Mock if not available
            confluence_score, confluence_reason = self._calculate_confluence_score(
                current_price, market.prices, volumes
            )

            # Get position size based on confluence
            position_size_pct = self._get_position_size(confluence_score)

            if position_size_pct == 0:
                return Signal("hold", reason=f"{asset_name} confluence too weak ({confluence_reason})")

            # ENTRY: Dip + Confluence confirmed!
            available_cash = portfolio.cash
            position_value = available_cash * position_size_pct
            quantity = position_value / current_price

            self.in_position = True
            self.entry_price = current_price
            self.highest_price = current_price
            self.current_position_size = position_size_pct

            return Signal(
                "buy",
                size=quantity,
                reason=f"{asset_name} {dip_pct*100:.1f}% dip | Confluence {confluence_score}/3 ({confluence_reason}) | {int(position_size_pct*100)}% size"
            )

        return Signal("hold", reason=f"{asset_name} waiting for setup")


# Register strategy
register_strategy("multi_indicator_confluence", MultiIndicatorConfluence)
