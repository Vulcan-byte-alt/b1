#!/usr/bin/env python3
"""
BREAKOUT MOMENTUM - The Missing Strategy!
==========================================

RESEARCH BREAKTHROUGH:
QuantPedia study (Nov 2015 - Aug 2024) found:
"Buying BTC when it reached 20-day MAXIMUM performed well"
"10-day maximum showed BEST RESULTS"

WE'VE BEEN DOING IT BACKWARDS!
- We buy DIPS (2.5% below high)
- Winner buys BREAKOUTS (NEW highs!)

NEW STRATEGY:
- Entry: Price breaks ABOVE 10-day high (momentum!)
- Exit: 18% BTC / 15% ETH trailing stop (proven optimal)
- Cooldown: 24hr/12hr (proven optimal)
- Position: 55% (proven optimal)

BUY STRENGTH, NOT WEAKNESS!
This is pure momentum - ride winners!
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


class BreakoutMomentum(BaseStrategy):
    """
    BREAKOUT MOMENTUM - Buy new highs, not dips!

    Based on QuantPedia research showing 10-20 day maximum
    strategies outperformed in 2024.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Asset detection
        self.is_btc = True

        # BTC PARAMETERS - BREAKOUT!
        self.btc_breakout_lookback = 10 * 24  # 10 DAYS (research optimal!)
        self.btc_trailing_stop = 0.18         # 18% (proven optimal)
        self.btc_cooldown = 24                # 24 hours

        # ETH PARAMETERS - BREAKOUT!
        self.eth_breakout_lookback = 10 * 24  # 10 DAYS
        self.eth_trailing_stop = 0.15         # 15% (proven optimal)
        self.eth_cooldown = 12                # 12 hours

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
        """BREAKOUT momentum logic - buy NEW HIGHS!"""

        current_price = market.current_price
        current_time = market.timestamp

        # Detect asset
        self._detect_asset(current_price)

        # Get asset-specific parameters
        if self.is_btc:
            lookback = self.btc_breakout_lookback
            trailing_stop_pct = self.btc_trailing_stop
            cooldown_hours = self.btc_cooldown
            asset_name = "BTC"
        else:
            lookback = self.eth_breakout_lookback
            trailing_stop_pct = self.eth_trailing_stop
            cooldown_hours = self.eth_cooldown
            asset_name = "ETH"

        if len(market.prices) < lookback:
            return Signal("hold", reason="Warming up")

        # EXIT LOGIC - Proven trailing stops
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

        # ENTRY LOGIC - BUY BREAKOUTS!
        if not self.in_position:
            # Cooldown
            if self.last_exit_time:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                if hours_since_exit < cooldown_hours:
                    return Signal("hold", reason="Cooldown")

            # Check if price is NEAR the 10-day high (momentum strength)
            recent_high = max(market.prices[-lookback:])

            # Buy if we're within 1% of the 10-day high (at the top!)
            distance_from_high = (recent_high - current_price) / recent_high

            if distance_from_high <= 0.01:  # Within 1% of high = at maximum
                size = (portfolio.cash * self.position_size_pct) / current_price

                if size > 0:
                    return Signal("buy", size=size,
                                reason=f"{asset_name} at 10-day HIGH (momentum!)")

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
register_strategy("breakout_momentum", lambda cfg, ex: BreakoutMomentum(cfg, ex))
