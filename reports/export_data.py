#!/usr/bin/env python3
"""
Export hourly BTC-USD and ETH-USD data to CSV files
for trading AI analysis
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'base-bot-template'))

try:
    import yfinance as yf
    import pandas as pd
except ImportError:
    print("ERROR: Required packages not installed!")
    sys.exit(1)

# Contest period
START_DATE = "2024-01-01"
END_DATE = "2024-06-30"

symbols = ["BTC-USD", "ETH-USD"]

for symbol in symbols:
    print(f"\n{'='*70}")
    print(f"Downloading {symbol} hourly data...")
    print(f"{'='*70}")

    # Download data
    data = yf.download(
        symbol,
        start=START_DATE,
        end=END_DATE,
        interval="1h",
        progress=False
    )

    if data.empty:
        print(f"ERROR: No data received for {symbol}")
        continue

    # Save to CSV
    filename = f"{symbol.replace('-', '_')}_hourly_jan_jun_2024.csv"
    filepath = os.path.join(os.path.dirname(__file__), filename)

    data.to_csv(filepath)

    print(f"SUCCESS: Exported {len(data)} hourly candles to: {filename}")
    print(f"\nFirst few rows:")
    print(data.head())
    print(f"\nLast few rows:")
    print(data.tail())
    print(f"\nColumns: {list(data.columns)}")
    print(f"Date range: {data.index[0]} to {data.index[-1]}")

print(f"\n{'='*70}")
print("SUCCESS: Export complete!")
print(f"{'='*70}")
