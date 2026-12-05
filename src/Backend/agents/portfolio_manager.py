from decimal import Decimal, ROUND_HALF_UP

from src.Backend.agents.state import AgentGraphState
from src.Backend.engines.accounting import AccountingEngine, RebalanceProposal
from src.Backend.engines.market_data import DEFAULT_METADATA
from src.Backend.models.policy import RiskProfile

ZERO = Decimal("0")
ONE = Decimal("1")
WEIGHT_Q = Decimal("0.0001")


def _q_weight(val: Decimal) -> Decimal:
    return val.quantize(WEIGHT_Q, rounding=ROUND_HALF_UP)


def build_target_allocations(state: AgentGraphState) -> dict[str, Decimal]:
    """Derive policy-respecting target weights tailored to risk profile and market regime."""
    client = state["client"]
    policy = client.policy
    regime = state.get("market_regime", "mixed")
    snapshot = state["snapshot"]

    restricted_set = set(policy.restricted_tickers)
    allowed_set = set(policy.allowed_tickers) if policy.allowed_tickers else None

    eligible = [
        t
        for t in sorted(snapshot.prices.keys())
        if t not in restricted_set and (allowed_set is None or t in allowed_set)
    ]
    if not eligible:
        return {"CASH": ONE}

    # Base risk-profile allocation envelope
    if policy.risk_profile == RiskProfile.CONSERVATIVE:
        base_invested = min(policy.max_equity_weight, Decimal("0.30"))
    elif policy.risk_profile == RiskProfile.MODERATE:
        base_invested = min(policy.max_equity_weight, Decimal("0.60"))
    else:
        base_invested = min(policy.max_equity_weight, Decimal("0.85"))

    cash_target = max(policy.min_cash_weight, ONE - base_invested)

    # Regime tilt (stay inside policy bounds)
    if regime == "risk_on":
        cash_target = max(policy.min_cash_weight, _q_weight(cash_target - Decimal("0.03")))
    elif regime == "risk_off":
        cash_target = min(ONE, _q_weight(cash_target + Decimal("0.05")))

    investable = min(policy.max_equity_weight, max(ZERO, ONE - cash_target))
    per_asset = _q_weight(investable / Decimal(str(len(eligible))))
    per_asset = min(per_asset, policy.max_single_position_weight)

    targets: dict[str, Decimal] = {}
    sector_totals: dict[str, Decimal] = {}
    allocated_assets = ZERO
    if per_asset > ZERO:
        for ticker in eligible:
            sector = str(DEFAULT_METADATA.get(ticker, {}).get("sector", "UNCLASSIFIED"))
            sec_used = sector_totals.get(sector, ZERO)
            room_sector = max(ZERO, policy.max_sector_weight - sec_used)
            room_investable = max(ZERO, investable - allocated_assets)
            alloc = min(per_asset, room_sector, room_investable)
            alloc = _q_weight(alloc)
            if alloc > ZERO and allocated_assets + alloc <= investable:
                targets[ticker] = alloc
                allocated_assets = _q_weight(allocated_assets + alloc)
                sector_totals[sector] = _q_weight(sec_used + alloc)

    targets["CASH"] = max(policy.min_cash_weight, _q_weight(ONE - allocated_assets))
    return targets


def portfolio_manager_node(
    state: AgentGraphState,
    accounting_engine: AccountingEngine | None = None,
) -> AgentGraphState:
    """Generate candidate buy/sell rebalance proposals aligned with client mandate."""
    trace = list(state.get("agent_trace", []))
    errors = list(state.get("errors", []))
    engine = accounting_engine or AccountingEngine()

    if errors:
        trace.append("portfolio_manager: skipped due to prior errors")
        return {**state, "proposals": [], "agent_trace": trace}

    targets = build_target_allocations(state)
    proposals: list[RebalanceProposal] = engine.propose_rebalance_trades(
        state=state["portfolio"],
        prices=state["snapshot"].prices,
        target_allocations=targets,
        as_of_date=state["as_of_date"],
        drift_threshold=Decimal("0.02"),
    )

    trace.append(f"portfolio_manager: generated {len(proposals)} proposals")
    return {
        **state,
        "target_allocations": targets,
        "proposals": proposals,
        "agent_trace": trace,
        "errors": errors,
    }