from decimal import Decimal, ROUND_HALF_UP
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from src.Backend.api.deps import RuntimeState, get_runtime
from src.Backend.engines.market_data import DEFAULT_METADATA
from src.Backend.engines.risk import compute_annualized_volatility, compute_max_drawdown
from src.Backend.models.policy import InvestmentPolicy, RiskProfile
from src.Backend.models.portfolio import PortfolioValuation
from src.Backend.models.risk import RiskAssessment
from src.Backend.simulation.metrics import PerformanceSnapshot

router = APIRouter(prefix="/portfolios", tags=["portfolios"])

CASH_Q = Decimal("0.01")


def _q2(val: Decimal) -> Decimal:
    return val.quantize(CASH_Q, rounding=ROUND_HALF_UP)


class FleetPortfolioSummary(BaseModel):
    client_id: str
    name: str
    risk_profile: RiskProfile
    policy_id: str
    initial_cash: Decimal
    cash_balance: Decimal
    positions_value: Decimal
    total_nav: Decimal
    cash_weight: Decimal
    equity_weight: Decimal
    cumulative_return: Decimal
    max_drawdown: Decimal
    annualized_volatility: Decimal | None = None
    max_equity_weight: Decimal
    min_cash_weight: Decimal
    restricted_tickers: list[str]
    positions_count: int
    risk_score: Decimal | None = None


class HoldingDetail(BaseModel):
    ticker: str
    sector: str
    asset_class: str
    quantity: Decimal
    avg_cost: Decimal
    current_price: Decimal
    market_value: Decimal
    unrealized_pnl: Decimal


class PortfolioDetailResponse(BaseModel):
    client_id: str
    name: str
    policy: InvestmentPolicy
    valuation: PortfolioValuation
    holdings: list[HoldingDetail]
    history: list[PerformanceSnapshot]
    latest_trace: list[str]
    risk_assessment: RiskAssessment | None = None


@router.get("", response_model=list[FleetPortfolioSummary])
def list_portfolio_summaries(runtime: RuntimeState = Depends(get_runtime)) -> list[FleetPortfolioSummary]:
    as_of = runtime.runner.clock.last_processed_date
    snap = runtime.market_engine.get_snapshot(as_of_date=as_of)
    items: list[FleetPortfolioSummary] = []

    for client in runtime.registry.list_all():
        cid = client.client_id
        state = runtime.runner.portfolios[cid]
        targets = client.policy.target_allocations or runtime.runner.latest_targets.get(cid)
        val = runtime.runner.accounting_engine.valuate(
            state=state,
            prices=snap.prices,
            as_of_date=snap.as_of_date,
            target_allocations=targets,
        )
        nav_hist = runtime.runner.nav_histories.get(cid, [state.initial_cash])
        risk = runtime.runner.latest_risk_assessments.get(cid)
        items.append(
            FleetPortfolioSummary(
                client_id=cid,
                name=client.name,
                risk_profile=client.policy.risk_profile,
                policy_id=client.policy.policy_id,
                initial_cash=client.initial_cash,
                cash_balance=val.cash_balance,
                positions_value=val.positions_value,
                total_nav=val.total_nav,
                cash_weight=val.cash_weight,
                equity_weight=val.equity_weight,
                cumulative_return=val.cumulative_return,
                max_drawdown=compute_max_drawdown(nav_hist),
                annualized_volatility=compute_annualized_volatility(nav_hist),
                max_equity_weight=client.policy.max_equity_weight,
                min_cash_weight=client.policy.min_cash_weight,
                restricted_tickers=client.policy.restricted_tickers,
                positions_count=sum(1 for p in state.positions.values() if p.quantity > Decimal("0")),
                risk_score=risk.risk_score if risk is not None else None,
            )
        )
    return items


@router.get("/{client_id}", response_model=PortfolioValuation)
def get_portfolio_valuation(client_id: str, runtime: RuntimeState = Depends(get_runtime)) -> PortfolioValuation:
    cid = client_id.strip().upper()
    if cid not in runtime.runner.portfolios:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Client {cid} not found")

    client = runtime.registry.get(cid)
    state = runtime.runner.portfolios[cid]
    snap = runtime.market_engine.get_snapshot(as_of_date=runtime.runner.clock.last_processed_date)
    targets = client.policy.target_allocations or runtime.runner.latest_targets.get(cid)
    return runtime.runner.accounting_engine.valuate(
        state=state,
        prices=snap.prices,
        as_of_date=snap.as_of_date,
        target_allocations=targets,
    )


@router.get("/{client_id}/detail", response_model=PortfolioDetailResponse)
def get_portfolio_detail(client_id: str, runtime: RuntimeState = Depends(get_runtime)) -> PortfolioDetailResponse:
    cid = client_id.strip().upper()
    if cid not in runtime.runner.portfolios:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Client {cid} not found")

    client = runtime.registry.get(cid)
    state = runtime.runner.portfolios[cid]
    snap = runtime.market_engine.get_snapshot(as_of_date=runtime.runner.clock.last_processed_date)
    targets = client.policy.target_allocations or runtime.runner.latest_targets.get(cid)
    val = runtime.runner.accounting_engine.valuate(
        state=state,
        prices=snap.prices,
        as_of_date=snap.as_of_date,
        target_allocations=targets,
    )

    holdings: list[HoldingDetail] = []
    for sym, pos in sorted(state.positions.items()):
        if pos.quantity <= Decimal("0"):
            continue
        px = snap.prices.get(sym, pos.avg_cost)
        mv = _q2(pos.quantity * px)
        cost_val = _q2(pos.quantity * pos.avg_cost)
        info = DEFAULT_METADATA.get(sym, {})
        holdings.append(
            HoldingDetail(
                ticker=sym,
                sector=str(info.get("sector", "UNCLASSIFIED")),
                asset_class=str(info.get("asset_class", "equity")),
                quantity=pos.quantity,
                avg_cost=pos.avg_cost,
                current_price=px,
                market_value=mv,
                unrealized_pnl=_q2(mv - cost_val),
            )
        )

    return PortfolioDetailResponse(
        client_id=cid,
        name=client.name,
        policy=client.policy,
        valuation=val,
        holdings=holdings,
        history=runtime.runner.snapshots_by_client.get(cid, []),
        latest_trace=runtime.runner.latest_traces.get(cid, []),
        risk_assessment=runtime.runner.latest_risk_assessments.get(cid),
    )
