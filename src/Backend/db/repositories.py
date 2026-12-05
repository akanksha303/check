from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.BackendBackenddb.orm_models import AuditLogORM, ClientORM, HoldingORM, OrderORM, PolicyORM, TransactionORM
from src.BackendBackendmodels.audit import AuditLogEntry
from src.BackendBackendmodels.client import ClientAccount
from src.BackendBackendmodels.order import OrderRecord, TransactionRecord
from src.BackendBackendmodels.portfolio import PortfolioState, Position


class PortfolioRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def upsert_client(self, client: ClientAccount) -> None:
        existing = self.db.get(ClientORM, client.client_id)
        if existing is None:
            client_row = ClientORM(
                client_id=client.client_id,
                name=client.name,
                initial_cash=client.initial_cash,
                cash_balance=client.cash_balance,
            )
            policy_row = PolicyORM(
                policy_id=client.policy.policy_id,
                client_id=client.client_id,
                risk_profile=client.policy.risk_profile.value,
                max_equity_weight=client.policy.max_equity_weight,
                min_cash_weight=client.policy.min_cash_weight,
                max_single_position_weight=client.policy.max_single_position_weight,
                max_sector_weight=client.policy.max_sector_weight,
                max_daily_turnover_weight=client.policy.max_daily_turnover_weight,
                target_allocations_json={k: str(v) for k, v in client.policy.target_allocations.items()},
                allowed_tickers_json=list(client.policy.allowed_tickers),
                restricted_tickers_json=list(client.policy.restricted_tickers),
            )
            self.db.add(client_row)
            self.db.add(policy_row)
        else:
            existing.name = client.name
            existing.cash_balance = client.cash_balance

    def sync_portfolio_state(self, state: PortfolioState) -> None:
        client_row = self.db.get(ClientORM, state.client_id)
        if client_row is not None:
            client_row.cash_balance = state.cash_balance

        existing_holdings = self.db.scalars(
            select(HoldingORM).where(HoldingORM.client_id == state.client_id)
        ).all()
        for h in existing_holdings:
            self.db.delete(h)

        for ticker, pos in state.positions.items():
            if pos.quantity > Decimal("0"):
                self.db.add(
                    HoldingORM(
                        client_id=state.client_id,
                        ticker=ticker,
                        quantity=pos.quantity,
                        avg_cost=pos.avg_cost,
                    )
                )

    def get_portfolio_state(self, client_id: str) -> PortfolioState | None:
        client_row = self.db.get(ClientORM, client_id)
        if client_row is None:
            return None
        holdings = self.db.scalars(
            select(HoldingORM).where(HoldingORM.client_id == client_id)
        ).all()
        positions = {
            h.ticker: Position(ticker=h.ticker, quantity=Decimal(str(h.quantity)), avg_cost=Decimal(str(h.avg_cost)))
            for h in holdings
        }
        return PortfolioState(
            client_id=client_row.client_id,
            initial_cash=Decimal(str(client_row.initial_cash)),
            cash_balance=Decimal(str(client_row.cash_balance)),
            positions=positions,
        )

    def save_order_and_audit(self, order: OrderRecord, tx: TransactionRecord | None, audit: AuditLogEntry) -> None:
        if self.db.get(OrderORM, order.order_id) is None:
            self.db.add(
                OrderORM(
                    order_id=order.order_id,
                    idempotency_key=order.idempotency_key,
                    client_id=order.client_id,
                    ticker=order.ticker,
                    side=order.side.value,
                    quantity=order.quantity,
                    price=order.price,
                    notional=order.notional,
                    status=order.status.value,
                    rejection_reasons_json=list(order.rejection_reasons),
                )
            )
        if tx is not None and self.db.get(TransactionORM, tx.transaction_id) is None:
            self.db.add(
                TransactionORM(
                    transaction_id=tx.transaction_id,
                    order_id=tx.order_id,
                    client_id=tx.client_id,
                    ticker=tx.ticker,
                    side=tx.side.value,
                    quantity=tx.quantity,
                    price=tx.price,
                    notional=tx.notional,
                    cash_after=tx.cash_after,
                )
            )
        if self.db.get(AuditLogORM, audit.audit_id) is None:
            self.db.add(
                AuditLogORM(
                    audit_id=audit.audit_id,
                    client_id=audit.client_id,
                    order_id=audit.order_id,
                    event_type=audit.event_type,
                    actor=audit.actor,
                    approved=audit.approved,
                    reason=audit.reason,
                )
            )

    def list_audit_logs(self, client_id: str) -> list[AuditLogORM]:
        return list(
            self.db.scalars(
                select(AuditLogORM).where(AuditLogORM.client_id == client_id).order_by(AuditLogORM.created_at)
            ).all()
        )