#!/usr/bin/env python3
"""
ULTIMATE RESEARCH - Every Optimization Technique Combined!
===========================================================

RESEARCH IMPLEMENTED:

1. KELLY CRITERION POSITION SIZING
   - Dynamic sizing based on win rate & profit factor
   - Use 1/2 Kelly (not full Kelly!)
   - Max 60% per position for safety

2. PYRAMIDING / SCALE-IN
   - Start with 40% position
   - Add 20% more if trade moves +5% in our favor
   - Compound into winners!

3. ATR-BASED TRAILING STOPS
   - BTC: 2.5x ATR (smoother trends)
   - ETH: 2.0x ATR (more volatile)
   - Dynamic, not fixed percentages!

4. AGGRESSIVE RE-ENTRY
   - 0 hour cooldown after WINS
   - 48 hour cooldown after LOSSES
   - Maximize compound opportunities!

5. SCALE-OUT
   - Take 1/3 profit at +15%
   - Let rest run with trailing stop
   - Lock in gains while capturing big moves!

This combines EVERYTHING we learned!
Target: +30-35% to challenge the leader!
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


class UltimateResearch(BaseStrategy):
    """
    The ULTIMATE strategy with ALL research optimizations!

    This is our best shot at beating +36.10%!
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # Asset detection
        self.is_btc = True

        # Entry parameters (asset-specific)
        self.btc_dip_threshold = 0.025  # 2.5%
        self.eth_dip_threshold = 0.020  # 2.0%
        self.lookback_for_high = 3 * 24

        # ATR parameters for dynamic stops
        self.atr_period = 14
        self.btc_atr_multiplier = 2.5  # BTC: wider stops for smooth trends
        self.eth_atr_multiplier = 2.0  # ETH: tighter for volatility

        # PYRAMIDING: Scale-in parameters
        self.initial_position_pct = 0.40  # Start with 40%
        self.pyramid_add_pct = 0.20       # Add 20% more
        self.pyramid_trigger = 0.05       # When trade is +5% in profit

        # SCALE-OUT parameters
        self.partial_exit_pct = 0.33      # Take 1/3 profit
        self.partial_exit_trigger = 0.15  # At +15% gain

        # Position sizing (will be dynamic based on Kelly)
        self.base_position_pct = 0.55
        self.max_position_pct = 0.60      # Safety cap

        # State
        self.in_position = False
        self.entry_price = 0.0
        self.current_position_size = 0.0
        self.pyramided = False
        self.partial_exit_done = False
        self.last_exit_time = None
        self.last_trade_was_win = None

        # Performance tracking for Kelly
        self.trades_history = []
        self.wins = 0
        self.losses = 0
        self.total_wins_amount = 0.0
        self.total_losses_amount = 0.0

        # AGGRESSIVE COMPOUNDING
        self.cooldown_after_win = 0       # ZERO cooldown after wins!
        self.cooldown_after_loss = 48     # 2 days after loss

    def _calculate_atr(self, prices: List[float]) -> float:
        """Calculate Average True Range."""
        if len(prices) < self.atr_period + 1:
            return 0.0

        true_ranges = []
        for i in range(1, len(prices)):
            true_range = abs(prices[i] - prices[i-1])
            true_ranges.append(true_range)

        recent_tr = true_ranges[-self.atr_period:]
        return sum(recent_tr) / len(recent_tr) if recent_tr else 0.0

    def _get_kelly_position_size(self) -> float:
        """Calculate Kelly Criterion position size."""
        if self.wins + self.losses < 5:  # Need at least 5 trades
            return self.base_position_pct

        win_rate = self.wins / (self.wins + self.losses)

        # Avoid division by zero
        if self.losses == 0 or self.total_losses_amount == 0:
            return self.max_position_pct

        avg_win = self.total_wins_amount / self.wins if self.wins > 0 else 0
        avg_loss = abs(self.total_losses_amount / self.losses) if self.losses > 0 else 1

        if avg_loss == 0:
            return self.max_position_pct

        win_loss_ratio = avg_win / avg_loss

        # Kelly formula: W - (1-W)/R
        kelly_pct = win_rate - ((1 - win_rate) / win_loss_ratio)

        # Use HALF Kelly for safety
        half_kelly = kelly_pct / 2

        # Cap at maximum
        return min(max(half_kelly, 0.3), self.max_position_pct)

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """Ultimate research-based trading logic!"""

        current_price = market.current_price
        current_time = market.timestamp

        # Detect asset
        self._detect_asset(current_price)

        # Get asset-specific parameters
        if self.is_btc:
            dip_threshold = self.btc_dip_threshold
            atr_multiplier = self.btc_atr_multiplier
            asset_name = "BTC"
        else:
            dip_threshold = self.eth_dip_threshold
            atr_multiplier = self.eth_atr_multiplier
            asset_name = "ETH"

        if len(market.prices) < self.lookback_for_high + self.atr_period:
            return Signal("hold", reason="Warming up")

        # Calculate ATR for dynamic stops
        atr = self._calculate_atr(market.prices)

        # EXIT LOGIC
        if self.in_position and portfolio.quantity > 0:
            gain_pct = (current_price - self.entry_price) / self.entry_price

            # SCALE-OUT: Take partial profit at +15%
            if not self.partial_exit_done and gain_pct >= self.partial_exit_trigger:
                exit_size = portfolio.quantity * self.partial_exit_pct
                self.partial_exit_done = True
                return Signal("sell", size=exit_size,
                            reason=f"{asset_name} scale-out 1/3 at +{gain_pct*100:.1f}%")

            # ATR-BASED TRAILING STOP
            if atr > 0:
                stop_distance = atr * atr_multiplier
                # Calculate stop as percentage for tracking
                stop_pct = stop_distance / current_price

                # Find recent high
                recent_high = max(market.prices[-self.lookback_for_high:])
                stop_price = recent_high - stop_distance

                if current_price <= stop_price:
                    return Signal("sell", size=portfolio.quantity,
                                reason=f"{asset_name} ATR stop ({atr_multiplier}x) +{gain_pct*100:.1f}%")

        # PYRAMIDING: Add to winning position
        if self.in_position and not self.pyramided and portfolio.quantity > 0:
            gain_pct = (current_price - self.entry_price) / self.entry_price

            if gain_pct >= self.pyramid_trigger and portfolio.cash > 100:
                # Add to position!
                add_size = (portfolio.cash * self.pyramid_add_pct) / current_price
                self.pyramided = True
                return Signal("buy", size=add_size,
                            reason=f"{asset_name} PYRAMID +{gain_pct*100:.1f}% profit!")

        # ENTRY LOGIC
        if not self.in_position:
            # SMART cooldown
            if self.last_exit_time and self.last_trade_was_win is not None:
                hours_since_exit = (current_time - self.last_exit_time).total_seconds() / 3600
                required_cooldown = self.cooldown_after_win if self.last_trade_was_win else self.cooldown_after_loss

                if hours_since_exit < required_cooldown:
                    return Signal("hold", reason="Cooldown")

            # Check for dip
            recent_high = max(market.prices[-self.lookback_for_high:])
            dip_pct = (recent_high - current_price) / recent_high

            if dip_pct >= dip_threshold:
                # KELLY-BASED POSITION SIZING
                kelly_size_pct = self._get_kelly_position_size()

                # Start with initial position (40% of Kelly allocation)
                actual_pct = kelly_size_pct * self.initial_position_pct / self.base_position_pct
                size = (portfolio.cash * actual_pct) / current_price

                if size > 0:
                    return Signal("buy", size=size,
                                reason=f"{asset_name} Kelly entry ({dip_pct*100:.1f}%, size:{actual_pct*100:.0f}%)")

        return Signal("hold", reason="Waiting")

    def on_trade(self, signal: Signal, execution_price: float, execution_size: float, timestamp: datetime) -> None:
        """Track state and performance."""
        if signal.action == "buy":
            if not self.in_position:
                # New position
                self.in_position = True
                self.entry_price = execution_price
                self.current_position_size = execution_size
                self.pyramided = False
                self.partial_exit_done = False
            else:
                # Pyramiding - average up
                total_cost = (self.entry_price * self.current_position_size) + (execution_price * execution_size)
                self.current_position_size += execution_size
                self.entry_price = total_cost / self.current_position_size

        elif signal.action == "sell":
            # Calculate profit/loss for Kelly tracking
            pnl = (execution_price - self.entry_price) * execution_size

            if pnl > 0:
                self.wins += 1
                self.total_wins_amount += pnl
                self.last_trade_was_win = True
            else:
                self.losses += 1
                self.total_losses_amount += pnl
                self.last_trade_was_win = False

            # Full exit or partial?
            if execution_size >= self.current_position_size * 0.9:  # Consider it full exit
                self.in_position = False
                self.entry_price = 0.0
                self.current_position_size = 0.0
                self.last_exit_time = timestamp
            else:
                # Partial exit
                self.current_position_size -= execution_size


# Register
register_strategy("ultimate_research", lambda cfg, ex: UltimateResearch(cfg, ex))
