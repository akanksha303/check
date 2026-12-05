from datetime import date
from decimal import Decimal
from typing import TypedDict

from src.BackendBackendengines.accounting import RebalanceProposal
from src.BackendBackendmodels.client import ClientAccount
from src.BackendBackendmodels.market import MarketSnapshot
from src.BackendBackendmodels.order import ExecutionOutcome
from src.BackendBackendmodels.portfolio import PortfolioState
from src.BackendBackendmodels.risk import RiskAssessment


class AgentGraphState(TypedDict, total=False):
    as_of_date: date
    client: ClientAccount
    portfolio: PortfolioState
    snapshot: MarketSnapshot
    nav_history: list[Decimal]
    daily_traded_notional: Decimal
    market_regime: str
    trend_signals: dict[str, str]
    proposals: list[RebalanceProposal]
    risk_assessment: RiskAssessment | None
    execution_outcomes: list[ExecutionOutcome]
    agent_trace: list[str]
    errors: list[str]