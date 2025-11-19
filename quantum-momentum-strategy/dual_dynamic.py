#!/usr/bin/env python3
"""
DUAL DYNAMIC - The Ultimate Combination Strategy
=================================================

COMBINES THE BEST OF BOTH WORLDS:
1. Dynamic Switching: +31.92% (proven!)
2. Dual Asset: Hold BOTH BTC + ETH simultaneously

HOW IT WORKS:
- Evaluates BOTH BTC and ETH independently
- Can buy BTC when it dips (55% of available cash)
- Can buy ETH when it dips (55% of available cash)
- Can hold BOTH at same time (110% total exposure!)
- Each exits independently on trailing stops
- Uses proven Medium Stops parameters

TARGET: 20-30+ trades, +35%+ return!

This is the ULTIMATE strategy combining all our learnings!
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


class DualDynamic(BaseStrategy):
    """
    Dual Dynamic: Holds BOTH BTC and ETH simultaneously with independent exits!
    """

    def __init__(self, config: Dict[str, Any], exchange=None):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # PROVEN MEDIUM STOPS PARAMETERS
        self.btc_dip_threshold = 0.025       # 2.5%
        self.eth_dip_threshold = 0.020       # 2.0%
        self.lookback = 72                   # 3 days

        self.btc_trailing_stop = 0.20        # 20%
        self.eth_trailing_stop = 0.17        # 17%

        self.btc_cooldown = 0
        self.eth_cooldown = 0

        # Contest limit
        self.position_size_pct = 0.55

        # Track BOTH assets independently
        self.btc_in_position = False
        self.btc_entry_price = 0.0
        self.btc_highest_price = 0.0
        self.btc_last_exit_time = None

        self.eth_in_position = False
        self.eth_entry_price = 0.0
        self.eth_highest_price = 0.0
        self.eth_last_exit_time = None

    def generate_signal(self, market, portfolio: Portfolio) -> Signal:
        """Required by BaseStrategy - not used in dual mode."""
        return Signal("hold", reason="Use generate_signals instead")

    def generate_signals(self, dual_market, portfolio: Portfolio,
                        btc_quantity: float, eth_quantity: float) -> List[Signal]:
        """
        DUAL DYNAMIC LOGIC:
        Evaluates BOTH assets, can generate 0, 1, or 2 signals!
        """

        btc_price = dual_market.btc_price
        eth_price = dual_market.eth_price
        current_time = dual_market.timestamp

        btc_prices = dual_market.btc_prices
        eth_prices = dual_market.eth_prices

        signals = []

        # Need enough history
        if len(btc_prices) < self.lookback or len(eth_prices) < self.lookback:
            return [Signal("hold", reason="Warming up")]

        # ======================
        # BTC LOGIC
        # ======================

        # BTC EXIT
        if self.btc_in_position and btc_quantity > 0:
            # Update highest
            if btc_price > self.btc_highest_price:
                self.btc_highest_price = btc_price

            stop_price = self.btc_highest_price * (1 - self.btc_trailing_stop)

            if btc_price <= stop_price:
                # Exit BTC
                self.btc_last_exit_time = current_time
                self.btc_in_position = False

                gain_pct = (btc_price - self.btc_entry_price) / self.btc_entry_price

                signals.append(Signal("sell", size=btc_quantity,
                                    reason=f"BTC 💎 20% ({gain_pct*100:.1f}%)",
                                    asset='BTC',
                                    entry_price=self.btc_entry_price))

        # BTC ENTRY
        elif not self.btc_in_position and btc_quantity == 0:
            # Cooldown check
            btc_on_cooldown = False
            if self.btc_last_exit_time and self.btc_cooldown > 0:
                hours_since = (current_time - self.btc_last_exit_time).total_seconds() / 3600
                if hours_since < self.btc_cooldown:
                    btc_on_cooldown = True

            if not btc_on_cooldown:
                # Check dip
                btc_recent_high = max(btc_prices[-self.lookback:])
                btc_dip_pct = (btc_recent_high - btc_price) / btc_recent_high

                if btc_dip_pct >= self.btc_dip_threshold:
                    # Buy BTC with 55% of available cash
                    available_cash = portfolio.cash
                    position_value = available_cash * self.position_size_pct
                    quantity = position_value / btc_price

                    self.btc_in_position = True
                    self.btc_entry_price = btc_price
                    self.btc_highest_price = btc_price

                    signals.append(Signal("buy", size=quantity,
                                        reason=f"BTC 💎 {btc_dip_pct*100:.1f}% dip",
                                        asset='BTC'))

        # ======================
        # ETH LOGIC
        # ======================

        # ETH EXIT
        if self.eth_in_position and eth_quantity > 0:
            # Update highest
            if eth_price > self.eth_highest_price:
                self.eth_highest_price = eth_price

            stop_price = self.eth_highest_price * (1 - self.eth_trailing_stop)

            if eth_price <= stop_price:
                # Exit ETH
                self.eth_last_exit_time = current_time
                self.eth_in_position = False

                gain_pct = (eth_price - self.eth_entry_price) / self.eth_entry_price

                signals.append(Signal("sell", size=eth_quantity,
                                    reason=f"ETH 💎 17% ({gain_pct*100:.1f}%)",
                                    asset='ETH',
                                    entry_price=self.eth_entry_price))

        # ETH ENTRY
        elif not self.eth_in_position and eth_quantity == 0:
            # Cooldown check
            eth_on_cooldown = False
            if self.eth_last_exit_time and self.eth_cooldown > 0:
                hours_since = (current_time - self.eth_last_exit_time).total_seconds() / 3600
                if hours_since < self.eth_cooldown:
                    eth_on_cooldown = True

            if not eth_on_cooldown:
                # Check dip
                eth_recent_high = max(eth_prices[-self.lookback:])
                eth_dip_pct = (eth_recent_high - eth_price) / eth_recent_high

                if eth_dip_pct >= self.eth_dip_threshold:
                    # Buy ETH with 55% of available cash
                    available_cash = portfolio.cash
                    position_value = available_cash * self.position_size_pct
                    quantity = position_value / eth_price

                    self.eth_in_position = True
                    self.eth_entry_price = eth_price
                    self.eth_highest_price = eth_price

                    signals.append(Signal("buy", size=quantity,
                                        reason=f"ETH 💎 {eth_dip_pct*100:.1f}% dip",
                                        asset='ETH'))

        # Return all signals (could be 0, 1, or 2!)
        if not signals:
            return [Signal("hold", reason="BTC+ETH 💎 waiting")]

        return signals


register_strategy("dual_dynamic", DualDynamic)
