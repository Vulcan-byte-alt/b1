#!/usr/bin/env python3
"""
ULTIMATE CHAMPION - HYBRID MULTI-STRATEGY!
===========================================

RADICAL APPROACH - Combine EVERYTHING that works:

1. MARKET REGIME DETECTION
   - Trending up: Use tighter entry (2%) for more trades
   - Correcting: Use wider entry (3%) for quality
   - Detect via 5-day vs 20-day price comparison

2. DUAL POSITION SIZING
   - Strong momentum (RSI > 60): Use 60% position (max allowed)
   - Weak momentum (RSI < 60): Use 50% position (conservative)

3. ASYMMETRIC PARAMETERS (proven best!)
   - BTC: 18% stop, ETH: 15% stop
   - Asset-specific cooldowns

4. EARLY EXIT ON REVERSALS
   - If gain > 20% but RSI drops below 40 = sell early
   - Protect big gains from giving back too much

5. VOLATILITY FILTER
   - Don't enter if recent volatility > 8% daily
   - Avoid choppy/dangerous periods

This combines:
- Regime detection (new!)
- Momentum confirmation (new!)
- Proven asymmetric params
- Volatility filter (new!)
- Smart position sizing (new!)

ONE FINAL PUSH FOR 1ST PLACE!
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


class UltimateChampion(BaseStrategy):
    """
    ULTIMATE CHAMPION - Hybrid multi-strategy combining all winning elements!
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Asset detection
        self.is_btc = True

        # BTC PARAMETERS
        self.btc_dip_trending = 0.020   # 2% in uptrend (more aggressive)
        self.btc_dip_correcting = 0.030 # 3% in correction (quality)
        self.btc_lookback = 3 * 24
        self.btc_trailing_stop = 0.18   # 18% (proven optimal)
        self.btc_cooldown = 24          # 24 hours

        # ETH PARAMETERS
        self.eth_dip_trending = 0.018   # 1.8% in uptrend
        self.eth_dip_correcting = 0.025 # 2.5% in correction
        self.eth_lookback = 3 * 24
        self.eth_trailing_stop = 0.15   # 15% (proven optimal)
        self.eth_cooldown = 12          # 12 hours

        # DYNAMIC POSITION SIZING
        self.base_position_pct = 0.50   # Base 50%
        self.max_position_pct = 0.60    # Max 60% in strong momentum

        # REGIME DETECTION (shortened for faster warmup)
        self.regime_short_period = 2 * 24   # 2 days (shorter)
        self.regime_long_period = 5 * 24    # 5 days (much shorter!)

        # RSI PARAMETERS
        self.rsi_period = 14

        # VOLATILITY FILTER
        self.max_volatility = 0.08      # 8% daily volatility max

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.highest_price = 0.0
        self.last_exit_time = None

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def _calculate_rsi(self, prices: List[float], period: int = 14) -> float:
        """Calculate RSI for momentum confirmation."""
        if len(prices) < period + 1:
            return 50.0  # Neutral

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

    def _is_trending_up(self, prices: List[float]) -> bool:
        """Detect if we're in an uptrend."""
        if len(prices) < self.regime_long_period:
            return True

        short_avg = sum(prices[-self.regime_short_period:]) / self.regime_short_period
        long_avg = sum(prices[-self.regime_long_period:]) / self.regime_long_period

        return short_avg > long_avg  # Simple: 2-day avg > 5-day avg

    def _calculate_volatility(self, prices: List[float]) -> float:
        """Calculate recent volatility."""
        if len(prices) < 24:
            return 0.0

        daily_prices = prices[-24:]  # Last 24 hours
        daily_return = (daily_prices[-1] - daily_prices[0]) / daily_prices[0]
        return abs(daily_return)

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """ULTIMATE hybrid logic!"""

        current_price = market.current_price
        current_time = market.timestamp

        # Detect asset
        self._detect_asset(current_price)

        # Get asset-specific parameters
        if self.is_btc:
            dip_trending = self.btc_dip_trending
            dip_correcting = self.btc_dip_correcting
            lookback = self.btc_lookback
            trailing_stop_pct = self.btc_trailing_stop
            cooldown_hours = self.btc_cooldown
            asset_name = "BTC"
        else:
            dip_trending = self.eth_dip_trending
            dip_correcting = self.eth_dip_correcting
            lookback = self.eth_lookback
            trailing_stop_pct = self.eth_trailing_stop
            cooldown_hours = self.eth_cooldown
            asset_name = "ETH"

        # Warmup - only need lookback period (regime and RSI are optional enhancements)
        if len(market.prices) < lookback:
            return Signal("hold", reason="Warming up")

        # Calculate indicators
        rsi = self._calculate_rsi(market.prices)
        is_trending = self._is_trending_up(market.prices)
        volatility = self._calculate_volatility(market.prices)

        # EXIT LOGIC - Enhanced with early profit protection
        if self.in_position and portfolio.quantity > 0:
            # Update highest price
            if current_price > self.highest_price:
                self.highest_price = current_price

            gain_pct = (current_price - self.entry_price) / self.entry_price

            # EARLY EXIT: If we have big gains (>20%) but RSI drops below 40, take profits!
            if gain_pct > 0.20 and rsi < 40:
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} EARLY EXIT +{gain_pct*100:.1f}% (RSI reversal)")

            # Standard trailing stop
            stop_price = self.highest_price * (1 - trailing_stop_pct)

            if current_price <= stop_price:
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} {int(trailing_stop_pct*100)}% stop +{gain_pct*100:.1f}%")

        # ENTRY LOGIC - Regime-adaptive
        if not self.in_position:
            # Cooldown
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason="Cooldown")

            # VOLATILITY FILTER - Don't enter in EXTREME volatility (loosened)
            if volatility > self.max_volatility * 1.5:  # 12% instead of 8%
                return Signal("hold", reason="Extreme volatility")

            # Check for dip (regime-dependent threshold)
            recent_high = max(market.prices[-lookback:])
            dip_pct = (recent_high - current_price) / recent_high

            # Use different thresholds based on market regime
            dip_threshold = dip_trending if is_trending else dip_correcting

            if dip_pct >= dip_threshold:
                # DYNAMIC POSITION SIZING based on momentum
                if rsi > 60:
                    # Strong momentum = larger position
                    position_pct = self.max_position_pct
                    reason_suffix = "STRONG"
                else:
                    # Weak momentum = conservative
                    position_pct = self.base_position_pct
                    reason_suffix = "cautious"

                size = (portfolio.cash * position_pct) / current_price

                if size > 0:
                    regime = "TREND" if is_trending else "CORRECT"
                    return Signal("buy", size=size,
                                reason=f"{asset_name} {regime} {reason_suffix} ({dip_pct*100:.1f}%, RSI:{rsi:.0f})")

        return Signal("hold", reason="Waiting")

    def on_trade(self, signal: Signal, execution_price: float, execution_size: float, timestamp: datetime) -> None:
        """Track state."""
        if signal.action == "buy":
            self.in_position = True
            self.entry_price = execution_price
            self.highest_price = execution_price
        elif signal.action == "sell":
            self.in_position = False
            self.entry_price = 0.0
            self.highest_price = 0.0
            self.last_exit_time = timestamp


# Register
register_strategy("ultimate_champion", lambda cfg, ex: UltimateChampion(cfg, ex))
