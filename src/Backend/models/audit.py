from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from typing import Any
from uuid import uuid4


def _normalize_for_hash(value: Any) -> Any:
    if isinstance(value, Decimal):
        return format(value.normalize(), "f")
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc).isoformat()
    if isinstance(value, dict):
        return {str(k): _normalize_for_hash(v) for k, v in sorted(value.items(), key=lambda item: str(item[0]))}
    if isinstance(value, (list, tuple)):
        return [_normalize_for_hash(item) for item in value]
    return value


def compute_payload_hash(payload: dict[str, Any]) -> str:
    """Produces a deterministic SHA-256 hex digest for an audit payload."""
    canonical = json.dumps(_normalize_for_hash(payload), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class AuditEvent:
    """Immutable record of a portfolio, risk, simulation, or compliance action."""

    event_id: str
    event_type: str
    actor: str
    portfolio_id: str | None
    summary: str
    payload_hash: str
    previous_hash: str | None
    timestamp: datetime
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "actor": self.actor,
            "portfolio_id": self.portfolio_id,
            "summary": self.summary,
            "payload_hash": self.payload_hash,
            "previous_hash": self.previous_hash,
            "timestamp": self.timestamp.isoformat(),
            "metadata": _normalize_for_hash(self.metadata),
        }


class AuditTrailEngine:
    """In-memory / session audit log with hash-chaining for tamper detection."""

    def __init__(self) -> None:
        self._events: list[AuditEvent] = []

    def record(
        self,
        event_type: str,
        actor: str,
        summary: str,
        payload: dict[str, Any] | None = None,
        portfolio_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AuditEvent:
        clean_payload = payload or {}
        previous_hash = self._events[-1].payload_hash if self._events else None
        combined_for_hash = {
            "event_type": event_type,
            "actor": actor,
            "portfolio_id": portfolio_id,
            "summary": summary,
            "previous_hash": previous_hash,
            "payload": clean_payload,
        }
        event = AuditEvent(
            event_id=str(uuid4()),
            event_type=event_type,
            actor=actor,
            portfolio_id=portfolio_id,
            summary=summary,
            payload_hash=compute_payload_hash(combined_for_hash),
            previous_hash=previous_hash,
            timestamp=datetime.now(timezone.utc),
            metadata=metadata or {},
        )
        self._events.append(event)
        return event

    def list_events(
        self,
        portfolio_id: str | None = None,
        event_type: str | None = None,
    ) -> list[AuditEvent]:
        results = self._events
        if portfolio_id is not None:
            results = [e for e in results if e.portfolio_id == portfolio_id]
        if event_type is not None:
            results = [e for e in results if e.event_type == event_type]
        return list(results)

    def verify_chain(self) -> bool:
        """Verifies that every event links cleanly to the previous event's hash."""
        expected_prev: str | None = None
        for event in self._events:
            if event.previous_hash != expected_prev:
                return False
            expected_prev = event.payload_hash
        return True