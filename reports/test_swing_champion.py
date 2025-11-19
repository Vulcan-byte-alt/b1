#!/usr/bin/env python3
"""Quick test of Swing Champion using existing CSV files"""

import sys
import os
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'base-bot-template'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'quantum-momentum-strategy'))

from swing_champion import SwingChampion
from backtest_runner import BacktestEngine

# Load CSV files
print("\nLoading CSV data...")
btc_data = pd.read_csv("BTC_USD_hourly_jan_jun_2024.csv", header=[0,1], index_col=0, parse_dates=True)
eth_data = pd.read_csv("ETH_USD_hourly_jan_jun_2024.csv", header=[0,1], index_col=0, parse_dates=True)

# Flatten multi-level columns
btc_data.columns = [col[0] for col in btc_data.columns]
eth_data.columns = [col[0] for col in eth_data.columns]

print(f"BTC: {len(btc_data)} candles")
print(f"ETH: {len(eth_data)} candles")

class MockExchange:
    name = "backtest"

# Test BTC
print("\n" + "="*70)
print("TESTING BTC-USD WITH SWING CHAMPION STRATEGY")
print("="*70)

btc_engine = BacktestEngine(starting_cash=10000.0)
btc_strategy = SwingChampion({"starting_cash": 10000.0}, MockExchange())
btc_results = btc_engine.run_backtest("BTC-USD", btc_data, btc_strategy)

# Test ETH
print("\n" + "="*70)
print("TESTING ETH-USD WITH SWING CHAMPION STRATEGY")
print("="*70)

eth_engine = BacktestEngine(starting_cash=10000.0)
eth_strategy = SwingChampion({"starting_cash": 10000.0}, MockExchange())
eth_results = eth_engine.run_backtest("ETH-USD", eth_data, eth_strategy)

# Combined results
print("\n" + "="*70)
print("COMBINED RESULTS")
print("="*70)

total_start = 20000.0
total_final = btc_results['final_value'] + eth_results['final_value']
total_pnl = total_final - total_start
total_return = (total_pnl / total_start) * 100

print(f"\n💰 PERFORMANCE SUMMARY")
print(f"   Total Starting Capital:  ${total_start:>12,.2f}")
print(f"   Total Final Value:       ${total_final:>12,.2f}")
print(f"   Total P&L:               ${total_pnl:>12,.2f}")
print(f"   📊 COMBINED RETURN:       {total_return:>11.2f}%")

total_trades = btc_results['total_trades'] + eth_results['total_trades']
total_wins = btc_results['winning_trades'] + eth_results['winning_trades']
total_losses = btc_results['losing_trades'] + eth_results['losing_trades']
combined_win_rate = (total_wins / (total_wins + total_losses) * 100) if (total_wins + total_losses) > 0 else 0

print(f"   Total Trades:            {total_trades:>12}")
print(f"   Win Rate:                {combined_win_rate:>11.1f}%")

max_dd = max(btc_results['max_drawdown_pct'], eth_results['max_drawdown_pct'])
print(f"   Max Drawdown:            {max_dd:>11.2f}%")

print(f"\n🏆 LEADERBOARD COMPARISON")
print(f"   Current Leader:          +36.10% (Qinglei W - 68 trades)")
print(f"   2nd Place:               +26.70% (Edudzi A)")
print(f"   Our Previous Best:       +27.23% (14 trades)")
print(f"   📊 NEW PERFORMANCE:       {total_return:+.2f}% ({total_trades} trades)")

if total_return > 36.10:
    print(f"\n   🏆🏆🏆 WE BEAT THE LEADER BY {total_return-36.10:.2f} POINTS! 🏆🏆🏆")
elif total_return > 27.23:
    print(f"\n   📈 IMPROVEMENT: +{total_return-27.23:.2f} points!")
    print(f"   📊 Trade Frequency: {total_trades} vs 14 ({total_trades/14:.1f}x increase)")

print("\n" + "="*70)
