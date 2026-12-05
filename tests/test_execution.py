from datetime import date
from decimal import Decimal

from src.BackendBackendengines.execution import ExecutionEngine
from src.BackendBackendmodels.order import OrderSide, OrderStatus
from src.BackendBackendmodels.policy import InvestmentPolicy, RiskProfile
from src.BackendBackendmodels.portfolio import PortfolioState


def _policy() -> InvestmentPolicy:
    return InvestmentPolicy(
        policy_id="POL-EXEC-01",
        risk_profile=RiskProfile.MODERATE,
        max_equity_weight=Decimal("0.70"),
        min_cash_weight=Decimal("0.10"),
        max_single_position_weight=Decimal("0.25"),
        max_daily_turnover_weight=Decimal("0.50"),
        allowed_tickers=["SPY", "GLD", "TLT"],
        restricted_tickers=["NVDA"],
    )


def test_executes_approved_order_and_updates_portfolio_and_audit() -> None:
    state = PortfolioState(
        client_id="CLIENT-001",
        initial_cash=Decimal("100000.00"),
        cash_balance=Decimal("100000.00"),
    )
    engine = ExecutionEngine()
    prices = {"GLD": Decimal("200.00")}

    outcome = engine.submit_order(
        state=state,
        policy=_policy(),
        ticker="GLD",
        side=OrderSide.BUY,
        quantity=Decimal("100"),
        price=Decimal("200.00"),
        prices_map=prices,
        as_of_date=date(2025, 5, 1),
        idempotency_key="IDEM-001",
    )

    assert outcome.order.status == OrderStatus.AUDIT_LOGGED
    assert outcome.transaction is not None
    assert outcome.duplicate_prevented is False
    assert state.cash_balance == Decimal("80000.00")
    assert state.positions["GLD"].quantity == Decimal("100.0000")
    assert len(engine.transactions) == 1
    assert len(engine.audit_logs) == 1
    assert OrderStatus.COMPLIANCE_CHECK.value in outcome.audit_events
    assert OrderStatus.PORTFOLIO_UPDATED.value in outcome.audit_events


def test_duplicate_idempotency_key_prevents_double_fill() -> None:
    state = PortfolioState(
        client_id="CLIENT-001",
        initial_cash=Decimal("100000.00"),
        cash_balance=Decimal("100000.00"),
    )
    engine = ExecutionEngine()
    prices = {"GLD": Decimal("200.00")}

    first = engine.submit_order(
        state=state,
        policy=_policy(),
        ticker="GLD",
        side=OrderSide.BUY,
        quantity=Decimal("50"),
        price=Decimal("200.00"),
        prices_map=prices,
        as_of_date=date(2025, 5, 1),
        idempotency_key="IDEM-DUP-1",
    )
    second = engine.submit_order(
        state=state,
        policy=_policy(),
        ticker="GLD",
        side=OrderSide.BUY,
        quantity=Decimal("50"),
        price=Decimal("200.00"),
        prices_map=prices,
        as_of_date=date(2025, 5, 1),
        idempotency_key="IDEM-DUP-1",
    )

    assert first.duplicate_prevented is False
    assert second.duplicate_prevented is True
    assert state.cash_balance == Decimal("90000.00")
    assert state.positions["GLD"].quantity == Decimal("50.0000")
    assert len(engine.transactions) == 1


def test_rejected_order_does_not_mutate_portfolio_and_logs_reason() -> None:
    state = PortfolioState(
        client_id="CLIENT-001",
        initial_cash=Decimal("100000.00"),
        cash_balance=Decimal("100000.00"),
    )
    engine = ExecutionEngine()
    prices = {"NVDA": Decimal("100.00")}

    outcome = engine.submit_order(
        state=state,
        policy=_policy(),
        ticker="NVDA",
        side=OrderSide.BUY,
        quantity=Decimal("10"),
        price=Decimal("100.00"),
        prices_map=prices,
        as_of_date=date(2025, 5, 1),
        idempotency_key="IDEM-REJ-1",
    )

    assert outcome.order.status == OrderStatus.AUDIT_LOGGED
    assert outcome.transaction is None
    assert any("RESTRICTED_ASSET" in r for r in outcome.order.rejection_reasons)
    assert state.cash_balance == Decimal("100000.00")
    assert state.positions == {}
    assert len(engine.transactions) == 0
    assert len(engine.audit_logs) == 1