# Mandate OS — Autonomous Portfolio Management System

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-1C3C3C)](https://github.com/langchain-ai/langgraph)
[![React](https://img.shields.io/badge/React-TypeScript-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![Pytest](https://img.shields.io/badge/Tests-Pytest-0A9EDC?logo=pytest&logoColor=white)](https://docs.pytest.org/)
[![Docker](https://img.shields.io/badge/Container-Docker-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)

Multi-agent portfolio management platform orchestrating **50 independent client mandates** across a simulated two-year (**504 trading-day**) investment horizon with **zero executed compliance breaches**.

Mandate OS pairs probabilistic multi-agent market reasoning with deterministic risk, compliance, and settlement engines. Language-driven agents analyze market conditions and propose portfolio actions, while deterministic financial controls validate every order before settlement.

> **Core Design Principle:** AI can propose decisions, but deterministic controls govern execution.

---

## Table of Contents

* [Problem Statement](#1-problem-statement)
* [Solution Overview](#2-solution-overview)
* [System Architecture](#3-system-architecture)
* [Core Engineering Features](#4-core-engineering-features)
* [Technology Stack](#5-technology-stack)
* [Project Structure](#6-project-structure)
* [Getting Started & One-Command Execution](#7-getting-started--one-command-execution--3-minutes)
* [Safety Invariants](#8-safety-invariants)
* [Testing & Evaluation](#9-testing--evaluation)
* [Documentation](#10-documentation)

---

## 1. Problem Statement

Design an autonomous portfolio management system capable of managing 50 distinct client accounts over a simulated two-year period while maintaining client-specific investment mandates, enforcing risk constraints, and preventing executed compliance violations.

Key engineering challenges addressed:

* **Client Diversity:** Managing varying risk profiles and investment restrictions across 50 independent accounts.
* **Continuous Analysis:** Performing daily market evaluation and portfolio rebalancing across 504 trading days.
* **Pre-Trade Validation:** Enforcing strict risk and compliance checks before any order reaches execution.
* **Accounting Integrity:** Ensuring accurate portfolio accounting, decimal precision, and atomic transaction settlement.
* **Operational Safety:** Preventing duplicate orders and maintaining strict client-level state isolation.
* **Auditability:** Supporting deterministic, reproducible simulations with full decision logs.

---

## 2. Solution Overview

Mandate OS uses a coordinated multi-agent workflow supported by a deterministic financial execution layer. For each client and trading day, the pipeline executes the following sequence:

1. **Data Preparation:** Historical point-in-time market data and technical indicators (`SMA-20`, `SMA-50`, `20D Volatility`) are loaded via `MarketDataEngine`.
2. **Market Intelligence:** The Market Intelligence Agent evaluates prevailing market regimes (`risk_on`/`mixed`/`risk_off`), trends, and ticker signals.
3. **Portfolio Allocation:** The Portfolio Manager Agent proposes policy-bounded target weights and drift rebalancing actions.
4. **Pre-Trade Risk Review:** The Risk Assessment Agent evaluates proposed exposure against concentration, sector, drawdown, and liquidity constraints.
5. **Proposal Routing:** The Execution Agent submits eligible trade proposals to the deterministic execution layer.
6. **Deterministic Validation:** Risk and compliance engines independently validate the proposed transactions.
7. **Settlement & Audit:** Approved transactions are settled atomically with idempotency keys and recorded in the immutable audit trail.

---

## 3. System Architecture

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

### Agent Responsibilities

| Agent | Responsibility |
| :--- | :--- |
| **Market Intelligence Agent** | Evaluates market regimes (`risk_on`/`mixed`/`risk_off`), trends, and ticker signals. |
| **Portfolio Manager Agent** | Generates policy-bounded target weights and drift rebalancing proposals. |
| **Risk Assessment Agent** | Evaluates pre-trade concentration, sector, drawdown, and liquidity checks. |
| **Execution Agent** | Routes eligible trade proposals to the deterministic settlement layer. |

### Deterministic Safety Layer

The safety layer operates independently of LLM-generated decisions—AI agents have zero authority to bypass these controls:

* **`RiskEngine`:** Evaluates concentration, sector exposure, drawdown, volatility, and liquidity constraints.
* **`ComplianceEngine`:** Enforces restricted tickers, allowed universe, minimum cash, maximum equity, and turnover limits.
* **`ExecutionEngine`:** Handles idempotency keys, atomic `Decimal` ledger updates, transaction settlement, and immutable audit logging.

---

## 4. Core Engineering Features

* **Multi-Agent Orchestration:** LangGraph coordinates explicit agent transitions and workflow state per client and trading day.
* **Client Isolation:** Each client maintains independent portfolio state, holdings, and investment policies.
* **Point-in-Time Market Data:** Uses historical OHLCV data and calculated indicators without look-ahead bias.
* **Deterministic Financial Accounting:** Uses Python `Decimal` arithmetic and explicit rounding for all financial calculations.
* **Strict Data Validation:** Pydantic models enforce structured inputs and policy constraints across agent boundaries.
* **Order Idempotency:** Idempotency keys block duplicate submissions from producing duplicate fills.
* **Atomic Settlement:** Database transactions ensure ledger consistency on every settlement.
* **Complete Auditability:** Approved and rejected trade proposals are recorded in an immutable audit log.
* **Reproducibility:** Simulation runs support configurable random seeds for deterministic benchmarking.

---

## 5. Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python 3.12, FastAPI |
| **Agent Orchestration** | LangGraph, LangChain |
| **Data Validation** | Pydantic |
| **Financial Calculations** | Python `Decimal`, NumPy, Pandas |
| **Persistence** | SQLAlchemy, PostgreSQL / SQLite |
| **Market Data** | Historical OHLCV, Parquet |
| **Frontend** | React, TypeScript, Vite, Tailwind CSS, Recharts |
| **Testing** | Pytest |
| **Deployment** | Docker, Render / Vercel |

---

## 6. Project Structure

```text
yubi-challenge-/
│
├── src/
│   ├── Backend/
│   │   ├── agents/
│   │   │   ├── market_intel.py
│   │   │   ├── portfolio_manager.py
│   │   │   ├── risk_analyst.py
│   │   │   ├── execution_agent.py
│   │   │   └── graph/
│   │   ├── api/
│   │   ├── data/
│   │   ├── db/
│   │   ├── engines/
│   │   ├── models/
│   │   ├── simulation/
│   │   ├── main.py
│   │   └── config.py
│   │
│   └── Frontend/
│
├── tests/
├── Dockerfile
├── pyproject.toml
├── README.md
└── SUBMISSION.md
```

---

## 7. Getting Started & One-Command Execution (< 3 Minutes)

### Prerequisites

* Python 3.12+
* Git & `pip`
* Node.js & `npm` *(for local frontend development)*
* Docker *(optional, recommended for reproducibility)*

### Clone & Setup

```powershell
git clone [https://github.com/akanksha303/yubi-challenge-.git](https://github.com/akanksha303/yubi-challenge-.git)
cd yubi-challenge-
```

Create and activate a virtual environment:

* **Windows PowerShell:**

  ```powershell
  python -m venv .venv
  .venv\Scripts\Activate.ps1
  ```

* **Linux / macOS:**

  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  ```

Install project dependencies:

```powershell
pip install -e .
```

### One-Command End-to-End Simulation (< 3 Minutes)

Run the full 50-client × 504-trading-day simulation, invariant verification, and benchmark summary with a single command:

* **Option A — Docker (Recommended for Reproducibility):**

  ```bash
  docker build -t yubi-portfolio . && docker run --rm yubi-portfolio python -m src.Backend.simulation.cli
  ```

* **Option B — Make / Local Python:**

  ```bash
  make run
  ```

  Or run directly with a reproducible seed:

  ```powershell
  python -m src.Backend.simulation.cli --clients 50 --days 504 --seed 42
  ```

### Running the Automated Test Suite

```powershell
pytest
```

Or run inside Docker:

```bash
docker run --rm yubi-portfolio pytest
```

### Local Development (Backend + Frontend)

#### Backend API (FastAPI)

```powershell
uvicorn src.Backend.main:app --host 0.0.0.0 --port 8000 --reload
```

* **Interactive API Docs:** `http://localhost:8000/docs`
* **Health Check:** `http://localhost:8000/health`

#### Frontend UI (React + Vite)

```powershell
cd src/Frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api/*` directly to `http://127.0.0.1:8000`.

### Deployment (Render + Vercel)

* **Backend on Render:** Deploy using the root `Dockerfile` (or `render.yaml`). Health check path: `/health`. Optionally set `CORS_ORIGINS` to your Vercel URL (`*.vercel.app` is also matched by default).
* **Frontend on Vercel:** Set **Root Directory** to `src/Frontend`, **Build Command** to `npm run build`, **Output Directory** to `dist`, and **Environment Variable** `VITE_API_BASE_URL=https://<your-render-service>.onrender.com` (or configure the backend URL directly in the UI via **Configure API**).

---

## 8. Safety Invariants

Mandate OS is engineered around seven non-negotiable financial and operational invariants:

1. No executed trade may violate configured client compliance policies.
2. Client portfolios must remain strictly isolated from one another.
3. Cash balances and asset holdings must remain non-negative.
4. Duplicate order submissions must never result in duplicate settlements.
5. Failed settlements must not leave partially updated financial records.
6. Portfolio accounting must reconcile cash, holdings, and total Net Asset Value (NAV).
7. Rejected orders must never be recorded as successful executions.

---

## 9. Testing & Evaluation

The `tests/` suite verifies financial calculations, policy enforcement, idempotency, execution behavior, and edge cases.

Key evaluation metrics tracked across reproducible simulation runs:

* Total clients processed & trading days completed
* Executed compliance violations *(target: 0)*
* Approved vs. rejected order counts
* Blocked duplicate execution attempts
* End-of-simulation portfolio accounting reconciliation
* Total simulation runtime

---

## 10. Documentation

For detailed technical decisions, architectural trade-offs, benchmark results, and AI assistance disclosure, refer to [`SUBMISSION.md`](./SUBMISSION.md).

---

**Project:** Mandate OS — Autonomous Portfolio Management System  
**Challenge:** Yubi Engineering Campus Challenge  
**Repository:** `https://github.com/akanksha303/yubi-challenge-`  
**Simulation Scale:** 50 Clients × 504 Trading Days