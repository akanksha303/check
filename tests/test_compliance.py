from decimal import Decimal

from src.Backend.engines.compliance import ComplianceEngine
from src.Backend.models.policy import InvestmentPolicy, RiskProfile
from src.Backend.models.portfolio import PortfolioState, Position


def _conservative_policy() -> InvestmentPolicy:
    return InvestmentPolicy(
        policy_id="POL-CONS-01",
        risk_profile=RiskProfile.CONSERVATIVE,
        max_equity_weight=Decimal("0.30"),
        min_cash_weight=Decimal("0.20"),
        max_single_position_weight=Decimal("0.15"),
        max_daily_turnover_weight=Decimal("0.25"),
        allowed_tickers=["SPY", "QQQ", "TLT", "GLD", "AAPL", "MSFT"],
        restricted_tickers=["NVDA"],
    )


def test_rejects_restricted_ticker_with_explicit_reason() -> None:
    policy = _conservative_policy()
    state = PortfolioState(
        client_id="CLIENT-001",
        initial_cash=Decimal("100000.00"),
        cash_balance=Decimal("50000.00"),
    )
    engine = ComplianceEngine()
    verdict = engine.evaluate_trade(
        policy=policy,
        state=state,
        ticker="NVDA",
        action="BUY",
        quantity=Decimal("10"),
        price=Decimal("100.00"),
        prices_map={"NVDA": Decimal("100.00")},
    )
    assert verdict.approved is False
    assert any(v.code == "RESTRICTED_ASSET" for v in verdict.violations)


def test_rejects_trade_breaching_min_cash_and_max_equity() -> None:
    policy = _conservative_policy()
    state = PortfolioState(
        client_id="CLIENT-001",
        initial_cash=Decimal("100000.00"),
        cash_balance=Decimal("25000.00"),
        positions={"TLT": Position(ticker="TLT", quantity=Decimal("750"), avg_cost=Decimal("100.00"))},
    )
    engine = ComplianceEngine()
    # Buying $10,000 SPY on $100,000 NAV drops cash from $25,000 (25%) to $15,000 (15% < 20% min cash)
    verdict = engine.evaluate_trade(
        policy=policy,
        state=state,
        ticker="SPY",
        action="BUY",
        quantity=Decimal("25"),
        price=Decimal("400.00"),
        prices_map={"SPY": Decimal("400.00"), "TLT": Decimal("100.00")},
    )
    assert verdict.approved is False
    codes = {v.code for v in verdict.violations}
    assert "MIN_CASH_VIOLATION" in codes


def test_rejects_negative_cash_and_oversized_sell() -> None:
    policy = _conservative_policy()
    state = PortfolioState(
        client_id="CLIENT-001",
        initial_cash=Decimal("100000.00"),
        cash_balance=Decimal("5000.00"),
        positions={"TLT": Position(ticker="TLT", quantity=Decimal("10"), avg_cost=Decimal("100.00"))},
    )
    engine = ComplianceEngine()

    buy_verdict = engine.evaluate_trade(
        policy=policy,
        state=state,
        ticker="TLT",
        action="BUY",
        quantity=Decimal("100"),
        price=Decimal("100.00"),
        prices_map={"TLT": Decimal("100.00")},
    )
    assert buy_verdict.approved is False
    assert any(v.code == "INSUFFICIENT_CASH" for v in buy_verdict.violations)

    sell_verdict = engine.evaluate_trade(
        policy=policy,
        state=state,
        ticker="TLT",
        action="SELL",
        quantity=Decimal("25"),
        price=Decimal("100.00"),
        prices_map={"TLT": Decimal("100.00")},
    )
    assert sell_verdict.approved is False
    assert any(v.code == "INSUFFICIENT_HOLDINGS" for v in sell_verdict.violations)


def test_approves_compliant_trade_without_mutating_state() -> None:
    policy = _conservative_policy()
    state = PortfolioState(
        client_id="CLIENT-001",
        initial_cash=Decimal("100000.00"),
        cash_balance=Decimal("50000.00"),
    )
    engine = ComplianceEngine()
    # Buying $5,000 GLD on $50,000 NAV = 10% position (within 15% cap and 25% turnover)
    verdict = engine.evaluate_trade(
        policy=policy,
        state=state,
        ticker="GLD",
        action="BUY",
        quantity=Decimal("25"),
        price=Decimal("200.00"),
        prices_map={"GLD": Decimal("200.00")},
    )
    assert verdict.approved is True
    assert verdict.violations == []
    assert verdict.projected_cash == Decimal("45000.00")
    assert state.cash_balance == Decimal("50000.00")
    assert state.positions == {}