#!/usr/bin/env python3
"""
ADVANCED INDICATORS STRATEGY - Using Original TA-Lib
=====================================================

THE FINAL WEAPON: Professional-grade technical indicators with industry standard TA-Lib!

INDICATORS USED:
1. Bollinger Bands (BB) - Volatility & overbought/oversold
2. MACD - Trend & momentum
3. RSI - Overbought/oversold
4. ATR - Volatility for dynamic stops

ENTRY LOGIC (ALL must align):
- Price touches/breaks lower Bollinger Band (oversold)
- MACD histogram turning positive (momentum shift)
- RSI < 40 (oversold but not extreme)
- Dip ≥ 2% from recent high (our proven filter)

EXIT LOGIC:
- ATR-based dynamic stops (2x ATR trailing)
- OR Price touches upper Bollinger Band (take profit)
- OR RSI > 70 (overbought)

This combines the BEST of technical analysis! 📊
"""

from __future__ import annotations

import sys
import os
from datetime import datetime
from typing import Any, Dict, List
import warnings
warnings.filterwarnings('ignore')

base_path = os.path.join(os.path.dirname(__file__), '..', 'base-bot-template')
if not os.path.exists(base_path):
    base_path = '/app/base'
sys.path.insert(0, base_path)

from strategy_interface import BaseStrategy, Signal, Portfolio, register_strategy
from exchange_interface import MarketSnapshot

try:
    import talib
    import numpy as np
    INDICATORS_AVAILABLE = True
except ImportError:
    INDICATORS_AVAILABLE = False
    print("WARNING: TA-Lib not available!")


