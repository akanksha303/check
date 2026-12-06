from datetime import date
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from src.Backend.api.deps import RuntimeState, get_runtime
from src.Backend.config import settings
from src.Backend.engines.market_data import DEFAULT_METADATA
from src.Backend.models.order import ExecutionOutcome, OrderSide
from src.Backend.simulation.metrics import SimulationSummary
from src.Backend.simulation.runner import SimulationStatus

router = APIRouter(prefix="/simulation", tags=["simulation"])


class SimulationRunRequest(BaseModel):
    max_steps: int | None = Field(default=None, ge=1, le=2000)


class SimulationResetRequest(BaseModel):
    seed: int = Field(default=settings.simulation_seed)
    client_count: int = Field(default=settings.default_client_count, ge=1, le=200)
    trading_days: int = Field(default=settings.default_trading_days, ge=5, le=1008)


class TestOrderRequest(BaseModel):
    client_id: str
    ticker: str
    side: OrderSide
    quantity: Decimal = Field(..., gt=Decimal("0"))
    idempotency_key: str | None = None


class StressTestRequest(BaseModel):
    shock_pct: float = Field(default=-0.20, ge=-0.80, le=0.50)
    steps: int = Field(default=5, ge=1, le=30)


class StressTestResponse(BaseModel):
    shock_pct: float
    steps_run: int
    summary: SimulationSummary
    orders_evaluated_delta: int
    orders_executed_delta: int
    orders_rejected_delta: int
    executed_compliance_violations: int


class MarketAssetItem(BaseModel):
    ticker: str
    sector: str
    asset_class: str
    price: Decimal
    daily_return: float
    sma_20: float | None = None
    sma_50: float | None = None
    volatility_20d: float | None = None
    signal: str


class MarketLatestResponse(BaseModel):
    as_of_date: date
    market_regime: str
    assets: list[MarketAssetItem]


@router.get("/current", response_model=SimulationSummary)
def get_current_simulation(runtime: RuntimeState = Depends(get_runtime)) -> SimulationSummary:
    return runtime.runner.summarize()


@router.post("/start", response_model=SimulationSummary)
def start_simulation(
    req: SimulationRunRequest | None = None,
    runtime: RuntimeState = Depends(get_runtime),
) -> SimulationSummary:
    if runtime.runner.status == SimulationStatus.PAUSED:
        runtime.runner.resume()
    steps = req.max_steps if req is not None else None
    return runtime.runner.run_until_complete(max_steps=steps)


@router.post("/pause", response_model=dict[str, str])
def pause_simulation(runtime: RuntimeState = Depends(get_runtime)) -> dict[str, str]:
    status_val = runtime.runner.pause()
    return {"simulation_id": runtime.runner.simulation_id, "status": status_val.value}


@router.post("/resume", response_model=dict[str, str])
def resume_simulation(runtime: RuntimeState = Depends(get_runtime)) -> dict[str, str]:
    status_val = runtime.runner.resume()
    return {"simulation_id": runtime.runner.simulation_id, "status": status_val.value}


@router.post("/reset", response_model=SimulationSummary)
def reset_simulation(
    req: SimulationResetRequest | None = None,
    runtime: RuntimeState = Depends(get_runtime),
) -> SimulationSummary:
    cfg = req or SimulationResetRequest()
    runner = runtime.reset(seed=cfg.seed, client_count=cfg.client_count, trading_days=cfg.trading_days)
    return runner.summarize()


