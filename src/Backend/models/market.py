from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class AssetMetadata:
    """Metadata describing a tradable instrument or ETF."""

    ticker: str
    name: str | None = None
    asset_class: str = "EQUITY"
    sector: str = "UNCLASSIFIED"
    currency: str = "USD"
    exchange: str | None = None
    avg_daily_dollar_volume: Decimal | float | int | None = None


@dataclass(frozen=True)
class PriceBar:
    """Single OHLCV bar for a ticker on a given trading date."""

    as_of_date: date
    ticker: str
    open_price: Decimal
    high_price: Decimal
    low_price: Decimal
    close_price: Decimal
    volume: int = 0


@dataclass
class MarketSnapshot:
    """Point-in-time market state and technical indicators."""

    as_of_date: date
    prices: dict[str, Decimal] = field(default_factory=dict)
    daily_returns: dict[str, float] = field(default_factory=dict)
    sma_20: dict[str, float | None] = field(default_factory=dict)
    sma_50: dict[str, float | None] = field(default_factory=dict)
    volatility_20d: dict[str, float | None] = field(default_factory=dict)