from datetime import date

from src.BackendBackendengines.client_generator import DEFAULT_UNIVERSE, generate_clients
from src.BackendBackendengines.market_data import MarketDataEngine
from src.BackendBackendsimulation.runner import SimulationStatus, TwoYearSimulationRunner


def test_fifty_client_simulation_runs_and_enforces_zero_restricted_fills() -> None:
    prices_df = MarketDataEngine.generate_synthetic_history(
        tickers=DEFAULT_UNIVERSE,
        start_date=date(2024, 1, 2),
        trading_days=60,
        seed=42,
    )
    market = MarketDataEngine(prices_df)
    clients = generate_clients(count=50, seed=42)

    runner = TwoYearSimulationRunner(market_engine=market, clients=clients, seed=42)
    summary = runner.run_until_complete()

    assert summary.status == SimulationStatus.COMPLETED.value
    assert summary.client_count == 50
    assert summary.trading_days_processed == 60
    assert summary.executed_compliance_violations == 0
    assert len(runner.snapshots) == 50 * 60


def test_simulation_pause_resume_and_determinism() -> None:
    prices_df = MarketDataEngine.generate_synthetic_history(
        tickers=DEFAULT_UNIVERSE,
        start_date=date(2024, 1, 2),
        trading_days=20,
        seed=99,
    )
    market = MarketDataEngine(prices_df)
    clients = generate_clients(count=10, seed=99)

    r1 = TwoYearSimulationRunner(market_engine=market, clients=clients, seed=99)
    r1.run_until_complete(max_steps=5)
    r1.pause()
    assert r1.status == SimulationStatus.PAUSED
    assert r1.clock.current_index == 5
    r1.resume()
    s1 = r1.run_until_complete()

    r2 = TwoYearSimulationRunner(market_engine=market, clients=clients, seed=99)
    s2 = r2.run_until_complete()

    assert s1.average_final_nav == s2.average_final_nav
    assert s1.total_orders_executed == s2.total_orders_executed