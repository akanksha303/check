from datetime import date
from decimal import Decimal
import pytest

from src.BackendBackendengines.accounting import AccountingEngine
from src.BackendBackendmodels.portfolio import PortfolioState, Position


def test_valuation_matches_hundred_thousand_example() -> None:
    state = PortfolioState(
        client_id="CLIENT-001",
        initial_cash=Decimal("100000.00"),
        cash_balance=Decimal("15000.00"),
        positions={
            "SPY": Position(ticker="SPY", quantity=Decimal("100"), avg_cost=Decimal("400.00")),
            "AAPL": Position(ticker="AAPL", quantity=Decimal("125"), avg_cost=Decimal("200.00")),
            "GLD": Position(ticker="GLD", quantity=Decimal("100"), avg_cost=Decimal("200.00")),
        },
    )
    prices = {
        "SPY": Decimal("400.00"),   # $40,000 -> 40%
        "AAPL": Decimal("200.00"),  # $25,000 -> 25%
        "GLD": Decimal("200.00"),   # $20,000 -> 20%
    }
    engine = AccountingEngine()
    val = engine.valuate(
        state=state,
        prices=prices,
        as_of_date=date(2025, 6, 15),
        target_allocations={
            "SPY": Decimal("0.35"),
            "AAPL": Decimal("0.25"),
            "GLD": Decimal("0.20"),
            "CASH": Decimal("0.20"),
        },
    )

    assert val.total_nav == Decimal("100000.00")
    assert val.positions_value == Decimal("85000.00")
    assert val.cash_weight == Decimal("0.1500")
    assert val.equity_weight == Decimal("0.6500")
    assert val.cumulative_return == Decimal("0.0000")

    by_ticker = {a.ticker: a for a in val.allocations}
    assert by_ticker["SPY"].drift == Decimal("0.0500")
    assert by_ticker["AAPL"].drift == Decimal("0.0000")
    assert by_ticker["CASH"].drift == Decimal("-0.0500")


def test_propose_rebalance_sells_overweight_and_buys_underweight() -> None:
    state = PortfolioState(
        client_id="CLIENT-002",
        initial_cash=Decimal("100000.00"),
        cash_balance=Decimal("10000.00"),
        positions={
            "SPY": Position(ticker="SPY", quantity=Decimal("150"), avg_cost=Decimal("400.00")),  # $60,000 (60%)
            "TLT": Position(ticker="TLT", quantity=Decimal("300"), avg_cost=Decimal("100.00")),  # $30,000 (30%)
        },
    )
    prices = {"SPY": Decimal("400.00"), "TLT": Decimal("100.00")}
    targets = {"SPY": Decimal("0.40"), "TLT": Decimal("0.40"), "CASH": Decimal("0.20")}

    engine = AccountingEngine()
    proposals = engine.propose_rebalance_trades(
        state=state,
        prices=prices,
        target_allocations=targets,
        as_of_date=date(2025, 7, 1),
        drift_threshold=Decimal("0.02"),
    )

    actions = [(p.action, p.ticker) for p in proposals]
    assert ("SELL", "SPY") in actions
    assert ("BUY", "TLT") in actions
    assert actions.index(("SELL", "SPY")) < actions.index(("BUY", "TLT"))


def test_missing_price_for_held_position_raises() -> None:
    state = PortfolioState(
        client_id="CLIENT-003",
        initial_cash=Decimal("50000.00"),
        cash_balance=Decimal("25000.00"),
        positions={"MSFT": Position(ticker="MSFT", quantity=Decimal("50"), avg_cost=Decimal("300.00"))},
    )
    engine = AccountingEngine()
    with pytest.raises(ValueError):
        engine.valuate(state=state, prices={}, as_of_date=date(2025, 7, 1))