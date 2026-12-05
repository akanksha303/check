from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
import uuid

from src.Backend.agents.graph import build_portfolio_graph
from src.Backend.agents.state import AgentGraphState
from src.Backend.engines.accounting import AccountingEngine
from src.Backend.engines.client_generator import ClientRegistry, generate_clients
from src.Backend.engines.compliance import ComplianceEngine
from src.Backend.engines.execution import ExecutionEngine
from src.Backend.engines.market_data import MarketDataEngine
from src.Backend.engines.risk import RiskEngine
from src.Backend.models.client import ClientAccount
from src.Backend.models.order import ExecutionOutcome
from src.Backend.models.portfolio import PortfolioState
from src.Backend.models.risk import RiskAssessment
from src.Backend.simulation.clock import SimulationClock
from src.Backend.simulation.metrics import PerformanceSnapshot, SimulationSummary

ZERO = Decimal("0")
CASH_Q = Decimal("0.01")
WEIGHT_Q = Decimal("0.0001")


def _q(val: Decimal, quantum: Decimal) -> Decimal:
    return val.quantize(quantum, rounding=ROUND_HALF_UP)


class SimulationStatus(str, Enum):
    CREATED = "CREATED"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"


class TwoYearSimulationRunner:
    """Runs the multi-agent portfolio workflow across clients over a multi-year trading horizon."""

    def __init__(
        self,
        market_engine: MarketDataEngine,
        clients: list[ClientAccount] | None = None,
        client_count: int = 50,
        seed: int = 42,
        simulation_id: str | None = None,
    ) -> None:
        self.simulation_id = simulation_id or f"SIM-{uuid.uuid4().hex[:10].upper()}"
        self.market_engine = market_engine
        self.accounting_engine = AccountingEngine()
        self.risk_engine = RiskEngine()
        self.compliance_engine = ComplianceEngine()
        self.execution_engine = ExecutionEngine(
            risk_engine=self.risk_engine,
            compliance_engine=self.compliance_engine,
        )
        self.graph = build_portfolio_graph(
            accounting_engine=self.accounting_engine,
            risk_engine=self.risk_engine,
            execution_engine=self.execution_engine,
        )

        raw_clients = clients if clients is not None else generate_clients(count=client_count, seed=seed)
        self.registry = ClientRegistry(raw_clients)
        self.portfolios: dict[str, PortfolioState] = {
            c.client_id: PortfolioState(
                client_id=c.client_id,
                initial_cash=c.initial_cash,
                cash_balance=c.cash_balance,
            )
            for c in self.registry.list_all()
        }
        self.nav_histories: dict[str, list[Decimal]] = {
            c.client_id: [c.cash_balance] for c in self.registry.list_all()
        }
        self.snapshots: list[PerformanceSnapshot] = []
        self.snapshots_by_client: dict[str, list[PerformanceSnapshot]] = {
            c.client_id: [] for c in self.registry.list_all()
        }
        self.outcomes: list[ExecutionOutcome] = []
        self.latest_targets: dict[str, dict[str, Decimal]] = {}
        self.latest_traces: dict[str, list[str]] = {}
        self.latest_risk_assessments: dict[str, RiskAssessment] = {}
        self.latest_market_regime: str = "warmup"
        self.latest_trend_signals: dict[str, str] = {}

        trading_dates = self.market_engine.get_trading_dates()
        if not trading_dates:
            raise ValueError("MarketDataEngine must contain trading dates before creating a simulation")
        self.clock = SimulationClock(trading_dates=trading_dates)
        self.status: SimulationStatus = SimulationStatus.CREATED

    def pause(self) -> SimulationStatus:
        if self.status == SimulationStatus.RUNNING:
            self.status = SimulationStatus.PAUSED
        return self.status

    def resume(self) -> SimulationStatus:
        if self.status == SimulationStatus.PAUSED:
            self.status = SimulationStatus.RUNNING
        return self.status

    def step_day(self) -> date | None:
        """Advance one trading day and run the workflow independently for every client."""
        if self.clock.is_complete:
            self.status = SimulationStatus.COMPLETED
            return None

        self.status = SimulationStatus.RUNNING
        current_date = self.clock.advance()
        if current_date is None:
            self.status = SimulationStatus.COMPLETED
            return None

        snapshot = self.market_engine.get_snapshot(as_of_date=current_date)
        clients = self.registry.list_all()

        for client in clients:
            cid = client.client_id
            portfolio = self.portfolios[cid]
            history = self.nav_histories[cid]

            targets_hint = client.policy.target_allocations or None
            state_input: AgentGraphState = {
                "as_of_date": current_date,
                "client": client,
                "portfolio": portfolio,
                "snapshot": snapshot,
                "nav_history": history,
                "daily_traded_notional": ZERO,
                "agent_trace": [],
                "errors": [],
            }

            result = self.graph.invoke(state_input)
            day_outcomes = result.get("execution_outcomes", [])
            self.outcomes.extend(day_outcomes)

            if result.get("target_allocations"):
                self.latest_targets[cid] = dict(result["target_allocations"])
            if result.get("agent_trace"):
                self.latest_traces[cid] = list(result["agent_trace"])
            if result.get("risk_assessment") is not None:
                self.latest_risk_assessments[cid] = result["risk_assessment"]
            if result.get("market_regime"):
                self.latest_market_regime = str(result["market_regime"])
            if result.get("trend_signals"):
                self.latest_trend_signals = dict(result["trend_signals"])

            effective_targets = targets_hint or self.latest_targets.get(cid)
            valuation = self.accounting_engine.valuate(
                state=portfolio,
                prices=snapshot.prices,
                as_of_date=current_date,
                target_allocations=effective_targets,
            )
            history.append(valuation.total_nav)

            snap_item = PerformanceSnapshot(
                as_of_date=current_date,
                client_id=cid,
                total_nav=valuation.total_nav,
                cash_balance=valuation.cash_balance,
                cash_weight=valuation.cash_weight,
                equity_weight=valuation.equity_weight,
                cumulative_return=valuation.cumulative_return,
                max_drawdown=self._safe_drawdown(history),
                annualized_volatility=self._safe_vol(history),
            )
            self.snapshots.append(snap_item)
            self.snapshots_by_client.setdefault(cid, []).append(snap_item)

        if self.clock.is_complete:
            self.status = SimulationStatus.COMPLETED
        return current_date

    def _safe_drawdown(self, history: list[Decimal]) -> Decimal:
        from src.Backend.engines.risk import compute_max_drawdown

        return compute_max_drawdown(history)

    def _safe_vol(self, history: list[Decimal]) -> Decimal | None:
        from src.Backend.engines.risk import compute_annualized_volatility

        return compute_annualized_volatility(history)

    def run_until_complete(self, max_steps: int | None = None) -> SimulationSummary:
        steps = 0
        while not self.clock.is_complete:
            if self.status == SimulationStatus.PAUSED:
                break
            if max_steps is not None and steps >= max_steps:
                break
            self.step_day()
            steps += 1
        return self.summarize()

    def summarize(self) -> SimulationSummary:
        clients = self.registry.list_all()
        client_count = len(clients)
        executed_txs = self.execution_engine.transactions
        rejected_orders = [o for o in self.execution_engine.orders if o.status.value == "AUDIT_LOGGED" and o.rejection_reasons]

        # Zero executed compliance violations invariant check
        violations = 0
        for tx in executed_txs:
            client = self.registry.get(tx.client_id)
            if tx.ticker in set(client.policy.restricted_tickers):
                violations += 1
            if client.policy.allowed_tickers and tx.ticker not in set(client.policy.allowed_tickers):
                violations += 1
            if tx.cash_after < ZERO:
                violations += 1

        final_navs: list[Decimal] = []
        cum_returns: list[Decimal] = []
        for c in clients:
            hist = self.nav_histories[c.client_id]
            final_nav = hist[-1] if hist else c.initial_cash
            final_navs.append(final_nav)
            ret = (final_nav - c.initial_cash) / c.initial_cash if c.initial_cash > ZERO else ZERO
            cum_returns.append(ret)

        avg_nav = _q(sum(final_navs, ZERO) / Decimal(str(max(1, client_count))), CASH_Q)
        mean_ret = _q(sum(cum_returns, ZERO) / Decimal(str(max(1, client_count))), WEIGHT_Q)

        return SimulationSummary(
            simulation_id=self.simulation_id,
            status=self.status.value,
            client_count=client_count,
            trading_days_processed=self.clock.current_index,
            total_trading_days=len(self.clock.trading_dates),
            total_orders_evaluated=len(self.execution_engine.orders),
            total_orders_executed=len(executed_txs),
            total_orders_rejected=len(rejected_orders),
            executed_compliance_violations=violations,
            mean_cumulative_return=mean_ret,
            average_final_nav=avg_nav,
        )