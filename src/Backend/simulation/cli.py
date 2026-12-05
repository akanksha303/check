from __future__ import annotations

import argparse
from datetime import date
from decimal import Decimal
import json
import time

from src.Backend.config import settings
from src.Backend.engines.client_generator import DEFAULT_UNIVERSE, generate_clients
from src.Backend.engines.market_data import MarketDataEngine
from src.Backend.simulation.runner import TwoYearSimulationRunner


def run_benchmark(
    clients_count: int = 50,
    trading_days: int = 504,
    seed: int = 42,
) -> dict[str, object]:
    t0 = time.perf_counter()
    prices_df = MarketDataEngine.generate_synthetic_history(
        tickers=DEFAULT_UNIVERSE,
        start_date=date(2024, 1, 2),
        trading_days=trading_days,
        seed=seed,
    )
    market = MarketDataEngine(prices_df)
    clients = generate_clients(count=clients_count, seed=seed)
    runner = TwoYearSimulationRunner(market_engine=market, clients=clients, seed=seed)
    summary = runner.run_until_complete()
    elapsed_s = round(time.perf_counter() - t0, 3)

    # Verify accounting parity and non-negative invariants across every client
    last_snap = market.get_snapshot(as_of_date=runner.clock.last_processed_date)
    reconciliation_failures = 0
    negative_balances = 0
    for client in clients:
        state = runner.portfolios[client.client_id]
        if state.cash_balance < Decimal("0"):
            negative_balances += 1
        val = runner.accounting_engine.valuate(
            state=state,
            prices=last_snap.prices,
            as_of_date=last_snap.as_of_date,
        )
        if val.total_nav != val.cash_balance + val.positions_value:
            reconciliation_failures += 1

    assert summary.executed_compliance_violations == 0, "Compliance breach invariant failed!"
    assert reconciliation_failures == 0, "Accounting parity invariant failed!"
    assert negative_balances == 0, "Non-negative cash invariant failed!"

    return {
        "simulation_id": summary.simulation_id,
        "status": summary.status,
        "client_count": summary.client_count,
        "trading_days_processed": summary.trading_days_processed,
        "total_orders_evaluated": summary.total_orders_evaluated,
        "total_orders_executed": summary.total_orders_executed,
        "total_orders_rejected": summary.total_orders_rejected,
        "executed_compliance_violations": summary.executed_compliance_violations,
        "mean_cumulative_return": str(summary.mean_cumulative_return),
        "average_final_nav": str(summary.average_final_nav),
        "elapsed_seconds": elapsed_s,
        "invariants_verified": True,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run end-to-end 50-client two-year portfolio simulation.")
    parser.add_argument("--clients", type=int, default=settings.default_client_count)
    parser.add_argument("--days", type=int, default=settings.default_trading_days)
    parser.add_argument("--seed", type=int, default=settings.simulation_seed)
    args = parser.parse_args()

    report = run_benchmark(clients_count=args.clients, trading_days=args.days, seed=args.seed)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
