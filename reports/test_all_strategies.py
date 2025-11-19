#!/usr/bin/env python3
"""Quick test all strategies to find the +27.23% winner"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'base-bot-template'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'quantum-momentum-strategy'))

from ultimate_research import UltimateResearch
from final_victory import FinalVictory
from ultra_btc import UltraBTC
from early_bird import EarlyBird
from super_wide_btc import SuperWideBTC
from rapid_compound import RapidCompound
from research_optimized import ResearchOptimized
from ultimate_asymmetric import UltimateAsymmetric
from absolute_final import AbsoluteFinal

# Import backtest runner logic
sys.path.insert(0, os.path.dirname(__file__))
from backtest_runner import BacktestEngine
import yfinance as yf

def quick_test(strategy_class, name):
    """Quick backtest a strategy"""
    START_DATE = "2024-01-01"
    END_DATE = "2024-06-30"

    results = []
    for symbol in ['BTC-USD', 'ETH-USD']:
        engine = BacktestEngine(starting_cash=10000.0)
        data = yf.download(symbol, start=START_DATE, end=END_DATE, interval="1h", progress=False)

        class MockExchange:
            name = "backtest"

        strategy = strategy_class({"starting_cash": 10000.0}, MockExchange())
        result = engine.run_backtest(symbol, data, strategy)
        results.append(result)

    # Calculate combined return
    total_start = sum(r['starting_cash'] for r in results)
    total_final = sum(r['final_value'] for r in results)
    combined_return = ((total_final - total_start) / total_start) * 100

    print(f"{name:30s}: {combined_return:+6.2f}%")
    return combined_return

print("\n" + "="*70)
print("TESTING ALL RECENT STRATEGIES TO FIND +27.23% WINNER")
print("="*70 + "\n")

strategies = [
    (UltimateResearch, "ultimate_research"),
    (FinalVictory, "final_victory"),
    (UltraBTC, "ultra_btc"),
    (EarlyBird, "early_bird"),
    (SuperWideBTC, "super_wide_btc"),
    (RapidCompound, "rapid_compound"),
    (ResearchOptimized, "research_optimized"),
    (UltimateAsymmetric, "ultimate_asymmetric"),
    (AbsoluteFinal, "absolute_final"),
]

best_return = 0
best_strategy = None

for strategy_class, name in strategies:
    try:
        ret = quick_test(strategy_class, name)
        if ret > best_return:
            best_return = ret
            best_strategy = name
    except Exception as e:
        print(f"{name:30s}: ERROR - {e}")

print(f"\n{'='*70}")
print(f"BEST STRATEGY: {best_strategy} with {best_return:+.2f}%")
print(f"{'='*70}\n")
