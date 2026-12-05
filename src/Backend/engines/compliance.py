from decimal import Decimal, ROUND_HALF_UP

from src.Backend.engines.market_data import DEFAULT_METADATA
from src.Backend.models.audit import ComplianceVerdict, ViolationReason
from src.Backend.models.portfolio import PortfolioState, Position
from src.Backend.models.policy import InvestmentPolicy

ZERO = Decimal("0")
ONE = Decimal("1")
CASH_Q = Decimal("0.01")
QTY_Q = Decimal("0.0001")
WEIGHT_Q = Decimal("0.0001")


def _q(val: Decimal, quantum: Decimal) -> Decimal:
    return val.quantize(quantum, rounding=ROUND_HALF_UP)


class ComplianceEngine:
    """Hard deterministic safety boundary enforcing client investment policies on proposed trades."""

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

    def evaluate_trade(
        self,
        policy: InvestmentPolicy,
        state: PortfolioState,
        ticker: str,
        action: str,
        quantity: Decimal,
        price: Decimal,
        prices_map: dict[str, Decimal],
        daily_traded_notional: Decimal = ZERO,
    ) -> ComplianceVerdict:
        sym = ticker.strip().upper()
        side = action.strip().upper()
        violations: list[ViolationReason] = []

        # 1. Basic input & market price validation
        if side not in {"BUY", "SELL"}:
            violations.append(
                ViolationReason(code="INVALID_ACTION", message=f"Unsupported trade action '{action}'")
            )
        if quantity <= ZERO:
            violations.append(
                ViolationReason(code="INVALID_QUANTITY", message=f"Order quantity must be > 0, got {quantity}")
            )
        if price <= ZERO:
            violations.append(
                ViolationReason(code="INVALID_PRICE", message=f"Execution price must be > 0 for {sym}, got {price}")
            )

        # Current NAV & current weights calculation using latest known prices
        current_positions_val = ZERO
        current_equity_val = ZERO
        current_sym_val = ZERO
        for pos_ticker, pos in state.positions.items():
            if pos.quantity <= ZERO:
                continue
            p_sym = pos_ticker.strip().upper()
            p_price = prices_map.get(p_sym)
            if p_price is None or p_price <= ZERO:
                violations.append(
                    ViolationReason(
                        code="MISSING_HOLDING_PRICE",
                        message=f"Missing or invalid market price for held position {p_sym}",
                    )
                )
                continue
            val = _q(pos.quantity * p_price, CASH_Q)
            current_positions_val += val
            if p_sym in self.equity_tickers:
                current_equity_val += val
            if p_sym == sym:
                current_sym_val = val

        current_nav = _q(state.cash_balance + current_positions_val, CASH_Q)
        if current_nav <= ZERO:
            violations.append(
                ViolationReason(
                    code="INVALID_PORTFOLIO_NAV",
                    message=f"Current portfolio NAV ({current_nav}) is non-positive",
                )
            )
        current_cash_weight = _q(state.cash_balance / current_nav, WEIGHT_Q) if current_nav > ZERO else ZERO
        current_equity_weight = _q(current_equity_val / current_nav, WEIGHT_Q) if current_nav > ZERO else ZERO
        current_pos_weight = _q(current_sym_val / current_nav, WEIGHT_Q) if current_nav > ZERO else ZERO

        # 2. Restricted & allowed asset checks
        if sym in policy.restricted_tickers:
            violations.append(
                ViolationReason(
                    code="RESTRICTED_ASSET",
                    message=f"Ticker {sym} is restricted under policy {policy.policy_id}",
                )
            )

        if policy.allowed_tickers and sym not in policy.allowed_tickers:
            violations.append(
                ViolationReason(
                    code="UNAPPROVED_ASSET",
                    message=f"Ticker {sym} is not in allowed universe for policy {policy.policy_id}",
                )
            )

        # 3. Project post-trade cash and position state
        notional = _q(max(ZERO, quantity) * max(ZERO, price), CASH_Q)
        proj_cash = state.cash_balance
        proj_positions: dict[str, Position] = {
            k.strip().upper(): v.model_copy(deep=True)
            for k, v in state.positions.items()
            if v.quantity > ZERO
        }

        if side == "BUY":
            proj_cash = _q(state.cash_balance - notional, CASH_Q)
            if proj_cash < ZERO:
                violations.append(
                    ViolationReason(
                        code="INSUFFICIENT_CASH",
                        message=(
                            f"Projected cash balance ({proj_cash}) cannot be negative for BUY of {sym} "
                            f"requiring {notional} (available {state.cash_balance})"
                        ),
                    )
                )

            existing = proj_positions.get(sym)
            new_qty = (existing.quantity if existing else ZERO) + quantity
            new_cost = (
                _q(
                    ((existing.quantity * existing.avg_cost) if existing else ZERO) + notional,
                    CASH_Q,
                )
                / new_qty
                if new_qty > ZERO
                else ZERO
            )
            proj_positions[sym] = Position(ticker=sym, quantity=new_qty, avg_cost=_q(new_cost, CASH_Q))

        elif side == "SELL":
            existing = proj_positions.get(sym)
            held_qty = existing.quantity if existing else ZERO
            if held_qty < quantity:
                violations.append(
                    ViolationReason(
                        code="INSUFFICIENT_HOLDINGS",
                        message=f"Cannot SELL {quantity} of {sym}; only {held_qty} held",
                    )
                )
            proj_cash = _q(state.cash_balance + notional, CASH_Q)
            remaining_qty = held_qty - quantity
            if remaining_qty <= ZERO:
                proj_positions.pop(sym, None)
            else:
                proj_positions[sym] = Position(ticker=sym, quantity=remaining_qty, avg_cost=existing.avg_cost)

        # 4. Compute projected NAV, weights & turnover
        proj_pos_values: dict[str, Decimal] = {}
        proj_total_pos_val = ZERO
        proj_equity_val = ZERO

        for p_sym, pos in proj_positions.items():
            p_price = prices_map.get(p_sym, price if p_sym == sym else ZERO)
            if p_price > ZERO:
                val = _q(pos.quantity * p_price, CASH_Q)
                proj_pos_values[p_sym] = val
                proj_total_pos_val += val
                if p_sym in self.equity_tickers:
                    proj_equity_val += val

        proj_nav = _q(proj_cash + proj_total_pos_val, CASH_Q)
        safe_nav = proj_nav if proj_nav > ZERO else Decimal("0.01")

        proj_cash_weight = _q(proj_cash / safe_nav, WEIGHT_Q)
        proj_equity_weight = _q(proj_equity_val / safe_nav, WEIGHT_Q)
        proj_pos_weight = _q(proj_pos_values.get(sym, ZERO) / safe_nav, WEIGHT_Q)

        # 5. Enforce policy limits (allow de-risking SELLs that strictly move toward compliance)
        if proj_cash_weight < policy.min_cash_weight and (side == "BUY" or proj_cash_weight < current_cash_weight):
            violations.append(
                ViolationReason(
                    code="MIN_CASH_VIOLATION",
                    message=(
                        f"Projected cash weight ({proj_cash_weight}) below policy minimum "
                        f"({policy.min_cash_weight}) for {policy.policy_id}"
                    ),
                )
            )

        if (
            sym in self.equity_tickers
            and proj_equity_weight > policy.max_equity_weight
            and (side == "BUY" or proj_equity_weight > current_equity_weight)
        ):
            violations.append(
                ViolationReason(
                    code="MAX_EQUITY_VIOLATION",
                    message=(
                        f"Projected equity weight ({proj_equity_weight}) exceeds policy maximum "
                        f"({policy.max_equity_weight}) for {policy.policy_id}"
                    ),
                )
            )

        if proj_pos_weight > policy.max_single_position_weight and (
            side == "BUY" or proj_pos_weight > current_pos_weight
        ):
            violations.append(
                ViolationReason(
                    code="MAX_POSITION_WEIGHT_VIOLATION",
                    message=(
                        f"Projected position weight for {sym} ({proj_pos_weight}) exceeds "
                        f"max_single_position_weight ({policy.max_single_position_weight})"
                    ),
                )
            )

        if current_nav > ZERO:
            proj_turnover = _q((daily_traded_notional + notional) / current_nav, WEIGHT_Q)
            if proj_turnover > policy.max_daily_turnover_weight:
                violations.append(
                    ViolationReason(
                        code="MAX_TURNOVER_VIOLATION",
                        message=(
                            f"Projected daily turnover ({proj_turnover}) exceeds "
                            f"max_daily_turnover_weight ({policy.max_daily_turnover_weight})"
                        ),
                    )
                )

        return ComplianceVerdict(
            client_id=state.client_id,
            policy_id=policy.policy_id,
            ticker=sym,
            action=side,
            approved=len(violations) == 0,
            projected_nav=proj_nav,
            projected_cash=proj_cash,
            projected_cash_weight=proj_cash_weight,
            projected_equity_weight=proj_equity_weight,
            projected_position_weight=proj_pos_weight,
            violations=violations,
        )