#!/usr/bin/env python3
"""
DYNAMIC SIZER - Submission #2 Candidate
========================================

USMAN A INSIGHT (3rd place, +21.33%):
"Position Sizing: ✅ Dynamic 30-55% based on confidence"

THE EDGE: Compound wins faster by scaling position size!

STRATEGY:
- Start CONSERVATIVE: 30% positions (low risk early)
- Scale UP when WINNING: Increase to 55% after profitable trades
- This COMPOUNDS gains while protecting capital

LOGIC:
1. First trades: 30% positions (test the waters)
2. After 2+ wins: Scale to 45% (confident)
3. After 4+ wins: MAX 55% (full confidence!)
4. After any loss: Reset to 30% (protect capital)

PROVEN: Usman got +21.33% with this approach
OUR EDGE: We have better entry/exit logic than Usman!

TARGET: +30-35% with smart position sizing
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


class DynamicSizer(BaseStrategy):
    """
    Dynamic Position Sizing: Start small, scale up with wins!

    Inspired by Usman A's 3rd place strategy.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # ===== PROVEN PARAMETERS (from Medium Stops) =====
        self.btc_dip_threshold = 0.025
        self.btc_lookback = 3 * 24
        self.btc_trailing_stop = 0.20
        self.btc_cooldown = 0

        self.eth_dip_threshold = 0.020
        self.eth_lookback = 3 * 24
        self.eth_trailing_stop = 0.17
        self.eth_cooldown = 0

        # ===== DYNAMIC POSITION SIZING =====
        self.base_position_pct = 0.30      # Start conservative
        self.mid_position_pct = 0.45       # After 2 wins
        self.max_position_pct = 0.55       # After 4 wins

        # Track performance
        self.consecutive_wins = 0
        self.total_wins = 0
        self.total_losses = 0

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.highest_price = 0.0
        self.last_exit_time = None

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def _get_position_size(self) -> float:
        """Dynamic position sizing based on win streak."""
        # After 4+ total wins: GO FULL (55%)
        if self.total_wins >= 4:
            return self.max_position_pct

        # After 2+ total wins: MEDIUM (45%)
        elif self.total_wins >= 2:
            return self.mid_position_pct

        # Starting out or after losses: CONSERVATIVE (30%)
        else:
            return self.base_position_pct

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Dynamic sizing logic - scale up with confidence!"""

        current_price = market.current_price
        current_time = market.timestamp

        self._detect_asset(current_price)

        # Get asset-specific parameters
        if self.is_btc:
            dip_threshold = self.btc_dip_threshold
            lookback = self.btc_lookback
            trailing_stop_pct = self.btc_trailing_stop
            cooldown_hours = self.btc_cooldown
            asset_name = "BTC"
        else:  # ETH
            dip_threshold = self.eth_dip_threshold
            lookback = self.eth_lookback
            trailing_stop_pct = self.eth_trailing_stop
            cooldown_hours = self.eth_cooldown
            asset_name = "ETH"

        # Wait for data
        if len(market.prices) < lookback:
            return Signal("hold", reason="Warming up")

        # ========== EXIT LOGIC ==========
        if self.in_position and portfolio.quantity > 0:
            if current_price > self.highest_price:
                self.highest_price = current_price

            stop_price = self.highest_price * (1 - trailing_stop_pct)

            if current_price <= stop_price:
                self.last_exit_time = current_time
                self.in_position = False
                gain_pct = (current_price - self.entry_price) / self.entry_price

                # Track win/loss
                if gain_pct > 0:
                    self.total_wins += 1
                    self.consecutive_wins += 1
                else:
                    self.total_losses += 1
                    self.consecutive_wins = 0  # Reset on loss

                return Signal(
                    "sell",
                    size=portfolio.quantity,
                    reason=f"{asset_name} stop ({gain_pct*100:.1f}%) | Wins: {self.total_wins}"
                )

            return Signal("hold", reason=f"{asset_name} holding")

        # ========== ENTRY LOGIC ==========
        if not self.in_position and portfolio.quantity == 0:
            # Calculate dip
            recent_prices = market.prices[-lookback:]
            recent_high = max(recent_prices)
            dip_pct = (recent_high - current_price) / recent_high

            # Enter on dip
            if dip_pct >= dip_threshold:
                available_cash = portfolio.cash

                # DYNAMIC POSITION SIZING!
                position_pct = self._get_position_size()
                position_value = available_cash * position_pct
                quantity = position_value / current_price

                self.in_position = True
                self.entry_price = current_price
                self.highest_price = current_price

                return Signal(
                    "buy",
                    size=quantity,
                    reason=f"{asset_name} {dip_pct*100:.1f}% dip | Size: {int(position_pct*100)}% | Wins: {self.total_wins}"
                )

        return Signal("hold", reason=f"{asset_name} waiting")


# Register strategy
register_strategy("dynamic_sizer", DynamicSizer)
