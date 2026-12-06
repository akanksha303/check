# CapitalMind — Autonomous Portfolio Management System

* **Problem:** Problem 5 – Autonomous Portfolio Management System
* **Candidate Name:** Akanksha Tripathi
* **Institution & Roll Identifier:** VIT Bhopal University | `23BCE10062`
* **GitHub Repository:** https://github.com/akanksha303/yubi-challenge-capitalmind
* **Target Commit Hash:** `5c7b6481a1b76536ecab393d0866d00ee3b87e5`

---

### 1. Problem Definition
CapitalMind automates portfolio management across **50 independent client accounts** over a **504-trading-day (two-year)** horizon. Each client operates under distinct capital constraints, risk appetites, sector caps, cash floors, turnover limits, and restricted ticker lists. The core challenge is enabling autonomous daily investment decisions across shifting market regimes while guaranteeing strict client isolation, exact financial consistency, and **zero executed compliance violations**.

### 2. Solution Approach & Use Case
CapitalMind separates probabilistic agent reasoning from deterministic financial execution. Using reproducible synthetic OHLCV market data (`seed=42`), the system processes each client independently per trading day through a seven-step pipeline:
1. **Market Ingestion:** `MarketDataEngine` loads point-in-time historical bars (`date <= as_of_date`) and computes technical indicators (`SMA-20`, `SMA-50`, and `20-day annualized volatility`).
2. **Market Intelligence Agent:** Evaluates ticker trends and classifies the broader market regime (`risk_on`, `mixed`, `risk_off`, or `warmup`).
3. **Portfolio Manager Agent:** Proposes mandate-bounded target weights and generates rebalancing trades (`SELL` before `BUY`) when drift exceeds `2%`.
4. **Risk Assessment Agent:** Evaluates portfolio concentration, sector exposure, drawdown, volatility, and liquidity.
5. **Execution Agent:** Routes eligible trade proposals with deterministic idempotency keys to the execution engine.
6. **Deterministic Validation:** `RiskEngine` and `ComplianceEngine` independently verify every order against mandate limits before settlement.
7. **Atomic Settlement:** `ExecutionEngine` updates cash and holdings atomically via `AccountingEngine` and writes an immutable audit log.

**Design Trade-off:** Restricting agents to trade *proposals* while vesting settlement authority exclusively in deterministic engines sacrifices unrestricted agent autonomy in favor of guaranteed policy safety and auditability.

### 3. User Interface Design
A **React + TypeScript + Vite** dashboard provides four operational views:
* **Overview:** Fleet-wide performance summaries, NAV trajectories, and key risk metrics.
* **50 Mandates:** Per-client holdings, target vs. actual allocations, and individual returns.
* **Orchestration & Stress:** Simulation playback controls, shock testing, and live execution monitoring.
* **Compliance & Export:** Rejected/approved order logs, violation tracking, and downloadable CSV audit reports.

### 4. System Architecture & Technical Approach
* **Stack:** Python 3.12, FastAPI, Pydantic v2, LangGraph, SQLite (via SQLAlchemy), and React + TypeScript.
* **Core Engines:** `MarketDataEngine`, `AccountingEngine`, `RiskEngine`, `ComplianceEngine`, and `ExecutionEngine`.
* **Financial Precision:** All monetary figures, share quantities, and weights use Python `decimal.Decimal` with explicit `ROUND_HALF_UP` rounding to eliminate floating-point drift. Key formulations include:
  * **Net Asset Value:** $NAV_t = C_t + \sum_i q_{i,t}P_{i,t}$
  * **Portfolio Weight & Drift:** $w_{i,t} = \frac{q_{i,t}P_{i,t}}{NAV_t}$, $\quad d_{i,t} = w_{i,t} - w_i^{\text{target}}$
  * **Daily Return:** $r_t = \frac{P_t - P_{t-1}}{P_{t-1}}$

The simulation can be triggered via FastAPI routers or run standalone via CLI:
```bash
python -m src.Backend.simulation.cli --clients 50 --days 504 --seed 42
```

### 5. Invariants & Verification
The automated `pytest` suite enforces seven core invariants across unit, integration, and adversarial edge-case tests (duplicate orders, restricted tickers, cash overdraws, and malformed market bars):
* **Compliance Safety:** Zero executed trades violate client mandates.
* **Accounting Integrity:** Cash and share balances remain non-negative; failed settlements roll back cleanly.
* **Order Idempotency:** Repeated `idempotency_key` submissions never trigger duplicate fills.
* **Client Isolation:** Account states and policy objects share no mutable references.
* **Execution Integrity & Deterministic Controls:** Rejected orders never settle, and agents cannot bypass validation gates.
* **Auditability:** Every approved and rejected order is persisted for full traceability.

### 6. Empirical Benchmarks (50 Clients × 504 Days, Seed 42)
| Metric | Observed Result |
| :--- | :--- |
| **Client Accounts / Trading Days** | 50 accounts / 504 days |
| **Orders Evaluated / Executed / Rejected** | 1,578 / 980 / 598 |
| **Executed Compliance Violations** | **0** |
| **Mean Cumulative Return** | **7.38%** |
| **Average Final NAV** | **303,627.39** |
| **Simulation Runtime & Invariants** | 555.3 seconds (All verified) |

*(Note: Metrics reflect a single deterministic synthetic benchmark rather than live market returns.)*

### 7. Trade-Offs & Scalability Limits
SQLite provides zero-configuration, reproducible persistence for single-node evaluation, though sequential client execution and SQLite write locks limit high-concurrency throughput. Scaling to 10× volume in production would replace SQLite with **PostgreSQL**, introduce **Redis** and **Celery** for parallel per-client task execution, and scale stateless **FastAPI** workers behind a load balancer.

### 8. AI Assistance Audit Log
AI coding assistants were used to explore portfolio workflow architectures, boilerplate schemas, and test scenarios. During review, an AI-drafted compliance rule was found to block partial de-risking `SELL` orders whenever market appreciation pushed an existing position above its maximum weight cap. The logic was corrected to permit risk-reducing sells while strictly enforcing restricted-ticker and turnover rules. All final logic was manually verified against project invariants.
7. Trade-Off Analysis & Scalability Limits
Sequential per-client execution per trading day guarantees deterministic state isolation and trivial rollback semantics at 50 clients, at the cost of single-core CPU utilization. At 10× scale (500+ clients or tick-level bars), sequential LangGraph invocations and single-process memory become bottlenecks. Remediation: shard clients across worker processes by `client_id` (mandates share zero mutable state), vectorize indicator computation in NumPy/Polars, and batch asynchronous PostgreSQL writes per day.

8. AI Assistance Audit Log (Mandatory)
- **Tools Utilized:** AI coding assistants (Gemini / LLM) were used for architectural scaffolding, Pydantic/SQLAlchemy boilerplate, and test-case design.
- **Diagnosed & Fixed Flaw:** Early generated code had two subtle bugs: (1) `AccountingEngine` and `ComplianceEngine` classified all ETFs—including commodity/bond ETFs (`GLD`, `TLT`)—as equity, inflating equity weights (`0.85` vs `0.65`); and (2) `ComplianceEngine` blocked partial de-risking `SELL` orders when price appreciation pushed weights slightly over policy ceilings. Diagnosed via unit/invariant testing and fixed by restricting `equity_tickers` to equity/tech ETFs and allowing strictly risk-reducing sells.
