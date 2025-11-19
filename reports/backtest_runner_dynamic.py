#!/usr/bin/env python3
"""
DYNAMIC SWITCHING BACKTEST RUNNER - The Qinglei Secret
=======================================================

THE BREAKTHROUGH:
Instead of separate $5K pools for BTC and ETH, use ONE $10K pool
that dynamically switches between assets!

This gives MORE trading opportunities:
- Not locked into one asset
- Can grab whichever dip comes first
- Can switch from BTC → cash → ETH → cash → BTC, etc.
- Target: 40-70 trades (like Qinglei's 68!)

Architecture:
- Single $10K starting capital
- Loads BOTH BTC and ETH data
- Merges on timestamp
- Passes BOTH prices to strategy at each step
- Strategy chooses: Buy BTC, Buy ETH, or Hold cash
- Can only hold ONE asset at a time (or cash)
"""

import sys
import os
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Any, Optional
import warnings
warnings.filterwarnings('ignore')

# Fix Windows console encoding
import io
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Add paths
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'base-bot-template'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'quantum-momentum-strategy'))

try:
    import yfinance as yf
    import pandas as pd
    import numpy as np
except ImportError:
    print("ERROR: Required packages not installed!")
    print("Please run: pip install yfinance pandas numpy")
    sys.exit(1)

from strategy_interface import Portfolio, MarketSnapshot, Signal


class DualMarketSnapshot:
    """Market snapshot containing BOTH BTC and ETH prices."""

    def __init__(self, btc_price: float, eth_price: float, timestamp: datetime,
                 btc_prices: List[float], eth_prices: List[float]):
        self.btc_price = btc_price
        self.eth_price = eth_price
        self.timestamp = timestamp
        self.btc_prices = btc_prices
        self.eth_prices = eth_prices


