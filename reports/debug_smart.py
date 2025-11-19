#!/usr/bin/env python3
"""Debug smart_swing to see what's blocking trades"""

import sys
import os
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'base-bot-template'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'quantum-momentum-strategy'))

from smart_swing import SmartSwing
from strategy_interface import Portfolio, MarketSnapshot

btc_data = pd.read_csv("BTC_USD_hourly_jan_jun_2024.csv", header=[0,1], index_col=0, parse_dates=True)
btc_data.columns = [col[0] for col in btc_data.columns]

print(f"Loaded {len(btc_data)} BTC candles\n")

class MockExchange:
    name = "backtest"

strategy = SmartSwing({"starting_cash": 10000.0}, MockExchange())

# Test key periods
test_indices = [300, 800, 1500, 2500, 3500]

for idx in test_indices:
    row = btc_data.iloc[idx]
    timestamp = btc_data.index[idx]
    prices = btc_data['Close'].iloc[:idx+1].tolist()

    market = MarketSnapshot(symbol="BTC-USD", timestamp=timestamp, current_price=row['Close'], prices=prices)
    portfolio = Portfolio(symbol="BTC-USD", cash=10000.0, quantity=0.0)

    signal = strategy.generate_signal(market, portfolio)

    # Calculate indicators
    ema_fast = strategy._calculate_ema(prices, 50)
    ema_slow = strategy._calculate_ema(prices, 200)
    momentum = strategy._calculate_momentum(prices, 10)

    print(f"[{timestamp.date()}] Price: ${row['Close']:.2f}")
    print(f"  50-EMA: ${ema_fast:.2f} | 200-EMA: ${ema_slow:.2f}")
    print(f"  Price > 200-EMA: {row['Close'] > ema_slow}")
    print(f"  50-EMA > 200-EMA: {ema_fast > ema_slow}")
    print(f"  Momentum: {momentum:.2f}% | Strong: {momentum > 2.0}")
    print(f"  Master Rule: {(row['Close'] > ema_slow) and (momentum > 2.0) and (ema_fast > ema_slow)}")
    print(f"  Signal: {signal.action} - {signal.reason}")
    print()
