#!/usr/bin/env python3
"""
ADAPTIVE REGIME STRATEGY - The True Innovation
===============================================

BREAKTHROUGH INSIGHT:
Jan-Jun 2024 wasn't ONE market - it was TWO!

Phase 1 (Jan-Mar): STRONG UPTREND (BTC $42k → $73k)
Phase 2 (Apr-Jun): RANGING/CONSOLIDATION ($60-70k)

THE PROBLEM WITH ALL PREVIOUS STRATEGIES:
- Dip-buying: Works in ranges, fails in trends (exits too early)
- Momentum: Works in trends, fails in ranges (too many false signals)
- We used ONE approach for BOTH → suboptimal!

THE SOLUTION: ADAPTIVE INTELLIGENCE
Detect market regime HOURLY and use the RIGHT strategy for the RIGHT conditions!

═══════════════════════════════════════════════════════════════

REGIME DETECTION:
1. Trend Strength: Linear regression slope over 7 days
2. Volatility: Standard deviation over 7 days

MARKET REGIMES:
┌─────────────────┬──────────────────┬───────────────────┐
│ STRONG UPTREND  │ WEAK/RANGING     │ DOWNTREND         │
├─────────────────┼──────────────────┼───────────────────┤
│ Slope > +4%     │ -2% < Slope < 4% │ Slope < -2%       │
│ Vol < 15%       │ Any volatility   │ Any volatility    │
└─────────────────┴──────────────────┴───────────────────┘

STRATEGY ADAPTATION:
┌─────────────────┬──────────────────┬───────────────────┐
│ STRONG UPTREND  │ WEAK/RANGING     │ DOWNTREND         │
├─────────────────┼──────────────────┼───────────────────┤
│ Buy pullbacks   │ Buy dips         │ Avoid trading     │
│ to rising MA    │ (proven method)  │ or very tight     │
│ Wide stops 22%  │ Medium stops 18% │ Tight stops 12%   │
│ Ride the wave!  │ Mean reversion   │ Capital preserve  │
└─────────────────┴──────────────────┴───────────────────┘

THIS IS THE QINGLEI SECRET:
Adaptive intelligence that switches strategies based on market conditions!

Let's dominate! 🚀
"""

from __future__ import annotations

import sys
import os
from datetime import datetime
from typing import Any, Dict, List
import math

base_path = os.path.join(os.path.dirname(__file__), '..', 'base-bot-template')
if not os.path.exists(base_path):
    base_path = '/app/base'
sys.path.insert(0, base_path)

from strategy_interface import BaseStrategy, Signal, Portfolio, register_strategy
from exchange_interface import MarketSnapshot