@router.get("/market/latest", response_model=MarketLatestResponse)
def get_latest_market(runtime: RuntimeState = Depends(get_runtime)) -> MarketLatestResponse:
    as_of = runtime.runner.clock.last_processed_date
    snap = runtime.market_engine.get_snapshot(as_of_date=as_of)
    signals = runtime.runner.latest_trend_signals

    assets: list[MarketAssetItem] = []
    for ticker in sorted(snap.prices.keys()):
        info = DEFAULT_METADATA.get(ticker, {})
        meta_obj = runtime.market_engine.metadata.get(ticker)
        sector = meta_obj.sector if meta_obj else str(info.get("sector", "UNCLASSIFIED"))
        asset_class = meta_obj.asset_class if meta_obj else str(info.get("asset_class", "equity"))
        px = snap.prices[ticker]
        s20 = snap.sma_20.get(ticker)
        s50 = snap.sma_50.get(ticker)
        sig = signals.get(ticker)
        if sig is None:
            if s20 is not None and s50 is not None:
                px_f = float(px)
                if px_f > s20 and s20 >= s50:
                    sig = "BULLISH"
                elif px_f < s20 and s20 <= s50:
                    sig = "BEARISH"
                else:
                    sig = "NEUTRAL"
            else:
                sig = "WARMUP"

        assets.append(
            MarketAssetItem(
                ticker=ticker,
                sector=sector,
                asset_class=asset_class,
                price=px,
                daily_return=snap.daily_returns.get(ticker, 0.0),
                sma_20=s20,
                sma_50=s50,
                volatility_20d=snap.volatility_20d.get(ticker),
                signal=sig,
            )
        )

    return MarketLatestResponse(
        as_of_date=snap.as_of_date,
        market_regime=runtime.runner.latest_market_regime,
        assets=assets,
    )


@router.post("/test-order", response_model=ExecutionOutcome)
def test_deterministic_order(
    req: TestOrderRequest,
    runtime: RuntimeState = Depends(get_runtime),
) -> ExecutionOutcome:
    cid = req.client_id.strip().upper()
    if cid not in runtime.runner.portfolios:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Client {cid} not found")

    client = runtime.registry.get(cid)
    state = runtime.runner.portfolios[cid]
    as_of = runtime.runner.clock.last_processed_date
    snap = runtime.market_engine.get_snapshot(as_of_date=as_of)
    sym = req.ticker.strip().upper()
    price = snap.prices.get(sym, Decimal("100.00"))

    return runtime.runner.execution_engine.submit_order(
        state=state,
        policy=client.policy,
        ticker=sym,
        side=req.side,
        quantity=req.quantity,
        price=price,
        prices_map=snap.prices,
        as_of_date=as_of,
        idempotency_key=req.idempotency_key,
        nav_history=runtime.runner.nav_histories.get(cid, []),
    )


@router.post("/stress-test", response_model=StressTestResponse)
def run_stress_test(
    req: StressTestRequest | None = None,
    runtime: RuntimeState = Depends(get_runtime),
) -> StressTestResponse:
    cfg = req or StressTestRequest()
    if runtime.runner.clock.is_complete:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Simulation horizon is already complete. Reset simulation before running a stress test.",
        )
    if runtime.runner.status == SimulationStatus.PAUSED:
        runtime.runner.resume()

    before = runtime.runner.summarize()
    start_idx = runtime.runner.clock.current_index
    end_idx = min(start_idx + cfg.steps, len(runtime.runner.clock.trading_dates))
    target_dates = set(runtime.runner.clock.trading_dates[start_idx:end_idx])

    df = runtime.market_engine._df.copy()
    mask = df["date"].isin(target_dates)
    factor = max(0.05, 1.0 + cfg.shock_pct)
    for col in ("open", "high", "low", "close"):
        df.loc[mask, col] = (df.loc[mask, col] * factor).clip(lower=0.01)
    runtime.market_engine.load_dataframe(df)

    after = runtime.runner.run_until_complete(max_steps=cfg.steps)
    return StressTestResponse(
        shock_pct=cfg.shock_pct,
        steps_run=after.trading_days_processed - before.trading_days_processed,
        summary=after,
        orders_evaluated_delta=after.total_orders_evaluated - before.total_orders_evaluated,
        orders_executed_delta=after.total_orders_executed - before.total_orders_executed,
        orders_rejected_delta=after.total_orders_rejected - before.total_orders_rejected,
        executed_compliance_violations=after.executed_compliance_violations,
    )


@router.get("/{simulation_id}/status", response_model=SimulationSummary)
def get_simulation_status(
    simulation_id: str,
    runtime: RuntimeState = Depends(get_runtime),
) -> SimulationSummary:
    if simulation_id != runtime.runner.simulation_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    return runtime.runner.summarize()
