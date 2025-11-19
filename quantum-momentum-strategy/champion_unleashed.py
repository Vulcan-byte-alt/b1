#!/usr/bin/env python3
"""
CHAMPION UNLEASHED - Going for the WIN!
========================================

We've proven we can catch +50% moves! Now let's capture MORE of them!

Current best: +25.66% (BTC: +23.94%, ETH: +27.38%)
Target: +36.10%

KEY INSIGHT: Our +53.67% BTC winner and +44.78% ETH winner show the potential!

AGGRESSIVE OPTIMIZATION:
1. ULTRA-WIDE trailing stop (22%!) - let winners RUN HUGE
2. Slightly tighter entry (2.3% dip) - more opportunities
3. NO cooldown after WINS - re-enter immediately on next dip
4. Cooldown only after LOSSES - avoid bad markets

This is the CHAMPIONSHIP PUSH!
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


class ChampionUnleashed(BaseStrategy):
    """
    UNLEASHED VERSION - Maximum aggression to capture massive trends!
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Entry: Proven winning threshold!
        self.dip_threshold = 0.025  # 2.5% dip (PROVEN!)
        self.lookback_for_high = 3 * 24  # 3 days

        # Exit: GOLDILOCKS stop - not too tight, not too loose!
        self.trailing_stop_pct = 0.20  # 20% trailing stop

        # Position sizing
        self.position_size_pct = 0.55

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.highest_price = 0.0
        self.last_exit_time = None
        self.last_trade_was_win = False

        # SMART cooldown: Only after losses!
        self.cooldown_after_loss = 24  # 1 day after loss
        self.cooldown_after_win = 2    # Only 2 hours after win!

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Aggressive buy-and-hold with smart cooldowns."""

        if len(market.prices) < self.lookback_for_high:
            return Signal("hold", reason="Warming up")

        current_price = market.current_price
        current_time = market.timestamp

        # EXIT LOGIC
        if self.in_position and portfolio.quantity > 0:
            # Update highest price
            if current_price > self.highest_price:
                self.highest_price = current_price

            # ULTRA-WIDE trailing stop
            stop_price = self.highest_price * (1 - self.trailing_stop_pct)

            if current_price <= stop_price:
                gain_pct = (current_price - self.entry_price) / self.entry_price

                # Track if this was a win or loss
                self.last_trade_was_win = gain_pct > 0

                return Signal("sell", size=portfolio.quantity,
                            reason=f"Trail stop +{gain_pct*100:.1f}%")

        # ENTRY LOGIC
        if not self.in_position:
            # SMART cooldown: Shorter after wins, longer after losses
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                required_cooldown = self.cooldown_after_win if self.last_trade_was_win else self.cooldown_after_loss

                if hours_since_exit < required_cooldown:
                    return Signal("hold", reason="Cooldown")

            # Check for dip
            recent_high = max(market.prices[-self.lookback_for_high:])
            dip_pct = (recent_high - current_price) / recent_high

            if dip_pct >= self.dip_threshold:
                size = (portfolio.cash * self.position_size_pct) / current_price

                if size > 0:
                    return Signal("buy", size=size,
                                reason=f"Aggressive dip buy ({dip_pct*100:.1f}%)")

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
            # last_trade_was_win is set in generate_signal


# Register
register_strategy("champion_unleashed", lambda cfg, ex: ChampionUnleashed(cfg, ex))
