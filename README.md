<div align="center">

<img src="docs/banner.png" alt="CapitalMind – Autonomous Portfolio Management System" width="100%"/>

<br/>

![Python](https://img.shields.io/badge/Python-3.12-EA580C?style=for-the-badge&logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-4--Node%20Graph-F97316?style=for-the-badge)
![FastAPI](https://img.shields.io/badge/FastAPI-REST%20API-D97706?style=for-the-badge&logo=fastapi&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-EA580C?style=for-the-badge)
![Database](https://img.shields.io/badge/DB-SQLite%20%7C%20PostgreSQL-B45309?style=for-the-badge&logo=postgresql&logoColor=white)
![React + TS](https://img.shields.io/badge/React%20%2B%20TS-Recharts-F59E0B?style=for-the-badge&logo=react&logoColor=black)
![Docker](https://img.shields.io/badge/Docker-one%20command-C2410C?style=for-the-badge&logo=docker&logoColor=white)
![Tests](https://img.shields.io/badge/tests-unit%20%C2%B7%20invariant%20%C2%B7%20e2e-success?style=for-the-badge)

**Yubi Engineering Challenge · Problem 05 · Autonomous Portfolio Management System**

[The Problem](#-1--the-problem) · [Features](#-2--features) · [Quick Start](#-3--quick-start) · [How It Works](#-4--how-it-works) · [Math](#-5--mathematics-and-financial-logic) · [API & CLI](#-7--api--cli) · [UI](#-8-%EF%B8%8F-user-interface) · [Invariants](#-9-%EF%B8%8F-invariants--tests) · [Deploy](#-13-%EF%B8%8F-deployment)

</div>

---

# CapitalMind – Autonomous Portfolio Management System

CapitalMind is a multi-agent portfolio management and compliance simulation platform built for **Problem 05** of the Yubi Engineering Challenge. It orchestrates **50 independent client accounts** across a **simulated two-year (504 trading-day) investment horizon**, separating agent-driven portfolio decisions from deterministic `Decimal` risk, compliance, and settlement engines.

---

## 1. 📌 The Problem

Managing 50 distinct client accounts simultaneously over 504 trading days introduces two core engineering challenges:

1. **Personalization at Scale:** Each client has a unique capital base, risk profile (`conservative`, `moderate`, `aggressive`), cash floor (`min_cash_weight`), equity ceiling (`max_equity_weight`), single-position limit, sector limit, daily turnover limit, and restricted ticker list.
2. **Safety Under Probabilistic Decisions:** When automated agents propose trades across changing market regimes, subtle bugs—such as look-ahead price leakage, binary floating-point rounding drift, duplicate order execution, or policy overrides—can corrupt client balances or violate mandate rules.

CapitalMind addresses this by isolating each client's state and routing every proposed trade through deterministic, non-LLM validation and atomic settlement gates.

---

## 2. ✨ Features

| Capability | Implementation |
| :--- | :--- |
| **50-Client Mandate Generator** | `generate_clients(count=50, seed=42)` creates 50 validated `ClientAccount` & `InvestmentPolicy` objects with isolated `ClientRegistry` deep copies. |
| **Point-in-Time Market Data** | `MarketDataEngine` generates deterministic 504-day OHLCV bars (or loads Parquet / `yfinance`) and computes `return_1d`, `sma_20`, `sma_50`, and `vol_20d` with strict `date <= as_of_date` filtering. |
| **4-Node LangGraph Workflow** | `StateGraph` orchestrates `market_intel` → `portfolio_manager` → `risk_analyst` → `execution_agent` per client per trading day. |
| **Deterministic Risk & Compliance** | `RiskEngine` checks concentration, sector exposure, drawdown, volatility, and liquidity; `ComplianceEngine` enforces restricted/allowed tickers, cash floors, equity ceilings, position caps, and turnover limits. |
| **Idempotent Settlement & Audit** | `ExecutionEngine` enforces `idempotency_key` / `order_id` deduplication, atomic `Decimal` ledger updates with rollback on error, and an immutable `AuditLogEntry` trail. |
| **FastAPI & SQLAlchemy 2.0** | Exposes 18 REST endpoints for simulation control, portfolio inspection, stress testing, adversarial order testing, and CSV/JSON audit export, backed by SQLite or PostgreSQL. |
| **CapitalMind Web UI** | React + TypeScript + Recharts dashboard with 4 tabs: **Overview**, **50 Mandates**, **Orchestration & Stress**, and **Compliance & Export**. |

---

## 3. 🚀 Quick Start

### Prerequisites
- **Docker** (recommended for reproducible runs), or **Python 3.12+** and **Node.js 20+** (for local development).

### Clone the Repository
```bash
git clone [https://github.com/akanksha303/yubi-challenge-.git](https://github.com/akanksha303/yubi-challenge-.git)
cd yubi-challenge-
```

### One-Command Docker Simulation
Build the container and run the 50-client × 504-day end-to-end simulation:
```bash
make docker-run
# or directly:
docker build -t yubi-portfolio . && docker run --rm yubi-portfolio python -m src.Backend.simulation.cli
```

<details>
<summary><b>🪟 Windows (PowerShell) Docker & Local Equivalents</b></summary>

```powershell
# Run Docker simulation
docker build -t yubi-portfolio .
docker run --rm yubi-portfolio python -m src.Backend.simulation.cli

# Start Backend API locally on Windows PowerShell
python -m uvicorn src.Backend.main:app --host 0.0.0.0 --port 8000 --reload
```

</details>

### Run Automated Tests
```bash
docker run --rm yubi-portfolio pytest
# or locally:
pytest
```

### Start the Backend API Locally
```bash
uvicorn src.Backend.main:app --host 0.0.0.0 --port 8000 --reload
```
On Windows PowerShell:
```powershell
python -m uvicorn src.Backend.main:app --host 0.0.0.0 --port 8000 --reload
```

### Start the Frontend UI Locally
```bash
cd src/Frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Vite proxies `/api/*` requests to `http://127.0.0.1:8000`.

---

## 4. 🔬 How It Works

On each simulated trading day, `TwoYearSimulationRunner.step_day()` advances `SimulationClock`, fetches a point-in-time `MarketSnapshot`, and invokes the compiled LangGraph `StateGraph` independently for each of the 50 clients:

```mermaid
flowchart LR
    MD["MarketDataEngine\n(Point-in-Time OHLCV + SMA/Vol)"] --> MI["1. Market Intelligence Agent\n(Regime & Trend Signals)"]
    MI --> PM["2. Portfolio Manager Agent\n(Policy-Bounded Targets & Drift)"]
    PM --> RA["3. Risk Analyst Agent\n(Pre-Trade Exposure & Concentration)"]
    RA --> EA["4. Execution Agent\n(Order Submission)"]
    EA --> EE["ExecutionEngine\n(Idempotency + RiskEngine + ComplianceEngine)"]
    EE -->|Approved| SETTLE["Atomic Decimal Settlement\n(Cash, Positions, AuditLog)"]
    EE -->|Rejected / Duplicate| AUDIT["AuditLogEntry\n(No Portfolio Mutation)"]
```

### Agent & Engine Responsibilities
1. **Market Intelligence (`market_intel_node`):** Receives `MarketSnapshot` (`prices`, `sma_20`, `sma_50`). Classifies each ticker as `BULLISH`, `BEARISH`, `NEUTRAL`, or `WARMUP`, and sets `market_regime` (`risk_on`, `mixed`, `risk_off`, or `warmup`).
2. **Portfolio Manager (`portfolio_manager_node`):** Receives client `InvestmentPolicy` and `market_regime`. Computes sector-capped target weights (`build_target_allocations`) and calls `AccountingEngine.propose_rebalance_trades` to generate `SELL` then `BUY` proposals where drift exceeds `0.02` (2%).
3. **Risk Analyst (`risk_analyst_node`):** Calls `RiskEngine.evaluate` on the portfolio plus proposed trades to compute concentration, sector exposure, drawdown, volatility, and liquidity participation.
4. **Execution Agent (`execution_agent_node`):** Submits each valid proposal with a deterministic `idempotency_key` to `ExecutionEngine.submit_order`.
5. **Deterministic Settlement (`ExecutionEngine`):** Checks idempotency, runs `RiskEngine.evaluate` and `ComplianceEngine.evaluate_trade`, and either rejects with explicit reasons or atomically updates `cash_balance` and `positions` (rolling back on any exception) before recording `AuditLogEntry`.

---

## 5. 🧮 Mathematics and Financial Logic

All monetary values (`0.01`), share quantities (`0.0001`), and portfolio weights (`0.0001`) use Python `decimal.Decimal` with `ROUND_HALF_UP` quantization.

- **Synthetic Price Generation (`MarketDataEngine.generate_synthetic_history`):**
  Generates 504 weekday bars using a geometric random walk:
  $$P_t = P_0 \cdot \exp\left(\sum_{k=1}^{t} \epsilon_k\right), \quad \epsilon_k \sim \mathcal{N}(0.00035,\, 0.014^2)$$
- **Technical Indicators (`MarketDataEngine.load_dataframe`):**
  - Daily Return: $r_t = \frac{P_t - P_{t-1}}{P_{t-1}}$
  - Moving Averages: $\text{SMA}_{20}$ and $\text{SMA}_{50}$ over rolling 20-day and 50-day windows.
  - 20-Day Annualized Volatility: $\sigma_{20d} = \text{std}(r_{t-19..t}) \times \sqrt{252}$.
- **Portfolio Valuation (`AccountingEngine.valuate`):**
  - Total NAV: $\text{NAV}_t = C_t + \sum_{i} (q_{i,t} \times P_{i,t})$
  - Asset Weight: $w_{i,t} = \frac{q_{i,t} \times P_{i,t}}{\text{NAV}_t}$
  - Allocation Drift: $\text{drift}_{i,t} = w_{i,t} - w_{i}^{\text{target}}$
  - Cumulative Return: $R_t = \frac{\text{NAV}_t - C_0}{C_0}$
- **Rebalancing (`AccountingEngine.propose_rebalance_trades`):**
  If $\vert{}\text{drift}_{i,t}\vert{} \ge 0.02$, the target dollar difference $\Delta V_i = (\text{NAV}_t \cdot w_i^{\text{target}}) - (q_{i,t} P_{i,t})$ is converted to share quantity $\vert{}\Delta V_i\vert{} / P_{i,t}$ (`SELL` orders queued before `BUY` orders).
- **Risk Metrics (`RiskEngine`):**
  - Maximum Drawdown: $\max_{t} \frac{\text{Peak}_t - \text{NAV}_t}{\text{Peak}_t}$
  - Annualized Portfolio Volatility: sample standard deviation of daily NAV returns $\times \sqrt{252}$.

---

## 6. Design Decisions & Trade-offs

| Decision | Why | Trade-off |
| :--- | :--- | :--- |
| **Deterministic Safety Core vs. Agent Autonomy** | Agents propose trades, but only `RiskEngine` and `ComplianceEngine` can approve settlement. | Sacrifices agent autonomy over fills in exchange for guaranteed policy enforcement. |
| **`Decimal` Arithmetic vs. `float`** | Using `decimal.Decimal` avoids binary floating-point drift near boundary constraints (e.g., `min_cash_weight + max_equity_weight <= 1`). | Minor CPU cost compared to raw floats. |
| **Synthetic Market Data vs. Live Feeds** | `generate_synthetic_history` (seed `42`) is the default so evaluation runs are 100% reproducible and offline-safe (`MarketDataEngine.fetch_yfinance` is available optionally). | No real-money brokerage integration is included. |
| **Chunked Simulation Execution in UI** | The frontend chunks full 504-day runs into 30-day `POST /simulation/start` batches. | Prevents HTTP request timeouts on cloud deployments (such as Render free tier). |

---

## 7. 🌐 API & CLI

Interactive Swagger documentation is available at `/docs` when the FastAPI server is running.

### CLI Command
```bash
python -m src.Backend.simulation.cli --clients 50 --days 504 --seed 42
```

### Core REST Endpoints

| Method & Path | Description |
| :--- | :--- |
| `GET /health` | Service health check (`{"status": "ok"}`). |
| `GET /clients` / `POST /clients` | List all client mandates with live cash balances, or register a new `ClientAccount`. |
| `GET /portfolios` | Live valuations, returns, drawdowns, and risk scores for all 50 clients. |
| `GET /portfolios/{client_id}/detail` | Full valuation, holdings, 2-year NAV history, policy, risk assessment, and LangGraph trace. |
| `GET /simulation/current` | Current `SimulationSummary` (progress, status, orders, mean return, average NAV). |
| `POST /simulation/start` | Run simulation (`{"max_steps": 30}` or full remaining horizon). |
| `POST /simulation/pause` / `resume` / `reset` | Pause, resume, or reset the simulation clock with custom `seed`, `client_count`, or `trading_days`. |
| `POST /simulation/stress-test` | Inject a synthetic price shock (`{"shock_pct": -0.20, "steps": 5}`) and verify invariants. |
| `POST /simulation/test-order` | Submit an adversarial or duplicate order directly to `ExecutionEngine`. |
| `GET /simulation/market/latest` | Latest point-in-time prices, SMA-20/50, 20D volatility, and market regime. |
| `GET /compliance/summary` | Fleet-wide evaluated, executed, rejected, and violation counts. |
| `GET /audit` / `GET /audit/{client_id}` | Query immutable audit logs globally or per client. |
| `GET /audit/export?format=csv\|json` | Download filtered audit logs as CSV or JSON. |

Example:
```bash
curl -X POST http://localhost:8000/simulation/start \
  -H "Content-Type: application/json" \
  -d '{"max_steps": 30}'
```

---

## 8. 🖥️ User Interface

The **CapitalMind** React + TypeScript + Recharts UI provides four focused tabs:
- **Overview:** Displays client NAV, cumulative return, max drawdown, volatility, a **Two-Year NAV Trajectory** area chart, an **Actual vs Target Allocation** bar chart, mandate guardrails, the latest 4-node LangGraph trace, and an active holdings table.
- **50 Mandates:** Fleet-wide AUM and mean return summary, search/filter/sort across all 50 accounts, and a **New Mandate** modal to register custom client policies.
- **Orchestration & Stress:** Step (`1d`, `30d`, `120d`, `504d`), pause/resume, or reset the simulation clock; run **Stress-Test Presets** (`-20%`, `-35%`, `+15%`); and inspect the live 10-asset market table.
- **Compliance & Export:** Submit adversarial orders (restricted ticker, cash overdraw, idempotency replay) to `ExecutionEngine`, filter the immutable audit ledger, and download **CSV** or **JSON** audit reports.

---

## 9. 🛡️ Invariants & Tests

The automated suite in `tests/` verifies:
- **Compliance & Policy Boundaries** (`test_compliance.py`, `test_clients_policies.py`): Rejects restricted tickers, unapproved assets, negative cash, oversized sells, and `extra="forbid"` schema payloads.
- **Idempotency & Atomic Settlement** (`test_execution.py`): Prevents double-fills on duplicate `idempotency_key` submissions and preserves portfolio state on rejected orders.
- **Accounting & Risk Parity** (`test_accounting.py`, `test_risk.py`): Verifies `total_nav == cash_balance + positions_value`, drift-triggered rebalancing, concentration/sector breach detection, and drawdown math.
- **Point-in-Time Market Data** (`test_market_data.py`): Confirms `get_snapshot` never leaks future prices and cleans NaN/duplicate/non-positive bars.
- **End-to-End & Adversarial Stress** (`test_agents_graph.py`, `test_simulation_e2e.py`, `test_invariants_and_benchmarks.py`, `test_health.py`): Tests full LangGraph execution, pause/resume determinism, burst duplicate/restricted/overdraw orders across 50 clients, and FastAPI endpoints.

---

## 10. ⚡ Benchmarks

Run the 50-client, 504-day simulation benchmark locally or in Docker:
```bash
python -m src.Backend.simulation.cli --clients 50 --days 504 --seed 42
```
In `tests/test_invariants_and_benchmarks.py`, `test_fifty_client_multi_day_benchmark_within_budget` enforces that a 50-client × 120-day simulation completes in `< 30.0` seconds with `0` executed compliance violations. Exact wall-clock timings for the full 504-day run depend on host CPU and are printed directly by `cli.py` (`elapsed_seconds`).

---

## 11. 📈 Scaling to 10×

The current implementation processes clients sequentially in-memory per trading day. At 10× scale (500+ clients or higher-frequency bars), potential bottlenecks and future improvements include:
- **Parallel Client Execution (Future):** Partition clients across worker processes by `client_id`, since client mandates share no mutable state.
- **Vectorized Indicators (Future):** Compute rolling indicators across tickers using vectorized Polars/NumPy operations.
- **Batched Database Persistence (Future):** Persist daily snapshots and audit logs asynchronously in batches to PostgreSQL rather than keeping all snapshots in memory.

---

## 12. 🗂️ Repository Structure

```text
yubi-challenge-/
├── README.md                  # Project documentation and run instructions
├── SUBMISSION.md              # Technical report (<= 800 words)
├── Dockerfile                 # Python 3.12-slim container definition
├── Makefile                   # One-command run, test, serve, and Docker targets
├── pyproject.toml             # Pinned Python dependencies and pytest config
├── render.yaml                # Render deployment blueprint
├── src/
│   ├── Backend/
│   │   ├── agents/            # LangGraph state, graph, and 4 agent nodes
│   │   ├── api/               # FastAPI routers (clients, portfolios, simulation, audit)
│   │   ├── data/              # Universe metadata and sample data directory
│   │   ├── db/                # SQLAlchemy 2.0 ORM models, session, and repository
│   │   ├── engines/           # Accounting, client generator, compliance, execution, market data, risk
│   │   ├── models/            # Pydantic v2 domain models
│   │   └── simulation/        # SimulationClock, metrics, runner, and CLI
│   └── Frontend/              # React + TypeScript + Vite + Recharts UI
└── tests/                     # Automated unit, invariant, e2e, and API tests
```

---

## 13. ☁️ Deployment

<details>
<summary><b>Deploy Backend on Render (Docker)</b></summary>

- Deployed via the root `Dockerfile` and `render.yaml` with health check `/health`.
- `config.py` normalizes `postgres://` DSNs for SQLAlchemy and defaults to local SQLite if `DATABASE_URL` is unset.
- `main.py` configures CORS for `CORS_ORIGINS` and `*.vercel.app` origins.

</details>

<details>
<summary><b>Deploy Frontend on Vercel</b></summary>

- Deployed from `src/Frontend` (`npm run build`, output `dist`, SPA rewrites in `vercel.json`).
- Set `VITE_API_BASE_URL` to your Render backend URL, or configure it at runtime via **Configure API** in the header.

</details>

---

## 14. 🧰 Troubleshooting

| Problem | Fix |
| :--- | :--- |
| **`Failed to fetch` / CORS error on Vercel** | Ensure the Render service is awake (free-tier cold starts take ~30–50s), `VITE_API_BASE_URL` has no trailing slash, and `CORS_ORIGINS` includes your Vercel domain. |
| **Empty `DATABASE_URL` error** | `config.py` automatically falls back to `sqlite:///./data/yubi_sim.db` when `DATABASE_URL` is blank. |
| **Simulation already completed** | Click **Reset Simulation** in the **Orchestration & Stress** tab (or `POST /simulation/reset`) to start a fresh run from Day 0. |

---

## 15. 🤖 AI Assistance

AI coding assistants were used for architectural scaffolding, Pydantic/SQLAlchemy boilerplate, and test-case brainstorming. All generated logic was reviewed and verified against domain invariants; specific diagnosed flaws and fixes are documented in [`SUBMISSION.md`](SUBMISSION.md).

---

<div align="center">

**Built for the Yubi Engineering Challenge · Problem 05**

*Autonomous portfolio decisions, deterministic compliance to the last basis point.*

</div>
