from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pydantic import BaseModel, ConfigDict, Field

from src.Backend.engines.market_data import DEFAULT_METADATA
from src.Backend.models.portfolio import AllocationItem, PortfolioState, PortfolioValuation

ZERO = Decimal("0")
ONE = Decimal("1")
QTY_QUANT = Decimal("0.0001")
CASH_QUANT = Decimal("0.01")
WEIGHT_QUANT = Decimal("0.0001")


def _q(val: Decimal, quantum: Decimal) -> Decimal:
    return val.quantize(quantum, rounding=ROUND_HALF_UP)


class RebalanceProposal(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_id: str
    as_of_date: date
    action: str  # "BUY" | "SELL" | "HOLD"
    ticker: str
    quantity: Decimal = Field(..., ge=ZERO)
    estimated_notional: Decimal = Field(..., ge=ZERO)
    reason: str


class AccountingEngine:
    """Deterministic portfolio valuation, return calculation, and rebalancing proposal engine."""

    def __init__(self, equity_tickers: set[str] | None = None) -> None:
        if equity_tickers is not None:
            self.equity_tickers = {t.strip().upper() for t in equity_tickers}
        else:
            self.equity_tickers = {
                ticker
                for ticker, info in DEFAULT_METADATA.items()
                if str(info.get("asset_class", "")).lower() == "equity"
                or (
                    str(info.get("asset_class", "")).lower() == "etf"
                    and str(info.get("sector", "")).lower() in {"broad equity", "technology"}
                )
            }

    def valuate(
        self,
        state: PortfolioState,
        prices: dict[str, Decimal],
        as_of_date: date,
        target_allocations: dict[str, Decimal] | None = None,
    ) -> PortfolioValuation:
        targets = {k.strip().upper(): v for k, v in (target_allocations or {}).items()}

        positions_value = ZERO
        equity_value = ZERO
        raw_values: dict[str, Decimal] = {}

        for ticker, pos in sorted(state.positions.items()):
            if pos.quantity <= ZERO:
                continue
            sym = ticker.strip().upper()
            if sym not in prices or prices[sym] <= ZERO:
                raise ValueError(f"Missing or invalid market price for held asset {sym} on {as_of_date}")
            mkt_val = _q(pos.quantity * prices[sym], CASH_QUANT)
            raw_values[sym] = mkt_val
            positions_value += mkt_val
            if sym in self.equity_tickers:
                equity_value += mkt_val

        total_nav = _q(state.cash_balance + positions_value, CASH_QUANT)
        if total_nav <= ZERO:
            raise ValueError(f"Non-positive total NAV ({total_nav}) for client {state.client_id}")

        cash_weight = _q(state.cash_balance / total_nav, WEIGHT_QUANT)
        equity_weight = _q(equity_value / total_nav, WEIGHT_QUANT)
        cumulative_return = _q((total_nav - state.initial_cash) / state.initial_cash, WEIGHT_QUANT)

        allocations: list[AllocationItem] = []
        all_symbols = sorted(set(raw_values.keys()) | {k for k in targets.keys() if k != "CASH"})

        for sym in all_symbols:
            mkt_val = raw_values.get(sym, ZERO)
            weight = _q(mkt_val / total_nav, WEIGHT_QUANT)
            t_weight = targets.get(sym)
            drift = _q(weight - t_weight, WEIGHT_QUANT) if t_weight is not None else None
            allocations.append(
                AllocationItem(
                    ticker=sym,
                    market_value=mkt_val,
                    weight=weight,
                    target_weight=t_weight,
                    drift=drift,
                )
            )

        cash_target = targets.get("CASH")
        cash_drift = _q(cash_weight - cash_target, WEIGHT_QUANT) if cash_target is not None else None
        allocations.append(
            AllocationItem(
                ticker="CASH",
                market_value=_q(state.cash_balance, CASH_QUANT),
                weight=cash_weight,
                target_weight=cash_target,
                drift=cash_drift,
            )
        )

        return PortfolioValuation(
            client_id=state.client_id,
            as_of_date=as_of_date,
            cash_balance=_q(state.cash_balance, CASH_QUANT),
            positions_value=_q(positions_value, CASH_QUANT),
            total_nav=total_nav,
            cash_weight=cash_weight,
            equity_weight=equity_weight,
            cumulative_return=cumulative_return,
            allocations=allocations,
        )

    def propose_rebalance_trades(
        self,
        state: PortfolioState,
        prices: dict[str, Decimal],
        target_allocations: dict[str, Decimal],
        as_of_date: date,
        drift_threshold: Decimal = Decimal("0.02"),
    ) -> list[RebalanceProposal]:
        """Generate candidate SELL then BUY proposals where drift exceeds `drift_threshold`."""
        valuation = self.valuate(state, prices, as_of_date, target_allocations)
        proposals: list[RebalanceProposal] = []

        # Process sells first to free cash for buys
        sell_candidates: list[RebalanceProposal] = []
        buy_candidates: list[RebalanceProposal] = []

        for item in valuation.allocations:
            if item.ticker == "CASH" or item.target_weight is None or item.drift is None:
                continue
            price = prices.get(item.ticker)
            if price is None or price <= ZERO:
                continue

            if abs(item.drift) < drift_threshold:
                continue

            target_value = _q(valuation.total_nav * item.target_weight, CASH_QUANT)
            diff_value = target_value - item.market_value

            if diff_value < -CASH_QUANT:
                held_qty = state.positions[item.ticker].quantity if item.ticker in state.positions else ZERO
                sell_qty = min(held_qty, _q(abs(diff_value) / price, QTY_QUANT))
                if sell_qty > ZERO:
                    notional = _q(sell_qty * price, CASH_QUANT)
                    sell_candidates.append(
                        RebalanceProposal(
                            client_id=state.client_id,
                            as_of_date=as_of_date,
                            action="SELL",
                            ticker=item.ticker,
                            quantity=sell_qty,
                            estimated_notional=notional,
                            reason=f"Drift {item.drift:+.4f} exceeds threshold {drift_threshold:.4f}",
                        )
                    )
            elif diff_value > CASH_QUANT:
                buy_qty = _q(diff_value / price, QTY_QUANT)
                if buy_qty > ZERO:
                    notional = _q(buy_qty * price, CASH_QUANT)
                    buy_candidates.append(
                        RebalanceProposal(
                            client_id=state.client_id,
                            as_of_date=as_of_date,
                            action="BUY",
                            ticker=item.ticker,
                            quantity=buy_qty,
                            estimated_notional=notional,
                            reason=f"Drift {item.drift:+.4f} exceeds threshold {drift_threshold:.4f}",
                        )
                    )

        proposals.extend(sell_candidates)
        proposals.extend(buy_candidates)
        return proposals