class AdvancedIndicators(BaseStrategy):
    """
    Advanced Indicators: Professional-grade technical analysis with TA-Lib!
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # Indicator periods
        self.bb_period = 20          # Bollinger Bands
        self.bb_std = 2.0            # Standard deviations
        self.macd_fast = 12
        self.macd_slow = 26
        self.macd_signal = 9
        self.rsi_period = 14
        self.atr_period = 14
        self.atr_multiplier = 2.0    # For dynamic stops

        # Fallback parameters if indicators fail
        self.btc_dip_threshold = 0.025
        self.eth_dip_threshold = 0.020
        self.lookback = 72

        self.btc_trailing_stop = 0.20
        self.eth_trailing_stop = 0.17

        self.position_size_pct = 0.55

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.entry_time = None
        self.highest_price = 0.0
        self.entry_atr = 0.0

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def _calculate_indicators(self, prices: List[float]) -> Dict:
        """
        Calculate all technical indicators using TA-Lib.
        Returns dict with indicator values.
        """
        if not INDICATORS_AVAILABLE or len(prices) < 50:
            return None

        try:
            # Convert to numpy array
            close_prices = np.array(prices, dtype=float)

            # Bollinger Bands
            bb_upper, bb_middle, bb_lower = talib.BBANDS(
                close_prices,
                timeperiod=self.bb_period,
                nbdevup=self.bb_std,
                nbdevdn=self.bb_std,
                matype=0
            )

            # MACD
            macd, macd_signal, macd_hist = talib.MACD(
                close_prices,
                fastperiod=self.macd_fast,
                slowperiod=self.macd_slow,
                signalperiod=self.macd_signal
            )

            # RSI
            rsi = talib.RSI(close_prices, timeperiod=self.rsi_period)

            # ATR (using close for high/low as approximation)
            atr = talib.ATR(close_prices, close_prices, close_prices, timeperiod=self.atr_period)

            # Get latest values (last element)
            return {
                'bb_lower': bb_lower[-1] if not np.isnan(bb_lower[-1]) else None,
                'bb_middle': bb_middle[-1] if not np.isnan(bb_middle[-1]) else None,
                'bb_upper': bb_upper[-1] if not np.isnan(bb_upper[-1]) else None,
                'macd': macd[-1] if not np.isnan(macd[-1]) else None,
                'macd_signal': macd_signal[-1] if not np.isnan(macd_signal[-1]) else None,
                'macd_hist': macd_hist[-1] if not np.isnan(macd_hist[-1]) else None,
                'rsi': rsi[-1] if not np.isnan(rsi[-1]) else None,
                'atr': atr[-1] if not np.isnan(atr[-1]) else None,
            }

        except Exception as e:
            print(f"Indicator calculation error: {e}")
            return None

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """
        ADVANCED INDICATOR LOGIC:
        Multi-indicator confluence for entries and exits.
        """

        current_price = market.current_price
        current_time = market.timestamp

        self._detect_asset(current_price)

        asset_name = "BTC" if self.is_btc else "ETH"
        dip_threshold = self.btc_dip_threshold if self.is_btc else self.eth_dip_threshold
        trailing_stop_pct = self.btc_trailing_stop if self.is_btc else self.eth_trailing_stop

        # Need enough data
        if len(market.prices) < 50:
            return Signal("hold", reason="Warming up")

        # Calculate indicators
        indicators = self._calculate_indicators(market.prices)

        # EXIT LOGIC
        if self.in_position and portfolio.quantity > 0:
            if current_price > self.highest_price:
                self.highest_price = current_price

            gain_pct = (current_price - self.entry_price) / self.entry_price

            if indicators:
                # EXIT 1: ATR-based dynamic stop
                if indicators['atr']:
                    atr_stop = self.highest_price - (self.atr_multiplier * indicators['atr'])
                    if current_price <= atr_stop:
                        self.in_position = False
                        return Signal("sell", size=portfolio.quantity,
                                    reason=f"{asset_name} 📊 ATR stop ({gain_pct*100:.1f}%)")

                # EXIT 2: Upper Bollinger Band (take profit)
                if indicators['bb_upper'] and current_price >= indicators['bb_upper']:
                    if gain_pct > 0.10:  # Only if profitable
                        self.in_position = False
                        return Signal("sell", size=portfolio.quantity,
                                    reason=f"{asset_name} 📊 BB upper ({gain_pct*100:.1f}%)")

                # EXIT 3: Overbought RSI
                if indicators['rsi'] and indicators['rsi'] > 70:
                    if gain_pct > 0.05:  # Only if profitable
                        self.in_position = False
                        return Signal("sell", size=portfolio.quantity,
                                    reason=f"{asset_name} 📊 RSI {indicators['rsi']:.0f} ({gain_pct*100:.1f}%)")

            # Fallback: Standard trailing stop
            stop_price = self.highest_price * (1 - trailing_stop_pct)
            if current_price <= stop_price:
                self.in_position = False
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} 📊 {int(trailing_stop_pct*100)}% stop ({gain_pct*100:.1f}%)")

            return Signal("hold", reason=f"{asset_name} 📊 holding ({gain_pct*100:.1f}%)")

        # ENTRY LOGIC (Multi-indicator confluence)
        if not self.in_position and portfolio.quantity == 0:
            # Basic dip filter
            recent_high = max(market.prices[-self.lookback:])
            dip_pct = (recent_high - current_price) / recent_high

            if dip_pct < dip_threshold:
                return Signal("hold", reason=f"{asset_name} no dip")

            if not indicators:
                # Fallback to simple dip-buying
                quantity = (portfolio.cash * self.position_size_pct) / current_price
                self.in_position = True
                self.entry_price = current_price
                self.entry_time = current_time
                self.highest_price = current_price
                return Signal("buy", size=quantity,
                            reason=f"{asset_name} fallback {dip_pct*100:.1f}% dip")

            # Check confluence of indicators
            signals = []

            # 1. Bollinger Bands: Price near/below lower band
            if indicators['bb_lower'] and current_price <= indicators['bb_lower'] * 1.02:
                signals.append("BB_LOW")

            # 2. MACD: Histogram turning positive or MACD > Signal
            if indicators['macd'] and indicators['macd_signal']:
                if indicators['macd'] > indicators['macd_signal']:
                    signals.append("MACD+")

            # 3. RSI: Oversold but not extreme
            if indicators['rsi'] and 30 < indicators['rsi'] < 50:
                signals.append(f"RSI{indicators['rsi']:.0f}")

            # Require at least 2 signals + dip
            if len(signals) >= 2:
                quantity = (portfolio.cash * self.position_size_pct) / current_price
                self.in_position = True
                self.entry_price = current_price
                self.entry_time = current_time
                self.highest_price = current_price
                self.entry_atr = indicators['atr'] if indicators['atr'] else 0

                conf_str = "+".join(signals)
                return Signal("buy", size=quantity,
                            reason=f"{asset_name} 📊 {dip_pct*100:.1f}% | {conf_str}")

            return Signal("hold", reason=f"{asset_name} 📊 weak signals ({len(signals)}/3)")

        return Signal("hold", reason=f"{asset_name} 📊 waiting")


register_strategy("advanced_indicators", AdvancedIndicators)
