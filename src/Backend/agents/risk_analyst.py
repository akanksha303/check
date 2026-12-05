from decimal import Decimal

from src.BackendBackendagents.state import AgentGraphState
from src.BackendBackendengines.risk import RiskEngine


def risk_analyst_node(
    state: AgentGraphState,
    risk_engine: RiskEngine | None = None,
) -> AgentGraphState:
    """Evaluate portfolio and proposed trade risk via the deterministic RiskEngine."""
    trace = list(state.get("agent_trace", []))
    errors = list(state.get("errors", []))
    engine = risk_engine or RiskEngine()

    if errors:
        trace.append("risk_analyst: skipped due to prior errors")
        return {**state, "agent_trace": trace}

    proposed_tuples = [
        (p.action, p.ticker, p.quantity, state["snapshot"].prices[p.ticker])
        for p in state.get("proposals", [])
        if p.action in {"BUY", "SELL"} and p.ticker in state["snapshot"].prices
    ]

    assessment = engine.evaluate(
        state=state["portfolio"],
        prices=state["snapshot"].prices,
        nav_history=state.get("nav_history", []),
        proposed_trades=proposed_tuples,
    )

    trace.append(
        f"risk_analyst: passed={assessment.passed} score={assessment.risk_score} breaches={len(assessment.breaches)}"
    )
    return {
        **state,
        "risk_assessment": assessment,
        "agent_trace": trace,
        "errors": errors,
    }