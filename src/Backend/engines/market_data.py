from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
import numpy as np
import pandas as pd

from src.Backend.models.market import AssetMetadata, MarketSnapshot, PriceBar

QUANT_4 = Decimal("0.0001")

DEFAULT_METADATA: dict[str, dict[str, object]] = {
    "SPY": {"asset_class": "etf", "sector": "Broad Equity", "avg_daily_dollar_volume": "25000000000"},
    "QQQ": {"asset_class": "etf", "sector": "Technology", "avg_daily_dollar_volume": "14000000000"},
    "TLT": {"asset_class": "etf", "sector": "Rates / Bonds", "avg_daily_dollar_volume": "2500000000"},
    "GLD": {"asset_class": "etf", "sector": "Commodities", "avg_daily_dollar_volume": "1500000000"},
    "AAPL": {"asset_class": "equity", "sector": "Technology", "avg_daily_dollar_volume": "8000000000"},
    "MSFT": {"asset_class": "equity", "sector": "Technology", "avg_daily_dollar_volume": "7500000000"},
    "NVDA": {"asset_class": "equity", "sector": "Technology", "avg_daily_dollar_volume": "18000000000"},
    "JPM": {"asset_class": "equity", "sector": "Financials", "avg_daily_dollar_volume": "2200000000"},
    "XOM": {"asset_class": "equity", "sector": "Energy", "avg_daily_dollar_volume": "2400000000"},
    "VNQ": {"asset_class": "etf", "sector": "Real Estate", "avg_daily_dollar_volume": "900000000"},
}

INDICATOR_COLUMNS = ["return_1d", "sma_20", "sma_50", "vol_20d"]
BASE_COLUMNS = ["date", "ticker", "open", "high", "low", "close", "volume"]
ALL_COLUMNS = BASE_COLUMNS + INDICATOR_COLUMNS


def _to_dec(value: float | int | str | Decimal) -> Decimal:
    return Decimal(str(value)).quantize(QUANT_4, rounding=ROUND_HALF_UP)


