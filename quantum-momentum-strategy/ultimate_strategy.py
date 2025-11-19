#!/usr/bin/env python3
"""
Ultimate Strategy V2 for the Trading Championship
=================================================

This is a revised strategy to address overtrading and improve profitability.
It is designed to be more selective in its entries and more patient with exits.

Core Logic:
1.  **Dual Trend Filter**: Uses two long-term Exponential Moving Averages (EMA)
    to confirm a very strong, stable uptrend. Price must be above both.
2.  **Selective RSI Entries**: Enters only on significant pullbacks when the
    RSI dips below a lower threshold (45).
3.  **Wider ATR Trailing Stop**: A larger ATR multiplier is used to give
    winning trades more room to grow and ride out volatility.
4.  **Cooldown Period**: After a trade is closed, the bot will wait for a
    fixed number of hours before entering a new trade, preventing losses from
    market chop.
"""

from __future__ import annotations
import sys
import os
from datetime import datetime, timedelta
from typing import Any, Dict, List

# --- Path setup to import base classes ---
base_path = os.path.join(os.path.dirname(__file__), '..', 'base-bot-template')
if not os.path.exists(base_path):
    base_path = '/app/base'
sys.path.insert(0, base_path)

from strategy_interface import BaseStrategy, Signal, Portfolio, register_strategy
from exchange_interface import MarketSnapshot

class UltimateStrategy(BaseStrategy):
    """
    A more robust trend-following strategy using a dual EMA filter, a
    selective RSI entry, a wide ATR trailing stop, and a cooldown period.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        # === STRATEGY PARAMETERS (V2 - TUNED FOR STABILITY AND PROFIT) ===

        # 1. Trend Filter (Dual EMA)
        self.trend_ema_slow = 100   # Slower EMA for major trend direction.
        self.trend_ema_fast = 50    # Faster EMA to confirm current momentum.

        # 2. Entry Signal (RSI)
        self.rsi_period = 14
        self.rsi_entry_level = 45   # Lowered to enter only on significant dips.

        # 3. Exit Signal (ATR Trailing Stop)
        self.atr_period = 14
        self.atr_multiplier = 3.5   # Increased to let winners run longer.

        # 4. Cooldown Period
        self.cooldown_hours = 12    # Wait 12 hours after a trade closes.

        # 5. Position Sizing
        self.position_size_pct = 0.55

        # --- State Variables ---
        self.in_position = False
        self.trailing_stop_price = 0.0
        self.last_trade_time: datetime | None = None

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Generates buy/sell signals based on the V2 strategy logic."""

        required_data_points = max(self.trend_ema_slow, self.rsi_period) + 5
        if len(market.prices) < required_data_points:
            return Signal("hold", reason="Warming up indicators...")

        current_price = market.current_price
        current_time = market.timestamp

        # --- Cooldown Check ---
        if self.last_trade_time:
            hours_since_last_trade = (current_time - self.last_trade_time).total_seconds() / 3600
            if hours_since_last_trade < self.cooldown_hours:
                return Signal("hold", reason=f"In cooldown for {self.cooldown_hours - hours_since_last_trade:.1f} more hours")

        # --- Indicator Calculations ---
        prices = market.prices
        ema_slow = self._calculate_ema(prices, self.trend_ema_slow)
        ema_fast = self._calculate_ema(prices, self.trend_ema_fast)
        rsi = self._calculate_rsi(prices, self.rsi_period)
        atr = self._calculate_atr(prices, self.atr_period)

        # === EXIT LOGIC (CHECK FIRST) ===
        if self.in_position:
            new_stop_price = current_price - (atr * self.atr_multiplier)
            self.trailing_stop_price = max(self.trailing_stop_price, new_stop_price)

            if current_price <= self.trailing_stop_price:
                self.in_position = False
                self.last_trade_time = current_time # Start cooldown
                return Signal("sell", size=portfolio.quantity, reason=f"ATR trailing stop hit at {current_price:.2f}")

        # === ENTRY LOGIC ===
        if not self.in_position:
            # Condition 1: Strong Uptrend (Price > Fast EMA > Slow EMA)
            is_strong_uptrend = current_price > ema_fast > ema_slow

            # Condition 2: Significant Pullback (RSI < Entry Level)
            is_pullback = rsi < self.rsi_entry_level

            if is_strong_uptrend and is_pullback:
                self.in_position = True
                self.trailing_stop_price = current_price - (atr * self.atr_multiplier)
                size = (portfolio.cash * self.position_size_pct) / current_price
                return Signal("buy", size=size, reason=f"Strong uptrend pullback (RSI: {rsi:.1f})")

        return Signal("hold", reason="Awaiting entry signal")

    def on_trade(self, signal: Signal, execution_price: float, execution_size: float, timestamp: datetime) -> None:
        """Resets state after a trade and sets the cooldown timer."""
        if signal.action == "sell":
            self.in_position = False
            self.trailing_stop_price = 0.0
            self.last_trade_time = timestamp # Cooldown starts from trade execution time

    # --- Indicator Calculation Helpers ---

    def _calculate_ema(self, prices: List[float], period: int) -> float:
        if len(prices) < period: return 0.0
        multiplier = 2 / (period + 1)
        ema = sum(prices[:period]) / period
        for price in prices[period:]:
            ema = (price - ema) * multiplier + ema
        return ema

    def _calculate_rsi(self, prices: List[float], period: int) -> float:
        if len(prices) < period + 1: return 50.0

        deltas = [prices[i] - prices[i-1] for i in range(1, len(prices))]
        # Use the full history of deltas for a smoother RSI
        gains = [d for d in deltas if d > 0]
        losses = [-d for d in deltas if d < 0]

        # Calculate smoothed average gains and losses
        avg_gain = sum(gains[-period:]) / period if gains else 0.0001
        avg_loss = sum(losses[-period:]) / period if losses else 0.0001
        
        if avg_loss == 0: return 100.0

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi

    def _calculate_atr(self, prices: List[float], period: int) -> float:
        if len(prices) < period + 1: return 0.0
        true_ranges = [abs(prices[i] - prices[i-1]) for i in range(1, len(prices))]
        return sum(true_ranges[-period:]) / period if true_ranges else 0.0

# --- Register the strategy so the bot can find it ---
register_strategy("ultimate", lambda cfg, ex: UltimateStrategy(cfg, ex))
