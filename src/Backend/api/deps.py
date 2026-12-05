from datetime import date
from pathlib import Path

from src.Backend.config import settings
from src.Backend.engines.client_generator import DEFAULT_UNIVERSE, ClientRegistry, generate_clients
from src.Backend.engines.market_data import MarketDataEngine
from src.Backend.simulation.runner import TwoYearSimulationRunner

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _build_runner(
    seed: int = settings.simulation_seed,
    client_count: int = settings.default_client_count,
    trading_days: int = settings.default_trading_days,
) -> tuple[MarketDataEngine, TwoYearSimulationRunner]:
    meta_path = DATA_DIR / "universe_metadata.json"
    metadata = None
    if meta_path.exists() and meta_path.stat().st_size > 0:
        metadata = MarketDataEngine.load_metadata_from_json(meta_path)

    parquet_path = DATA_DIR / "sample_market_prices.parquet"
    if parquet_path.exists() and parquet_path.stat().st_size > 0 and trading_days == settings.default_trading_days:
        market_engine = MarketDataEngine(metadata=metadata)
        market_engine.load_parquet(parquet_path)
    else:
        prices_df = MarketDataEngine.generate_synthetic_history(
            tickers=DEFAULT_UNIVERSE,
            start_date=date(2024, 1, 2),
            trading_days=trading_days,
            seed=seed,
        )
        market_engine = MarketDataEngine(prices_df, metadata=metadata)

    runner = TwoYearSimulationRunner(
        market_engine=market_engine,
        clients=generate_clients(count=client_count, seed=seed),
        seed=seed,
    )
    return market_engine, runner


class RuntimeState:
    def __init__(self) -> None:
        self.market_engine, self.runner = _build_runner()
        self.registry: ClientRegistry = self.runner.registry

    def reset(
        self,
        seed: int = settings.simulation_seed,
        client_count: int = settings.default_client_count,
        trading_days: int = settings.default_trading_days,
    ) -> TwoYearSimulationRunner:
        self.market_engine, self.runner = _build_runner(
            seed=seed,
            client_count=client_count,
            trading_days=trading_days,
        )
        self.registry = self.runner.registry
        return self.runner


runtime_state = RuntimeState()


def get_runtime() -> RuntimeState:
    return runtime_state
