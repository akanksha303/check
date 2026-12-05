from datetime import date

from src.BackendBackendconfig import settings
from src.BackendBackendengines.client_generator import DEFAULT_UNIVERSE, ClientRegistry, generate_clients
from src.BackendBackendengines.market_data import MarketDataEngine
from src.BackendBackendsimulation.runner import TwoYearSimulationRunner


class RuntimeState:
    def __init__(self) -> None:
        prices_df = MarketDataEngine.generate_synthetic_history(
            tickers=DEFAULT_UNIVERSE,
            start_date=date(2024, 1, 2),
            trading_days=settings.default_trading_days,
            seed=settings.simulation_seed,
        )
        self.market_engine = MarketDataEngine(prices_df)
        self.runner = TwoYearSimulationRunner(
            market_engine=self.market_engine,
            clients=generate_clients(count=settings.default_client_count, seed=settings.simulation_seed),
            seed=settings.simulation_seed,
        )
        self.registry: ClientRegistry = self.runner.registry


runtime_state = RuntimeState()


def get_runtime() -> RuntimeState:
    return runtime_state