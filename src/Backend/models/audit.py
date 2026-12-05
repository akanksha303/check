from datetime import datetime, timezone
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


class ViolationReason(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    message: str


class ComplianceVerdict(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_id: str
    policy_id: str
    ticker: str
    action: str
    approved: bool
    projected_nav: Decimal
    projected_cash: Decimal
    projected_cash_weight: Decimal
    projected_equity_weight: Decimal
    projected_position_weight: Decimal
    violations: list[ViolationReason] = Field(default_factory=list)


class AuditLogEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    audit_id: str
    client_id: str
    order_id: str | None = None
    event_type: str
    actor: str
    approved: bool | None = None
    reason: str
    metadata: dict[str, str] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
