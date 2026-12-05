from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pydantic import BaseModel, ConfigDict, Field

from src.BackendBackendengines.risk import compute_annualized_volatility, compute_max_drawdown

ZERO = Decimal("0")
WEIGHT_Q = Decimal("0.0001")
CASH_Q = Decimal("0.01")


def _q(val: Decimal, quantum: Decimal) -> Decimal:
    return val.quantize(quantum, rounding=ROUND_HALF_UP)


class PerformanceSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    as_of_date: date
    client_id: str
    total_nav: Decimal
    cash_balance: Decimal
    cash_weight: Decimal
    equity_weight: Decimal
    cumulative_return: Decimal
    max_drawdown: Decimal
    annualized_volatility: Decimal | None = None


class SimulationSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    simulation_id: str
    status: str
    client_count: int
    trading_days_processed: int
    total_trading_days: int
    total_orders_evaluated: int
    total_orders_executed: int
    total_orders_rejected: int
    executed_compliance_violations: int
    mean_cumulative_return: Decimal
    average_final_nav: Decimal