#!/usr/bin/env python3
"""
RAPID FIRE - Ultra High-Frequency Strategy for 1st Place
=========================================================

KEY INSIGHT: Leader holds positions for ~2.6 days per trade.
We hold for 19+ days. We need 7x faster turnover!

SOLUTION:
- Tight profit targets (5-8%) - Take profits FAST
- Tighter stops (10% vs 18%) - Cut losses FAST
- Short cooldowns (4hr) - Re-enter FAST

TARGET: 60-70 trades in 6 months = Beat 1st place!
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


class RapidFire(BaseStrategy):
    """
    Ultra high-frequency strategy: Trade fast, exit fast, repeat.

    GOAL: 60-70 trades with quick 2-3 day holding periods.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Asset detection
        self.is_btc = True

        # RAPID ENTRY (Low threshold = more entries)
        self.btc_dip_threshold = 0.012      # 1.2%
        self.eth_dip_threshold = 0.010      # 1.0%
        self.lookback = 2 * 24              # 2 days

        # RAPID EXIT (Tight stops + profit targets)
        self.btc_profit_target = 0.06       # 6% profit target
        self.btc_stop_loss = 0.10           # 10% stop (vs 18%)

        self.eth_profit_target = 0.05       # 5% profit target
        self.eth_stop_loss = 0.08           # 8% stop (vs 15%)

        # RAPID RE-ENTRY
        self.cooldown_hours = 4             # 4 hours only!

        # POSITION SIZING
        self.position_size_pct = 0.60       # 60% (max allowed)

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.highest_price = 0.0
        self.last_exit_time = None

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """RAPID FIRE: Quick entries, quick exits, high frequency."""

        current_price = market.current_price
        current_time = market.timestamp

        # Detect asset
        self._detect_asset(current_price)

        # Get asset-specific parameters
        if self.is_btc:
            dip_threshold = self.btc_dip_threshold
            profit_target = self.btc_profit_target
            stop_loss = self.btc_stop_loss
            asset_name = "BTC"
        else:
            dip_threshold = self.eth_dip_threshold
            profit_target = self.eth_profit_target
            stop_loss = self.eth_stop_loss
            asset_name = "ETH"

        # Warmup
        if len(market.prices) < self.lookback:
            return Signal("hold", reason="Warming up")

        # EXIT LOGIC - FAST exits for high turnover
        if self.in_position and portfolio.quantity > 0:
            gain_pct = (current_price - self.entry_price) / self.entry_price

            # Exit 1: PROFIT TARGET (Take profits fast!)
            if gain_pct >= profit_target:
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} PROFIT TARGET +{gain_pct*100:.1f}%")

            # Exit 2: STOP LOSS (Cut losses fast!)
            if gain_pct <= -stop_loss:
                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} STOP LOSS {gain_pct*100:.1f}%")

            # Exit 3: TRAILING STOP (Let some winners run a bit)
            if current_price > self.highest_price:
                self.highest_price = current_price

            # Only trail after +3% gain
            if gain_pct > 0.03:
                trail_stop = self.highest_price * (1 - stop_loss)
                if current_price <= trail_stop:
                    return Signal("sell", size=portfolio.quantity,
                                reason=f"{asset_name} TRAIL {gain_pct*100:.1f}%")

        # ENTRY LOGIC - AGGRESSIVE entries
        if not self.in_position:
            # SHORT cooldown
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < self.cooldown_hours:
                    return Signal("hold", reason="4hr cooldown")

            # Low threshold = more dips captured
            recent_high = max(market.prices[-self.lookback:])
            dip_pct = (recent_high - current_price) / recent_high

            if dip_pct >= dip_threshold:
                size = (portfolio.cash * self.position_size_pct) / current_price

                if size > 0:
                    return Signal("buy", size=size,
                                reason=f"{asset_name} RAPID ENTRY {dip_pct*100:.1f}%")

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
register_strategy("rapid_fire", lambda cfg, ex: RapidFire(cfg, ex))
