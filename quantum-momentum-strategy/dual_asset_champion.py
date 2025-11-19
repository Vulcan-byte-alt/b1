#!/usr/bin/env python3
"""
DUAL ASSET CHAMPION - Contest-Correct $10K Total Implementation
================================================================

THE BREAKTHROUGH: We've been testing WRONG!
- Contest uses: $10K TOTAL starting capital
- We've been using: $10K PER ASSET ($20K total)
- Contest allows: 55% per trade = CAN HOLD BOTH BTC+ETH SIMULTANEOUSLY!

QINGLEI'S SECRET (68 trades, +36.10%):
- $10K total starting capital
- 55% on BTC when it dips ($5.5K position)
- 55% on ETH when it dips ($5.5K position)
- Can hold BOTH at same time (110% total exposure!)
- Result: More opportunities, more compounding!

OUR APPROACH:
- Start with $10K total
- Use Medium Stops parameters (proven best)
- Trade BOTH assets simultaneously when they dip
- 55% position size per asset
- Target: Beat +36.10%!

This is THE BREAKTHROUGH! 🚀
"""

from __future__ import annotations

import sys
import os
from datetime import datetime
from typing import Any, Dict, List
import warnings
warnings.filterwarnings('ignore')

base_path = os.path.join(os.path.dirname(__file__), '..', 'base-bot-template')
if not os.path.exists(base_path):
    base_path = '/app/base'
sys.path.insert(0, base_path)

from strategy_interface import BaseStrategy, Signal, Portfolio, register_strategy
from exchange_interface import MarketSnapshot


class DualAssetChampion(BaseStrategy):
    """
    Dual Asset Champion: Contest-correct $10K total with simultaneous positions!
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        # CONTEST-CORRECT: $10K TOTAL starting capital
        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # PROVEN MEDIUM STOPS PARAMETERS
        self.btc_dip_threshold = 0.025       # 2.5%
        self.eth_dip_threshold = 0.020       # 2.0%
        self.lookback = 72                   # 3 days

        self.btc_trailing_stop = 0.20        # 20%
        self.eth_trailing_stop = 0.17        # 17%

        self.btc_cooldown = 0
        self.eth_cooldown = 0

        # CONTEST LIMIT: 55% per trade
        self.position_size_pct = 0.55

        # State for BOTH assets (can hold simultaneously!)
        self.btc_in_position = False
        self.btc_entry_price = 0.0
        self.btc_highest_price = 0.0
        self.btc_last_exit_time = None

        self.eth_in_position = False
        self.eth_entry_price = 0.0
        self.eth_highest_price = 0.0
        self.eth_last_exit_time = None

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """
        DUAL ASSET LOGIC:
        Trade BOTH BTC and ETH independently with same $10K pool!
        """

        current_price = market.current_price
        current_time = market.timestamp

        self._detect_asset(current_price)

        asset_name = "BTC" if self.is_btc else "ETH"

        # Select parameters based on asset
        if self.is_btc:
            dip_threshold = self.btc_dip_threshold
            trailing_stop_pct = self.btc_trailing_stop
            cooldown_hours = self.btc_cooldown
            in_position = self.btc_in_position
            entry_price = self.btc_entry_price
            highest_price = self.btc_highest_price
            last_exit_time = self.btc_last_exit_time
        else:
            dip_threshold = self.eth_dip_threshold
            trailing_stop_pct = self.eth_trailing_stop
            cooldown_hours = self.eth_cooldown
            in_position = self.eth_in_position
            entry_price = self.eth_entry_price
            highest_price = self.eth_highest_price
            last_exit_time = self.eth_last_exit_time

        if len(market.prices) < self.lookback:
            return Signal("hold", reason="Warming up")

        # EXIT LOGIC
        if in_position and portfolio.quantity > 0:
            # Update highest price
            if current_price > highest_price:
                if self.is_btc:
                    self.btc_highest_price = current_price
                else:
                    self.eth_highest_price = current_price
                highest_price = current_price

            stop_price = highest_price * (1 - trailing_stop_pct)

            if current_price <= stop_price:
                # Exit position
                if self.is_btc:
                    self.btc_last_exit_time = current_time
                    self.btc_in_position = False
                else:
                    self.eth_last_exit_time = current_time
                    self.eth_in_position = False

                gain_pct = (current_price - entry_price) / entry_price
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} 💎 {int(trailing_stop_pct*100)}% ({gain_pct*100:.1f}%)")

            gain_pct = (current_price - entry_price) / entry_price
            return Signal("hold", reason=f"{asset_name} 💎 holding ({gain_pct*100:.1f}%)")

        # ENTRY LOGIC
        if not in_position and portfolio.quantity == 0:
            # Cooldown check
            if last_exit_time and cooldown_hours > 0:
                hours_since_exit = (current_time - last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason=f"{asset_name} cooldown")

            # Check dip
            recent_high = max(market.prices[-self.lookback:])
            dip_pct = (recent_high - current_price) / recent_high

            if dip_pct >= dip_threshold:
                # Calculate position size (55% of AVAILABLE cash)
                # This allows both BTC and ETH to have positions simultaneously!
                available_cash = portfolio.cash
                position_value = available_cash * self.position_size_pct
                quantity = position_value / current_price

                # Enter position
                if self.is_btc:
                    self.btc_in_position = True
                    self.btc_entry_price = current_price
                    self.btc_highest_price = current_price
                else:
                    self.eth_in_position = True
                    self.eth_entry_price = current_price
                    self.eth_highest_price = current_price

                return Signal("buy", size=quantity,
                            reason=f"{asset_name} 💎 {dip_pct*100:.1f}% dip")

        return Signal("hold", reason=f"{asset_name} 💎 waiting")


register_strategy("dual_asset_champion", DualAssetChampion)
