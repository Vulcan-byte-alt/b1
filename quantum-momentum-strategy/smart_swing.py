#!/usr/bin/env python3
"""
SMART SWING - PDF Strategy WITHOUT Complex ADX
================================================

USER IS RIGHT: We should beat 1st place!

INSIGHT: Leader achieved 68 trades without complex ADX.
Let's use SIMPLER regime detection that only needs close prices:

REGIME DETECTION (Simple but Effective):
1. Price > 200-EMA (trend direction) ✓
2. Volatility increasing (trend strength proxy) ✓
3. Price momentum positive (replaces ADX) ✓

This captures the SAME concept (trending vs choppy) without needing OHLC data!

TARGET: 60-70 trades, 35-40% return, BEAT 1ST PLACE!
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


class SmartSwing(BaseStrategy):
    """
    Smart swing trading WITHOUT complex ADX - using close prices only.

    GOAL: Beat +36.10% (1st place) by achieving 60-70 high-quality trades.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Asset detection
        self.is_btc = True

        # SIMPLIFIED REGIME FILTERS (Close prices only!)
        self.ema_fast = 50     # Fast EMA
        self.ema_slow = 200    # Slow EMA
        self.momentum_period = 48  # 48-hour (2-day) momentum

        # ENTRY SIGNALS (PDF strategy)
        self.breakout_lookback = 20
        self.rsi_period = 14
        self.rsi_dip_threshold = 40

        # EXIT SIGNALS
        self.atr_period = 14
        self.btc_atr_multiplier = 3.5
        self.eth_atr_multiplier = 4.0

        # POSITION SIZING
        self.position_size_pct = 0.12  # Slightly larger for more compounding

        # COOLDOWN (Short for high frequency)
        self.cooldown_hours = 3  # Even shorter - 3 hours

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.highest_price = 0.0
        self.last_exit_time = None
        self.last_rsi_below_40 = False

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def _calculate_ema(self, prices: List[float], period: int) -> float:
        """Calculate EMA."""
        if len(prices) < period:
            return sum(prices) / len(prices)

        multiplier = 2 / (period + 1)
        ema = sum(prices[:period]) / period

        for price in prices[period:]:
            ema = (price * multiplier) + (ema * (1 - multiplier))

        return ema

    def _calculate_momentum(self, prices: List[float], period: int = 10) -> float:
        """
        Calculate price momentum (rate of change).

        Replaces ADX for identifying strong trends.
        Positive momentum = trending up
        """
        if len(prices) < period:
            return 0.0

        old_price = prices[-period]
        new_price = prices[-1]

        momentum = ((new_price - old_price) / old_price) * 100
        return momentum

    def _calculate_volatility(self, prices: List[float], period: int = 20) -> float:
        """
        Calculate recent volatility (standard deviation).

        High volatility = strong moves = trending
        Low volatility = choppy range
        """
        if len(prices) < period:
            return 0.0

        recent_prices = prices[-period:]
        mean = sum(recent_prices) / len(recent_prices)

        variance = sum((p - mean) ** 2 for p in recent_prices) / len(recent_prices)
        std_dev = variance ** 0.5

        # Return as percentage of price
        return (std_dev / mean) * 100 if mean > 0 else 0.0

    def _calculate_rsi(self, prices: List[float], period: int = 14) -> float:
        """Calculate RSI."""
        if len(prices) < period + 1:
            return 50.0

        changes = [prices[i] - prices[i-1] for i in range(1, len(prices))]
        recent_changes = changes[-period:]

        gains = [c if c > 0 else 0 for c in recent_changes]
        losses = [-c if c < 0 else 0 for c in recent_changes]

        avg_gain = sum(gains) / period
        avg_loss = sum(losses) / period

        if avg_loss == 0:
            return 100.0

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi

    def _calculate_atr(self, prices: List[float], period: int = 14) -> float:
        """Calculate ATR using close-to-close approximation."""
        if len(prices) < period + 1:
            return 0.0

        # Use close-to-close absolute changes as TR approximation
        ranges = [abs(prices[i] - prices[i-1]) for i in range(1, len(prices))]
        recent_ranges = ranges[-period:]

        return sum(recent_ranges) / len(recent_ranges)

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Smart swing logic - PDF strategy with SIMPLE regime detection."""

        current_price = market.current_price
        current_time = market.timestamp

        # Detect asset
        self._detect_asset(current_price)

        atr_multiplier = self.btc_atr_multiplier if self.is_btc else self.eth_atr_multiplier
        asset_name = "BTC" if self.is_btc else "ETH"

        # Warmup
        if len(market.prices) < self.ema_slow:
            return Signal("hold", reason="Warming up")

        prices = market.prices

        # Calculate indicators (NO ADX!)
        ema_fast = self._calculate_ema(prices, self.ema_fast)
        ema_slow = self._calculate_ema(prices, self.ema_slow)
        momentum = self._calculate_momentum(prices, self.momentum_period)
        volatility = self._calculate_volatility(prices, 20)
        rsi = self._calculate_rsi(prices, self.rsi_period)
        atr = self._calculate_atr(prices, self.atr_period)

        # SIMPLIFIED MASTER RULE (Works with close prices only!)
        # 1. Price above long-term trend
        trend_up = current_price > ema_slow

        # 2. Positive momentum (replacing ADX)
        strong_momentum = momentum > 2.0  # At least 2% momentum

        # 3. Fast EMA above slow EMA (confirms trend)
        ema_aligned = ema_fast > ema_slow

        # Master rule: All three must be true
        master_rule = trend_up and strong_momentum and ema_aligned

        # EXIT LOGIC
        if self.in_position and portfolio.quantity > 0:
            if current_price > self.highest_price:
                self.highest_price = current_price

            gain_pct = (current_price - self.entry_price) / self.entry_price

            # Regime exit
            if not master_rule:
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} REGIME EXIT +{gain_pct*100:.1f}%")

            # ATR trailing stop
            if atr > 0:
                stop_price = self.highest_price - (atr * atr_multiplier)

                if current_price <= stop_price:
                    return Signal("sell", size=portfolio.quantity,
                                reason=f"{asset_name} ATR trail +{gain_pct*100:.1f}%")

        # ENTRY LOGIC
        if not self.in_position and master_rule:
            # Cooldown
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < self.cooldown_hours:
                    return Signal("hold", reason="3hr cooldown")

            # Entry 1: Breakout
            if len(prices) >= self.breakout_lookback:
                recent_high = max(prices[-self.breakout_lookback:])

                if current_price >= recent_high:
                    size = (portfolio.cash * self.position_size_pct) / current_price

                    if size > 0:
                        return Signal("buy", size=size,
                                    reason=f"{asset_name} BREAKOUT (MOM:{momentum:.1f}%)")

            # Entry 2: RSI dip
            rsi_above_40 = rsi > self.rsi_dip_threshold

            if rsi_above_40 and self.last_rsi_below_40:
                size = (portfolio.cash * self.position_size_pct) / current_price

                if size > 0:
                    self.last_rsi_below_40 = False
                    return Signal("buy", size=size,
                                reason=f"{asset_name} DIP-BUY (RSI:{rsi:.0f}, MOM:{momentum:.1f}%)")

            self.last_rsi_below_40 = not rsi_above_40

        # Debug hold
        if not trend_up:
            return Signal("hold", reason=f"Below {self.ema_slow}-EMA")
        elif not strong_momentum:
            return Signal("hold", reason=f"Weak momentum ({momentum:.1f}%)")
        elif not ema_aligned:
            return Signal("hold", reason="EMAs not aligned")
        else:
            return Signal("hold", reason="Waiting for signal")

    def on_trade(self, signal: Signal, execution_price: float, execution_size: float, timestamp: datetime) -> None:
        """Track state."""
        if signal.action == "buy":
            self.in_position = True
            self.entry_price = execution_price
            self.highest_price = execution_price
            self.last_rsi_below_40 = False
        elif signal.action == "sell":
            self.in_position = False
            self.entry_price = 0.0
            self.highest_price = 0.0
            self.last_exit_time = timestamp


# Register
register_strategy("smart_swing", lambda cfg, ex: SmartSwing(cfg, ex))