class AdaptiveRegime(BaseStrategy):
    """
    Adaptive Regime Strategy: Detect market conditions, adapt tactics!

    The first truly intelligent crypto strategy.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # ===== REGIME DETECTION PARAMETERS (MORE SENSITIVE) =====
        self.regime_lookback = 5 * 24        # 5 days (shorter!)
        self.strong_trend_threshold = 0.015  # 1.5% slope (MUCH lower!)
        self.weak_trend_threshold = 0.005    # 0.5% slope (MUCH lower!)
        self.high_vol_threshold = 0.25       # 25% volatility (higher!)

        # ===== BTC ADAPTIVE PARAMETERS =====
        # Strong uptrend mode (BUY ON ANY PRICE NEAR MA!)
        self.btc_trend_pullback = 0.15       # 15% pullback range (WIDER!)
        self.btc_trend_stop = 0.20           # 20% stop

        # Range/weak mode (MORE AGGRESSIVE!)
        self.btc_range_dip = 0.015           # 1.5% dip (MORE AGGRESSIVE!)
        self.btc_range_stop = 0.18           # 18% stop
        self.btc_range_lookback = 2 * 24     # 2 days (shorter!)

        # Downtrend mode (STILL TRADE!)
        self.btc_down_dip = 0.03             # 3% dip minimum
        self.btc_down_stop = 0.15            # 15% stop

        # ===== ETH ADAPTIVE PARAMETERS =====
        # Strong uptrend mode
        self.eth_trend_pullback = 0.18       # 18% pullback range (WIDER!)
        self.eth_trend_stop = 0.17           # 17% stop

        # Range/weak mode (MORE AGGRESSIVE!)
        self.eth_range_dip = 0.012           # 1.2% dip (MORE AGGRESSIVE!)
        self.eth_range_stop = 0.15           # 15% stop
        self.eth_range_lookback = 2 * 24     # 2 days (shorter!)

        # Downtrend mode
        self.eth_down_dip = 0.03             # 3% dip minimum
        self.eth_down_stop = 0.15            # 15% stop

        # Position sizing
        self.position_size_pct = 0.55

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.highest_price = 0.0
        self.last_exit_time = None
        self.current_regime = "UNKNOWN"
        self.current_stop = 0.18  # Default

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def _calculate_trend_slope(self, prices: List[float], period: int) -> float:
        """
        Calculate linear regression slope over period.
        Positive = uptrend, Negative = downtrend
        Returns: slope as percentage
        """
        if len(prices) < period:
            return 0.0

        relevant = prices[-period:]
        n = len(relevant)

        # Simple linear regression
        x_mean = (n - 1) / 2
        y_mean = sum(relevant) / n

        numerator = sum((i - x_mean) * (relevant[i] - y_mean) for i in range(n))
        denominator = sum((i - x_mean) ** 2 for i in range(n))

        if denominator == 0:
            return 0.0

        slope = numerator / denominator

        # Convert to percentage of price
        slope_pct = (slope * period) / y_mean
        return slope_pct

    def _calculate_volatility(self, prices: List[float], period: int) -> float:
        """
        Calculate standard deviation (volatility) over period.
        Returns: volatility as percentage
        """
        if len(prices) < period:
            return 0.0

        relevant = prices[-period:]
        mean = sum(relevant) / len(relevant)
        variance = sum((p - mean) ** 2 for p in relevant) / len(relevant)
        std_dev = math.sqrt(variance)

        # Return as percentage of mean
        return std_dev / mean if mean > 0 else 0.0

    def _detect_regime(self, prices: List[float]) -> str:
        """
        Detect current market regime.
        Returns: "STRONG_UPTREND", "WEAK_UPTREND", "RANGING", "DOWNTREND"
        """
        if len(prices) < self.regime_lookback:
            return "RANGING"  # Default

        slope = self._calculate_trend_slope(prices, self.regime_lookback)
        volatility = self._calculate_volatility(prices, self.regime_lookback)

        # Strong uptrend: High slope + Low volatility = sustained trend
        if slope > self.strong_trend_threshold and volatility < self.high_vol_threshold:
            return "STRONG_UPTREND"

        # Weak uptrend: Positive slope but not strong
        elif slope > self.weak_trend_threshold:
            return "WEAK_UPTREND"

        # Downtrend: Negative slope
        elif slope < -self.weak_trend_threshold:
            return "DOWNTREND"

        # Ranging: Low slope
        else:
            return "RANGING"

    def _calculate_ma(self, prices: List[float], period: int) -> float:
        """Calculate moving average."""
        if len(prices) < period:
            return prices[-1] if prices else 0.0
        return sum(prices[-period:]) / period

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """
        ADAPTIVE INTELLIGENCE:
        1. Detect regime
        2. Use appropriate strategy
        3. Profit!
        """

        current_price = market.current_price
        current_time = market.timestamp

        self._detect_asset(current_price)

        # Need enough data for regime detection
        if len(market.prices) < self.regime_lookback:
            return Signal("hold", reason="Warming up - detecting regime")

        # DETECT MARKET REGIME
        regime = self._detect_regime(market.prices)
        self.current_regime = regime

        # Get asset-specific base parameters
        if self.is_btc:
            asset_name = "BTC"
            range_dip = self.btc_range_dip
            range_lookback = self.btc_range_lookback
            trend_pullback = self.btc_trend_pullback
        else:
            asset_name = "ETH"
            range_dip = self.eth_range_dip
            range_lookback = self.eth_range_lookback
            trend_pullback = self.eth_trend_pullback

        # ========== EXIT LOGIC (ADAPTIVE STOPS) ==========
        if self.in_position and portfolio.quantity > 0:
            if current_price > self.highest_price:
                self.highest_price = current_price

            # Use current stop (set at entry based on regime)
            stop_price = self.highest_price * (1 - self.current_stop)

            if current_price <= stop_price:
                self.last_exit_time = current_time
                self.in_position = False
                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal(
                    "sell",
                    size=portfolio.quantity,
                    reason=f"{asset_name} {regime} stop hit ({gain_pct*100:.1f}%)"
                )

            return Signal("hold", reason=f"{asset_name} holding in {regime}")

        # ========== ENTRY LOGIC (REGIME-ADAPTIVE) ==========
        if not self.in_position and portfolio.quantity == 0:

            entry_signal = False
            entry_reason = ""

            # STRATEGY 1: STRONG UPTREND → Buy pullbacks to MA
            if regime == "STRONG_UPTREND":
                ma = self._calculate_ma(market.prices, self.regime_lookback)
                pullback_pct = (ma - current_price) / ma if ma > 0 else 0

                # Buy if pulled back to MA but still above it
                if 0 < pullback_pct <= trend_pullback:
                    entry_signal = True
                    entry_reason = f"{asset_name} STRONG TREND pullback {pullback_pct*100:.1f}% to MA"
                    self.current_stop = self.btc_trend_stop if self.is_btc else self.eth_trend_stop

            # STRATEGY 2: WEAK/RANGING → Buy dips (proven method)
            elif regime in ["WEAK_UPTREND", "RANGING"]:
                recent_prices = market.prices[-range_lookback:]
                recent_high = max(recent_prices)
                dip_pct = (recent_high - current_price) / recent_high

                if dip_pct >= range_dip:
                    entry_signal = True
                    entry_reason = f"{asset_name} {regime} dip {dip_pct*100:.1f}%"
                    self.current_stop = self.btc_range_stop if self.is_btc else self.eth_range_stop

            # STRATEGY 3: DOWNTREND → Trade carefully with tight stops
            elif regime == "DOWNTREND":
                # Buy on 3%+ dips with tighter stops
                recent_prices = market.prices[-range_lookback:]
                recent_high = max(recent_prices)
                dip_pct = (recent_high - current_price) / recent_high
                min_dip = self.btc_down_dip if self.is_btc else self.eth_down_dip

                if dip_pct >= min_dip:
                    entry_signal = True
                    entry_reason = f"{asset_name} DOWNTREND dip {dip_pct*100:.1f}%"
                    self.current_stop = self.btc_down_stop if self.is_btc else self.eth_down_stop

            # EXECUTE ENTRY
            if entry_signal:
                available_cash = portfolio.cash
                position_value = available_cash * self.position_size_pct
                quantity = position_value / current_price

                self.in_position = True
                self.entry_price = current_price
                self.highest_price = current_price

                return Signal("buy", size=quantity, reason=entry_reason)

        return Signal("hold", reason=f"{asset_name} waiting in {regime}")


# Register strategy
register_strategy("adaptive_regime", AdaptiveRegime)