class MarketDataEngine:
    """Loads, validates, cleans, and serves point-in-time market data and technical indicators."""

    def __init__(
        self,
        prices_df: pd.DataFrame | None = None,
        metadata: dict[str, AssetMetadata] | None = None,
    ) -> None:
        self.metadata: dict[str, AssetMetadata] = metadata or {
            ticker: AssetMetadata(
                ticker=ticker,
                asset_class=str(info["asset_class"]),
                sector=str(info["sector"]),
                avg_daily_dollar_volume=Decimal(str(info["avg_daily_dollar_volume"])),
            )
            for ticker, info in DEFAULT_METADATA.items()
        }
        self._df: pd.DataFrame = pd.DataFrame(columns=ALL_COLUMNS)
        if prices_df is not None and not prices_df.empty:
            self.load_dataframe(prices_df)

    @classmethod
    def load_metadata_from_json(cls, path: Path) -> dict[str, AssetMetadata]:
        raw = json.loads(path.read_text(encoding="utf-8"))
        parsed: dict[str, AssetMetadata] = {}
        for ticker, item in raw.items():
            sym = ticker.strip().upper()
            payload = dict(item)
            if "avg_daily_dollar_volume" in payload and payload["avg_daily_dollar_volume"] is not None:
                payload["avg_daily_dollar_volume"] = Decimal(str(payload["avg_daily_dollar_volume"]))
            meta = AssetMetadata(ticker=sym, **payload)
            parsed[meta.ticker] = meta
        return parsed

    @classmethod
    def generate_synthetic_history(
        cls,
        tickers: list[str],
        start_date: date = date(2024, 1, 2),
        trading_days: int = 504,
        seed: int = 42,
    ) -> pd.DataFrame:
        """Deterministic ~2-year (504 trading days) geometric random walk for offline/reproducible runs."""
        rng = np.random.default_rng(seed)
        dates: list[date] = []
        current = start_date
        while len(dates) < trading_days:
            if current.weekday() < 5:
                dates.append(current)
            current += timedelta(days=1)

        base_prices = {
            "SPY": 470.0,
            "QQQ": 405.0,
            "TLT": 94.0,
            "GLD": 190.0,
            "AAPL": 185.0,
            "MSFT": 375.0,
            "NVDA": 49.0,
            "JPM": 170.0,
            "XOM": 100.0,
            "VNQ": 88.0,
        }

        rows: list[dict[str, object]] = []
        for idx, raw_ticker in enumerate(tickers):
            ticker = raw_ticker.strip().upper()
            s0 = base_prices.get(ticker, 100.0 + idx * 15.0)
            drift = 0.00035
            sigma = 0.014
            shocks = rng.normal(loc=drift, scale=sigma, size=trading_days)
            closes = s0 * np.exp(np.cumsum(shocks))

            for d_idx, dt in enumerate(dates):
                close_val = float(closes[d_idx])
                prev_close = float(closes[d_idx - 1]) if d_idx > 0 else float(s0)
                open_val = prev_close
                spread = abs(float(rng.normal(0.0, 0.006))) * close_val
                high_val = max(open_val, close_val) + spread
                low_val = max(0.01, min(open_val, close_val) - spread)
                vol = int(rng.integers(1_000_000, 50_000_000))
                rows.append(
                    {
                        "date": dt,
                        "ticker": ticker,
                        "open": open_val,
                        "high": high_val,
                        "low": low_val,
                        "close": close_val,
                        "volume": vol,
                    }
                )

        return pd.DataFrame(rows)

    @classmethod
    def fetch_yfinance(cls, tickers: list[str], start_date: date, end_date: date) -> pd.DataFrame:
        """Fetch historical OHLCV data via yfinance and normalize column names."""
        import yfinance as yf

        normalized = sorted({t.strip().upper() for t in tickers if t.strip()})
        raw = yf.download(
            tickers=normalized,
            start=start_date.isoformat(),
            end=end_date.isoformat(),
            auto_adjust=True,
            progress=False,
            group_by="ticker",
        )
        if raw is None or raw.empty:
            raise ValueError("yfinance returned an empty dataset")

        records: list[dict[str, object]] = []
        is_multi = isinstance(raw.columns, pd.MultiIndex)

        for dt, row in raw.iterrows():
            bar_date = dt.date() if hasattr(dt, "date") else pd.to_datetime(dt).date()
            for ticker in normalized:
                try:
                    sub = row[ticker] if is_multi else row
                    close_val = float(sub["Close"])
                    if np.isnan(close_val):
                        continue
                    open_val = float(sub.get("Open", close_val))
                    high_val = float(sub.get("High", close_val))
                    low_val = float(sub.get("Low", close_val))
                    raw_vol = sub.get("Volume", 0)
                    vol_val = 0 if pd.isna(raw_vol) else int(float(raw_vol))
                except (KeyError, TypeError, ValueError):
                    continue

                records.append(
                    {
                        "date": bar_date,
                        "ticker": ticker,
                        "open": open_val,
                        "high": high_val,
                        "low": low_val,
                        "close": close_val,
                        "volume": vol_val,
                    }
                )

        return pd.DataFrame(records)

    def load_dataframe(self, df: pd.DataFrame) -> None:
        """Validate, clean, sort, and compute point-in-time indicators per ticker."""
        required = {"date", "ticker", "close"}
        if not required.issubset(df.columns):
            raise ValueError(f"Missing required market data columns: {sorted(required - set(df.columns))}")

        clean = df.copy()
        clean["date"] = pd.to_datetime(clean["date"], errors="coerce").dt.date
        clean["ticker"] = clean["ticker"].astype(str).str.strip().str.upper()

        for col in ("open", "high", "low", "close"):
            if col not in clean.columns:
                clean[col] = clean["close"]
            clean[col] = pd.to_numeric(clean[col], errors="coerce")

        if "volume" not in clean.columns:
            clean["volume"] = 0
        clean["volume"] = pd.to_numeric(clean["volume"], errors="coerce").fillna(0).astype(int)

        clean = clean.dropna(subset=["date", "ticker", "close"])
        clean = clean[clean["ticker"] != ""]
        clean = clean[clean["close"] > 0]
        clean = clean[clean["volume"] >= 0]
        clean = clean.sort_values(["ticker", "date"]).drop_duplicates(subset=["ticker", "date"], keep="last")

        enriched_frames: list[pd.DataFrame] = []
        for _, grp in clean.groupby("ticker", sort=True):
            g = grp.sort_values("date").copy()
            g["return_1d"] = g["close"].pct_change()
            g["sma_20"] = g["close"].rolling(window=20, min_periods=20).mean()
            g["sma_50"] = g["close"].rolling(window=50, min_periods=50).mean()
            g["vol_20d"] = g["return_1d"].rolling(window=20, min_periods=20).std() * np.sqrt(252)
            enriched_frames.append(g[ALL_COLUMNS])

        self._df = (
            pd.concat(enriched_frames, ignore_index=True)
            if enriched_frames
            else pd.DataFrame(columns=ALL_COLUMNS)
        )

    def save_parquet(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._df.to_parquet(path, index=False)

    def load_parquet(self, path: Path) -> None:
        self.load_dataframe(pd.read_parquet(path))

    def get_trading_dates(self) -> list[date]:
        if self._df.empty:
            return []
        return sorted(self._df["date"].unique().tolist())

    def get_snapshot(self, as_of_date: date, tickers: list[str] | None = None) -> MarketSnapshot:
        """Return point-in-time prices and indicators on or before `as_of_date` (no look-ahead)."""
        if self._df.empty:
            raise ValueError("MarketDataEngine has no loaded data")

        sub = self._df[self._df["date"] <= as_of_date]
        if sub.empty:
            raise ValueError(f"No market data available on or before {as_of_date}")

        if tickers:
            allowed = {t.strip().upper() for t in tickers if t.strip()}
            sub = sub[sub["ticker"].isin(allowed)]

        if sub.empty:
            raise ValueError(f"No market data available for requested tickers on or before {as_of_date}")

        latest_per_ticker = sub.sort_values("date").groupby("ticker", as_index=False).last()
        snapshot_date = max(latest_per_ticker["date"].tolist())

        prices: dict[str, Decimal] = {}
        daily_returns: dict[str, float] = {}
        sma_20: dict[str, float | None] = {}
        sma_50: dict[str, float | None] = {}
        volatility_20d: dict[str, float | None] = {}

        for _, row in latest_per_ticker.iterrows():
            t = str(row["ticker"])
            prices[t] = _to_dec(float(row["close"]))
            ret = row["return_1d"]
            daily_returns[t] = 0.0 if pd.isna(ret) else float(ret)
            s20 = row["sma_20"]
            sma_20[t] = None if pd.isna(s20) else float(s20)
            s50 = row["sma_50"]
            sma_50[t] = None if pd.isna(s50) else float(s50)
            v20 = row["vol_20d"]
            volatility_20d[t] = None if pd.isna(v20) else float(v20)

        return MarketSnapshot(
            as_of_date=snapshot_date,
            prices=prices,
            daily_returns=daily_returns,
            sma_20=sma_20,
            sma_50=sma_50,
            volatility_20d=volatility_20d,
        )

    def get_bar(self, as_of_date: date, ticker: str) -> PriceBar | None:
        sym = ticker.strip().upper()
        sub = self._df[(self._df["date"] == as_of_date) & (self._df["ticker"] == sym)]
        if sub.empty:
            return None
        row = sub.iloc[-1]
        return PriceBar(
            as_of_date=row["date"],
            ticker=sym,
            open_price=_to_dec(float(row["open"])),
            high_price=_to_dec(float(row["high"])),
            low_price=_to_dec(float(row["low"])),
            close_price=_to_dec(float(row["close"])),
            volume=int(row["volume"]),
        )