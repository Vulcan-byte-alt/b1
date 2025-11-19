#!/usr/bin/env python3
"""
HYBRID CHAMPION - AI-Optimized Strategy to Beat 1st Place
==========================================================

SYNTHESIS OF 3 AI RECOMMENDATIONS:
- ChatGPT: Lower thresholds (1.2-1.8% BTC, 1.0-1.5% ETH)
- Perplexity: Adaptive volatility thresholds (ATR-based)
- Updated PDF: Multi-timeframe entries + regime filtering

STRATEGY:
1. DUAL ENTRY TYPES: Dips + Breakouts (capture both mean-reversion + momentum)
2. ADAPTIVE THRESHOLDS: Base thresholds adjust to volatility (ATR)
3. SHORTER COOLDOWNS: 6-8hr BTC, 4-6hr ETH (faster re-entry)
4. PROVEN EXITS: Keep 18% BTC / 15% ETH trailing stops (WORKING!)

TARGET: 40-50 trades, 35-40% return, profit factor > 3.0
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


class HybridChampion(BaseStrategy):
    """
    Hybrid strategy combining:
    - Adaptive dip-buying (volatility-adjusted)
    - Breakout momentum entries
    - Proven trailing stops

    Goal: Beat +36.10% (1st place) with 40-50 trades
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Asset detection
        self.is_btc = True

        # BASE PARAMETERS (AI-optimized)
        # BTC
        self.btc_dip_threshold_base = 0.015      # 1.5% base (was 2.5%)
        self.btc_lookback_short = 36             # 36 hours (was 72)
        self.btc_lookback_long = 72              # 3 days for context
        self.btc_breakout_period = 20            # 20-hour breakout
        self.btc_trailing_stop = 0.18            # 18% (PROVEN!)
        self.btc_cooldown = 7                    # 7 hours (was 24)

        # ETH
        self.eth_dip_threshold_base = 0.012      # 1.2% base (was 2.0%)
        self.eth_lookback_short = 24             # 24 hours (was 72)
        self.eth_lookback_long = 72              # 3 days for context
        self.eth_breakout_period = 20            # 20-hour breakout
        self.eth_trailing_stop = 0.15            # 15% (PROVEN!)
        self.eth_cooldown = 5                    # 5 hours (was 12)

        # ADAPTIVE PARAMETERS
        self.atr_period = 24                     # 24-hour ATR for volatility
        self.volatility_multiplier = 0.8         # Adjust threshold by 80% of volatility change

        # Position sizing
        self.position_size_pct = 0.55            # 55% (proven optimal)

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.highest_price = 0.0
        self.last_exit_time = None

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def _calculate_atr(self, prices: List[float], period: int = 24) -> float:
        """Calculate ATR using close-to-close approximation."""
        if len(prices) < period + 1:
            return 0.0

        # Use close-to-close absolute changes
        ranges = [abs(prices[i] - prices[i-1]) for i in range(1, len(prices))]
        recent_ranges = ranges[-period:]

        return sum(recent_ranges) / len(recent_ranges)

    def _get_adaptive_threshold(self, prices: List[float], base_threshold: float, current_price: float) -> float:
        """
        Adjust entry threshold based on volatility.

        High volatility = wider threshold (wait for bigger dips)
        Low volatility = tighter threshold (take smaller dips)
        """
        if len(prices) < self.atr_period + 1:
            return base_threshold

        atr = self._calculate_atr(prices, self.atr_period)

        if atr == 0 or current_price == 0:
            return base_threshold

        # Calculate volatility as % of price
        volatility_pct = (atr / current_price)

        # Adjust threshold: if volatility is high, require bigger dip
        # Baseline volatility: 2% for BTC, 3% for ETH
        baseline_vol = 0.02 if self.is_btc else 0.03
        vol_adjustment = (volatility_pct - baseline_vol) * self.volatility_multiplier

        adaptive_threshold = base_threshold + vol_adjustment

        # Clamp to reasonable range
        min_threshold = base_threshold * 0.5
        max_threshold = base_threshold * 2.0

        return max(min_threshold, min(max_threshold, adaptive_threshold))

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """HYBRID LOGIC: Adaptive dips + breakouts with proven exits."""

        current_price = market.current_price
        current_time = market.timestamp

        # Detect asset
        self._detect_asset(current_price)

        # Get asset-specific parameters
        if self.is_btc:
            base_threshold = self.btc_dip_threshold_base
            lookback_short = self.btc_lookback_short
            lookback_long = self.btc_lookback_long
            breakout_period = self.btc_breakout_period
            trailing_stop_pct = self.btc_trailing_stop
            cooldown_hours = self.btc_cooldown
            asset_name = "BTC"
        else:
            base_threshold = self.eth_dip_threshold_base
            lookback_short = self.eth_lookback_short
            lookback_long = self.eth_lookback_long
            breakout_period = self.eth_breakout_period
            trailing_stop_pct = self.eth_trailing_stop
            cooldown_hours = self.eth_cooldown
            asset_name = "ETH"

        # Warmup
        if len(market.prices) < lookback_long:
            return Signal("hold", reason="Warming up")

        prices = market.prices

        # EXIT LOGIC - PROVEN trailing stops (keep what works!)
        if self.in_position and portfolio.quantity > 0:
            # Update highest price
            if current_price > self.highest_price:
                self.highest_price = current_price

            # Trailing stop
            stop_price = self.highest_price * (1 - trailing_stop_pct)

            if current_price <= stop_price:
                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} {int(trailing_stop_pct*100)}% stop +{gain_pct*100:.1f}%")

        # ENTRY LOGIC - HYBRID approach
        if not self.in_position:
            # Cooldown (SHORTER = more trades)
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason=f"{cooldown_hours}hr cooldown")

            # Get adaptive threshold based on current volatility
            adaptive_threshold = self._get_adaptive_threshold(prices, base_threshold, current_price)

            # ENTRY TYPE 1: ADAPTIVE DIP BUYING
            recent_high_short = max(prices[-lookback_short:])
            dip_pct = (recent_high_short - current_price) / recent_high_short

            if dip_pct >= adaptive_threshold:
                size = (portfolio.cash * self.position_size_pct) / current_price

                if size > 0:
                    return Signal("buy", size=size,
                                reason=f"{asset_name} ADAPTIVE DIP {dip_pct*100:.1f}% (thresh:{adaptive_threshold*100:.1f}%)")

            # ENTRY TYPE 2: BREAKOUT MOMENTUM
            # Only check breakouts if we're not in a deep dip (avoid buying tops)
            if dip_pct < 0.05:  # Not more than 5% from high
                if len(prices) >= breakout_period:
                    breakout_high = max(prices[-breakout_period:])

                    # Breakout above recent high
                    if current_price >= breakout_high:
                        # Confirm with price above longer-term average
                        long_avg = sum(prices[-lookback_long:]) / lookback_long

                        if current_price > long_avg:
                            size = (portfolio.cash * self.position_size_pct) / current_price

                            if size > 0:
                                return Signal("buy", size=size,
                                            reason=f"{asset_name} BREAKOUT {breakout_period}hr high")

        return Signal("hold", reason="Waiting for signal")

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
register_strategy("hybrid_champion", lambda cfg, ex: HybridChampion(cfg, ex))
