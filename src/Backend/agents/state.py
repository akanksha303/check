from datetime import date
from decimal import Decimal
from typing import TypedDict

from src.Backend.engines.accounting import RebalanceProposal
from src.Backend.models.client import ClientAccount
from src.Backend.models.market import MarketSnapshot
from src.Backend.models.order import ExecutionOutcome
from src.Backend.models.portfolio import PortfolioState
from src.Backend.models.risk import RiskAssessment


class AgentGraphState(TypedDict, total=False):
    as_of_date: date
    client: ClientAccount
    portfolio: PortfolioState
    snapshot: MarketSnapshot
    nav_history: list[Decimal]
    daily_traded_notional: Decimal
    market_regime: str
    trend_signals: dict[str, str]
    target_allocations: dict[str, Decimal]
    proposals: list[RebalanceProposal]
    risk_assessment: RiskAssessment | None
    execution_outcomes: list[ExecutionOutcome]
    agent_trace: list[str]
    errors: list[str]