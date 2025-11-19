#!/usr/bin/env python3
"""
ML QUANTUM STRATEGY - Machine Learning Powered Trading
=======================================================

THE BREAKTHROUGH: LET THE MACHINE FIND THE EDGE!

Instead of hand-crafted rules, use MACHINE LEARNING to:
- Detect subtle patterns in price data
- Predict optimal entry points
- Adapt to changing market conditions

APPROACH:
1. FEATURE ENGINEERING (30+ features from price data):
   - Multi-timeframe returns (1h, 6h, 24h, 72h, 168h)
   - RSI (multiple periods: 6h, 12h, 24h)
   - Moving averages (7d, 14d, 21d)
   - Momentum indicators
   - Volatility measures
   - Price ratios (current/high, current/low)

2. ML MODEL:
   - Random Forest Classifier
   - Predicts: "Will a trade entered NOW be profitable?"
   - Training: First 60% of data (Jan-Mar)
   - Testing: Last 40% of data (Apr-Jun)

3. ENTRY LOGIC:
   - ML predicts probability of profitable trade
   - Enter when confidence > 70%
   - Position size scales with confidence (70% conf = 40% size, 90% conf = 55% size)

4. EXIT LOGIC:
   - Proven 20%/17% trailing stops (don't mess with what works!)
   - Let ML find entries, proven logic for exits

This is how we beat 1st place! 🚀
"""

from __future__ import annotations

import sys
import os
from datetime import datetime
from typing import Any, Dict, List, Tuple
import math

base_path = os.path.join(os.path.dirname(__file__), '..', 'base-bot-template')
if not os.path.exists(base_path):
    base_path = '/app/base'
sys.path.insert(0, base_path)

from strategy_interface import BaseStrategy, Signal, Portfolio, register_strategy
from exchange_interface import MarketSnapshot

# ML imports
try:
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.preprocessing import StandardScaler
    import numpy as np
    ML_AVAILABLE = True
except ImportError:
    ML_AVAILABLE = False
    print("WARNING: sklearn not available, ML features disabled!")


