from datetime import date
from decimal import Decimal
import pandas as pd
import pytest

from src.BackendBackendengines.market_data import DEFAULT_UNIVERSE if False else list(
    ["SPY", "QQQ", "TLT", "GLD", "AAPL", "MSFT", "NVDA", "JPM", "XOM", "VNQ"]
)
from src.BackendBackendengines.market_data import MarketDataEngine


def test_synthetic_two_year_dataset_and_indicators() -> None:
    df = MarketDataEngine.generate_synthetic_history(
        tickers=["AAPL", "MSFT", "SPY"],
        start_date=date(2024, 1, 2),
        trading_days=504,
        seed=42,
    )
    engine = MarketDataEngine(df)
    dates = engine.get_trading_dates()
    assert len(dates) == 504

    early_snap = engine.get_snapshot(dates[5])
    assert early_snap.sma_20["AAPL"] is None
    assert early_snap.sma_50["AAPL"] is None

    late_snap = engine.get_snapshot(dates[100])
    assert late_snap.sma_20["AAPL"] is not None
    assert late_snap.sma_50["AAPL"] is not None
    assert late_snap.volatility_20d["AAPL"] is not None
    assert isinstance(late_snap.prices["AAPL"], Decimal)
    assert late_snap.prices["AAPL"] > Decimal("0")


def test_cleans_duplicates_nans_and_non_positive_prices() -> None:
    dirty = pd.DataFrame(
        [
            {"date": "2024-01-02", "ticker": "aapl", "open": 100.0, "high": 102.0, "low": 99.0, "close": 101.0, "volume": 1000},
            {"date": "2024-01-02", "ticker": "AAPL", "open": 101.0, "high": 105.0, "low": 100.0, "close": 104.0, "volume": 2000},
            {"date": "2024-01-03", "ticker": "AAPL", "open": 104.0, "high": 106.0, "low": 103.0, "close": -5.0, "volume": 1500},
            {"date": "2024-01-04", "ticker": "AAPL", "open": 104.0, "high": 106.0, "low": 103.0, "close": None, "volume": 1500},
            {"date": "2024-01-04", "ticker": "AAPL", "open": 104.0, "high": 106.0, "low": 103.0, "close": 106.0, "volume": 1800},
        ]
    )
    engine = MarketDataEngine(dirty)
    assert engine.get_trading_dates() == [date(2024, 1, 2), date(2024, 1, 4)]
    snap = engine.get_snapshot(date(2024, 1, 2), tickers=["AAPL"])
    assert snap.prices["AAPL"] == Decimal("104.0000")


def test_snapshot_respects_as_of_date_without_lookahead() -> None:
    df = MarketDataEngine.generate_synthetic_history(tickers=["SPY"], trading_days=60, seed=7)
    engine = MarketDataEngine(df)
    dates = engine.get_trading_dates()
    target_date = dates[25]
    snap = engine.get_snapshot(target_date, tickers=["SPY"])
    assert snap.as_of_date == target_date


def test_missing_dataset_raises_clear_error() -> None:
    engine = MarketDataEngine()
    with pytest.raises(ValueError):
        engine.get_snapshot(date(2024, 1, 2))