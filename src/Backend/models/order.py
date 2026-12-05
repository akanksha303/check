from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field, field_validator


class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderStatus(str, Enum):
    PROPOSED = "PROPOSED"
    RISK_CHECK = "RISK_CHECK"
    COMPLIANCE_CHECK = "COMPLIANCE_CHECK"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXECUTED = "EXECUTED"
    PORTFOLIO_UPDATED = "PORTFOLIO_UPDATED"
    AUDIT_LOGGED = "AUDIT_LOGGED"


class OrderRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    order_id: str = Field(..., min_length=1, max_length=64)
    idempotency_key: str = Field(..., min_length=1, max_length=128)
    client_id: str = Field(..., min_length=1, max_length=32)
    ticker: str = Field(..., min_length=1, max_length=16)
    side: OrderSide
    quantity: Decimal = Field(..., gt=Decimal("0"))
    price: Decimal = Field(..., gt=Decimal("0"))
    notional: Decimal = Field(..., ge=Decimal("0"))
    status: OrderStatus = OrderStatus.PROPOSED
    rejection_reasons: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("ticker")
    @classmethod
    def normalize_ticker(cls, value: str) -> str:
        return value.strip().upper()


class TransactionRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    transaction_id: str = Field(..., min_length=1, max_length=64)
    order_id: str = Field(..., min_length=1, max_length=64)
    client_id: str = Field(..., min_length=1, max_length=32)
    ticker: str = Field(..., min_length=1, max_length=16)
    side: OrderSide
    quantity: Decimal = Field(..., gt=Decimal("0"))
    price: Decimal = Field(..., gt=Decimal("0"))
    notional: Decimal = Field(..., gt=Decimal("0"))
    cash_after: Decimal = Field(..., ge=Decimal("0"))
    executed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ExecutionOutcome(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order: OrderRecord
    transaction: TransactionRecord | None = None
    duplicate_prevented: bool = False
    audit_events: list[str] = Field(default_factory=list)