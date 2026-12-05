from fastapi import APIRouter, Depends

from src.BackendBackendapi.deps import RuntimeState, get_runtime
from src.BackendBackendmodels.audit import AuditLogEntry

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


@router.get("/audit/{client_id}", response_model=list[AuditLogEntry])
def client_audit_history(client_id: str, runtime: RuntimeState = Depends(get_runtime)) -> list[AuditLogEntry]:
    cid = client_id.strip().upper()
    return [entry for entry in runtime.runner.execution_engine.audit_logs if entry.client_id == cid]