from decimal import Decimal, ROUND_HALF_UP
import random

from src.BackendBackendmodels.client import ClientAccount, ClientSummaryResponse
from src.BackendBackendmodels.policy import InvestmentPolicy, RiskProfile

DEFAULT_UNIVERSE = ["SPY", "QQQ", "TLT", "GLD", "AAPL", "MSFT", "NVDA", "JPM", "XOM", "VNQ"]
EQUITY_UNIVERSE = ["AAPL", "JPM", "MSFT", "NVDA", "QQQ", "SPY", "VNQ", "XOM"]


def _q2(val: float) -> Decimal:
    return Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class ClientRegistry:
    """In-memory indexed store of validated client accounts for fast lookup and isolation checks."""

    def __init__(self, clients: list[ClientAccount] | None = None) -> None:
        self._clients: dict[str, ClientAccount] = {}
        if clients:
            for client in clients:
                self.register(client)

    def register(self, client: ClientAccount) -> ClientAccount:
        if client.client_id in self._clients:
            raise ValueError(f"Duplicate client_id: {client.client_id}")
        self._clients[client.client_id] = client.model_copy(deep=True)
        return self._clients[client.client_id]

    def get(self, client_id: str) -> ClientAccount:
        key = client_id.strip().upper()
        if key not in self._clients:
            raise KeyError(f"Client not found: {key}")
        return self._clients[key].model_copy(deep=True)

    def list_all(self) -> list[ClientAccount]:
        return [c.model_copy(deep=True) for c in self._clients.values()]

    def summaries(self) -> list[ClientSummaryResponse]:
        return [
            ClientSummaryResponse(
                client_id=c.client_id,
                name=c.name,
                risk_profile=c.policy.risk_profile,
                policy_id=c.policy.policy_id,
                initial_cash=c.initial_cash,
                cash_balance=c.cash_balance,
                max_equity_weight=c.policy.max_equity_weight,
                min_cash_weight=c.policy.min_cash_weight,
                restricted_tickers=c.policy.restricted_tickers,
            )
            for c in self._clients.values()
        ]


def generate_clients(count: int = 50, seed: int = 42) -> list[ClientAccount]:
    if count <= 0:
        raise ValueError("Client count must be greater than zero")

    rng = random.Random(seed)
    profiles = [RiskProfile.CONSERVATIVE, RiskProfile.MODERATE, RiskProfile.AGGRESSIVE]
    accounts: list[ClientAccount] = []

    for idx in range(1, count + 1):
        client_id = f"CLIENT-{idx:03d}"
        profile = profiles[(idx - 1) % len(profiles)]

        if profile == RiskProfile.CONSERVATIVE:
            max_equity = _q2(rng.uniform(0.25, 0.35))
            min_cash = _q2(rng.uniform(0.15, 0.25))
            max_pos = Decimal("0.15")
        elif profile == RiskProfile.MODERATE:
            max_equity = _q2(rng.uniform(0.55, 0.70))
            min_cash = _q2(rng.uniform(0.08, 0.15))
            max_pos = Decimal("0.20")
        else:
            max_equity = _q2(rng.uniform(0.80, 0.92))
            min_cash = _q2(rng.uniform(0.03, 0.08))
            max_pos = Decimal("0.25")

        if min_cash + max_equity > Decimal("1.00"):
            max_equity = Decimal("1.00") - min_cash - Decimal("0.02")

        restricted = rng.sample(EQUITY_UNIVERSE, k=(idx % 2) + 1)
        allowed = [t for t in DEFAULT_UNIVERSE if t not in restricted]

        policy = InvestmentPolicy(
            policy_id=f"POL-{idx:03d}",
            risk_profile=profile,
            max_equity_weight=max_equity,
            min_cash_weight=min_cash,
            max_single_position_weight=max_pos,
            max_sector_weight=Decimal("0.45"),
            max_daily_turnover_weight=Decimal("0.20"),
            allowed_tickers=allowed,
            restricted_tickers=restricted,
        )

        initial_cash = Decimal(str(rng.randrange(50_000, 500_001, 10_000)))
        accounts.append(
            ClientAccount(
                client_id=client_id,
                name=f"Institutional Mandate {idx:03d}",
                initial_cash=initial_cash,
                cash_balance=initial_cash,
                policy=policy,
            )
        )

    return accounts