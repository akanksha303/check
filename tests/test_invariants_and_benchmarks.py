from datetime import date
from decimal import Decimal
import time

from src.BackendBackendengines.accounting import AccountingEngine
from src.BackendBackendengines.client_generator import DEFAULT_UNIVERSE, generate_clients
from src.BackendBackendengines.execution import ExecutionEngine
from src.BackendBackendengines.market_data import MarketDataEngine
from src.BackendBackendmodels.order import OrderSide
from src.BackendBackendmodels.portfolio import PortfolioState
from src.BackendBackendsimulation.runner import TwoYearSimulationRunner


def test_adversarial_burst_and_duplicate_orders_preserve_invariants() -> None:
    clients = generate_clients(count=50, seed=42)
    exec_engine = ExecutionEngine()
    acct = AccountingEngine()
    prices = {t: Decimal("150.00") for t in DEFAULT_UNIVERSE}
    as_of = date(2025, 3, 15)

    portfolios = {
        c.client_id: PortfolioState(
            client_id=c.client_id,
            initial_cash=c.initial_cash,
            cash_balance=c.cash_balance,
        )
        for c in clients
    }

    # Fire duplicate and adversarial orders (restricted tickers, huge quantities, zero/negative cash attempts)
    for client in clients:
        state = portfolios[client.client_id]
        restricted_ticker = client.policy.restricted_tickers[0] if client.policy.restricted_tickers else "NVDA"
        allowed_ticker = client.policy.allowed_tickers[0] if client.policy.allowed_tickers else "TLT"

        idem_key = f"ADV-{client.client_id}-1"
        for _ in range(3):
            exec_engine.submit_order(
                state=state,
                policy=client.policy,
                ticker=allowed_ticker,
                side=OrderSide.BUY,
                quantity=Decimal("10"),
                price=Decimal("150.00"),
                prices_map=prices,
                as_of_date=as_of,
                idempotency_key=idem_key,
            )

        # Adversarial restricted ticker order must always be rejected
        rej = exec_engine.submit_order(
            state=state,
            policy=client.policy,
            ticker=restricted_ticker,
            side=OrderSide.BUY,
            quantity=Decimal("5"),
            price=Decimal("150.00"),
            prices_map=prices,
            as_of_date=as_of,
            idempotency_key=f"ADV-{client.client_id}-RESTRICTED",
        )
        assert rej.transaction is None

        # Adversarial oversized cash drain must never make cash negative
        overdraw = exec_engine.submit_order(
            state=state,
            policy=client.policy,
            ticker=allowed_ticker,
            side=OrderSide.BUY,
            quantity=Decimal("9999999"),
            price=Decimal("150.00"),
            prices_map=prices,
            as_of_date=as_of,
            idempotency_key=f"ADV-{client.client_id}-OVERDRAW",
        )
        assert overdraw.transaction is None
        assert state.cash_balance >= Decimal("0")

        # Accounting reconciliation invariant
        val = acct.valuate(state=state, prices=prices, as_of_date=as_of)
        assert val.total_nav == val.cash_balance + val.positions_value

    # Every executed transaction must respect client restricted_tickers
    for tx in exec_engine.transactions:
        owner = next(c for c in clients if c.client_id == tx.client_id)
        assert tx.ticker not in set(owner.policy.restricted_tickers)


def test_fifty_client_multi_day_benchmark_within_budget() -> None:
    prices_df = MarketDataEngine.generate_synthetic_history(
        tickers=DEFAULT_UNIVERSE,
        start_date=date(2024, 1, 2),
        trading_days=120,
        seed=42,
    )
    market = MarketDataEngine(prices_df)
    clients = generate_clients(count=50, seed=42)

    t0 = time.perf_counter()
    runner = TwoYearSimulationRunner(market_engine=market, clients=clients, seed=42)
    summary = runner.run_until_complete()
    elapsed_s = time.perf_counter() - t0

    assert summary.trading_days_processed == 120
    assert summary.executed_compliance_violations == 0
    assert elapsed_s < 30.0