#!/usr/bin/env python3
"""
HYBRID MOMENTUM-DIP STRATEGY - Attempt #2
==========================================

STRATEGY INSIGHT FROM LEADERBOARD:
- Market: "Strong BTC uptrend favored momentum over mean reversion"
- Qinglei W: +42.50% BTC using momentum (68 trades)
- Our ETH: +30.51% using dips (ALREADY beats Qinglei's +29.70%!)

SOLUTION: Hybrid approach!
- ETH: KEEP dip-buying (it's working great!)
- BTC: SWITCH to momentum/breakout (fix the weak performance)

TARGET:
- BTC: +42%+ (momentum breakouts, higher frequency)
- ETH: +30%+ (keep current dip-buying)
- Combined: +36%+ (BEAT 1ST PLACE!)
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


class HybridMomentumDip(BaseStrategy):
    """
    Hybrid strategy:
    - BTC: Momentum/breakout buying (for uptrend markets)
    - ETH: Dip-buying (already proven successful)
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # ===== BTC MOMENTUM PARAMETERS =====
        # Buy breakouts above recent highs (momentum approach)
        self.btc_breakout_threshold = 0.015  # 1.5% above 2-day high
        self.btc_lookback = 2 * 24           # 2 days (shorter for momentum)
        self.btc_trailing_stop = 0.16        # 16% stop (tighter for higher frequency)
        self.btc_cooldown = 12               # 12 hours (more trades)

        # Trend filter for BTC
        self.btc_trend_lookback = 7 * 24    # 7 days

        # ===== ETH DIP PARAMETERS =====
        # Keep proven dip-buying approach
        self.eth_dip_threshold = 0.020       # 2.0% dip (proven winner)
        self.eth_lookback = 3 * 24           # 3 days
        self.eth_trailing_stop = 0.15        # 15% stop (proven winner)
        self.eth_cooldown = 12               # 12 hours

        # Position sizing
        self.position_size_pct = 0.55

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.highest_price = 0.0
        self.last_exit_time = None

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def _calculate_trend_strength(self, prices: List[float]) -> float:
        """Calculate trend strength (positive = uptrend)."""
        if len(prices) < self.btc_trend_lookback:
            return 0.0

        recent_prices = prices[-self.btc_trend_lookback:]
        start_price = recent_prices[0]
        end_price = recent_prices[-1]

        return (end_price - start_price) / start_price

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Hybrid logic: Momentum for BTC, Dips for ETH."""

        current_price = market.current_price
        current_time = market.timestamp

        self._detect_asset(current_price)

        # Get asset-specific parameters
        if self.is_btc:
            lookback = self.btc_lookback
            trailing_stop_pct = self.btc_trailing_stop
            cooldown_hours = self.btc_cooldown
            asset_name = "BTC"
        else:  # ETH
            lookback = self.eth_lookback
            trailing_stop_pct = self.eth_trailing_stop
            cooldown_hours = self.eth_cooldown
            asset_name = "ETH"

        # Wait for data
        if len(market.prices) < lookback:
            return Signal("hold", reason="Warming up")

        # ========== EXIT LOGIC (same for both) ==========
        if self.in_position and portfolio.quantity > 0:
            if current_price > self.highest_price:
                self.highest_price = current_price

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

            return Signal("hold", reason=f"{asset_name} holding position")

        # ========== ENTRY LOGIC (DIFFERENT!) ==========
        if not self.in_position and portfolio.quantity == 0:
            # Cooldown check
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason=f"{asset_name} cooldown active")

            if self.is_btc:
                # ===== BTC: MOMENTUM/BREAKOUT ENTRY =====
                recent_prices = market.prices[-self.btc_lookback:]
                recent_high = max(recent_prices)

                # Check if in uptrend (7-day trend filter)
                trend_strength = self._calculate_trend_strength(market.prices)
                in_uptrend = trend_strength > 0.05  # 5%+ uptrend

                # Breakout entry: Price breaks above recent high
                breakout_pct = (current_price - recent_high) / recent_high

                if breakout_pct >= self.btc_breakout_threshold and in_uptrend:
                    available_cash = portfolio.cash
                    position_value = available_cash * self.position_size_pct
                    quantity = position_value / current_price

                    self.in_position = True
                    self.entry_price = current_price
                    self.highest_price = current_price

                    return Signal(
                        "buy",
                        size=quantity,
                        reason=f"BTC momentum breakout ({breakout_pct*100:.1f}% above high, uptrend: {trend_strength*100:.1f}%)"
                    )
            else:
                # ===== ETH: DIP-BUYING ENTRY (PROVEN APPROACH) =====
                recent_prices = market.prices[-self.eth_lookback:]
                recent_high = max(recent_prices)

                dip_pct = (recent_high - current_price) / recent_high

                if dip_pct >= self.eth_dip_threshold:
                    available_cash = portfolio.cash
                    position_value = available_cash * self.position_size_pct
                    quantity = position_value / current_price

                    self.in_position = True
                    self.entry_price = current_price
                    self.highest_price = current_price

                    return Signal(
                        "buy",
                        size=quantity,
                        reason=f"ETH {dip_pct*100:.1f}% dip from {self.eth_lookback/24:.0f}-day high"
                    )

        return Signal("hold", reason=f"{asset_name} waiting for setup")


# Register strategy
register_strategy("hybrid_momentum_dip", HybridMomentumDip)
