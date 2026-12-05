from fastapi import APIRouter, Depends, HTTPException, status

from src.BackendBackendapi.deps import RuntimeState, get_runtime
from src.BackendBackendmodels.portfolio import PortfolioValuation

router = APIRouter(prefix="/portfolios", tags=["portfolios"])


@router.get("/{client_id}", response_model=PortfolioValuation)
def get_portfolio_valuation(client_id: str, runtime: RuntimeState = Depends(get_runtime)) -> PortfolioValuation:
    cid = client_id.strip().upper()
    if cid not in runtime.runner.portfolios:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Client {cid} not found")

    client = runtime.registry.get(cid)
    state = runtime.runner.portfolios[cid]
    snap = runtime.market_engine.get_snapshot(as_of_date=runtime.runner.clock.current_date)
    return runtime.runner.accounting_engine.valuate(
        state=state,
        prices=snap.prices,
        as_of_date=snap.as_of_date,
        target_allocations=client.policy.target_allocations or None,
    )