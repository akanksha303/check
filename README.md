# Autonomous Portfolio Management System (`yubi-challenge-`)

Multi-agent portfolio management platform orchestrating **50 independent client mandates** across a **simulated two-year (504 trading-day) investment horizon** with **zero executed compliance violations**.

## Architecture Overview

```text
MarketDataEngine (Point-in-Time OHLCV + SMA/Volatility)
        │
        ▼
LangGraph Workflow (Per Client / Trading Day)
  ├── 1. Market Intelligence Agent  ──► Regime & trend classification
  ├── 2. Portfolio Manager Agent    ──► Policy-bounded target weights & rebalance proposals
  ├── 3. Risk Assessment Agent      ──► Pre-trade concentration, sector, drawdown & liquidity checks
  └── 4. Execution Agent            ──► Routes proposals to deterministic settlement
        │
        ▼
Deterministic Safety & Settlement Core (Zero LLM Authority)
  ├── RiskEngine        ──► Enforces concentration, sector, drawdown, volatility & liquidity limits
  ├── ComplianceEngine  ──► Enforces restricted tickers, allowed universe, min cash, max equity & turnover
  └── ExecutionEngine   ──► Idempotency keys, atomic Decimal ledger updates & immutable audit trail
        │
        ▼
FastAPI + SQLAlchemy (PostgreSQL / SQLite) + React/TypeScript Operational UI