#!/usr/bin/env python3
"""
AGGRESSIVE HYBRID - Simpler Approach with Lower Thresholds
===========================================================

LEARNING: Adaptive thresholds adjusted TOO MUCH (made thresholds looser).
Instead: Use FIXED lower thresholds + dual entries + shorter cooldowns.

PARAMETERS (ChatGPT recommendations):
- BTC dip: 1.5% (was 2.5%)
- ETH dip: 1.2% (was 2.0%)
- Lookback: 48hr BTC, 36hr ETH (was 72hr)
- Cooldown: 7hr BTC, 5hr ETH (was 24hr/12hr)
- Add breakout entries (20-hour highs)

TARGET: 40-50 trades, 35%+ return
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


class AggressiveHybrid(BaseStrategy):
    """
    Aggressive dual-entry strategy with:
    - Lower fixed thresholds (1.5% BTC, 1.2% ETH)
    - Shorter lookbacks (48hr BTC, 36hr ETH)
    - Shorter cooldowns (7hr BTC, 5hr ETH)
    - Dual entries: Dips + Breakouts
    - Proven exits: 18% BTC, 15% ETH trailing stops
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Asset detection
        self.is_btc = True

        # BTC PARAMETERS (aggressive)
        self.btc_dip_threshold = 0.015      # 1.5% (was 2.5%)
        self.btc_lookback = 48              # 48 hours (was 72)
        self.btc_breakout_period = 20       # 20-hour breakout
        self.btc_trailing_stop = 0.18       # 18% (PROVEN!)
        self.btc_cooldown = 7               # 7 hours (was 24)

        # ETH PARAMETERS (aggressive)
        self.eth_dip_threshold = 0.012      # 1.2% (was 2.0%)
        self.eth_lookback = 36              # 36 hours (was 72)
        self.eth_breakout_period = 20       # 20-hour breakout
        self.eth_trailing_stop = 0.15       # 15% (PROVEN!)
        self.eth_cooldown = 5               # 5 hours (was 12)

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

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """AGGRESSIVE DUAL ENTRY: Lower thresholds + breakouts."""

        current_price = market.current_price
        current_time = market.timestamp

        # Detect asset
        self._detect_asset(current_price)

        # Get asset-specific parameters
        if self.is_btc:
            dip_threshold = self.btc_dip_threshold
            lookback = self.btc_lookback
            breakout_period = self.btc_breakout_period
            trailing_stop_pct = self.btc_trailing_stop
            cooldown_hours = self.btc_cooldown
            asset_name = "BTC"
        else:
            dip_threshold = self.eth_dip_threshold
            lookback = self.eth_lookback
            breakout_period = self.eth_breakout_period
            trailing_stop_pct = self.eth_trailing_stop
            cooldown_hours = self.eth_cooldown
            asset_name = "ETH"

        # Warmup
        if len(market.prices) < lookback:
            return Signal("hold", reason="Warming up")

        prices = market.prices

        # EXIT LOGIC - PROVEN trailing stops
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

        # ENTRY LOGIC - DUAL entries
        if not self.in_position:
            # Shorter cooldown
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason=f"{cooldown_hours}hr cooldown")

            # ENTRY TYPE 1: DIP BUYING (lower threshold = more entries)
            recent_high = max(prices[-lookback:])
            dip_pct = (recent_high - current_price) / recent_high

            if dip_pct >= dip_threshold:
                size = (portfolio.cash * self.position_size_pct) / current_price

                if size > 0:
                    return Signal("buy", size=size,
                                reason=f"{asset_name} DIP {dip_pct*100:.1f}% (thresh:{dip_threshold*100:.1f}%)")

            # ENTRY TYPE 2: BREAKOUT (catch momentum too)
            if len(prices) >= breakout_period:
                breakout_high = max(prices[-breakout_period:])

                # Breakout confirmation: price at or above recent high
                if current_price >= breakout_high * 0.998:  # Within 0.2% of high
                    # Additional filter: make sure we're in an uptrend (price > average)
                    recent_avg = sum(prices[-lookback:]) / lookback

                    if current_price > recent_avg:
                        size = (portfolio.cash * self.position_size_pct) / current_price

                        if size > 0:
                            return Signal("buy", size=size,
                                        reason=f"{asset_name} BREAKOUT {breakout_period}hr")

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
register_strategy("aggressive_hybrid", lambda cfg, ex: AggressiveHybrid(cfg, ex))
