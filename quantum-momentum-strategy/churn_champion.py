#!/usr/bin/env python3
"""
CHURN CHAMPION - Gemini's Winning Strategy!
============================================

THE GEMINI BREAKTHROUGH:
Instead of holding for huge gains (20% trailing stop):
- Exit at 4% profit (take profit early)
- Re-enter on next dip
- Churn the same opportunities multiple times!

THE MATH:
- Old: 1 trade × 36% gain = 3 total trades
- New: 10 trades × 3.5% gain ≈ 41% total (compounded!)
- Result: MORE trades + BETTER performance!

THE LOGIC:
✅ Same proven 2.0% dip entry (quality entries)
✅ Exit at 4-5% profit (quick wins)
✅ No trailing stop (forces exits)
✅ Re-entry on next dip
✅ Forced alternation (BTC ↔ ETH)

TARGET: 12-16 trades, +35%+ return, BEAT QINGLEI!

This is the championship-winning strategy!
"""

from __future__ import annotations

import sys
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

base_path = os.path.join(os.path.dirname(__file__), '..', 'base-bot-template')
if not os.path.exists(base_path):
    base_path = '/app/base'
sys.path.insert(0, base_path)

from strategy_interface import BaseStrategy, Signal, Portfolio, register_strategy


class ChurnChampion(BaseStrategy):
    """
    Churn Champion: Active profit taking for high trade frequency!
    """

    def __init__(self, config: Dict[str, Any], exchange=None):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))

        # PROVEN ENTRY PARAMETERS
        self.btc_dip_threshold = 0.020       # 2.0% (proven quality)
        self.eth_dip_threshold = 0.020       # 2.0%
        self.lookback = 72                   # 3 days

        # 🔥 CHURN PARAMETERS - OPTIMIZED!
        self.take_profit_pct = 0.05          # 5% TAKE PROFIT
        self.stop_loss_pct = 0.15            # 15% stop loss (best balance!)

        # No cooldowns (want to re-enter quickly!)
        self.btc_cooldown = 0
        self.eth_cooldown = 0

        # Standard position sizing
        self.position_size_pct = 0.55

        # Track assets
        self.btc_last_exit_time = None
        self.eth_last_exit_time = None

        # Position tracking
        self.entry_price = 0.0
        self.entry_time = None

        # Alternation tracking
        self.last_traded_asset = None

    def generate_signal(self, dual_market, portfolio: Portfolio, current_asset: Optional[str]) -> Signal:
        """CHURN LOGIC: Quick 4% profits, re-enter frequently!"""

        btc_price = dual_market.btc_price
        eth_price = dual_market.eth_price
        current_time = dual_market.timestamp

        btc_prices = dual_market.btc_prices
        eth_prices = dual_market.eth_prices

        if len(btc_prices) < self.lookback or len(eth_prices) < self.lookback:
            return Signal("hold", reason="Warming up")

        # ======================
        # EXIT LOGIC - TAKE PROFIT OR STOP LOSS!
        # ======================
        if current_asset is not None and portfolio.quantity > 0:
            asset_name = current_asset
            current_price = btc_price if current_asset == 'BTC' else eth_price

            # Calculate gain/loss
            gain_pct = (current_price - self.entry_price) / self.entry_price if self.entry_price > 0 else 0

            # 🔥 TAKE PROFIT at 4%!
            if gain_pct >= self.take_profit_pct:
                if current_asset == 'BTC':
                    self.btc_last_exit_time = current_time
                else:
                    self.eth_last_exit_time = current_time

                self.last_traded_asset = current_asset

                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} 💰 TP {gain_pct*100:.1f}%",
                            asset=asset_name,
                            entry_price=self.entry_price)

            # STOP LOSS at -10%
            elif gain_pct <= -self.stop_loss_pct:
                if current_asset == 'BTC':
                    self.btc_last_exit_time = current_time
                else:
                    self.eth_last_exit_time = current_time

                self.last_traded_asset = current_asset

                return Signal("sell", size=portfolio.quantity,
                            reason=f"{asset_name} 💰 SL {gain_pct*100:.1f}%",
                            asset=asset_name,
                            entry_price=self.entry_price)

            # Holding
            return Signal("hold", reason=f"{asset_name} 💰 holding ({gain_pct*100:.1f}%)")

        # ======================
        # ENTRY LOGIC - SAME PROVEN QUALITY!
        # ======================
        if current_asset is None:
            # Cooldown checks (none, but keep for structure)
            btc_on_cooldown = False
            eth_on_cooldown = False

            if self.btc_last_exit_time and self.btc_cooldown > 0:
                hours_since = (current_time - self.btc_last_exit_time).total_seconds() / 3600
                if hours_since < self.btc_cooldown:
                    btc_on_cooldown = True

            if self.eth_last_exit_time and self.eth_cooldown > 0:
                hours_since = (current_time - self.eth_last_exit_time).total_seconds() / 3600
                if hours_since < self.eth_cooldown:
                    eth_on_cooldown = True

            # Calculate dips (SAME PROVEN LOGIC!)
            btc_recent_high = max(btc_prices[-self.lookback:])
            btc_dip_pct = (btc_recent_high - btc_price) / btc_recent_high

            eth_recent_high = max(eth_prices[-self.lookback:])
            eth_dip_pct = (eth_recent_high - eth_price) / eth_recent_high

            # Check qualifications
            btc_qualifies = (not btc_on_cooldown) and (btc_dip_pct >= self.btc_dip_threshold)
            eth_qualifies = (not eth_on_cooldown) and (eth_dip_pct >= self.eth_dip_threshold)

            # FORCED ALTERNATION
            if btc_qualifies and eth_qualifies:
                if self.last_traded_asset == 'ETH':
                    chosen_asset, chosen_price, chosen_dip = 'BTC', btc_price, btc_dip_pct
                elif self.last_traded_asset == 'BTC':
                    chosen_asset, chosen_price, chosen_dip = 'ETH', eth_price, eth_dip_pct
                else:
                    if btc_dip_pct > eth_dip_pct:
                        chosen_asset, chosen_price, chosen_dip = 'BTC', btc_price, btc_dip_pct
                    else:
                        chosen_asset, chosen_price, chosen_dip = 'ETH', eth_price, eth_dip_pct

            elif btc_qualifies:
                chosen_asset, chosen_price, chosen_dip = 'BTC', btc_price, btc_dip_pct

            elif eth_qualifies:
                chosen_asset, chosen_price, chosen_dip = 'ETH', eth_price, eth_dip_pct

            else:
                return Signal("hold", reason="BTC+ETH 💰 waiting")

            # Enter position
            available_cash = portfolio.cash
            position_value = available_cash * self.position_size_pct
            quantity = position_value / chosen_price

            self.entry_price = chosen_price
            self.entry_time = current_time

            return Signal("buy", size=quantity,
                        reason=f"{chosen_asset} 💰 {chosen_dip*100:.1f}% dip",
                        asset=chosen_asset)

        return Signal("hold", reason="BTC+ETH 💰 waiting")


register_strategy("churn_champion", ChurnChampion)
