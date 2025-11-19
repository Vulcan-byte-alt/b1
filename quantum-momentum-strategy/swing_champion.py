#!/usr/bin/env python3
"""
SWING CHAMPION - Filtered Bull-Regime Swing Strategy
=====================================================

Based on PDF analysis of leader's 68-trade, 71.9% win rate strategy.

KEY INSIGHT: Leader achieved 4.86x more trades through swing trading,
not position trading. This strategy targets 60-70 trades vs our 14.

THREE PILLARS:
1. REGIME DETECTION: 200-EMA + ADX(25) master filter (71.9% win rate)
2. HYBRID ENTRY: 20-hour breakout + RSI>40 dip-buy (high frequency)
3. ATR TRAILING STOP: Chandelier Exit (let winners run)

PARAMETERS (from PDF research):
- BTC: ATR(14) * 3.5 trailing stop
- ETH: ATR(14) * 4.0 trailing stop (wider for volatility)
- Position: 11% per trade (Quarter Kelly)
- Cooldown: 4 hours (enables 2-3 trades/week)

EXPECTED PERFORMANCE:
- Trade Frequency: 60-70 trades (vs current 14)
- Win Rate: 70%+ (regime filtering)
- Target Return: +35%+ (matching leader)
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


class SwingChampion(BaseStrategy):
    """
    PDF-validated swing trading strategy targeting leader's performance.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Asset detection
        self.is_btc = True

        # REGIME FILTERS (Master Rule)
        self.ema_period = 200         # Long-term trend (8.3 days on 1H)
        self.adx_period = 14          # Trend strength
        self.adx_threshold = 25       # Strong trend confirmation

        # ENTRY SIGNALS (Hybrid System)
        self.breakout_lookback = 20   # 20-hour high breakout
        self.rsi_period = 14          # Standard RSI
        self.rsi_dip_threshold = 40   # Bull market support level

        # EXIT SIGNALS (ATR Chandelier)
        self.atr_period = 14
        self.btc_atr_multiplier = 3.5 # BTC trailing stop
        self.eth_atr_multiplier = 4.0 # ETH trailing stop (wider)

        # POSITION SIZING (Quarter Kelly ≈ 11%)
        self.position_size_pct = 0.11

        # COOLDOWN (4 hours for high frequency)
        self.cooldown_hours = 4

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.highest_price = 0.0
        self.last_exit_time = None
        self.last_rsi_below_40 = False  # Track RSI crossover

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def _calculate_ema(self, prices: List[float], period: int) -> float:
        """Calculate Exponential Moving Average."""
        if len(prices) < period:
            return sum(prices) / len(prices)

        multiplier = 2 / (period + 1)
        ema = sum(prices[:period]) / period  # Start with SMA

        for price in prices[period:]:
            ema = (price * multiplier) + (ema * (1 - multiplier))

        return ema

    def _calculate_adx(self, prices: List[float], period: int = 14) -> float:
        """
        Calculate Average Directional Index (ADX).
        Measures trend strength. ADX > 25 = strong trend.
        """
        if len(prices) < period + 1:
            return 0.0

        # Simplified ADX calculation
        # Calculate True Range and Directional Movement
        highs = prices
        lows = prices

        tr_sum = 0
        plus_dm_sum = 0
        minus_dm_sum = 0

        for i in range(1, min(period + 1, len(prices))):
            high_diff = highs[i] - highs[i-1]
            low_diff = lows[i-1] - lows[i]

            tr = abs(highs[i] - lows[i-1])
            tr_sum += tr

            if high_diff > low_diff and high_diff > 0:
                plus_dm_sum += high_diff
            if low_diff > high_diff and low_diff > 0:
                minus_dm_sum += low_diff

        if tr_sum == 0:
            return 0.0

        plus_di = (plus_dm_sum / tr_sum) * 100
        minus_di = (minus_dm_sum / tr_sum) * 100

        dx = abs(plus_di - minus_di) / (plus_di + minus_di + 0.0001) * 100

        return dx  # Simplified ADX approximation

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
        """Calculate Average True Range."""
        if len(prices) < period + 1:
            return 0.0

        true_ranges = []
        for i in range(1, len(prices)):
            tr = abs(prices[i] - prices[i-1])
            true_ranges.append(tr)

        recent_tr = true_ranges[-period:]
        return sum(recent_tr) / len(recent_tr)

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """PDF-validated swing trading logic."""

        current_price = market.current_price
        current_time = market.timestamp

        # Detect asset
        self._detect_asset(current_price)

        # Get ATR multiplier based on asset
        atr_multiplier = self.btc_atr_multiplier if self.is_btc else self.eth_atr_multiplier
        asset_name = "BTC" if self.is_btc else "ETH"

        # Warmup check
        if len(market.prices) < self.ema_period:
            return Signal("hold", reason="Warming up for 200-EMA")

        # Calculate indicators
        ema_200 = self._calculate_ema(market.prices, self.ema_period)
        adx = self._calculate_adx(market.prices, self.adx_period)
        rsi = self._calculate_rsi(market.prices, self.rsi_period)
        atr = self._calculate_atr(market.prices, self.atr_period)

        # MASTER RULE: Regime Detection
        regime_bull_trend = current_price > ema_200
        regime_strong_trend = adx > self.adx_threshold
        master_rule = regime_bull_trend and regime_strong_trend

        # EXIT LOGIC
        if self.in_position and portfolio.quantity > 0:
            # Update highest price for trailing stop
            if current_price > self.highest_price:
                self.highest_price = current_price

            gain_pct = (current_price - self.entry_price) / self.entry_price

            # EXIT 1: Regime Exit (override)
            if not master_rule:
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} REGIME EXIT +{gain_pct*100:.1f}% (trend weakened)")

            # EXIT 2: ATR Chandelier Trailing Stop
            if atr > 0:
                stop_price = self.highest_price - (atr * atr_multiplier)

                if current_price <= stop_price:
                    return Signal("sell", size=portfolio.quantity,
                                reason=f"{asset_name} ATR trail +{gain_pct*100:.1f}%")

        # ENTRY LOGIC - Only when Master Rule is TRUE
        if not self.in_position and master_rule:
            # Cooldown check
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < self.cooldown_hours:
                    return Signal("hold", reason="4hr cooldown")

            # ENTRY 1: Breakout Entry (20-hour high)
            if len(market.prices) >= self.breakout_lookback:
                recent_high = max(market.prices[-self.breakout_lookback:])

                if current_price >= recent_high:
                    size = (portfolio.cash * self.position_size_pct) / current_price

                    if size > 0:
                        return Signal("buy", size=size,
                                    reason=f"{asset_name} BREAKOUT 20H-high (ADX:{adx:.0f})")

            # ENTRY 2: Pullback/Dip Entry (RSI > 40 crossover)
            rsi_above_40 = rsi > self.rsi_dip_threshold

            if rsi_above_40 and self.last_rsi_below_40:
                size = (portfolio.cash * self.position_size_pct) / current_price

                if size > 0:
                    # Update RSI state before returning
                    self.last_rsi_below_40 = False
                    return Signal("buy", size=size,
                                reason=f"{asset_name} DIP-BUY RSI>{self.rsi_dip_threshold} (ADX:{adx:.0f})")

            # Update RSI crossover state
            self.last_rsi_below_40 = not rsi_above_40

        # Provide informative hold reasons
        if not master_rule:
            if not regime_bull_trend:
                return Signal("hold", reason=f"Below 200-EMA (${ema_200:.0f})")
            elif not regime_strong_trend:
                return Signal("hold", reason=f"Weak trend (ADX:{adx:.0f}<25)")

        return Signal("hold", reason="Waiting for signal")

    def on_trade(self, signal: Signal, execution_price: float, execution_size: float, timestamp: datetime) -> None:
        """Track state."""
        if signal.action == "buy":
            self.in_position = True
            self.entry_price = execution_price
            self.highest_price = execution_price
            self.last_rsi_below_40 = False  # Reset on entry
        elif signal.action == "sell":
            self.in_position = False
            self.entry_price = 0.0
            self.highest_price = 0.0
            self.last_exit_time = timestamp


# Register
register_strategy("swing_champion", lambda cfg, ex: SwingChampion(cfg, ex))
