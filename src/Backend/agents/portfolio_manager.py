from decimal import Decimal, ROUND_HALF_UP

from src.BackendBackendagents.state import AgentGraphState
from src.BackendBackendengines.accounting import AccountingEngine, RebalanceProposal
from src.BackendBackendmodels.policy import RiskProfile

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

    eligible = [
        t
        for t in sorted(snapshot.prices.keys())
        if t not in set(policy.restricted_tickers)
        and (not policy.allowed_tickers or t in set(policy.allowed_tickers))
    ]
    if not eligible:
        return {"CASH": ONE}

    # Base risk-profile allocation envelope
    if policy.risk_profile == RiskProfile.CONSERVATIVE:
        base_invested = min(policy.max_equity_weight, Decimal("0.30"))
        cash_target = max(policy.min_cash_weight, ONE - base_invested)
    elif policy.risk_profile == RiskProfile.MODERATE:
        base_invested = min(policy.max_equity_weight, Decimal("0.60"))
        cash_target = max(policy.min_cash_weight, ONE - base_invested)
    else:
        base_invested = min(policy.max_equity_weight, Decimal("0.85"))
        cash_target = max(policy.min_cash_weight, ONE - base_invested)

    # Regime tilt (stay inside policy bounds)
    if regime == "risk_on":
        cash_target = max(policy.min_cash_weight, _q_weight(cash_target - Decimal("0.03")))
    elif regime == "risk_off":
        cash_target = min(ONE, _q_weight(cash_target + Decimal("0.05")))

    investable = max(ZERO, ONE - cash_target)
    per_asset = _q_weight(investable / Decimal(str(len(eligible))))
    per_asset = min(per_asset, policy.max_single_position_weight)

    targets: dict[str, Decimal] = {}
    allocated_assets = ZERO
    for ticker in eligible:
        if allocated_assets + per_asset <= investable + Decimal("0.0001"):
            targets[ticker] = per_asset
            allocated_assets += per_asset

    leftover_cash = max(policy.min_cash_weight, _q_weight(ONE - allocated_assets))
    targets["CASH"] = leftover_cash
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
        "proposals": proposals,
        "agent_trace": trace,
        "errors": errors,
    }