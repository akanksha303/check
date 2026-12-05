# Autonomous Portfolio Management System (`yubi-challenge-`)

Multi-agent portfolio management platform orchestrating **50 independent client mandates** across a **simulated two-year (504 trading-day) investment horizon** with **zero executed compliance breaches**.

## Architecture Overview

```text
MarketDataEngine (Point-in-Time OHLCV + SMA-20 / SMA-50 / 20D Volatility)
        │
        ▼
LangGraph Workflow (Per Client / Trading Day)
  ├── 1. Market Intelligence Agent  ──► Regime (risk_on/mixed/risk_off) & ticker signals
  ├── 2. Portfolio Manager Agent    ──► Policy-bounded target weights & drift rebalance proposals
  ├── 3. Risk Assessment Agent      ──► Pre-trade concentration, sector, drawdown & liquidity checks
  └── 4. Execution Agent            ──► Routes proposals to deterministic settlement
        │
        ▼
Deterministic Safety & Settlement Core (Zero LLM Authority)
  ├── RiskEngine        ──► Concentration, sector, drawdown, volatility & liquidity limits
  ├── ComplianceEngine  ──► Restricted tickers, allowed universe, min cash, max equity & turnover
  └── ExecutionEngine   ──► Idempotency keys, atomic Decimal ledger updates & immutable audit log
        │
        ▼
FastAPI + SQLAlchemy (SQLite / PostgreSQL) + React/TypeScript Operational UI
```

## One-Command End-to-End Execution (< 3 Minutes)

Run the full 50-client × 504-trading-day simulation, invariant verification, and benchmark summary with a single command:

### Option A — Docker (Recommended for Reproducibility)
```bash
docker build -t yubi-portfolio . && docker run --rm yubi-portfolio python -m src.Backend.simulation.cli
```

### Option B — Make / Local Python
```bash
make run
# or directly:
python -m src.Backend.simulation.cli --clients 50 --days 504 --seed 42
```

## Running the Automated Test Suite
```bash
pytest
# or inside Docker:
docker run --rm yubi-portfolio pytest
```

## Local Development (Backend + Frontend)

### Backend API (FastAPI)
```bash
uvicorn src.Backend.main:app --host 0.0.0.0 --port 8000 --reload
```

### Frontend UI (React + Vite)
```bash
cd src/Frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Vite proxies `/api/*` directly to `http://127.0.0.1:8000`.

## Deployment (Render + Vercel)
- **Backend on Render:** Deploy using the root `Dockerfile` (or `render.yaml`). Health check path: `/health`. Optionally set `CORS_ORIGINS` to your Vercel URL (`*.vercel.app` is also matched by default).
- **Frontend on Vercel:** Set Root Directory to `src/Frontend`, Build Command `npm run build`, Output Directory `dist`, and Environment Variable `VITE_API_BASE_URL=https://<your-render-service>.onrender.com` (or configure the backend URL directly in the UI via **Configure API**).
