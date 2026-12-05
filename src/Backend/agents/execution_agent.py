from decimal import Decimal

from src.Backend.agents.state import AgentGraphState
from src.Backend.engines.execution import ExecutionEngine
from src.Backend.models.order import ExecutionOutcome

ZERO = Decimal("0")


def _to_decimal(value: object) -> Decimal:
    if value is None:
        return ZERO
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def execution_agent_node(
    state: AgentGraphState,
    execution_engine: ExecutionEngine,
) -> AgentGraphState:
    """Submit proposed trades to the deterministic ExecutionEngine (risk + compliance + settlement)."""
    trace = list(state.get("agent_trace", []))
    errors = list(state.get("errors", []))

    if errors:
        trace.append("execution_agent: skipped due to prior errors")
        return {**state, "execution_outcomes": [], "agent_trace": trace}

    client = state["client"]
    portfolio = state["portfolio"]
    snapshot = state["snapshot"]
    as_of_date = state["as_of_date"]
    nav_history = state.get("nav_history", [])
    daily_notional = _to_decimal(state.get("daily_traded_notional", ZERO))

    outcomes: list[ExecutionOutcome] = []
    executed_count = 0
    rejected_count = 0

    for idx, prop in enumerate(state.get("proposals", [])):
        if prop.action not in {"BUY", "SELL"}:
            continue

        if _to_decimal(prop.quantity) <= ZERO:
            errors.append(f"EXECUTION_INVALID_QUANTITY:{prop.ticker}")
            continue

        raw_price = snapshot.prices.get(prop.ticker)
        if raw_price is None:
            errors.append(f"EXECUTION_MISSING_PRICE:{prop.ticker}")
            continue

        price = _to_decimal(raw_price)
        if price <= ZERO:
            errors.append(f"EXECUTION_MISSING_PRICE:{prop.ticker}")
            continue

        idem_key = (
            f"{client.client_id}:{as_of_date.isoformat()}:{prop.ticker}:{prop.action}:{prop.quantity}:{idx}"
        )
        outcome = execution_engine.submit_order(
            state=portfolio,
            policy=client.policy,
            ticker=prop.ticker,
            side=prop.action,
            quantity=prop.quantity,
            price=price,
            prices_map=snapshot.prices,
            as_of_date=as_of_date,
            idempotency_key=idem_key,
            nav_history=nav_history,
            daily_traded_notional=daily_notional,
        )
        outcomes.append(outcome)
        if outcome.transaction is not None:
            executed_count += 1
            daily_notional += _to_decimal(outcome.transaction.notional)
        else:
            rejected_count += 1

    trace.append(f"execution_agent: executed={executed_count} rejected={rejected_count}")
    return {
        **state,
        "portfolio": portfolio,
        "daily_traded_notional": daily_notional,
        "execution_outcomes": outcomes,
        "agent_trace": trace,
        "errors": errors,
    }