from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class ViolationReason(str, Enum):
    """Standardized compliance and risk breach codes."""

    MAX_SINGLE_POSITION_EXCEEDED = "MAX_SINGLE_POSITION_EXCEEDED"
    MAX_SECTOR_CONCENTRATION_EXCEEDED = "MAX_SECTOR_CONCENTRATION_EXCEEDED"
    MAX_GROSS_EXPOSURE_EXCEEDED = "MAX_GROSS_EXPOSURE_EXCEEDED"
    MIN_CASH_BUFFER_BREACHED = "MIN_CASH_BUFFER_BREACHED"
    MAX_DRAWDOWN_EXCEEDED = "MAX_DRAWDOWN_EXCEEDED"
    INSUFFICIENT_BUYING_POWER = "INSUFFICIENT_BUYING_POWER"
    UNSUPPORTED_ASSET = "UNSUPPORTED_ASSET"
    POLICY_RULE_VIOLATION = "POLICY_RULE_VIOLATION"



@dataclass
class AuditLogEntry:
    """Audit entry recorded during order execution, risk checks, or state transitions."""

    action: str
    actor: str = "system"
    portfolio_id: str | None = None
    client_id: str | None = None
    symbol: str | None = None
    status: str = "RECORDED"
    reason: str | None = None
    payload: dict[str, Any] = field(default_factory=dict)
    entry_id: str = field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict[str, Any]:
        return {
            "entry_id": self.entry_id,
            "action": self.action,
            "actor": self.actor,
            "portfolio_id": self.portfolio_id,
            "client_id": self.client_id,
            "symbol": self.symbol,
            "status": self.status,
            "reason": self.reason,
            "payload": dict(self.payload),
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class ComplianceVerdict:
    """Result of evaluating a portfolio, rebalance, or order against rules."""

    passed: bool
    approved: bool = True
    reasons: list[ViolationReason] = field(default_factory=list)
    violations: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)
    evaluated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        if self.reasons and self.passed:
            self.passed = False
        if not self.passed and self.approved:
            self.approved = False


