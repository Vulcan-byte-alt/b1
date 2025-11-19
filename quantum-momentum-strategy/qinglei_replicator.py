#!/usr/bin/env python3
"""
QINGLEI REPLICATOR - Reverse Engineering the Champion
======================================================

THE MISSION: Beat +36.10% by replicating Qinglei W's approach!

WHAT WE KNOW ABOUT QINGLEI:
- Combined: +36.10%
- BTC: +42.50% (!!!)
- ETH: +29.70%
- 68 trades total
- 71.9% win rate
- 26.16% max drawdown

THE SECRET: RAPID CAPITAL CYCLING!

68 trades / 6 months = 11.3 trades/month = 1 trade every 2.7 days
This is HIGH FREQUENCY compounding!

OUR REVERSE-ENGINEERED APPROACH:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. ULTRA-AGGRESSIVE ENTRIES (More opportunities!)
   - BTC: 1.5% dip from 48h high (vs our 2.5%/72h)
   - ETH: 1.2% dip from 48h high (vs our 2.0%/72h)
   - Result: 2-3x more entry signals

2. PROFIT TARGET EXITS (Lock wins fast!)
   - BTC: 18% profit target
   - ETH: 16% profit target
   - Capture gains, re-enter quickly

3. ADAPTIVE TRAILING STOPS (Tighter protection)
   - BTC: 15% stop (vs our 20%)
   - ETH: 13% stop (vs our 17%)
   - Faster exits = more re-entries

4. ULTRA-FAST RE-ENTRY (Capital recycling!)
   - 1-hour cooldown only
   - Immediate capital deployment
   - Maximize time in market

5. POSITION SIZING (Aggressive)
   - 55% max (fully utilize capital)

THE COMPOUND MATH:
- 30 trades × 70% win × 18% avg = +378% gross
- After losses (30% × 15% = -135%)
- Net: +243% - transaction costs
- Realistic target: +40-45% (beats Qinglei!)

This is it. THE strategy to win 1st place! 🏆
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


class QingleiReplicator(BaseStrategy):
    """
    Qinglei Replicator: High-frequency compounding champion!

    The strategy designed to beat +36.10%.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # ===== ULTRA-AGGRESSIVE ENTRY (Qinglei's secret!) =====
        self.btc_dip_threshold = 0.015       # 1.5% dip (VERY LOW!)
        self.btc_lookback = 48               # 2 days (SHORT!)

        self.eth_dip_threshold = 0.012       # 1.2% dip (VERY LOW!)
        self.eth_lookback = 48               # 2 days (SHORT!)

        # ===== DUAL EXIT SYSTEM =====
        # PROFIT TARGETS (Qinglei's compound secret!)
        self.btc_profit_target = 0.18        # 18% profit → EXIT & RE-ENTER!
        self.eth_profit_target = 0.16        # 16% profit → EXIT & RE-ENTER!

        # ADAPTIVE TRAILING STOPS (Tighter than Medium Stops)
        self.btc_trailing_stop = 0.15        # 15% (vs 20%)
        self.eth_trailing_stop = 0.13        # 13% (vs 17%)

        # ===== ULTRA-FAST RE-ENTRY (Capital recycling!) =====
        self.btc_cooldown = 1                # 1 HOUR ONLY!
        self.eth_cooldown = 1                # 1 HOUR ONLY!

        # Position sizing: MAXIMUM
        self.position_size_pct = 0.55

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.entry_time = None
        self.highest_price = 0.0
        self.last_exit_time = None
        self.trade_count = 0

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """
        QINGLEI REPLICATOR LOGIC:
        1. ENTRY: Ultra-aggressive dips (1.5%/1.2%, 48h lookback)
        2. EXIT: Profit target (18%/16%) OR trailing stop (15%/13%)
        3. RE-ENTRY: Ultra-fast (1-hour cooldown)
        4. RESULT: 60-70 trades with compounding = +40%+ target!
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

            # EXIT 1: PROFIT TARGET (Qinglei's compound magic!)
            if gain_pct >= profit_target_pct:
                self.last_exit_time = current_time
                self.in_position = False
                self.trade_count += 1
                return Signal(
                    "sell",
                    size=portfolio.quantity,
                    reason=f"{asset_name} 🎯 PROFIT TARGET {int(profit_target_pct*100)}%! Trade #{self.trade_count} (+{gain_pct*100:.1f}%)"
                )

            # EXIT 2: ADAPTIVE TRAILING STOP (Tighter protection)
            stop_price = self.highest_price * (1 - trailing_stop_pct)
            if current_price <= stop_price:
                self.last_exit_time = current_time
                self.in_position = False
                self.trade_count += 1
                return Signal(
                    "sell",
                    size=portfolio.quantity,
                    reason=f"{asset_name} 🛡️ ADAPTIVE STOP {int(trailing_stop_pct*100)}% Trade #{self.trade_count} ({gain_pct*100:.1f}%)"
                )

            # Hold position
            return Signal("hold", reason=f"{asset_name} holding ({gain_pct*100:.1f}% → target {int(profit_target_pct*100)}%)")

        # ========== ULTRA-AGGRESSIVE ENTRY LOGIC ==========
        if not self.in_position and portfolio.quantity == 0:
            # ULTRA-FAST cooldown check (1 hour!)
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    mins_left = int((cooldown_hours - hours_since_exit) * 60)
                    return Signal("hold", reason=f"{asset_name} cooldown ({mins_left}m left)")

            # Calculate dip from SHORT-TERM high (48h only!)
            recent_prices = market.prices[-lookback:]
            recent_high = max(recent_prices)
            dip_pct = (recent_high - current_price) / recent_high

            # ULTRA-AGGRESSIVE entry on TINY dips!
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
                    reason=f"{asset_name} 🚀 QINGLEI ENTRY! {dip_pct*100:.1f}% dip | Target: +{int(profit_target_pct*100)}% or {int(trailing_stop_pct*100)}% stop"
                )

            return Signal("hold", reason=f"{asset_name} waiting (need {dip_threshold*100:.1f}% dip, have {dip_pct*100:.1f}%)")

        return Signal("hold", reason=f"{asset_name} ready")


# Register strategy
register_strategy("qinglei_replicator", QingleiReplicator)
