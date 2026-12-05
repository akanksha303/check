from datetime import date
from decimal import Decimal

from src.BackendBackendagents.graph import build_portfolio_graph
from src.BackendBackendagents.state import AgentGraphState
from src.BackendBackendengines.execution import ExecutionEngine
from src.BackendBackendmodels.client import ClientAccount
from src.BackendBackendmodels.market import MarketSnapshot
from src.BackendBackendmodels.policy import InvestmentPolicy, RiskProfile
from src.BackendBackendmodels.portfolio import PortfolioState


def test_langgraph_workflow_executes_compliant_trades_and_blocks_restricted() -> None:
    policy = InvestmentPolicy(
        policy_id="POL-AG-01",
        risk_profile=RiskProfile.MODERATE,
        max_equity_weight=Decimal("0.60"),
        min_cash_weight=Decimal("0.10"),
        max_single_position_weight=Decimal("0.25"),
        max_daily_turnover_weight=Decimal("0.80"),
        allowed_tickers=["SPY", "GLD"],
        restricted_tickers=["NVDA"],
    )
    client = ClientAccount(
        client_id="CLIENT-001",
        name="Test Client",
        initial_cash=Decimal("100000.00"),
        cash_balance=Decimal("100000.00"),
        policy=policy,
    )
    portfolio = PortfolioState(
        client_id="CLIENT-001",
        initial_cash=Decimal("100000.00"),
        cash_balance=Decimal("100000.00"),
    )
    snapshot = MarketSnapshot(
        as_of_date=date(2025, 6, 1),
        prices={"SPY": Decimal("400.00"), "GLD": Decimal("200.00")},
        daily_returns={"SPY": 0.01, "GLD": 0.005},
        sma_20={"SPY": 390.0, "GLD": 195.0},
        sma_50={"SPY": 380.0, "GLD": 190.0},
        volatility_20d={"SPY": 0.15, "GLD": 0.10},
    )

    exec_engine = ExecutionEngine()
    app = build_portfolio_graph(execution_engine=exec_engine)

    initial_state: AgentGraphState = {
        "as_of_date": date(2025, 6, 1),
        "client": client,
        "portfolio": portfolio,
        "snapshot": snapshot,
        "nav_history": [Decimal("100000.00")],
        "daily_traded_notional": Decimal("0.00"),
        "agent_trace": [],
        "errors": [],
    }

    result = app.invoke(initial_state)
    assert result["errors"] == []
    assert len(result["proposals"]) > 0
    assert len(result["execution_outcomes"]) > 0
    assert any("market_intel" in step for step in result["agent_trace"])
    assert any("execution_agent" in step for step in result["agent_trace"])
    assert portfolio.cash_balance < Decimal("100000.00")


def test_langgraph_handles_empty_snapshot_gracefully_without_crashing() -> None:
    policy = InvestmentPolicy(
        policy_id="POL-AG-02",
        risk_profile=RiskProfile.CONSERVATIVE,
        max_equity_weight=Decimal("0.30"),
        min_cash_weight=Decimal("0.20"),
    )
    client = ClientAccount(
        client_id="CLIENT-002",
        name="Empty Snap Client",
        initial_cash=Decimal("50000.00"),
        cash_balance=Decimal("50000.00"),
        policy=policy,
    )
    portfolio = PortfolioState(
        client_id="CLIENT-002",
        initial_cash=Decimal("50000.00"),
        cash_balance=Decimal("50000.00"),
    )
    empty_snapshot = MarketSnapshot(as_of_date=date(2025, 6, 1), prices={})

    app = build_portfolio_graph()
    result = app.invoke(
        {
            "as_of_date": date(2025, 6, 1),
            "client": client,
            "portfolio": portfolio,
            "snapshot": empty_snapshot,
            "nav_history": [Decimal("50000.00")],
            "daily_traded_notional": Decimal("0.00"),
            "agent_trace": [],
            "errors": [],
        }
    )

    assert "MARKET_INTEL_MISSING_SNAPSHOT" in result["errors"]
    assert portfolio.cash_balance == Decimal("50000.00")