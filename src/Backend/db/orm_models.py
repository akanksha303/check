from datetime import date, datetime, timezone
from decimal import Decimal
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, JSON, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.BackendBackenddb.session import Base


class ClientORM(Base):
    __tablename__ = "clients"

    client_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    initial_cash: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    cash_balance: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    policy: Mapped["PolicyORM"] = relationship(back_populates="client", uselist=False, cascade="all, delete-orphan")
    holdings: Mapped[list["HoldingORM"]] = relationship(back_populates="client", cascade="all, delete-orphan")
    orders: Mapped[list["OrderORM"]] = relationship(back_populates="client", cascade="all, delete-orphan")
    transactions: Mapped[list["TransactionORM"]] = relationship(back_populates="client", cascade="all, delete-orphan")
    audit_logs: Mapped[list["AuditLogORM"]] = relationship(back_populates="client", cascade="all, delete-orphan")


class PolicyORM(Base):
    __tablename__ = "policies"

    policy_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    client_id: Mapped[str] = mapped_column(String(32), ForeignKey("clients.client_id"), unique=True, nullable=False)
    risk_profile: Mapped[str] = mapped_column(String(32), nullable=False)
    max_equity_weight: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    min_cash_weight: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    max_single_position_weight: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    max_sector_weight: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    max_daily_turnover_weight: Mapped[Decimal] = mapped_column(Numeric(10, 4), nullable=False)
    target_allocations_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    allowed_tickers_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    restricted_tickers_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    client: Mapped["ClientORM"] = relationship(back_populates="policy")


class HoldingORM(Base):
    __tablename__ = "holdings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    client_id: Mapped[str] = mapped_column(String(32), ForeignKey("clients.client_id"), index=True, nullable=False)
    ticker: Mapped[str] = mapped_column(String(16), index=True, nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    avg_cost: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)

    client: Mapped["ClientORM"] = relationship(back_populates="holdings")


class MarketPriceORM(Base):
    __tablename__ = "market_prices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    as_of_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    ticker: Mapped[str] = mapped_column(String(16), index=True, nullable=False)
    close_price: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    volume: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class OrderORM(Base):
    __tablename__ = "orders"

    order_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    idempotency_key: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    client_id: Mapped[str] = mapped_column(String(32), ForeignKey("clients.client_id"), index=True, nullable=False)
    ticker: Mapped[str] = mapped_column(String(16), nullable=False)
    side: Mapped[str] = mapped_column(String(8), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    notional: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    rejection_reasons_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    client: Mapped["ClientORM"] = relationship(back_populates="orders")


class TransactionORM(Base):
    __tablename__ = "transactions"

    transaction_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    order_id: Mapped[str] = mapped_column(String(64), ForeignKey("orders.order_id"), nullable=False)
    client_id: Mapped[str] = mapped_column(String(32), ForeignKey("clients.client_id"), index=True, nullable=False)
    ticker: Mapped[str] = mapped_column(String(16), nullable=False)
    side: Mapped[str] = mapped_column(String(8), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    notional: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    cash_after: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    executed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    client: Mapped["ClientORM"] = relationship(back_populates="transactions")


class AuditLogORM(Base):
    __tablename__ = "audit_logs"

    audit_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    client_id: Mapped[str] = mapped_column(String(32), ForeignKey("clients.client_id"), index=True, nullable=False)
    order_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    actor: Mapped[str] = mapped_column(String(64), nullable=False)
    approved: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    client: Mapped["ClientORM"] = relationship(back_populates="audit_logs")