#!/usr/bin/env python3
"""
QUANTUM MOMENTUM BOT - Startup Script
======================================

Entry point for the championship-level Quantum Momentum trading bot.

This bot implements a sophisticated multi-indicator momentum strategy
optimized for the Jan-Jun 2024 contest period.

Usage:
    python startup.py [config_path]

Author: Championship Submission
Date: November 2025
"""

from __future__ import annotations

import sys
import os

# Import base infrastructure from base-bot-template
base_path = os.path.join(os.path.dirname(__file__), '..', 'base-bot-template')
if not os.path.exists(base_path):
    base_path = '/app/base'

sys.path.insert(0, base_path)

# Import our strategies (this registers them)
import quantum_momentum_strategy
import simple_trend_strategy  # SIMPLE TREND RIDER

# Import base bot infrastructure
from universal_bot import UniversalBot


def main() -> None:
    """
    Main entry point for Quantum Momentum Bot.

    Initializes the universal bot with quantum_momentum strategy and starts trading.
    """
    config_path = sys.argv[1] if len(sys.argv) > 1 else None

    # Create bot instance
    bot = UniversalBot(config_path)

    # Print championship banner
    print("=" * 70)
    print("🏆  QUANTUM MOMENTUM TRADING BOT - CHAMPIONSHIP EDITION  🏆")
    print("=" * 70)
    print(f"Bot ID:          {bot.config.bot_instance_id}")
    print(f"User ID:         {bot.config.user_id}")
    print(f"Strategy:        {bot.config.strategy.upper()}")
    print(f"Symbol:          {bot.config.symbol}")
    print(f"Exchange:        {bot.config.exchange}")
    print(f"Starting Cash:   ${bot.config.starting_cash:,.2f}")
    print("=" * 70)
    print("Strategy Features:")
    print("  ✓ Multi-indicator scoring system (70+ threshold)")
    print("  ✓ Dynamic position sizing (20-55% allocation)")
    print("  ✓ 3-tier profit taking (4%, 8%, trailing)")
    print("  ✓ ATR-based adaptive stops")
    print("  ✓ Asset-specific optimization (BTC/ETH)")
    print("  ✓ Drawdown protection at -20%")
    print("=" * 70)
    print("Target Performance: +40-45% return, <30% drawdown")
    print("=" * 70)
    print()

    # Start the bot
    bot.run()


if __name__ == "__main__":
    main()