class MLQuantum(BaseStrategy):
    """
    ML Quantum: Machine learning powered entry prediction!

    The strategy that learns to win.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)

        self.starting_cash = float(config.get("starting_cash", 10000.0))
        self.is_btc = True

        # ===== ML PARAMETERS =====
        self.ml_confidence_threshold = 0.55  # 55% confidence to enter (lowered!)
        self.training_period = 30 * 24       # First 30 days for training (faster!)
        self.min_data_for_features = 168     # 7 days minimum

        # ===== EXIT PARAMETERS (PROVEN!) =====
        self.btc_trailing_stop = 0.20        # 20%
        self.eth_trailing_stop = 0.17        # 17%

        # ===== POSITION SIZING =====
        self.min_position = 0.40             # 40% at 70% confidence
        self.max_position = 0.55             # 55% at 90%+ confidence

        # ===== ML STATE =====
        self.model = None
        self.scaler = None
        self.is_trained = False
        self.training_data_x = []
        self.training_data_y = []

        # ===== TRADE STATE =====
        self.in_position = False
        self.entry_price = 0.0
        self.entry_time = None
        self.highest_price = 0.0
        self.last_exit_time = None

    def _detect_asset(self, current_price: float):
        """Auto-detect BTC vs ETH."""
        self.is_btc = current_price > 10000

    def _calculate_features(self, prices: List[float]) -> List[float]:
        """
        Extract 30+ features from price data.
        Returns: List of feature values
        """
        if len(prices) < self.min_data_for_features:
            return None

        features = []
        current_price = prices[-1]

        # FEATURE GROUP 1: Multi-timeframe returns
        for period in [1, 6, 24, 72, 168]:  # 1h, 6h, 1d, 3d, 7d
            if len(prices) > period:
                ret = (prices[-1] - prices[-period]) / prices[-period]
                features.append(ret)
            else:
                features.append(0.0)

        # FEATURE GROUP 2: RSI (multiple periods)
        for period in [6, 12, 24]:  # 6h, 12h, 24h
            rsi = self._calculate_rsi(prices, period)
            features.append(rsi / 100.0)  # Normalize to 0-1

        # FEATURE GROUP 3: Moving averages (distance from MA)
        for period in [24, 72, 168]:  # 1d, 3d, 7d
            ma = self._calculate_ma(prices, period)
            dist = (current_price - ma) / ma if ma > 0 else 0
            features.append(dist)

        # FEATURE GROUP 4: Volatility
        for period in [24, 72]:  # 1d, 3d
            vol = self._calculate_volatility(prices, period)
            features.append(vol)

        # FEATURE GROUP 5: Price position metrics
        if len(prices) >= 168:
            week_high = max(prices[-168:])
            week_low = min(prices[-168:])
            range_size = week_high - week_low
            if range_size > 0:
                position_in_range = (current_price - week_low) / range_size
                features.append(position_in_range)
                features.append((week_high - current_price) / current_price)  # Distance from high
                features.append((current_price - week_low) / current_price)    # Distance from low
            else:
                features.extend([0.5, 0.0, 0.0])
        else:
            features.extend([0.5, 0.0, 0.0])

        # FEATURE GROUP 6: Momentum
        if len(prices) >= 72:
            momentum_3d = (prices[-1] - prices[-72]) / prices[-72]
            features.append(momentum_3d)
        else:
            features.append(0.0)

        return features

    def _calculate_rsi(self, prices: List[float], period: int) -> float:
        """Calculate RSI indicator."""
        if len(prices) < period + 1:
            return 50.0

        changes = [prices[i] - prices[i-1] for i in range(-period, 0)]
        gains = [max(c, 0) for c in changes]
        losses = [abs(min(c, 0)) for c in changes]

        avg_gain = sum(gains) / period
        avg_loss = sum(losses) / period

        if avg_loss == 0:
            return 100.0

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return rsi

    def _calculate_ma(self, prices: List[float], period: int) -> float:
        """Calculate moving average."""
        if len(prices) < period:
            return prices[-1] if prices else 0.0
        return sum(prices[-period:]) / period

    def _calculate_volatility(self, prices: List[float], period: int) -> float:
        """Calculate volatility (standard deviation)."""
        if len(prices) < period:
            return 0.0

        relevant = prices[-period:]
        mean = sum(relevant) / len(relevant)
        variance = sum((p - mean) ** 2 for p in relevant) / len(relevant)
        std_dev = math.sqrt(variance)
        return std_dev / mean if mean > 0 else 0.0

    def _calculate_future_return(self, prices: List[float], entry_idx: int, horizon: int = 48) -> float:
        """
        Calculate forward return from entry point.
        Used for training labels.
        """
        if entry_idx + horizon >= len(prices):
            return 0.0

        entry_price = prices[entry_idx]
        future_prices = prices[entry_idx+1:entry_idx+horizon+1]
        max_future_price = max(future_prices) if future_prices else entry_price

        return (max_future_price - entry_price) / entry_price

    def _train_model(self, prices: List[float]):
        """
        Train ML model on historical data.
        """
        if not ML_AVAILABLE:
            return

        # Need enough data for training
        if len(prices) < self.training_period + 168:
            return

        print(f"\n{'='*60}")
        print(f"🤖 TRAINING ML MODEL...")
        print(f"{'='*60}")

        X_train = []
        y_train = []

        # Generate training samples
        training_end = min(self.training_period, len(prices) - 72)  # Leave some for testing

        for i in range(self.min_data_for_features, training_end):
            features = self._calculate_features(prices[:i+1])
            if features is None:
                continue

            # Calculate future return (label)
            future_return = self._calculate_future_return(prices, i, horizon=48)

            # Binary classification: profitable (>5%) or not
            label = 1 if future_return > 0.05 else 0

            X_train.append(features)
            y_train.append(label)

        if len(X_train) < 50:
            print("⚠️  Not enough training data!")
            return

        # Train model
        X_train = np.array(X_train)
        y_train = np.array(y_train)

        # Normalize features
        self.scaler = StandardScaler()
        X_train_scaled = self.scaler.fit_transform(X_train)

        # Train Random Forest
        self.model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            min_samples_split=20,
            random_state=42
        )
        self.model.fit(X_train_scaled, y_train)

        # Calculate training accuracy
        train_score = self.model.score(X_train_scaled, y_train)

        self.is_trained = True

        print(f"✅ Model trained on {len(X_train)} samples")
        print(f"📊 Training accuracy: {train_score*100:.1f}%")
        print(f"🎯 Positive samples: {sum(y_train)}/{len(y_train)} ({sum(y_train)/len(y_train)*100:.1f}%)")
        print(f"{'='*60}\n")

    def _predict_entry_probability(self, prices: List[float]) -> float:
        """
        Use ML model to predict probability of profitable trade.
        Returns: 0.0-1.0 confidence score
        """
        if not ML_AVAILABLE or not self.is_trained:
            return 0.0

        features = self._calculate_features(prices)
        if features is None:
            return 0.0

        features_scaled = self.scaler.transform([features])
        probability = self.model.predict_proba(features_scaled)[0][1]  # Probability of class 1 (profitable)

        return probability

    def generate_signal(self, market: MarketSnapshot, portfolio: Portfolio) -> Signal:
        """
        ML QUANTUM LOGIC:
        1. Train ML model on first 60 days
        2. Use ML to predict entry points
        3. Exit with proven 20%/17% stops
        """

        current_price = market.current_price
        current_time = market.timestamp

        self._detect_asset(current_price)

        asset_name = "BTC" if self.is_btc else "ETH"
        trailing_stop_pct = self.btc_trailing_stop if self.is_btc else self.eth_trailing_stop

        # Train model once we have enough data
        if not self.is_trained and len(market.prices) >= self.training_period + 168:
            self._train_model(market.prices)

        # ========== EXIT LOGIC (PROVEN STOPS!) ==========
        if self.in_position and portfolio.quantity > 0:
            if current_price > self.highest_price:
                self.highest_price = current_price

            stop_price = self.highest_price * (1 - trailing_stop_pct)

            if current_price <= stop_price:
                self.in_position = False
                gain_pct = (current_price - self.entry_price) / self.entry_price
                return Signal(
                    "sell",
                    size=portfolio.quantity,
                    reason=f"{asset_name} ML STOP {int(trailing_stop_pct*100)}% ({gain_pct*100:.1f}%)"
                )

            gain_pct = (current_price - self.entry_price) / self.entry_price
            return Signal("hold", reason=f"{asset_name} ML holding ({gain_pct*100:.1f}%)")

        # ========== ML ENTRY LOGIC ==========
        if not self.in_position and portfolio.quantity == 0:
            # Need trained model
            if not self.is_trained:
                # FALLBACK: Use simple dip-buying while training
                if len(market.prices) >= 72:
                    recent_high = max(market.prices[-72:])
                    dip_pct = (recent_high - current_price) / recent_high
                    dip_threshold = 0.025 if self.is_btc else 0.020

                    if dip_pct >= dip_threshold:
                        quantity = (portfolio.cash * 0.55) / current_price
                        self.in_position = True
                        self.entry_price = current_price
                        self.entry_time = current_time
                        self.highest_price = current_price
                        return Signal("buy", size=quantity, reason=f"{asset_name} FALLBACK dip {dip_pct*100:.1f}% (ML training...)")

                return Signal("hold", reason=f"{asset_name} ML training...")

            # Get ML prediction
            confidence = self._predict_entry_probability(market.prices)

            # Enter if confidence high enough
            if confidence >= self.ml_confidence_threshold:
                # Scale position size with confidence (70% → 40%, 90% → 55%)
                confidence_range = 1.0 - self.ml_confidence_threshold
                size_range = self.max_position - self.min_position
                position_pct = self.min_position + (confidence - self.ml_confidence_threshold) / confidence_range * size_range
                position_pct = min(position_pct, self.max_position)

                quantity = (portfolio.cash * position_pct) / current_price

                self.in_position = True
                self.entry_price = current_price
                self.entry_time = current_time
                self.highest_price = current_price

                return Signal(
                    "buy",
                    size=quantity,
                    reason=f"{asset_name} ML ENTRY! Confidence: {confidence*100:.0f}% | Size: {int(position_pct*100)}%"
                )

            return Signal("hold", reason=f"{asset_name} ML: {confidence*100:.0f}% (need {self.ml_confidence_threshold*100:.0f}%)")

        return Signal("hold", reason=f"{asset_name} ML waiting")


# Register strategy
register_strategy("ml_quantum", MLQuantum)
