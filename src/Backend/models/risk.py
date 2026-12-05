from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


class RiskMetrics(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_id: str
    gross_exposure_weight: Decimal = Field(..., ge=Decimal("0"))
    net_exposure_weight: Decimal
    max_single_asset_weight: Decimal = Field(..., ge=Decimal("0"))
    top_concentrated_ticker: str | None = None
    sector_exposures: dict[str, Decimal] = Field(default_factory=dict)
    max_sector_weight: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))
    annualized_volatility: Decimal | None = None
    max_drawdown: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))
    max_liquidity_participation: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))


class RiskWarning(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    severity: str  # "LOW" | "MEDIUM" | "HIGH"
    message: str


class RiskAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_id: str
    passed: bool
    risk_score: Decimal = Field(..., ge=Decimal("0"), le=Decimal("100"))
    metrics: RiskMetrics
    warnings: list[RiskWarning] = Field(default_factory=list)
    breaches: list[str] = Field(default_factory=list)