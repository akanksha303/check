from decimal import Decimal
import pytest

from src.BackendBackendengines.risk import RiskEngine, compute_max_drawdown
from src.BackendBackendmodels.portfolio import PortfolioState, Position


def test_compute_max_drawdown_accurate() -> None:
    navs = [Decimal("100000"), Decimal("110000"), Decimal("88000"), Decimal("99000")]
    # Peak 110,000 -> trough 88,000 => 22,000 / 110,000 = 0.2000
    assert compute_max_drawdown(navs) == Decimal("0.2000")


def test_detects_concentration_and_sector_breach() -> None:
    state = PortfolioState(
        client_id="CLIENT-010",
        initial_cash=Decimal("100000.00"),
        cash_balance=Decimal("10000.00"),
        positions={
            "AAPL": Position(ticker="AAPL", quantity=Decimal("200"), avg_cost=Decimal("200.00")),  # $40,000 (40%)
            "MSFT": Position(ticker="MSFT", quantity=Decimal("100"), avg_cost=Decimal("500.00")),  # $50,000 (50%)
        },
    )
    prices = {"AAPL": Decimal("200.00"), "MSFT": Decimal("500.00")}
    engine = RiskEngine(max_concentration_weight=Decimal("0.30"), max_sector_weight=Decimal("0.45"))

    assessment = engine.evaluate(state=state, prices=prices)
    assert assessment.passed is False
    assert assessment.metrics.top_concentrated_ticker == "MSFT"
    assert assessment.metrics.max_single_asset_weight == Decimal("0.5000")
    assert assessment.metrics.sector_exposures["Technology"] == Decimal("0.9000")
    assert any("CONCENTRATION_BREACH" in b for b in assessment.breaches)
    assert any("SECTOR_EXPOSURE_BREACH" in b for b in assessment.breaches)


def test_pre_trade_proposed_buy_evaluated_before_execution() -> None:
    state = PortfolioState(
        client_id="CLIENT-011",
        initial_cash=Decimal("100000.00"),
        cash_balance=Decimal("60000.00"),
        positions={"SPY": Position(ticker="SPY", quantity=Decimal("50"), avg_cost=Decimal("400.00"))},  # $20,000
    )
    prices = {"SPY": Decimal("400.00"), "NVDA": Decimal("100.00")}
    engine = RiskEngine(max_concentration_weight=Decimal("0.30"))

    # Adding $30,000 NVDA on $80,000 NAV -> $30,000 / $80,000 = 37.5% > 30%
    assessment = engine.evaluate(
        state=state,
        prices=prices,
        proposed_trades=[("BUY", "NVDA", Decimal("300"), Decimal("100.00"))],
    )
    assert assessment.passed is False
    assert any("CONCENTRATION_BREACH" in b for b in assessment.breaches)
    # Original state must remain untouched
    assert state.cash_balance == Decimal("60000.00")
    assert "NVDA" not in state.positions


def test_missing_price_raises_value_error() -> None:
    state = PortfolioState(
        client_id="CLIENT-012",
        initial_cash=Decimal("50000.00"),
        cash_balance=Decimal("10000.00"),
        positions={"GLD": Position(ticker="GLD", quantity=Decimal("100"), avg_cost=Decimal("200.00"))},
    )
    engine = RiskEngine()
    with pytest.raises(ValueError):
        engine.evaluate(state=state, prices={})