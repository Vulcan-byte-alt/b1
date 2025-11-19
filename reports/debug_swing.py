#!/usr/bin/env python3
"""Debug Swing Champion to see why no trades"""

import sys
import os
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'base-bot-template'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'quantum-momentum-strategy'))

from swing_champion import SwingChampion
from strategy_interface import Portfolio, MarketSnapshot
from datetime import datetime

# Load BTC data
btc_data = pd.read_csv("BTC_USD_hourly_jan_jun_2024.csv", header=[0,1], index_col=0, parse_dates=True)
btc_data.columns = [col[0] for col in btc_data.columns]

print(f"Loaded {len(btc_data)} BTC candles")
print(f"Date range: {btc_data.index[0]} to {btc_data.index[-1]}")

class MockExchange:
    name = "backtest"

strategy = SwingChampion({"starting_cash": 10000.0}, MockExchange())

# Test on a few key dates
test_indices = [250, 500, 1000, 2000, 3000, 4000]

for idx in test_indices:
    if idx >= len(btc_data):
        continue

    row = btc_data.iloc[idx]
    timestamp = btc_data.index[idx]

    # Build market snapshot
    prices = btc_data['Close'].iloc[:idx+1].tolist()

    market = MarketSnapshot(
        symbol="BTC-USD",
        timestamp=timestamp,
        current_price=row['Close'],
        prices=prices
    )

    portfolio = Portfolio(symbol="BTC-USD", cash=10000.0, quantity=0.0)

    # Get signal
    signal = strategy.generate_signal(market, portfolio)

    # Calculate indicators manually
    ema_200 = strategy._calculate_ema(prices, 200)
    adx = strategy._calculate_adx(prices, 14)
    rsi = strategy._calculate_rsi(prices, 14)

    print(f"\n[{timestamp.date()}] Price: ${row['Close']:.2f}")
    print(f"  200-EMA: ${ema_200:.2f} | Above: {row['Close'] > ema_200}")
    print(f"  ADX: {adx:.1f} | Strong: {adx > 25}")
    print(f"  RSI: {rsi:.1f}")
    print(f"  Master Rule: {row['Close'] > ema_200 and adx > 25}")
    print(f"  Signal: {signal.action} - {signal.reason}")
