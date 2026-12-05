from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import copy
import uuid

from src.Backend.engines.compliance import ComplianceEngine
from src.Backend.engines.risk import RiskEngine
from src.Backend.models.audit import AuditLogEntry
from src.Backend.models.order import (
    ExecutionOutcome,
    OrderRecord,
    OrderSide,
    OrderStatus,
    TransactionRecord,
)
from src.Backend.models.policy import InvestmentPolicy
from src.Backend.models.portfolio import PortfolioState, Position

ZERO = Decimal("0")
CASH_Q = Decimal("0.01")
QTY_Q = Decimal("0.0001")


def _q(val: Decimal, quantum: Decimal) -> Decimal:
    return val.quantize(quantum, rounding=ROUND_HALF_UP)


class ExecutionEngine:
    """Executes risk- and compliance-checked orders with idempotency, atomic settlement, and audit logs."""

    def __init__(
        self,
        risk_engine: RiskEngine | None = None,
        compliance_engine: ComplianceEngine | None = None,
    ) -> None:
        self.risk_engine = risk_engine or RiskEngine()
        self.compliance_engine = compliance_engine or ComplianceEngine()
        self._orders_by_key: dict[str, ExecutionOutcome] = {}
        self._orders_by_id: dict[str, OrderRecord] = {}
        self._transactions: list[TransactionRecord] = []
        self._audit_logs: list[AuditLogEntry] = []

    @property
    def orders(self) -> list[OrderRecord]:
        return list(self._orders_by_id.values())

    @property
    def transactions(self) -> list[TransactionRecord]:
        return list(self._transactions)

    @property
    def audit_logs(self) -> list[AuditLogEntry]:
        return list(self._audit_logs)

    def _record_audit(
        self,
        client_id: str,
        event_type: str,
        actor: str,
        reason: str,
        order_id: str | None = None,
        approved: bool | None = None,
        metadata: dict[str, str] | None = None,
    ) -> AuditLogEntry:
        entry = AuditLogEntry(
            audit_id=f"AUD-{uuid.uuid4().hex[:12].upper()}",
            client_id=client_id,
            order_id=order_id,
            event_type=event_type,
            actor=actor,
            approved=approved,
            reason=reason,
            metadata=metadata or {},
        )
        self._audit_logs.append(entry)
        return entry

    def submit_order(
        self,
        state: PortfolioState,
        policy: InvestmentPolicy,
        ticker: str,
        side: OrderSide | str,
        quantity: Decimal,
        price: Decimal,
        prices_map: dict[str, Decimal],
        as_of_date: date,
        idempotency_key: str | None = None,
        order_id: str | None = None,
        nav_history: list[Decimal] | None = None,
        daily_traded_notional: Decimal = ZERO,
    ) -> ExecutionOutcome:
        sym = ticker.strip().upper()
        order_side = side if isinstance(side, OrderSide) else OrderSide(side.strip().upper())
        oid = order_id or f"ORD-{uuid.uuid4().hex[:12].upper()}"
        ikey = idempotency_key or f"{state.client_id}:{as_of_date.isoformat()}:{sym}:{order_side.value}:{quantity}:{price}:{oid}"

        # 1. Idempotency guard: return prior outcome without re-executing
        if ikey in self._orders_by_key or oid in self._orders_by_id:
            existing_outcome = self._orders_by_key.get(ikey)
            if existing_outcome is None and oid in self._orders_by_id:
                existing_order = self._orders_by_id[oid]
                existing_outcome = self._orders_by_key.get(existing_order.idempotency_key)
            if existing_outcome is not None:
                self._record_audit(
                    client_id=state.client_id,
                    order_id=existing_outcome.order.order_id,
                    event_type="DUPLICATE_PREVENTED",
                    actor="execution_engine",
                    approved=None,
                    reason=f"Duplicate order suppressed for idempotency_key={ikey}",
                )
                return ExecutionOutcome(
                    order=existing_outcome.order.model_copy(deep=True),
                    transaction=existing_outcome.transaction.model_copy(deep=True)
                    if existing_outcome.transaction
                    else None,
                    duplicate_prevented=True,
                    audit_events=[OrderStatus.AUDIT_LOGGED.value],
                )

        notional = _q(quantity * price, CASH_Q)
        order = OrderRecord(
            order_id=oid,
            idempotency_key=ikey,
            client_id=state.client_id,
            ticker=sym,
            side=order_side,
            quantity=quantity,
            price=price,
            notional=notional,
            status=OrderStatus.PROPOSED,
        )
        lifecycle_events: list[str] = [OrderStatus.PROPOSED.value]

        # Snapshot pre-mutation state for atomic rollback safety
        cash_backup = state.cash_balance
        positions_backup = copy.deepcopy(state.positions)
        tx_count_backup = len(self._transactions)
        audit_count_backup = len(self._audit_logs)

        try:
            # 2. Risk check
            order.status = OrderStatus.RISK_CHECK
            order.updated_at = datetime.now(timezone.utc)
            lifecycle_events.append(OrderStatus.RISK_CHECK.value)

            risk_assessment = self.risk_engine.evaluate(
                state=state,
                prices=prices_map,
                nav_history=nav_history,
                proposed_trades=[(order_side.value, sym, quantity, price)],
            )

            # 3. Compliance check
            order.status = OrderStatus.COMPLIANCE_CHECK
            order.updated_at = datetime.now(timezone.utc)
            lifecycle_events.append(OrderStatus.COMPLIANCE_CHECK.value)

            compliance_verdict = self.compliance_engine.evaluate_trade(
                policy=policy,
                state=state,
                ticker=sym,
                action=order_side.value,
                quantity=quantity,
                price=price,
                prices_map=prices_map,
                daily_traded_notional=daily_traded_notional,
            )

            reasons: list[str] = []
            if not risk_assessment.passed:
                reasons.extend(risk_assessment.breaches)
            if not compliance_verdict.approved:
                reasons.extend(f"{v.code}: {v.message}" for v in compliance_verdict.violations)

            if reasons:
                order.status = OrderStatus.REJECTED
                order.rejection_reasons = reasons
                order.updated_at = datetime.now(timezone.utc)
                lifecycle_events.append(OrderStatus.REJECTED.value)

                self._record_audit(
                    client_id=state.client_id,
                    order_id=order.order_id,
                    event_type="ORDER_REJECTED",
                    actor="compliance_and_risk_engines",
                    approved=False,
                    reason=" | ".join(reasons),
                )
                order.status = OrderStatus.AUDIT_LOGGED
                lifecycle_events.append(OrderStatus.AUDIT_LOGGED.value)

                outcome = ExecutionOutcome(
                    order=order,
                    transaction=None,
                    duplicate_prevented=False,
                    audit_events=lifecycle_events,
                )
                self._orders_by_key[ikey] = outcome
                self._orders_by_id[order.order_id] = order
                return outcome

            # 4. Approved & simulated fill
            order.status = OrderStatus.APPROVED
            order.updated_at = datetime.now(timezone.utc)
            lifecycle_events.append(OrderStatus.APPROVED.value)

            order.status = OrderStatus.EXECUTED
            order.updated_at = datetime.now(timezone.utc)
            lifecycle_events.append(OrderStatus.EXECUTED.value)

            # 5. Atomic portfolio update
            if order_side == OrderSide.BUY:
                new_cash = _q(state.cash_balance - notional, CASH_Q)
                if new_cash < ZERO:
                    raise RuntimeError("Invariant violation: cash balance would become negative")
                existing = state.positions.get(sym)
                new_qty = _q((existing.quantity if existing else ZERO) + quantity, QTY_Q)
                prior_cost_basis = (existing.quantity * existing.avg_cost) if existing else ZERO
                new_avg_cost = _q((prior_cost_basis + notional) / new_qty, CASH_Q)
                state.cash_balance = new_cash
                state.positions[sym] = Position(ticker=sym, quantity=new_qty, avg_cost=new_avg_cost)
            else:
                existing = state.positions.get(sym)
                if existing is None or existing.quantity < quantity:
                    raise RuntimeError("Invariant violation: insufficient position quantity on SELL")
                new_cash = _q(state.cash_balance + notional, CASH_Q)
                rem_qty = _q(existing.quantity - quantity, QTY_Q)
                state.cash_balance = new_cash
                if rem_qty <= ZERO:
                    state.positions.pop(sym, None)
                else:
                    state.positions[sym] = Position(ticker=sym, quantity=rem_qty, avg_cost=existing.avg_cost)

            order.status = OrderStatus.PORTFOLIO_UPDATED
            order.updated_at = datetime.now(timezone.utc)
            lifecycle_events.append(OrderStatus.PORTFOLIO_UPDATED.value)

            tx = TransactionRecord(
                transaction_id=f"TX-{uuid.uuid4().hex[:12].upper()}",
                order_id=order.order_id,
                client_id=state.client_id,
                ticker=sym,
                side=order_side,
                quantity=quantity,
                price=price,
                notional=notional,
                cash_after=state.cash_balance,
            )
            self._transactions.append(tx)

            # 6. Audit log
            self._record_audit(
                client_id=state.client_id,
                order_id=order.order_id,
                event_type="ORDER_EXECUTED",
                actor="execution_engine",
                approved=True,
                reason=f"Executed {order_side.value} {quantity} {sym} @ {price} (notional={notional})",
            )
            order.status = OrderStatus.AUDIT_LOGGED
            order.updated_at = datetime.now(timezone.utc)
            lifecycle_events.append(OrderStatus.AUDIT_LOGGED.value)

            outcome = ExecutionOutcome(
                order=order,
                transaction=tx,
                duplicate_prevented=False,
                audit_events=lifecycle_events,
            )
            self._orders_by_key[ikey] = outcome
            self._orders_by_id[order.order_id] = order
            return outcome

        except Exception:
            state.cash_balance = cash_backup
            state.positions = positions_backup
            del self._transactions[tx_count_backup:]
            del self._audit_logs[audit_count_backup:]
            raise