from datetime import date
from decimal import Decimal
import pandas as pd
import pytest

from src.Backend.engines.client_generator import DEFAULT_UNIVERSE
from src.Backend.engines.market_data import MarketDataEngine


def test_default_universe_has_expected_tickers() -> None:
    assert len(DEFAULT_UNIVERSE) >= 1
    assert "SPY" in DEFAULT_UNIVERSE


def test_synthetic_two_year_dataset_and_indicators() -> None:
    tickers = ["AAPL", "MSFT", "SPY"]
    df = MarketDataEngine.generate_synthetic_history(
        tickers=tickers,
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
    assert Decimal(str(snap.prices["AAPL"])) == Decimal("104")


def test_snapshot_respects_as_of_date_without_lookahead() -> None:
    base_df = MarketDataEngine.generate_synthetic_history(
        tickers=["SPY"],
        start_date=date(2024, 1, 2),
        trading_days=60,
        seed=7,
    )
    engine_before = MarketDataEngine(base_df)
    dates = engine_before.get_trading_dates()
    target_date = dates[25]
    snap_before = engine_before.get_snapshot(target_date, tickers=["SPY"])

    # Spike future prices after target_date and verify target_date snapshot is unchanged
    mutated_df = base_df.copy()
    future_mask = pd.to_datetime(mutated_df["date"]).dt.date > target_date
    mutated_df.loc[future_mask, "close"] = mutated_df.loc[future_mask, "close"] * 100

    engine_after = MarketDataEngine(mutated_df)
    snap_after = engine_after.get_snapshot(target_date, tickers=["SPY"])

    assert snap_before.as_of_date == target_date
    assert snap_after.as_of_date == target_date
    assert snap_before.prices["SPY"] == snap_after.prices["SPY"]
    assert snap_before.sma_20["SPY"] == snap_after.sma_20["SPY"]


def test_missing_dataset_raises_clear_error() -> None:
    engine = MarketDataEngine()
    with pytest.raises(ValueError):
        engine.get_snapshot(date(2024, 1, 2))
