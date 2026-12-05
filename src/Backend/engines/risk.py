from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable


QUANT_4 = Decimal("0.0001")
QUANT_2 = Decimal("0.01")
ZERO = Decimal("0")
ONE = Decimal("1")
HUNDRED = Decimal("100")


def _q(value: Decimal, quantum: Decimal = QUANT_4) -> Decimal:
    return value.quantize(quantum, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class PositionSnapshot:
    """Represents a single holding with deterministic monetary values."""

    symbol: str
    quantity: Decimal
    price: Decimal
    sector: str = "UNCLASSIFIED"

    @property
    def market_value(self) -> Decimal:
        return _q(self.quantity * self.price)


@dataclass(frozen=True)
class RiskLimits:
    """Configurable portfolio risk thresholds."""

    max_single_position_pct: Decimal = Decimal("25.00")
    max_sector_concentration_pct: Decimal = Decimal("40.00")
    max_gross_exposure_pct: Decimal = Decimal("100.00")
    max_drawdown_pct: Decimal = Decimal("15.00")
    min_cash_buffer_pct: Decimal = Decimal("5.00")


@dataclass
class RiskAssessment:
    """Deterministic risk evaluation output for a portfolio snapshot."""

    nav: Decimal
    cash: Decimal
    gross_exposure: Decimal
    net_exposure: Decimal
    cash_pct: Decimal
    gross_exposure_pct: Decimal
    max_position_pct: Decimal
    max_sector_pct: Decimal
    drawdown_pct: Decimal
    position_weights_pct: dict[str, Decimal] = field(default_factory=dict)
    sector_weights_pct: dict[str, Decimal] = field(default_factory=dict)
    breaches: list[str] = field(default_factory=list)

    @property
    def is_within_limits(self) -> bool:
        return len(self.breaches) == 0


class RiskEngine:
    """Computes deterministic exposure, concentration, and drawdown metrics."""

    def __init__(self, limits: RiskLimits | None = None) -> None:
        self.limits = limits or RiskLimits()

    def evaluate(
        self,
        cash: Decimal,
        positions: Iterable[PositionSnapshot],
        peak_nav: Decimal | None = None,
        limits: RiskLimits | None = None,
    ) -> RiskAssessment:
        active_limits = limits or self.limits
        cash_dec = Decimal(str(cash))
        pos_list = list(positions)

        gross_exposure = ZERO
        net_exposure = ZERO
        raw_pos_mv: dict[str, Decimal] = {}
        raw_sector_mv: dict[str, Decimal] = {}

        for pos in pos_list:
            qty = Decimal(str(pos.quantity))
            px = Decimal(str(pos.price))
            mv = qty * px
            gross_exposure += abs(mv)
            net_exposure += mv

            raw_pos_mv[pos.symbol] = raw_pos_mv.get(pos.symbol, ZERO) + mv
            raw_sector_mv[pos.sector] = raw_sector_mv.get(pos.sector, ZERO) + abs(mv)

        nav = cash_dec + net_exposure
        gross_exposure = _q(gross_exposure)
        net_exposure = _q(net_exposure)
        nav = _q(nav)

        if nav <= ZERO:
            return RiskAssessment(
                nav=nav,
                cash=_q(cash_dec),
                gross_exposure=gross_exposure,
                net_exposure=net_exposure,
                cash_pct=ZERO,
                gross_exposure_pct=ZERO,
                max_position_pct=ZERO,
                max_sector_pct=ZERO,
                drawdown_pct=HUNDRED,
                breaches=["NON_POSITIVE_NAV"],
            )

        cash_pct = _q((cash_dec / nav) * HUNDRED, QUANT_2)
        gross_exposure_pct = _q((gross_exposure / nav) * HUNDRED, QUANT_2)

        position_weights_pct: dict[str, Decimal] = {
            sym: _q((abs(mv) / nav) * HUNDRED, QUANT_2)
            for sym, mv in sorted(raw_pos_mv.items())
        }
        sector_weights_pct: dict[str, Decimal] = {
            sec: _q((mv / nav) * HUNDRED, QUANT_2)
            for sec, mv in sorted(raw_sector_mv.items())
        }

        max_position_pct = max(position_weights_pct.values(), default=ZERO)
        max_sector_pct = max(sector_weights_pct.values(), default=ZERO)

        effective_peak = max(Decimal(str(peak_nav)), nav) if peak_nav is not None else nav
        drawdown_pct = (
            _q(((effective_peak - nav) / effective_peak) * HUNDRED, QUANT_2)
            if effective_peak > ZERO
            else ZERO
        )

        breaches: list[str] = []
        if max_position_pct > active_limits.max_single_position_pct:
            breaches.append(
                f"MAX_SINGLE_POSITION_BREACH: {max_position_pct}% > {active_limits.max_single_position_pct}%"
            )
        if max_sector_pct > active_limits.max_sector_concentration_pct:
            breaches.append(
                f"MAX_SECTOR_CONCENTRATION_BREACH: {max_sector_pct}% > {active_limits.max_sector_concentration_pct}%"
            )
        if gross_exposure_pct > active_limits.max_gross_exposure_pct:
            breaches.append(
                f"MAX_GROSS_EXPOSURE_BREACH: {gross_exposure_pct}% > {active_limits.max_gross_exposure_pct}%"
            )
        if drawdown_pct > active_limits.max_drawdown_pct:
            breaches.append(
                f"MAX_DRAWDOWN_BREACH: {drawdown_pct}% > {active_limits.max_drawdown_pct}%"
            )
        if cash_pct < active_limits.min_cash_buffer_pct:
            breaches.append(
                f"MIN_CASH_BUFFER_BREACH: {cash_pct}% < {active_limits.min_cash_buffer_pct}%"
            )

        return RiskAssessment(
            nav=nav,
            cash=_q(cash_dec),
            gross_exposure=gross_exposure,
            net_exposure=net_exposure,
            cash_pct=cash_pct,
            gross_exposure_pct=gross_exposure_pct,
            max_position_pct=max_position_pct,
            max_sector_pct=max_sector_pct,
            drawdown_pct=drawdown_pct,
            position_weights_pct=position_weights_pct,
            sector_weights_pct=sector_weights_pct,
            breaches=breaches,
        )

import math


def compute_annualized_volatility(
    returns: Iterable[Decimal | float | int],
    trading_days: int = 252,
) -> Decimal:
    """Computes annualized return volatility using sample standard deviation."""
    vals = [float(Decimal(str(r))) for r in returns]
    if len(vals) < 2:
        return ZERO
    mean = sum(vals) / len(vals)
    variance = sum((x - mean) ** 2 for x in vals) / (len(vals) - 1)
    annualized = math.sqrt(max(variance, 0.0)) * math.sqrt(trading_days)
    return _q(Decimal(str(annualized)), QUANT_4)


def compute_max_drawdown(
    equity_curve: Iterable[Decimal | float | int],
) -> Decimal:
    """Computes maximum drawdown as a non-negative fraction (e.g., 0.15 = 15%)."""
    peak: Decimal | None = None
    max_dd = ZERO
    for point in equity_curve:
        val = Decimal(str(point))
        if peak is None or val > peak:
            peak = val
        elif peak > ZERO:
            dd = (peak - val) / peak
            if dd > max_dd:
                max_dd = dd
    return _q(max_dd, QUANT_4)