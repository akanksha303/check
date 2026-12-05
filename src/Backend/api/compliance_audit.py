from fastapi import APIRouter, Depends, Query

from src.Backend.api.deps import RuntimeState, get_runtime
from src.Backend.models.audit import AuditLogEntry

router = APIRouter(tags=["compliance", "audit"])


@router.get("/compliance/summary")
def compliance_summary(runtime: RuntimeState = Depends(get_runtime)) -> dict[str, int]:
    summary = runtime.runner.summarize()
    return {
        "total_orders_evaluated": summary.total_orders_evaluated,
        "total_orders_executed": summary.total_orders_executed,
        "total_orders_rejected": summary.total_orders_rejected,
        "executed_compliance_violations": summary.executed_compliance_violations,
    }


@router.get("/audit", response_model=list[AuditLogEntry])
def list_audit_logs(
    client_id: str | None = Query(default=None),
    event_type: str | None = Query(default=None),
    limit: int = Query(default=200, ge=1, le=1000),
    runtime: RuntimeState = Depends(get_runtime),
) -> list[AuditLogEntry]:
    logs = runtime.runner.execution_engine.audit_logs
    if client_id:
        cid = client_id.strip().upper()
        logs = [entry for entry in logs if entry.client_id == cid]
    if event_type:
        ev = event_type.strip().upper()
        logs = [entry for entry in logs if entry.event_type.upper() == ev]
    return list(reversed(logs))[:limit]


@router.get("/audit/{client_id}", response_model=list[AuditLogEntry])
def client_audit_history(client_id: str, runtime: RuntimeState = Depends(get_runtime)) -> list[AuditLogEntry]:
    cid = client_id.strip().upper()
    return [entry for entry in runtime.runner.execution_engine.audit_logs if entry.client_id == cid]
