#!/usr/bin/env python3
"""
Prepare optimized BTC data for faster parameter optimization
- Sample to 2-hour intervals (cut size by 50%)
- Focus on BTC only (our weak point)
"""

import pandas as pd
import os

print("="*70)
print("PREPARING OPTIMIZED BTC DATA FOR PARAMETER OPTIMIZATION")
print("="*70)

# Read hourly BTC data
btc_file = "BTC_USD_hourly_jan_jun_2024.csv"
print(f"\n1. Reading {btc_file}...")

df = pd.read_csv(btc_file, header=[0,1], index_col=0)

# Flatten column names
df.columns = [col[0] for col in df.columns]

print(f"   Original: {len(df)} hourly candles")

# Sample every 2 hours (keep every 2nd row)
df_2h = df.iloc[::2].copy()

print(f"   2-hour sample: {len(df_2h)} candles (50% reduction)")

# Save optimized version
output_file = "BTC_USD_2hour_jan_jun_2024.csv"
df_2h.to_csv(output_file)

print(f"\n2. Saved to: {output_file}")
print(f"   File size reduction: {os.path.getsize(btc_file)/1024:.1f} KB -> {os.path.getsize(output_file)/1024:.1f} KB")

# Show sample
print(f"\n3. Sample data:")
print(df_2h.head(10))

print(f"\n4. Summary stats:")
print(f"   Start: {df_2h.index[0]}")
print(f"   End: {df_2h.index[-1]}")
print(f"   Open: ${df_2h['Open'].iloc[0]:.2f} -> ${df_2h['Open'].iloc[-1]:.2f}")
print(f"   Close: ${df_2h['Close'].iloc[0]:.2f} -> ${df_2h['Close'].iloc[-1]:.2f}")
print(f"   Return: {((df_2h['Close'].iloc[-1] / df_2h['Close'].iloc[0]) - 1) * 100:.2f}%")

print(f"\n{'='*70}")
print("SUCCESS! Send BTC_USD_2hour_jan_jun_2024.csv to ChatGPT")
print("="*70)
