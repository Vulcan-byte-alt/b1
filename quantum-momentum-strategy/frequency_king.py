#!/usr/bin/env python3
"""
FREQUENCY KING - Submission #2 Candidate
=========================================

THE QINGLEI INSIGHT:
Qinglei W (1st place): 68 trades, +36.10%
Our best: 14 trades, +27.23%

THE FREQUENCY GAP: 68 ÷ 14 = 4.86x more trades!

HYPOTHESIS: More trades in strong uptrend = capture more opportunities!

RADICAL APPROACH:
- BTC: 1.5% dips (vs 2.5% original) = 66% more sensitive!
- ETH: 1.2% dips (vs 2.0% original) = 40% more sensitive!
- Shorter lookbacks: 1-2 days (vs 3 days) = faster signals
- 20% BTC / 17% ETH stops (Medium proven to work)
- ZERO cooldowns = immediate re-entry!

TARGET: 50-60 trades, +32-38% return

RISK: Higher frequency might mean lower quality trades
REWARD: Could finally beat +36.10%!

Let's find out! 🚀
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


class FrequencyKing(BaseStrategy):
    """
    Frequency King: Trade way more often to capture every opportunity.

    If Qinglei won with 68 trades, we need similar frequency!
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # ===== BTC HIGH FREQUENCY PARAMETERS =====
        self.btc_dip_threshold = 0.015       # 1.5% (very aggressive!)
        self.btc_lookback = 1 * 24           # 1 day (fast signals!)
        self.btc_trailing_stop = 0.20        # 20% (proven sweet spot)
        self.btc_cooldown = 0                # NO COOLDOWN!

        # ===== ETH HIGH FREQUENCY PARAMETERS =====
        self.eth_dip_threshold = 0.012       # 1.2% (very aggressive!)
        self.eth_lookback = 2 * 24           # 2 days (fast signals!)
        self.eth_trailing_stop = 0.17        # 17% (proven sweet spot)
        self.eth_cooldown = 0                # NO COOLDOWN!

        # Position sizing: MAX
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
        """High frequency trading logic - catch every opportunity!"""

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
                return Signal(
                    "sell",
                    size=portfolio.quantity,
                    reason=f"{asset_name} {int(trailing_stop_pct*100)}% stop (+{gain_pct*100:.1f}%)"
                )

            return Signal("hold", reason=f"{asset_name} holding")

        # ========== ENTRY LOGIC (HIGH FREQUENCY!) ==========
        if not self.in_position and portfolio.quantity == 0:
            # NO cooldown - immediate re-entry allowed!

            # Calculate dip from recent high
            recent_prices = market.prices[-lookback:]
            recent_high = max(recent_prices)
            dip_pct = (recent_high - current_price) / recent_high

            # Enter on small dips (HIGH FREQUENCY!)
            if dip_pct >= dip_threshold:
                available_cash = portfolio.cash
                position_value = available_cash * self.position_size_pct
                quantity = position_value / current_price

                self.in_position = True
                self.entry_price = current_price
                self.highest_price = current_price

                return Signal(
                    "buy",
                    size=quantity,
                    reason=f"{asset_name} {dip_pct*100:.1f}% dip (high frequency)"
                )

        return Signal("hold", reason=f"{asset_name} waiting")


# Register strategy
register_strategy("frequency_king", FrequencyKing)
