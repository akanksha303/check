from datetime import date
from decimal import Decimal
from typing import TypedDict

from src.Backendengines.accounting import RebalanceProposal
from src.Backendmodels.client import ClientAccount
from src.Backendmodels.market import MarketSnapshot
from src.Backendmodels.order import ExecutionOutcome
from src.Backendmodels.portfolio import PortfolioState
from src.Backendmodels.risk import RiskAssessment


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