from fastapi import APIRouter, Depends, HTTPException, status

from src.Backend.api.deps import RuntimeState, get_runtime
from src.Backend.models.client import ClientAccount, ClientCreateRequest, ClientSummaryResponse
from src.Backend.models.portfolio import PortfolioState

router = APIRouter(prefix="/clients", tags=["clients"])


@router.post("", response_model=ClientSummaryResponse, status_code=status.HTTP_201_CREATED)
def create_client(payload: ClientCreateRequest, runtime: RuntimeState = Depends(get_runtime)) -> ClientSummaryResponse:
    account = ClientAccount(
        client_id=payload.client_id,
        name=payload.name,
        initial_cash=payload.initial_cash,
        cash_balance=payload.initial_cash,
        policy=payload.policy,
    )
    try:
        registered = runtime.registry.register(account)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    runtime.runner.portfolios[registered.client_id] = PortfolioState(
        client_id=registered.client_id,
        initial_cash=registered.initial_cash,
        cash_balance=registered.cash_balance,
    )
    runtime.runner.nav_histories[registered.client_id] = [registered.cash_balance]
    runtime.runner.snapshots_by_client[registered.client_id] = []

    return ClientSummaryResponse(
        client_id=registered.client_id,
        name=registered.name,
        risk_profile=registered.policy.risk_profile,
        policy_id=registered.policy.policy_id,
        initial_cash=registered.initial_cash,
        cash_balance=registered.cash_balance,
        max_equity_weight=registered.policy.max_equity_weight,
        min_cash_weight=registered.policy.min_cash_weight,
        restricted_tickers=registered.policy.restricted_tickers,
    )


@router.get("", response_model=list[ClientSummaryResponse])
def list_clients(runtime: RuntimeState = Depends(get_runtime)) -> list[ClientSummaryResponse]:
    summaries = runtime.registry.summaries()
    for item in summaries:
        live_state = runtime.runner.portfolios.get(item.client_id)
        if live_state is not None:
            item.cash_balance = live_state.cash_balance
    return summaries
