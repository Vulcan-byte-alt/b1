#!/usr/bin/env python3
"""
PURE HODL - Testing the Theoretical Maximum
============================================

What if we just buy on day 1 and NEVER sell?

BTC Jan-Jun 2024: $42k → $61k = +45% theoretical max
ETH Jan-Jun 2024: $2.2k → $3.5k = +59% theoretical max

Combined theoretical: ~+52%

This will show us how close we can get to perfect!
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


class PureHODL(BaseStrategy):
    """
    Buy and hold - NO STOPS, NO EXITS!

    This is the theoretical maximum.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.bought = False

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Buy on first candle and NEVER sell."""

        # Buy as soon as possible
        if not self.bought and portfolio.cash > 100:
            current_price = market.current_price
            # Use ALL cash (55% max per rules)
            size = (portfolio.cash * 0.55) / current_price
            return Signal("buy", size=size, reason="HODL entry")

        # Never sell!
        return Signal("hold", reason="HODL forever!")

    def on_trade(self, signal: Signal, execution_price: float, execution_size: float, timestamp: datetime) -> None:
        """Track state."""
        if signal.action == "buy":
            self.bought = True


# Register
register_strategy("pure_hodl", lambda cfg, ex: PureHODL(cfg, ex))
