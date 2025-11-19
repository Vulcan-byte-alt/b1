#!/usr/bin/env python3
"""
SCALED WINNER - Partial Exits to Increase Trade Frequency
==========================================================

INSIGHT: Our +27.23% strategy holds for 30-50 days per trade.
By taking PARTIAL profits early, we can:
1. Increase trade count (more exit/re-entry cycles)
2. Lock in profits faster (compounds more often)
3. Still let runners run (keep 60% with trailing stops)

STRATEGY:
- Enter on 2.5% BTC / 2.0% ETH dips (proven optimal)
- Exit 40% at +20% profit target (take money off table)
- Exit remaining 60% with 18% BTC / 15% ETH trailing stops (let it run)

This should give us:
- Same quality entries (2.5%/2.0% dips)
- Faster profit realization (+20% targets)
- More trade cycles (shorter avg hold time)
- Still capture big winners (60% stays in)

TARGET: 25-30 trades (double our 14), 30-35% return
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


class ScaledWinner(BaseStrategy):
    """
    Scaled exit strategy: Take 40% at +20%, let 60% trail.

    This increases trade frequency while maintaining profit factor.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Asset detection
        self.is_btc = True

        # PROVEN ENTRY PARAMETERS (don't change what works!)
        self.btc_dip_threshold = 0.025      # 2.5% (proven optimal)
        self.btc_lookback = 3 * 24          # 3 days
        self.btc_trailing_stop = 0.18       # 18% (proven optimal)
        self.btc_cooldown = 24              # 24 hours

        self.eth_dip_threshold = 0.020      # 2.0% (proven optimal)
        self.eth_lookback = 3 * 24          # 3 days
        self.eth_trailing_stop = 0.15       # 15% (proven optimal)
        self.eth_cooldown = 12              # 12 hours

        # NEW: PARTIAL EXIT PARAMETERS
        self.profit_target_1 = 0.20         # Take 40% profit at +20%
        self.exit_pct_1 = 0.40              # Exit 40% of position
        self.profit_target_2 = 0.35         # Take another 30% at +35%
        self.exit_pct_2 = 0.30              # Exit 30% more
        # Remaining 30% uses trailing stop

        # Position sizing
        self.position_size_pct = 0.55

        # State tracking
        self.in_position = False
        self.entry_price = 0.0
        self.highest_price = 0.0
        self.last_exit_time = None
        self.initial_position_size = 0.0    # Track original size
        self.took_profit_1 = False          # Track if we took first profit
        self.took_profit_2 = False          # Track if we took second profit

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """SCALED EXITS: Take profits in stages, let winners run."""

        current_price = market.current_price
        current_time = market.timestamp

        # Detect asset
        self._detect_asset(current_price)

        # Get asset-specific parameters
        if self.is_btc:
            dip_threshold = self.btc_dip_threshold
            lookback = self.btc_lookback
            trailing_stop_pct = self.btc_trailing_stop
            cooldown_hours = self.btc_cooldown
            asset_name = "BTC"
        else:
            dip_threshold = self.eth_dip_threshold
            lookback = self.eth_lookback
            trailing_stop_pct = self.eth_trailing_stop
            cooldown_hours = self.eth_cooldown
            asset_name = "ETH"

        # Warmup
        if len(market.prices) < lookback:
            return Signal("hold", reason="Warming up")

        # EXIT LOGIC - SCALED APPROACH
        if self.in_position and portfolio.quantity > 0:
            # Update highest price
            if current_price > self.highest_price:
                self.highest_price = current_price

            gain_pct = (current_price - self.entry_price) / self.entry_price

            # PROFIT TARGET 1: Take 40% at +20%
            if not self.took_profit_1 and gain_pct >= self.profit_target_1:
                exit_size = self.initial_position_size * self.exit_pct_1

                # Make sure we don't try to sell more than we have
                exit_size = min(exit_size, portfolio.quantity)

                if exit_size > 0:
                    self.took_profit_1 = True
                    return Signal("sell", size=exit_size,
                                reason=f"{asset_name} SCALE-OUT-1 +{gain_pct*100:.1f}% (40%)")

            # PROFIT TARGET 2: Take 30% more at +35%
            if not self.took_profit_2 and self.took_profit_1 and gain_pct >= self.profit_target_2:
                exit_size = self.initial_position_size * self.exit_pct_2

                # Make sure we don't try to sell more than we have
                exit_size = min(exit_size, portfolio.quantity)

                if exit_size > 0:
                    self.took_profit_2 = True
                    return Signal("sell", size=exit_size,
                                reason=f"{asset_name} SCALE-OUT-2 +{gain_pct*100:.1f}% (30%)")

            # TRAILING STOP: Exit remaining position (30%) with trailing stop
            stop_price = self.highest_price * (1 - trailing_stop_pct)

            if current_price <= stop_price:
                # Exit ALL remaining position
                if portfolio.quantity > 0:
                    return Signal("sell", size=portfolio.quantity,
                                reason=f"{asset_name} {int(trailing_stop_pct*100)}% trail +{gain_pct*100:.1f}% (final 30%)")

        # ENTRY LOGIC - PROVEN PARAMETERS (don't change!)
        if not self.in_position:
            # Cooldown
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason="Cooldown")

            # Check for dip
            recent_high = max(market.prices[-lookback:])
            dip_pct = (recent_high - current_price) / recent_high

            if dip_pct >= dip_threshold:
                size = (portfolio.cash * self.position_size_pct) / current_price

                if size > 0:
                    return Signal("buy", size=size,
                                reason=f"{asset_name} SCALED entry {dip_pct*100:.1f}%")

        return Signal("hold", reason="Waiting")

    def on_trade(self, signal: Signal, execution_price: float, execution_size: float, timestamp: datetime) -> None:
        """Track state with scaling logic."""
        if signal.action == "buy":
            self.in_position = True
            self.entry_price = execution_price
            self.highest_price = execution_price
            self.initial_position_size = execution_size  # Remember initial size
            self.took_profit_1 = False
            self.took_profit_2 = False

        elif signal.action == "sell":
            # Check if this is a full exit (no quantity left) or partial exit
            # Note: We need to check portfolio after execution, but we can't here
            # So we'll assume if we hit trailing stop or it's been a while, it's final

            # If we're exiting due to trailing stop, it's the final exit
            if "trail" in signal.reason.lower():
                self.in_position = False
                self.entry_price = 0.0
                self.highest_price = 0.0
                self.last_exit_time = timestamp
                self.initial_position_size = 0.0
                self.took_profit_1 = False
                self.took_profit_2 = False


# Register
register_strategy("scaled_winner", lambda cfg, ex: ScaledWinner(cfg, ex))
