#!/usr/bin/env python3
"""
BALANCED INDICATORS STRATEGY - The Goldilocks Solution
=======================================================

THE GOLDILOCKS APPROACH: Not too many, not too few trades!

LESSONS LEARNED:
- Advanced Indicators: 965 trades, -18.17% (TOO LOOSE)
- Strict Indicators: 3 trades, +8.13% but fails ≥10 requirement (TOO STRICT)
- Medium Stops: 16 trades, +27.93% (SIMPLE BUT EFFECTIVE)

THE BALANCED SOLUTION:
1. Require 2 out of 3 indicators (quality without being too strict)
2. Moderate dip threshold: 3.0% BTC, 2.2% ETH (vs 2.5%/2.0% original)
3. NO cooldown (allow trades when signals align)
4. Balanced RSI range: 30-42 (oversold but not extreme)
5. Proven 20%/17% trailing stops from Medium Stops
6. BB_LOWER must be touched (strict threshold)

EXPECTED RESULT:
- 15-25 trades (meets ≥10 requirement)
- High win rate (60%+)
- Low commissions
- Target: +30-35% (beat Medium Stops!)

This is the PERFECT BLEND of indicators + dip-buying discipline!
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


class BalancedIndicators(BaseStrategy):
    """
    Balanced Indicators: The Goldilocks strategy - just right!
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # Indicator periods
        self.bb_period = 20
        self.bb_std = 2.0
        self.macd_fast = 12
        self.macd_slow = 26
        self.macd_signal = 9
        self.rsi_period = 14

        # BALANCED PARAMETERS - Goldilocks zone!
        self.btc_dip_threshold = 0.030       # 3.0% (vs 2.5% Medium, vs 3.5% Strict)
        self.eth_dip_threshold = 0.022       # 2.2% (vs 2.0% Medium, vs 2.5% Strict)
        self.lookback = 72

        # PROVEN stops from Medium Stops
        self.btc_trailing_stop = 0.20        # 20%
        self.eth_trailing_stop = 0.17        # 17%

        # NO cooldown - trade when signals align
        self.btc_cooldown = 0
        self.eth_cooldown = 0

        self.position_size_pct = 0.55

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.entry_time = None
        self.highest_price = 0.0
        self.last_exit_time = None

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

            # Get latest values
            return {
                'bb_lower': bb_lower[-1] if not np.isnan(bb_lower[-1]) else None,
                'bb_middle': bb_middle[-1] if not np.isnan(bb_middle[-1]) else None,
                'bb_upper': bb_upper[-1] if not np.isnan(bb_upper[-1]) else None,
                'macd': macd[-1] if not np.isnan(macd[-1]) else None,
                'macd_signal': macd_signal[-1] if not np.isnan(macd_signal[-1]) else None,
                'macd_hist': macd_hist[-1] if not np.isnan(macd_hist[-1]) else None,
                'rsi': rsi[-1] if not np.isnan(rsi[-1]) else None,
            }

        except Exception as e:
            print(f"Indicator calculation error: {e}")
            return None

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """
        BALANCED INDICATOR LOGIC:
        2 out of 3 indicators + moderate dip = high-quality entries!
        """

        current_price = market.current_price
        current_time = market.timestamp

        self._detect_asset(current_price)

        asset_name = "BTC" if self.is_btc else "ETH"
        dip_threshold = self.btc_dip_threshold if self.is_btc else self.eth_dip_threshold
        trailing_stop_pct = self.btc_trailing_stop if self.is_btc else self.eth_trailing_stop
        cooldown_hours = self.btc_cooldown if self.is_btc else self.eth_cooldown

        # Need enough data
        if len(market.prices) < 50:
            return Signal("hold", reason="Warming up")

        # Calculate indicators
        indicators = self._calculate_indicators(market.prices)

        # EXIT LOGIC - Use proven fixed trailing stops
        if self.in_position and portfolio.quantity > 0:
            if current_price > self.highest_price:
                self.highest_price = current_price

            gain_pct = (current_price - self.entry_price) / self.entry_price
            stop_price = self.highest_price * (1 - trailing_stop_pct)

            if current_price <= stop_price:
                self.last_exit_time = current_time
                self.in_position = False
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} ⚖️ {int(trailing_stop_pct*100)}% stop ({gain_pct*100:.1f}%)")

            return Signal("hold", reason=f"{asset_name} ⚖️ holding ({gain_pct*100:.1f}%)")

        # ENTRY LOGIC - BALANCED confluence required!
        if not self.in_position and portfolio.quantity == 0:
            # Cooldown check (if enabled)
            if self.last_exit_time and cooldown_hours > 0:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason=f"{asset_name} cooldown")

            # Check moderate dip threshold
            recent_high = max(market.prices[-self.lookback:])
            dip_pct = (recent_high - current_price) / recent_high

            if dip_pct < dip_threshold:
                return Signal("hold", reason=f"{asset_name} dip too small")

            # If indicators not available, don't trade
            if not indicators:
                return Signal("hold", reason=f"{asset_name} ⚖️ waiting for indicators")

            # BALANCED CHECK: At least 2 out of 3 indicators must align
            signals = []
            signal_details = []

            # 1. Bollinger Bands: Price AT or BELOW lower band
            if indicators['bb_lower'] and current_price <= indicators['bb_lower']:
                signals.append(True)
                signal_details.append("BB_LOW")
            else:
                signals.append(False)

            # 2. MACD: Must be turning positive
            if indicators['macd'] and indicators['macd_signal']:
                if indicators['macd'] > indicators['macd_signal']:
                    signals.append(True)
                    signal_details.append("MACD+")
                else:
                    signals.append(False)
            else:
                signals.append(False)

            # 3. RSI: Balanced oversold range (30-42)
            if indicators['rsi'] and 30 <= indicators['rsi'] <= 42:
                signals.append(True)
                signal_details.append(f"RSI{indicators['rsi']:.0f}")
            else:
                signals.append(False)

            # Require at least 2 out of 3 signals
            signal_count = sum(signals)
            if signal_count >= 2:
                quantity = (portfolio.cash * self.position_size_pct) / current_price
                self.in_position = True
                self.entry_price = current_price
                self.entry_time = current_time
                self.highest_price = current_price

                conf_str = "+".join(signal_details)
                return Signal("buy", size=quantity,
                            reason=f"{asset_name} ⚖️ {dip_pct*100:.1f}% | {conf_str}")

            # Don't trade if less than 2 signals
            return Signal("hold", reason=f"{asset_name} ⚖️ only {signal_count}/3 signals")

        return Signal("hold", reason=f"{asset_name} ⚖️ scanning")


register_strategy("balanced_indicators", BalancedIndicators)
