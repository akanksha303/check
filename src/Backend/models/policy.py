from decimal import Decimal
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class RiskProfile(str, Enum):
    CONSERVATIVE = "conservative"
    MODERATE = "moderate"
    AGGRESSIVE = "aggressive"


class InvestmentPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    policy_id: str = Field(..., min_length=1, max_length=64)
    risk_profile: RiskProfile
    max_equity_weight: Decimal = Field(..., ge=Decimal("0"), le=Decimal("1"))
    min_cash_weight: Decimal = Field(..., ge=Decimal("0"), le=Decimal("1"))
    max_single_position_weight: Decimal = Field(default=Decimal("0.25"), gt=Decimal("0"), le=Decimal("1"))
    max_sector_weight: Decimal = Field(default=Decimal("0.45"), gt=Decimal("0"), le=Decimal("1"))
    max_daily_turnover_weight: Decimal = Field(default=Decimal("0.20"), gt=Decimal("0"), le=Decimal("1"))
    target_allocations: dict[str, Decimal] = Field(default_factory=dict)
    allowed_tickers: list[str] = Field(default_factory=list)
    restricted_tickers: list[str] = Field(default_factory=list)

    @field_validator("allowed_tickers", "restricted_tickers", mode="before")
    @classmethod
    def normalize_tickers(cls, value: list[str] | None) -> list[str]:
        if not value:
            return []
        cleaned = {item.strip().upper() for item in value if isinstance(item, str) and item.strip()}
        return sorted(cleaned)

    @field_validator("target_allocations", mode="before")
    @classmethod
    def normalize_allocations(cls, value: dict[str, Decimal | float | int | str] | None) -> dict[str, Decimal]:
        if not value:
            return {}
        normalized: dict[str, Decimal] = {}
        for ticker, weight in value.items():
            symbol = ticker.strip().upper()
            dec_weight = Decimal(str(weight))
            if dec_weight < Decimal("0") or dec_weight > Decimal("1"):
                raise ValueError(f"Target weight for {symbol} out of [0, 1] range: {dec_weight}")
            normalized[symbol] = dec_weight
        return normalized

    @model_validator(mode="after")
    def verify_policy_invariants(self) -> "InvestmentPolicy":
        if self.min_cash_weight + self.max_equity_weight > Decimal("1"):
            raise ValueError(
                f"min_cash_weight ({self.min_cash_weight}) + max_equity_weight ({self.max_equity_weight}) "
                "cannot exceed 1.0"
            )

        overlap = set(self.allowed_tickers) & set(self.restricted_tickers)
        if overlap:
            raise ValueError(f"Tickers cannot be both allowed and restricted: {sorted(overlap)}")

        if self.target_allocations:
            total_target = sum(self.target_allocations.values(), Decimal("0"))
            if total_target > Decimal("1"):
                raise ValueError(f"Sum of target_allocations ({total_target}) cannot exceed 1.0")

            for symbol, weight in self.target_allocations.items():
                if symbol == "CASH":
                    if weight < self.min_cash_weight:
                        raise ValueError(
                            f"Target CASH ({weight}) violates min_cash_weight ({self.min_cash_weight})"
                        )
                    continue

                if symbol in self.restricted_tickers:
                    raise ValueError(f"Restricted asset {symbol} cannot appear in target_allocations")

                if self.allowed_tickers and symbol not in self.allowed_tickers:
                    raise ValueError(f"Asset {symbol} is not in allowed_tickers")

                if weight > self.max_single_position_weight:
                    raise ValueError(
                        f"Target weight ({weight}) for {symbol} exceeds "
                        f"max_single_position_weight ({self.max_single_position_weight})"
                    )

        return self