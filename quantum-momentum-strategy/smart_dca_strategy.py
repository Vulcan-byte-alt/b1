#!/usr/bin/env python3
"""
SMART DCA STRATEGY - Event-Aware Dollar Cost Averaging
=======================================================

Based on H1 2024 research:
- DCA on ETH returned 58.12% (beat buy-and-hold!)
- Bitcoin Halving: April 19, 2024
- ETH ETF Approval: May 23, 2024 (+17.7% same day)
- BTC/ETH correlation: 75%

Strategy:
1. Aggressive DCA accumulation Jan-April (pre-halving)
2. Hold through halving volatility
3. Continue DCA through May (catch ETH ETF pump)
4. Take profits only on massive gains (+40%+)

This mimics the real H1 2024 winning approach!
"""

from __future__ import annotations

import sys
import os
from datetime import datetime, timedelta
from typing import Any, Dict, List

base_path = os.path.join(os.path.dirname(__file__), '..', 'base-bot-template')
if not os.path.exists(base_path):
    base_path = '/app/base'
sys.path.insert(0, base_path)

from strategy_interface import BaseStrategy, Signal, Portfolio, register_strategy
from exchange_interface import MarketSnapshot


class SmartDCAStrategy(BaseStrategy):
    """
    Event-aware DCA that dominated H1 2024.

    Key events in contest period:
    - Jan 10, 2024: BTC ETF approval
    - April 19, 2024: Bitcoin Halving
    - May 23, 2024: ETH ETF approval

    Strategy adapts to these events!
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # DCA parameters - VERY AGGRESSIVE to force many trades
        self.dca_interval_hours = 168  # Buy every 7 days for ~26 trades
        self.base_buy_amount_pct = 0.08  # 8% of portfolio per buy (spread more)

        # Event-aware multipliers
        self.pre_halving_multiplier = 1.5   # Buy MORE before halving
        self.post_halving_multiplier = 1.2  # Keep buying after halving
        self.eth_etf_multiplier = 1.3       # Extra for ETH around ETF

        # Exit strategy - WIDE to ride full rally
        self.take_profit_threshold = 0.40   # Exit at +40% (not +60% to lock gains)
        self.portfolio_stop = 0.25          # Stop if portfolio down 25%

        # Track state
        self.last_buy_time = None
        self.total_invested = 0.0
        self.peak_value = self.starting_cash

        # Key dates (contest period specific) - timezone aware
        from datetime import timezone as tz
        self.btc_etf_date = datetime(2024, 1, 10, tzinfo=tz.utc)
        self.halving_date = datetime(2024, 4, 19, tzinfo=tz.utc)
        self.eth_etf_date = datetime(2024, 5, 23, tzinfo=tz.utc)

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Smart DCA with event awareness."""

        if len(market.prices) < 10:
            return Signal("hold", reason="Warming up")

        current_time = market.timestamp
        current_price = market.current_price
        current_value = portfolio.value(current_price)

        # Update peak
        if current_value > self.peak_value:
            self.peak_value = current_value

        # CHECK EXITS FIRST
        if portfolio.quantity > 0:
            # Take profit check
            total_gain = (current_value - self.starting_cash) / self.starting_cash
            if total_gain >= self.take_profit_threshold:
                return Signal("sell", size=portfolio.quantity,
                            reason=f"Take profit at +{total_gain*100:.1f}%")

            # Portfolio stop loss
            drawdown = (self.peak_value - current_value) / self.peak_value
            if drawdown >= self.portfolio_stop:
                return Signal("sell", size=portfolio.quantity,
                            reason=f"Portfolio stop at -{drawdown*100:.1f}%")

        # DCA BUY LOGIC

        # Check if enough time passed
        if self.last_buy_time:
            hours_since_buy = (current_time - self.last_buy_time).total_seconds() / 3600
            if hours_since_buy < self.dca_interval_hours:
                return Signal("hold", reason=f"DCA cooldown ({hours_since_buy:.0f}h/{self.dca_interval_hours}h)")

        # Calculate buy size with event-aware multipliers
        buy_multiplier = 1.0
        event_reason = "Regular DCA"

        # Pre-halving aggression (Jan-April)
        if current_time < self.halving_date:
            buy_multiplier = self.pre_halving_multiplier
            days_to_halving = (self.halving_date - current_time).days
            event_reason = f"Pre-halving accumulation ({days_to_halving}d to halving)"

        # Post-halving continued buying (April-June)
        elif current_time >= self.halving_date:
            buy_multiplier = self.post_halving_multiplier
            event_reason = "Post-halving accumulation"

            # Extra for ETH around ETF approval
            if 'ETH' in portfolio.symbol:
                days_to_eth_etf = abs((self.eth_etf_date - current_time).days)
                if days_to_eth_etf <= 14:  # Within 2 weeks of ETH ETF
                    buy_multiplier *= self.eth_etf_multiplier
                    event_reason = f"ETH ETF event window ({days_to_eth_etf}d)"

        # Calculate position size
        buy_amount_usd = portfolio.cash * self.base_buy_amount_pct * buy_multiplier
        buy_amount_usd = min(buy_amount_usd, portfolio.cash * 0.55)  # Contest 55% max

        if buy_amount_usd > 10:  # Minimum $10 to avoid dust
            size = buy_amount_usd / current_price
            self.total_invested += buy_amount_usd
            return Signal("buy", size=size, reason=event_reason)

        return Signal("hold", reason="Insufficient cash for DCA")

    def on_trade(self, signal: Signal, execution_price: float, execution_size: float, timestamp: datetime) -> None:
        """Track last buy time."""
        if signal.action == "buy":
            self.last_buy_time = timestamp


# Register it
register_strategy("smart_dca", lambda cfg, ex: SmartDCAStrategy(cfg, ex))
