#!/usr/bin/env python3
"""
PARAMETER TEST SUITE - Focused Optimization Around Goldilocks Zone
===================================================================

Smart testing of parameters NEAR the known optimum (20%/17%, 2.5%/2.0%).

We'll test 5 KEY variations that might beat +27.93%:

1. SLIGHTLY WIDER STOPS: 20.5% BTC, 17.5% ETH
2. SLIGHTLY TIGHTER DIPS: 2.4% BTC, 1.9% ETH
3. OPTIMAL LOOKBACK: 69h (2.875 days - between 66h and 72h)
4. HYBRID 1: 20.5% stops + 2.4% dips + 69h
5. HYBRID 2: 20% stops + 2.4% dips + 69h

Total: 5 quick tests to find if we can beat +27.93%!
"""

# Parameters to test
TEST_CONFIGS = [
    {
        "name": "SlightlyWider",
        "btc_stop": 0.205,
        "eth_stop": 0.175,
        "btc_dip": 0.025,
        "eth_dip": 0.020,
        "lookback": 72,
    },
    {
        "name": "TighterDips",
        "btc_stop": 0.200,
        "eth_stop": 0.170,
        "btc_dip": 0.024,
        "eth_dip": 0.019,
        "lookback": 72,
    },
    {
        "name": "OptimalLookback",
        "btc_stop": 0.200,
        "eth_stop": 0.170,
        "btc_dip": 0.025,
        "eth_dip": 0.020,
        "lookback": 69,
    },
    {
        "name": "Hybrid1",
        "btc_stop": 0.205,
        "eth_stop": 0.175,
        "btc_dip": 0.024,
        "eth_dip": 0.019,
        "lookback": 69,
    },
    {
        "name": "Hybrid2",
        "btc_stop": 0.200,
        "eth_stop": 0.170,
        "btc_dip": 0.024,
        "eth_dip": 0.019,
        "lookback": 69,
    },
]

print("📋 PARAMETER TEST SUITE")
print("="*60)
print(f"Testing {len(TEST_CONFIGS)} configurations around Goldilocks zone")
print("="*60)
for i, config in enumerate(TEST_CONFIGS, 1):
    print(f"\n{i}. {config['name']}:")
    print(f"   BTC: {config['btc_stop']*100:.1f}% stop, {config['btc_dip']*100:.1f}% dip")
    print(f"   ETH: {config['eth_stop']*100:.1f}% stop, {config['eth_dip']*100:.1f}% dip")
    print(f"   Lookback: {config['lookback']}h")

print("\n" + "="*60)
print("Ready to test! Run each config through backtest_runner.py")
print("="*60)
