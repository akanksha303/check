from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
import math
from typing import Iterable

from src.Backend.engines.market_data import DEFAULT_METADATA
from src.Backend.models.portfolio import PortfolioState, Position
from src.Backend.models.risk import RiskAssessment, RiskMetrics, RiskWarning

ZERO = Decimal("0")
ONE = Decimal("1")
HUNDRED = Decimal("100")
CASH_Q = Decimal("0.01")
QTY_Q = Decimal("0.0001")
WEIGHT_Q = Decimal("0.0001")


def _q(val: Decimal, quantum: Decimal = WEIGHT_Q) -> Decimal:
    return val.quantize(quantum, rounding=ROUND_HALF_UP)


def compute_max_drawdown(nav_history: Iterable[Decimal | float | int]) -> Decimal:
    """Compute maximum peak-to-trough drawdown as a non-negative fraction (e.g., 0.2000 = 20%)."""
    peak: Decimal | None = None
    max_dd = ZERO
    for point in nav_history:
        val = point if isinstance(point, Decimal) else Decimal(str(point))
        if peak is None or val > peak:
            peak = val
        elif peak > ZERO:
            dd = (peak - val) / peak
            if dd > max_dd:
                max_dd = dd
    return _q(max_dd, WEIGHT_Q)


def compute_annualized_volatility(
    nav_history: Iterable[Decimal | float | int],
    trading_days: int = 252,
) -> Decimal | None:
    """Compute annualized return volatility from an equity/NAV curve using sample std dev."""
    navs = [float(p if isinstance(p, Decimal) else Decimal(str(p))) for p in nav_history]
    if len(navs) < 3:
        return None
    returns: list[float] = []
    for prev, curr in zip(navs, navs[1:]):
        if prev > 0.0:
            returns.append((curr - prev) / prev)
    if len(returns) < 2:
        return None
    mean = sum(returns) / len(returns)
    variance = sum((r - mean) ** 2 for r in returns) / (len(returns) - 1)
    annualized = math.sqrt(max(variance, 0.0)) * math.sqrt(trading_days)
    return _q(Decimal(str(annualized)), WEIGHT_Q)


