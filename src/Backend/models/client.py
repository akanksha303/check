from datetime import datetime, timezone
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from src.BackendBackendmodels.policy import InvestmentPolicy, RiskProfile


class ClientAccount(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    client_id: str = Field(..., min_length=1, max_length=32)
    name: str = Field(..., min_length=1, max_length=120)
    initial_cash: Decimal = Field(..., gt=Decimal("0"))
    cash_balance: Decimal = Field(..., ge=Decimal("0"))
    policy: InvestmentPolicy
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("client_id")
    @classmethod
    def normalize_client_id(cls, value: str) -> str:
        return value.strip().upper()

    @model_validator(mode="after")
    def verify_account_state(self) -> "ClientAccount":
        min_required_cash = self.initial_cash * self.policy.min_cash_weight
        if self.cash_balance < min_required_cash:
            raise ValueError(
                f"Initial cash_balance ({self.cash_balance}) is below required minimum cash "
                f"({min_required_cash}) for policy {self.policy.policy_id}"
            )
        return self


class ClientCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    client_id: str = Field(..., min_length=1, max_length=32)
    name: str = Field(..., min_length=1, max_length=120)
    initial_cash: Decimal = Field(..., gt=Decimal("0"))
    policy: InvestmentPolicy


class ClientSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    client_id: str
    name: str
    risk_profile: RiskProfile
    policy_id: str
    initial_cash: Decimal
    cash_balance: Decimal
    max_equity_weight: Decimal
    min_cash_weight: Decimal
    restricted_tickers: list[str]