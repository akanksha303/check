from decimal import Decimal
import pytest
from pydantic import ValidationError

from src.BackendBackendengines.client_generator import ClientRegistry, generate_clients
from src.BackendBackendmodels.policy import InvestmentPolicy, RiskProfile


def test_fifty_clients_unique_and_valid() -> None:
    clients = generate_clients(count=50, seed=42)
    assert len(clients) == 50
    assert len({c.client_id for c in clients}) == 50
    assert len({c.policy.policy_id for c in clients}) == 50

    for c in clients:
        assert c.policy.min_cash_weight + c.policy.max_equity_weight <= Decimal("1")
        assert c.cash_balance >= c.initial_cash * c.policy.min_cash_weight
        assert not (set(c.policy.allowed_tickers) & set(c.policy.restricted_tickers))


def test_registry_prevents_shared_state_leakage() -> None:
    registry = ClientRegistry(generate_clients(count=50, seed=42))
    c1 = registry.get("CLIENT-001")
    c1.cash_balance = Decimal("0.01")

    fresh_c1 = registry.get("CLIENT-001")
    c2 = registry.get("CLIENT-002")
    assert fresh_c1.cash_balance != Decimal("0.01")
    assert c2.cash_balance != Decimal("0.01")


def test_extra_fields_rejected_strictly() -> None:
    with pytest.raises(ValidationError):
        InvestmentPolicy(
            policy_id="POL-EXTRA",
            risk_profile=RiskProfile.MODERATE,
            max_equity_weight=Decimal("0.60"),
            min_cash_weight=Decimal("0.10"),
            unknown_field=123,
        )


def test_restricted_asset_in_target_allocations_rejected() -> None:
    with pytest.raises(ValidationError):
        InvestmentPolicy(
            policy_id="POL-BAD-ALLOC",
            risk_profile=RiskProfile.CONSERVATIVE,
            max_equity_weight=Decimal("0.30"),
            min_cash_weight=Decimal("0.20"),
            restricted_tickers=["NVDA"],
            target_allocations={"NVDA": Decimal("0.10"), "CASH": Decimal("0.20")},
        )