from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

# Assuming these interfaces are available from your project structure
# Make sure the paths are correct for your environment
try:
    from strategy_interface import BaseStrategy, Signal
    from exchange_interface import MarketSnapshot
except ImportError:
    # Simple dummy classes for standalone testing if interfaces are not found
    class BaseStrategy:
        def __init__(self, config, exchange): pass
        def generate_signal(self, market, portfolio): raise NotImplementedError
        def on_trade(self, signal, execution_price, execution_size, timestamp): pass
        def get_state(self): return {}
        def set_state(self, state): pass

    class Signal:
        def __init__(self, action, reason="", size=None):
            self.action = action
            self.reason = reason
            self.size = size

    class MarketSnapshot:
        def __init__(self, timestamp, current_price):
            self.timestamp = timestamp
            self.current_price = current_price

# --- Corrected DCA Strategy ---

class FixedDcaStrategy(BaseStrategy):
    """
    A corrected, simplified Dollar-Cost Averaging strategy.

    This strategy buys a fixed amount of a crypto asset at regular intervals,
    addressing common bugs related to state management and timezones.
    """

    def __init__(self, config: Dict[str, Any], exchange):
        super().__init__(config=config, exchange=exchange)
        
        # --- Parameters ---
        # Interval in hours for DCA buys.
        self.dca_interval_hours = int(config.get("dca_interval_hours", 168)) # Default: 7 days
        # Amount to spend in quote currency (e.g., USD) for each DCA buy.
        self.buy_amount_usd = float(config.get("buy_amount_usd", 100.0))

        # --- State ---
        # The timestamp of the last successful buy. Must be timezone-aware.
        self.last_buy_time: Optional[datetime] = None

    def get_current_time(self) -> datetime:
        """Returns the current time as a timezone-aware datetime object in UTC."""
        return datetime.now(timezone.utc)

    def generate_signal(self, market: MarketSnapshot, portfolio) -> Signal:
        """
        Generates a buy signal if the DCA interval has passed since the last buy.
        """
        current_time = self.get_current_time()
        
        should_buy = False
        reason = ""

        if self.last_buy_time is None:
            # First trade ever for this strategy instance.
            should_buy = True
            reason = "First DCA buy"
        else:
            # Check if enough time has passed since the last buy.
            hours_since_last_buy = (current_time - self.last_buy_time).total_seconds() / 3600
            if hours_since_last_buy >= self.dca_interval_hours:
                should_buy = True
                reason = f"Interval of {self.dca_interval_hours}h passed"
            else:
                wait_hours = self.dca_interval_hours - hours_since_last_buy
                reason = f"Waiting for {wait_hours:.2f} more hours"

        if should_buy:
            # Check for sufficient cash
            if portfolio.cash < self.buy_amount_usd:
                return Signal("hold", reason="Insufficient cash for DCA buy")

            # Calculate size and create buy signal
            size = self.buy_amount_usd / market.current_price
            return Signal("buy", reason=reason, size=size)

        return Signal("hold", reason=reason)

    def on_trade(self, signal: Signal, execution_price: float, execution_size: float, timestamp: datetime):
        """
        This method is called by the trading engine after a trade is executed.
        It's the correct place to update the strategy's state.
        """
        if signal.action == "buy" and execution_size > 0:
            # Ensure the timestamp is timezone-aware (UTC) before storing it.
            if timestamp.tzinfo is None:
                aware_timestamp = timestamp.replace(tzinfo=timezone.utc)
            else:
                aware_timestamp = timestamp.astimezone(timezone.utc)
            
            self.last_buy_time = aware_timestamp
            print(f"DCA: Buy executed. Updating last_buy_time to {self.last_buy_time.isoformat()}")

    def get_state(self) -> Dict[str, Any]:
        """
        Serializes the strategy's state so it can be saved.
        The backtesting engine should call this to persist state.
        """
        if self.last_buy_time:
            return {"last_buy_time": self.last_buy_time.isoformat()}
        return {}

    def set_state(self, state: Dict[str, Any]):
        """
        Deserializes the state, allowing the strategy to resume from where it left off.
        The backtesting engine should call this at the start of a run.
        """
        if "last_buy_time" in state and state["last_buy_time"] is not None:
            # Convert the ISO format string back to a timezone-aware datetime object.
            self.last_buy_time = datetime.fromisoformat(state["last_buy_time"])
            print(f"DCA: Restored state. last_buy_time is {self.last_buy_time.isoformat()}")

# You would typically have a function to register the strategy with your trading engine.
# Example: register_strategy("fixed_dca", FixedDcaStrategy)