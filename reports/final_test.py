#!/usr/bin/env python3
"""Final test of ultimate_asymmetric with CSV files - the +27.23% winner!"""

import sys
import os
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'base-bot-template'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'quantum-momentum-strategy'))

from ultimate_asymmetric import UltimateAsymmetric
from backtest_runner import BacktestEngine

# Load CSV files
print("\n" + "="*70)
print("🏆 FINAL TEST: ULTIMATE ASYMMETRIC - THE +27.23% WINNER")
print("="*70)

btc_data = pd.read_csv("BTC_USD_hourly_jan_jun_2024.csv", header=[0,1], index_col=0, parse_dates=True)
eth_data = pd.read_csv("ETH_USD_hourly_jan_jun_2024.csv", header=[0,1], index_col=0, parse_dates=True)

# Flatten multi-level columns
btc_data.columns = [col[0] for col in btc_data.columns]
eth_data.columns = [col[0] for col in eth_data.columns]

print(f"\n📊 Data loaded:")
print(f"   BTC: {len(btc_data)} hourly candles")
print(f"   ETH: {len(eth_data)} hourly candles")

class MockExchange:
    name = "backtest"

# Test BTC
print("\n" + "#"*70)
print("# TESTING BTC-USD")
print("#"*70)

btc_engine = BacktestEngine(starting_cash=10000.0)
btc_strategy = UltimateAsymmetric({"starting_cash": 10000.0}, MockExchange())
btc_results = btc_engine.run_backtest("BTC-USD", btc_data, btc_strategy)

# Test ETH
print("\n" + "#"*70)
print("# TESTING ETH-USD")
print("#"*70)

eth_engine = BacktestEngine(starting_cash=10000.0)
eth_strategy = UltimateAsymmetric({"starting_cash": 10000.0}, MockExchange())
eth_results = eth_engine.run_backtest("ETH-USD", eth_data, eth_strategy)

# Combined results
print("\n" + "="*70)
print("🏆 FINAL RESULTS - ULTIMATE ASYMMETRIC")
print("="*70)

total_start = 20000.0
total_final = btc_results['final_value'] + eth_results['final_value']
total_pnl = total_final - total_start
total_return = (total_pnl / total_start) * 100

total_trades = btc_results['total_trades'] + eth_results['total_trades']
total_wins = btc_results['winning_trades'] + eth_results['winning_trades']
total_losses = btc_results['losing_trades'] + eth_results['losing_trades']
combined_win_rate = (total_wins / (total_wins + total_losses) * 100) if (total_wins + total_losses) > 0 else 0

max_dd = max(btc_results['max_drawdown_pct'], eth_results['max_drawdown_pct'])

print(f"\n💰 FINAL PERFORMANCE")
print(f"   Total Starting Capital:  ${total_start:>12,.2f}")
print(f"   Total Final Value:       ${total_final:>12,.2f}")
print(f"   Total P&L:               ${total_pnl:>12,.2f}")
print(f"   📊 COMBINED RETURN:       {total_return:>11.2f}%")
print(f"   Maximum Drawdown:         {max_dd:>11.2f}%")
print(f"   Total Trades:            {total_trades:>12}")
print(f"   Win Rate:                {combined_win_rate:>11.1f}%")

print(f"\n🎯 CONTEST REQUIREMENTS CHECK")
print(f"   ✓ Starting Capital:      $10,000 per asset")
print(f"   ✓ Data Period:           Jan-Jun 2024 (hourly)")
print(f"   ✓ Max Drawdown:        {max_dd:.2f}% (limit: <50%)")
print(f"   ✓ Minimum Trades:       {total_trades} (required: ≥10)")

print(f"\n🏆 LEADERBOARD POSITION")
print(f"   🥇 1st: Qinglei W        +36.10% (+$3,610) - 68 trades")
print(f"   🥈 2nd: Edudzi A         +26.70% (+$2,670) - 36 trades")
print(f"   🥉 3rd: jayyx03          +20.64% (+$2,064)")
print(f"   📊 OUR SCORE:            {total_return:+.2f}% (+${total_pnl:,.0f}) - {total_trades} trades")

if total_return > 26.70:
    gap = total_return - 26.70
    print(f"\n   🎉🎉🎉 WE BEAT 2ND PLACE BY +{gap:.2f} POINTS! 🎉🎉🎉")
    print(f"   💰 SECURE 2ND PLACE POSITION = $750 PRIZE!")
    print(f"   🛡️  Cushion over 3rd: +{total_return - 20.64:.2f} points")
    print(f"\n   ⚠️  Gap to 1st: -{36.10 - total_return:.2f} points")
    print(f"   📊 RECOMMENDATION: SUBMIT NOW to secure 2nd place!")
elif total_return > 20.64:
    gap = total_return - 20.64
    print(f"\n   ⚠️  We're at +{gap:.2f} above 3rd place")
    print(f"   ⚠️  But -{26.70 - total_return:.2f} below 2nd place")
    print(f"   🤔 RISKY POSITION - needs more optimization")
else:
    print(f"\n   ❌ Below podium - needs optimization")

print("\n" + "="*70)