class RiskEngine:
    """Deterministic pre-trade and portfolio-level risk assessment engine."""

    def __init__(
        self,
        max_concentration_weight: Decimal = Decimal("0.25"),
        max_sector_weight: Decimal = Decimal("0.45"),
        max_drawdown_limit: Decimal = Decimal("0.25"),
        max_volatility_limit: Decimal = Decimal("0.45"),
        max_liquidity_participation: Decimal = Decimal("0.05"),
        metadata: dict[str, dict[str, object]] | None = None,
    ) -> None:
        self.max_concentration_weight = max_concentration_weight
        self.max_sector_weight = max_sector_weight
        self.max_drawdown_limit = max_drawdown_limit
        self.max_volatility_limit = max_volatility_limit
        self.max_liquidity_participation = max_liquidity_participation
        self.metadata = metadata or DEFAULT_METADATA

    def _sector_for(self, ticker: str) -> str:
        info = self.metadata.get(ticker.strip().upper(), {})
        return str(info.get("sector", "UNCLASSIFIED"))

    def _adv_for(self, ticker: str) -> Decimal | None:
        info = self.metadata.get(ticker.strip().upper(), {})
        raw = info.get("avg_daily_dollar_volume")
        if raw is None:
            return None
        adv = Decimal(str(raw))
        return adv if adv > ZERO else None

    def _compute_exposures(
        self,
        cash: Decimal,
        positions: dict[str, Position],
        prices: dict[str, Decimal],
    ) -> tuple[Decimal, Decimal, Decimal, dict[str, Decimal], dict[str, Decimal], str | None, Decimal, Decimal]:
        pos_values: dict[str, Decimal] = {}
        sector_values: dict[str, Decimal] = {}
        gross = ZERO
        net = ZERO

        for raw_sym, pos in sorted(positions.items()):
            if pos.quantity <= ZERO:
                continue
            sym = raw_sym.strip().upper()
            px = prices.get(sym)
            if px is None or px <= ZERO:
                raise ValueError(f"Missing or invalid market price for position {sym}")
            mv = _q(pos.quantity * px, CASH_Q)
            pos_values[sym] = mv
            gross += abs(mv)
            net += mv
            sec = self._sector_for(sym)
            sector_values[sec] = sector_values.get(sec, ZERO) + abs(mv)

        nav = _q(cash + net, CASH_Q)
        if nav <= ZERO:
            return nav, ZERO, ZERO, {}, {}, None, ZERO, ZERO

        pos_weights = {sym: _q(abs(mv) / nav, WEIGHT_Q) for sym, mv in pos_values.items()}
        sector_weights = {sec: _q(mv / nav, WEIGHT_Q) for sec, mv in sorted(sector_values.items())}

        top_ticker: str | None = None
        max_asset_w = ZERO
        for sym, w in pos_weights.items():
            if w > max_asset_w:
                max_asset_w = w
                top_ticker = sym

        max_sec_w = max(sector_weights.values(), default=ZERO)
        gross_w = _q(gross / nav, WEIGHT_Q)
        net_w = _q(net / nav, WEIGHT_Q)
        return nav, gross_w, net_w, pos_weights, sector_weights, top_ticker, max_asset_w, max_sec_w

    def evaluate(
        self,
        state: PortfolioState,
        prices: dict[str, Decimal],
        nav_history: list[Decimal] | None = None,
        proposed_trades: list[tuple[str, str, Decimal, Decimal]] | None = None,
    ) -> RiskAssessment:
        # Validate prices for existing holdings first and capture pre-trade exposures
        pre_positions: dict[str, Position] = {
            k.strip().upper(): v.model_copy(deep=True)
            for k, v in state.positions.items()
            if v.quantity > ZERO
        }
        (
            _,
            _,
            _,
            pre_pos_weights,
            pre_sector_weights,
            _,
            pre_max_asset_w,
            pre_max_sec_w,
        ) = self._compute_exposures(state.cash_balance, pre_positions, prices)

        proj_cash = state.cash_balance
        proj_positions = {k: v.model_copy(deep=True) for k, v in pre_positions.items()}
        effective_prices = {k.strip().upper(): v for k, v in prices.items()}

        max_liq_part = ZERO
        all_sells = bool(proposed_trades) and all(
            action.strip().upper() == "SELL" for action, _, _, _ in (proposed_trades or [])
        )

        for action, raw_ticker, raw_qty, raw_px in proposed_trades or []:
            side = action.strip().upper()
            sym = raw_ticker.strip().upper()
            qty = raw_qty if isinstance(raw_qty, Decimal) else Decimal(str(raw_qty))
            px = raw_px if isinstance(raw_px, Decimal) else Decimal(str(raw_px))
            if sym not in effective_prices and px > ZERO:
                effective_prices[sym] = px

            notional = _q(max(ZERO, qty) * max(ZERO, px), CASH_Q)
            adv = self._adv_for(sym)
            if adv is not None and notional > ZERO:
                part = _q(notional / adv, WEIGHT_Q)
                if part > max_liq_part:
                    max_liq_part = part

            if side == "BUY":
                proj_cash = _q(proj_cash - notional, CASH_Q)
                existing = proj_positions.get(sym)
                new_qty = _q((existing.quantity if existing else ZERO) + qty, QTY_Q)
                prior_basis = (existing.quantity * existing.avg_cost) if existing else ZERO
                new_avg = _q((prior_basis + notional) / new_qty, CASH_Q) if new_qty > ZERO else ZERO
                if new_qty > ZERO:
                    proj_positions[sym] = Position(ticker=sym, quantity=new_qty, avg_cost=new_avg)
            elif side == "SELL":
                proj_cash = _q(proj_cash + notional, CASH_Q)
                existing = proj_positions.get(sym)
                if existing is not None:
                    rem_qty = _q(existing.quantity - qty, QTY_Q)
                    if rem_qty <= ZERO:
                        proj_positions.pop(sym, None)
                    else:
                        proj_positions[sym] = Position(
                            ticker=sym,
                            quantity=rem_qty,
                            avg_cost=existing.avg_cost,
                        )

        (
            nav,
            gross_w,
            net_w,
            pos_weights,
            sector_weights,
            top_ticker,
            max_asset_w,
            max_sec_w,
        ) = self._compute_exposures(proj_cash, proj_positions, effective_prices)

        max_dd = compute_max_drawdown(nav_history) if nav_history else ZERO
        ann_vol = compute_annualized_volatility(nav_history) if nav_history else None

        breaches: list[str] = []
        warnings: list[RiskWarning] = []

        if nav <= ZERO:
            breaches.append(f"NON_POSITIVE_NAV: Projected NAV ({nav}) <= 0")

        if max_asset_w > self.max_concentration_weight:
            msg = (
                f"CONCENTRATION_BREACH: {top_ticker or 'ASSET'} weight {max_asset_w:.4f} "
                f"exceeds limit {self.max_concentration_weight:.4f}"
            )
            if all_sells and max_asset_w <= pre_max_asset_w:
                warnings.append(RiskWarning(code="DE_RISKING_CONCENTRATION", severity="MEDIUM", message=msg))
            else:
                breaches.append(msg)

        if max_sec_w > self.max_sector_weight:
            top_sec = max(sector_weights.items(), key=lambda kv: kv[1])[0] if sector_weights else "UNKNOWN"
            msg = (
                f"SECTOR_EXPOSURE_BREACH: {top_sec} weight {max_sec_w:.4f} "
                f"exceeds limit {self.max_sector_weight:.4f}"
            )
            if all_sells and max_sec_w <= pre_max_sec_w:
                warnings.append(RiskWarning(code="DE_RISKING_SECTOR", severity="MEDIUM", message=msg))
            else:
                breaches.append(msg)

        if max_liq_part > self.max_liquidity_participation:
            breaches.append(
                f"LIQUIDITY_PARTICIPATION_BREACH: {max_liq_part:.4f} exceeds {self.max_liquidity_participation:.4f}"
            )

        if max_dd > self.max_drawdown_limit:
            warnings.append(
                RiskWarning(
                    code="HIGH_DRAWDOWN",
                    severity="HIGH",
                    message=f"Historical drawdown {max_dd:.4f} exceeds limit {self.max_drawdown_limit:.4f}",
                )
            )

        if ann_vol is not None and ann_vol > self.max_volatility_limit:
            warnings.append(
                RiskWarning(
                    code="ELEVATED_VOLATILITY",
                    severity="MEDIUM",
                    message=f"Annualized volatility {ann_vol:.4f} exceeds limit {self.max_volatility_limit:.4f}",
                )
            )

        # Deterministic risk score in [0, 100]
        conc_ratio = min(Decimal("1.5"), max_asset_w / self.max_concentration_weight) if self.max_concentration_weight > ZERO else ZERO
        sec_ratio = min(Decimal("1.5"), max_sec_w / self.max_sector_weight) if self.max_sector_weight > ZERO else ZERO
        dd_ratio = min(Decimal("1.5"), max_dd / self.max_drawdown_limit) if self.max_drawdown_limit > ZERO else ZERO
        raw_score = (conc_ratio * Decimal("35")) + (sec_ratio * Decimal("30")) + (dd_ratio * Decimal("25")) + (Decimal(len(breaches)) * Decimal("10"))
        risk_score = _q(min(HUNDRED, max(ZERO, raw_score)), CASH_Q)

        metrics = RiskMetrics(
            client_id=state.client_id,
            gross_exposure_weight=gross_w,
            net_exposure_weight=net_w,
            max_single_asset_weight=max_asset_w,
            top_concentrated_ticker=top_ticker,
            sector_exposures=sector_weights,
            max_sector_weight=max_sec_w,
            annualized_volatility=ann_vol,
            max_drawdown=max_dd,
            max_liquidity_participation=max_liq_part,
        )
        return RiskAssessment(
            client_id=state.client_id,
            passed=len(breaches) == 0,
            risk_score=risk_score,
            metrics=metrics,
            warnings=warnings,
            breaches=breaches,
        )
