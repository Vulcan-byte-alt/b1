#!/usr/bin/env python3
"""
COMPOUND MAXIMIZER - The Final Attempt
=======================================

THE BREAKTHROUGH:
We've been optimizing the WRONG metric!

WRONG: Maximize per-trade return (hold for +30-50%)
RIGHT: Maximize TOTAL return through compounding!

THE INSIGHT FROM QINGLEI'S 68 TRADES:
- More trades = more compounding opportunities
- Small frequent wins (15-20%) > Big rare wins (30-50%)
- Fast capital recycling = exponential growth!

OUR APPROACH:
┌─────────────────────────────────────────────────────────────┐
│ ENTRY: Aggressive (shorter lookback, lower thresholds)     │
│ - BTC: 1.8% dip from 2-day high                           │
│ - ETH: 1.5% dip from 2-day high                           │
│ - Result: 20-25 entry opportunities (vs 14 currently)      │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ EXIT: DUAL SYSTEM (First to trigger wins!)                 │
│ 1. PROFIT TARGET: +15% (lock in quick wins, re-enter)     │
│ 2. TRAILING STOP: 20%/17% (protect from crashes)          │
│ - Whichever comes first!                                    │
└─────────────────────────────────────────────────────────────┘

THE COMPOUNDING EFFECT:
- Trade 1: $10,000 → $11,500 (+15%)
- Trade 2: $11,500 → $13,225 (+15%)
- Trade 3: $13,225 → $15,209 (+15%)
- ...
- Trade 8: $30,590 (+205% total!)

Even with 60% win rate and 15% average wins:
20 trades × 60% win × 15% avg = potential +35-40%!

This is THE strategy that could beat 1st place! 🚀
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


class CompoundMaximizer(BaseStrategy):
    """
    Compound Maximizer: Fast cycling, profit targets, compounding!

    The strategy designed to beat 1st place.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # ===== AGGRESSIVE ENTRY (More opportunities!) =====
        self.btc_dip_threshold = 0.018       # 1.8% (vs 2.5% before)
        self.btc_lookback = 2 * 24           # 2 days (vs 3 days before)

        self.eth_dip_threshold = 0.015       # 1.5% (vs 2.0% before)
        self.eth_lookback = 2 * 24           # 2 days (vs 3 days before)

        # ===== DUAL EXIT SYSTEM =====
        # PROFIT TARGETS (lock in wins early!)
        self.btc_profit_target = 0.15        # 15% profit → EXIT!
        self.eth_profit_target = 0.15        # 15% profit → EXIT!

        # TRAILING STOPS (protection)
        self.btc_trailing_stop = 0.20        # 20% (proven)
        self.eth_trailing_stop = 0.17        # 17% (proven)

        # ===== FAST RE-ENTRY =====
        self.btc_cooldown = 3                # 3 hours (very short!)
        self.eth_cooldown = 3                # 3 hours (very short!)

        # Position sizing: MAX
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

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """
        COMPOUND MAXIMIZER LOGIC:
        1. ENTRY: Aggressive dip-buying (1.8%/1.5%, 2-day lookback)
        2. EXIT: Profit target (15%) OR trailing stop (20%/17%)
        3. RE-ENTRY: Fast (3-hour cooldown)
        4. RESULT: 20-25 trades with compounding!
        """

        current_price = market.current_price
        current_time = market.timestamp

        self._detect_asset(current_price)

        # Get asset-specific parameters
        if self.is_btc:
            dip_threshold = self.btc_dip_threshold
            lookback = self.btc_lookback
            profit_target_pct = self.btc_profit_target
            trailing_stop_pct = self.btc_trailing_stop
            cooldown_hours = self.btc_cooldown
            asset_name = "BTC"
        else:  # ETH
            dip_threshold = self.eth_dip_threshold
            lookback = self.eth_lookback
            profit_target_pct = self.eth_profit_target
            trailing_stop_pct = self.eth_trailing_stop
            cooldown_hours = self.eth_cooldown
            asset_name = "ETH"

        # Wait for data
        if len(market.prices) < lookback:
            return Signal("hold", reason="Warming up")

        # ========== DUAL EXIT LOGIC ==========
        if self.in_position and portfolio.quantity > 0:
            # Track highest price
            if current_price > self.highest_price:
                self.highest_price = current_price

            # Calculate current gain
            gain_pct = (current_price - self.entry_price) / self.entry_price

            # EXIT 1: PROFIT TARGET (take quick wins!)
            if gain_pct >= profit_target_pct:
                self.last_exit_time = current_time
                self.in_position = False
                return Signal(
                    "sell",
                    size=portfolio.quantity,
                    reason=f"{asset_name} PROFIT TARGET {int(profit_target_pct*100)}% hit! (+{gain_pct*100:.1f}%)"
                )

            # EXIT 2: TRAILING STOP (protection)
            stop_price = self.highest_price * (1 - trailing_stop_pct)
            if current_price <= stop_price:
                self.last_exit_time = current_time
                self.in_position = False
                return Signal(
                    "sell",
                    size=portfolio.quantity,
                    reason=f"{asset_name} TRAILING STOP {int(trailing_stop_pct*100)}% ({gain_pct*100:.1f}%)"
                )

            # Hold position
            return Signal("hold", reason=f"{asset_name} holding ({gain_pct*100:.1f}%)")

        # ========== AGGRESSIVE ENTRY LOGIC ==========
        if not self.in_position and portfolio.quantity == 0:
            # Cooldown check (short!)
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason=f"{asset_name} cooldown ({cooldown_hours-hours_since_exit:.0f}h left)")

            # Calculate dip from recent high
            recent_prices = market.prices[-lookback:]
            recent_high = max(recent_prices)
            dip_pct = (recent_high - current_price) / recent_high

            # AGGRESSIVE entry on smaller dips!
            if dip_pct >= dip_threshold:
                available_cash = portfolio.cash
                position_value = available_cash * self.position_size_pct
                quantity = position_value / current_price

                self.in_position = True
                self.entry_price = current_price
                self.entry_time = current_time
                self.highest_price = current_price

                return Signal(
                    "buy",
                    size=quantity,
                    reason=f"{asset_name} {dip_pct*100:.1f}% dip | Target: +{int(profit_target_pct*100)}% or {int(trailing_stop_pct*100)}% stop"
                )

        return Signal("hold", reason=f"{asset_name} waiting for dip")


# Register strategy
register_strategy("compound_maximizer", CompoundMaximizer)
