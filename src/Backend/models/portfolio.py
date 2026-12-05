from datetime import date
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, field_validator


class Position(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    ticker: str = Field(..., min_length=1, max_length=16)
    quantity: Decimal = Field(..., ge=Decimal("0"))
    avg_cost: Decimal = Field(..., ge=Decimal("0"))

    @field_validator("ticker")
    @classmethod
    def normalize_ticker(cls, value: str) -> str:
        return value.strip().upper()


class AllocationItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticker: str
    market_value: Decimal
    weight: Decimal
    target_weight: Decimal | None = None
    drift: Decimal | None = None


class PortfolioValuation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_id: str
    as_of_date: date
    cash_balance: Decimal
    positions_value: Decimal
    total_nav: Decimal
    cash_weight: Decimal
    equity_weight: Decimal
    cumulative_return: Decimal
    allocations: list[AllocationItem] = Field(default_factory=list)


class PortfolioState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_id: str
    initial_cash: Decimal = Field(..., gt=Decimal("0"))
    cash_balance: Decimal = Field(..., ge=Decimal("0"))
    positions: dict[str, Position] = Field(default_factory=dict)

    @field_validator("positions", mode="before")
    @classmethod
    def normalize_positions(cls, value: dict[str, Position | dict] | None) -> dict[str, Position]:
        if not value:
            return {}
        normalized: dict[str, Position] = {}
        for ticker, pos in value.items():
            key = ticker.strip().upper()
            item = pos if isinstance(pos, Position) else Position(**pos)
            if item.quantity > Decimal("0"):
                normalized[key] = item
        return normalized