class DynamicBacktestEngine:
    """
    Dynamic backtesting engine that switches between BTC and ETH.
    """

    def __init__(self, starting_cash: float = 10000.0, commission_pct: float = 0.001):
        self.starting_cash = starting_cash
        self.commission_pct = commission_pct

        self.trades: List[Dict[str, Any]] = []
        self.equity_curve: List[float] = []
        self.timestamps: List[datetime] = []

    def download_data(self, symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
        """Download hourly data from Yahoo Finance."""
        print(f"📊 Downloading {symbol} hourly data...")

        try:
            ticker = yf.Ticker(symbol)
            df = ticker.history(start=start_date, end=end_date, interval='1h')

            if df.empty:
                raise ValueError(f"No data returned for {symbol}")

            print(f"   ✓ Downloaded {len(df)} hourly candles")
            return df

        except Exception as e:
            print(f"   ✗ Error downloading data: {e}")
            raise

    def run_dynamic_backtest(self, btc_data: pd.DataFrame, eth_data: pd.DataFrame,
                           strategy) -> Dict[str, Any]:
        """
        Run backtest with DYNAMIC SWITCHING between BTC and ETH.

        Strategy receives BOTH prices at each step and decides which to trade.
        """
        print(f"\n{'='*70}")
        print(f"🚀 DYNAMIC SWITCHING BACKTEST - BTC + ETH")
        print(f"{'='*70}")

        # Merge data on timestamp
        btc_data = btc_data.copy()
        eth_data = eth_data.copy()
        btc_data.columns = ['BTC_' + col for col in btc_data.columns]
        eth_data.columns = ['ETH_' + col for col in eth_data.columns]

        combined = pd.merge(btc_data, eth_data, left_index=True, right_index=True, how='inner')

        print(f"📅 Merged {len(combined)} timestamps")

        # Initialize portfolio
        portfolio = Portfolio(symbol="MULTI", cash=self.starting_cash, quantity=0.0)

        # Track current position
        current_asset = None  # 'BTC', 'ETH', or None (cash)
        position_entry_price = 0.0
        position_size = 0.0

        # Simulate each hour
        for i, (timestamp, row) in enumerate(combined.iterrows()):
            btc_price = row['BTC_Close']
            eth_price = row['ETH_Close']

            # Build price history (need 250+ for SMA(200) + slope lookback)
            lookback = min(300, i + 1)  # Increased from 100 to 300
            btc_prices = combined['BTC_Close'].iloc[max(0, i-lookback+1):i+1].tolist()
            eth_prices = combined['ETH_Close'].iloc[max(0, i-lookback+1):i+1].tolist()

            # Create dual market snapshot
            dual_market = DualMarketSnapshot(
                btc_price=btc_price,
                eth_price=eth_price,
                timestamp=timestamp,
                btc_prices=btc_prices,
                eth_prices=eth_prices
            )

            # Generate signal from strategy
            signal = strategy.generate_signal(dual_market, portfolio, current_asset)

            # Execute BUY
            if signal.action == "buy" and current_asset is None and signal.size > 0:
                # Determine which asset to buy
                asset = signal.asset if signal.asset else 'BTC'
                price = btc_price if asset == 'BTC' else eth_price

                # Calculate cost
                cost = signal.size * price
                commission = cost * self.commission_pct
                total_cost = cost + commission

                if total_cost <= portfolio.cash:
                    # Execute buy
                    portfolio.cash -= total_cost
                    portfolio.quantity = signal.size
                    current_asset = asset
                    position_entry_price = price
                    position_size = signal.size

                    # Record trade
                    trade = {
                        'timestamp': timestamp,
                        'symbol': asset,
                        'action': 'BUY',
                        'price': price,
                        'size': signal.size,
                        'cost': total_cost,
                        'commission': commission,
                        'reason': signal.reason,
                        'portfolio_value': portfolio.cash + portfolio.quantity * price
                    }
                    self.trades.append(trade)

                    print(f"📈 BUY  {asset} | {timestamp.strftime('%Y-%m-%d %H:%M')} | "
                          f"${price:>8,.2f} | Size: {signal.size:.6f} | "
                          f"Cost: ${total_cost:,.2f} | {signal.reason}")

            # Execute SELL
            elif signal.action == "sell" and current_asset is not None and signal.size > 0:
                asset = current_asset
                price = btc_price if asset == 'BTC' else eth_price

                # Calculate proceeds
                sell_size = min(signal.size, portfolio.quantity)
                proceeds = sell_size * price
                commission = proceeds * self.commission_pct
                net_proceeds = proceeds - commission

                # Calculate P&L
                entry_cost = sell_size * position_entry_price
                pnl = net_proceeds - entry_cost
                pnl_pct = (pnl / entry_cost) * 100 if entry_cost > 0 else 0

                # Execute sell
                portfolio.cash += net_proceeds
                portfolio.quantity -= sell_size

                # Record trade
                trade = {
                    'timestamp': timestamp,
                    'symbol': asset,
                    'action': 'SELL',
                    'price': price,
                    'size': sell_size,
                    'proceeds': net_proceeds,
                    'commission': commission,
                    'pnl': pnl,
                    'pnl_pct': pnl_pct,
                    'reason': signal.reason,
                    'portfolio_value': portfolio.cash + portfolio.quantity * price
                }
                self.trades.append(trade)

                print(f"📉 SELL {asset} | {timestamp.strftime('%Y-%m-%d %H:%M')} | "
                      f"${price:>8,.2f} | Size: {sell_size:.6f} | "
                      f"P&L: ${pnl:>+8,.2f} ({pnl_pct:>+6.2f}%) | {signal.reason}")

                # Close position
                if portfolio.quantity < 1e-8:
                    current_asset = None
                    position_entry_price = 0.0
                    position_size = 0.0

            # Track equity curve
            if current_asset == 'BTC':
                portfolio_value = portfolio.cash + portfolio.quantity * btc_price
            elif current_asset == 'ETH':
                portfolio_value = portfolio.cash + portfolio.quantity * eth_price
            else:
                portfolio_value = portfolio.cash

            self.equity_curve.append(portfolio_value)
            self.timestamps.append(timestamp)

        # Final value
        if current_asset == 'BTC':
            final_value = portfolio.cash + portfolio.quantity * combined['BTC_Close'].iloc[-1]
        elif current_asset == 'ETH':
            final_value = portfolio.cash + portfolio.quantity * combined['ETH_Close'].iloc[-1]
        else:
            final_value = portfolio.cash

        # Calculate metrics
        results = self.calculate_metrics(final_value)

        return results

    def calculate_metrics(self, final_value: float) -> Dict[str, Any]:
        """Calculate performance metrics."""
        print(f"\n{'='*70}")
        print(f"📊 PERFORMANCE METRICS")
        print(f"{'='*70}")

        # Basic returns
        total_return = ((final_value - self.starting_cash) / self.starting_cash) * 100
        total_pnl = final_value - self.starting_cash

        # Drawdown
        peak = self.starting_cash
        max_drawdown = 0.0

        for value in self.equity_curve:
            if value > peak:
                peak = value
            drawdown = peak - value
            if drawdown > max_drawdown:
                max_drawdown = drawdown

        max_drawdown_pct = (max_drawdown / peak) * 100 if peak > 0 else 0

        # Trade statistics
        buy_trades = [t for t in self.trades if t['action'] == 'BUY']
        sell_trades = [t for t in self.trades if t['action'] == 'SELL']

        wins = [t for t in sell_trades if t['pnl'] > 0]
        losses = [t for t in sell_trades if t['pnl'] <= 0]

        win_rate = (len(wins) / len(sell_trades) * 100) if sell_trades else 0

        avg_win = np.mean([t['pnl'] for t in wins]) if wins else 0
        avg_loss = np.mean([t['pnl'] for t in losses]) if losses else 0

        total_commissions = sum(t.get('commission', 0) for t in self.trades)

        # Sharpe ratio (simplified)
        if len(self.equity_curve) > 1:
            returns = np.diff(self.equity_curve) / self.equity_curve[:-1]
            sharpe = (np.mean(returns) / np.std(returns)) * np.sqrt(252 * 24) if np.std(returns) > 0 else 0
        else:
            sharpe = 0

        # Print summary
        print(f"\n💰 FINAL RESULTS:")
        print(f"   Starting Capital:  ${self.starting_cash:,.2f}")
        print(f"   Final Value:       ${final_value:,.2f}")
        print(f"   Total Return:      {total_return:+.2f}%")
        print(f"   Total P&L:         ${total_pnl:+,.2f}")
        print(f"\n📉 RISK METRICS:")
        print(f"   Max Drawdown:      {max_drawdown_pct:.2f}%")
        print(f"   Sharpe Ratio:      {sharpe:.2f}")
        print(f"\n📊 TRADE STATISTICS:")
        print(f"   Total Trades:      {len(sell_trades)}")
        print(f"   Win Rate:          {win_rate:.1f}%")
        print(f"   Average Win:       ${avg_win:,.2f}")
        print(f"   Average Loss:      ${avg_loss:,.2f}")
        print(f"   Total Commissions: ${total_commissions:,.2f}")

        # Count asset breakdown
        btc_buys = len([t for t in buy_trades if t['symbol'] == 'BTC'])
        eth_buys = len([t for t in buy_trades if t['symbol'] == 'ETH'])

        print(f"\n🔄 ASSET SWITCHING:")
        print(f"   BTC Trades:        {btc_buys}")
        print(f"   ETH Trades:        {eth_buys}")

        return {
            'starting_cash': self.starting_cash,
            'final_value': final_value,
            'total_return': total_return,
            'total_pnl': total_pnl,
            'max_drawdown_pct': max_drawdown_pct,
            'sharpe_ratio': sharpe,
            'total_trades': len(sell_trades),
            'win_rate': win_rate,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'total_commissions': total_commissions,
            'btc_trades': btc_buys,
            'eth_trades': eth_buys
        }


# Contest parameters
START_DATE = "2024-01-01"
END_DATE = "2024-06-30"
STARTING_CASH = 10000.0  # $10K TOTAL


if __name__ == "__main__":
    print("="*70)
    print("🚀 DYNAMIC SWITCHING BACKTEST - Qinglei's Secret!")
    print("="*70)
    print(f"Contest Period:    {START_DATE} to {END_DATE}")
    print(f"Starting Cash:     ${STARTING_CASH:,.2f} TOTAL")
    print(f"Strategy:          Dynamic Asset Switching")
    print(f"Max Position:      55% per trade")
    print("="*70)

    # Initialize engine
    engine = DynamicBacktestEngine(starting_cash=STARTING_CASH)

    # Download data
    btc_data = engine.download_data("BTC-USD", START_DATE, END_DATE)
    eth_data = engine.download_data("ETH-USD", START_DATE, END_DATE)

    # Import and run strategy
    print("\n🎯 Loading Churn + Tight Stops (Hybrid Solution)...")

    from churn_tight_stops import ChurnTightStops

    config = {
        "starting_cash": STARTING_CASH,
        "position_size_pct": 0.55
    }

    strategy = ChurnTightStops(config=config, exchange=None)

    # Run backtest
    results = engine.run_dynamic_backtest(btc_data, eth_data, strategy)

    print("\n" + "="*70)
    print("✅ BACKTEST COMPLETE!")
    print("="*70)
