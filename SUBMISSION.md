Submission Header: Problem 05 – Autonomous Portfolio Management System (50-Client Multi-Agent Simulation)
Candidate Name: Akanksha Tripathi
Institution & Roll Identifier: VIT Bhopal University | [Your Roll Number]
GitHub Repository Link: https://github.com/akanksha303/yubi-challenge-
Target Commit Hash: [Exact 7-to-40 character SHA]

1. Problem Definition
Autonomous wealth management requires orchestrating continuous, personalized portfolio decisions across 50 heterogeneous client mandates over a two-year (504-trading-day) horizon with zero compliance breaches or unsuitable trades. When probabilistic agents operate over volatile markets, subtle engineering failures—look-ahead price leakage, binary floating-point drift, duplicate order fills, or policy overrides—can corrupt client ledgers. The challenge is guaranteeing deterministic policy enforcement, full auditability, and reproducible sub-three-minute execution.

2. Solution Approach with Use Case
From an operator's perspective, the system initializes 50 distinct client accounts with validated risk profiles (Conservative, Moderate, Aggressive), capital bases, cash floors, equity ceilings, and restricted asset lists:
1. Point-in-time market bars and technical indicators (SMA-20, SMA-50, 20-day annualized volatility) are loaded with strict `date <= as_of_date` isolation.
2. Each virtual trading day, a LangGraph workflow runs per client: Market Intelligence classifies the regime (`risk_on`, `mixed`, `risk_off`), Portfolio Manager computes sector-capped target weights and drift-triggered rebalance proposals, Risk Analyst evaluates pre-trade exposure, and Execution Agent submits orders.
3. Every proposed trade passes through deterministic `RiskEngine` and `ComplianceEngine` gates before atomic `ExecutionEngine` settlement.
4. Operators can also run live stress-test shocks (`-20%` / `-35%`), test adversarial orders, and export CSV/JSON audit proofs.
Trade-off & Rationale: Stripping LLM/agent authority from final execution sacrifices agent autonomy over fills, but guarantees 100% policy compliance even under adversarial or malformed proposals.

3. User Interface Design
A React, TypeScript, Tailwind CSS, and Recharts operational console (`CapitalMind`) connects to FastAPI endpoints. Across four focused tabs—**Overview**, **50 Mandates**, **Orchestration & Stress**, and **Compliance & Export**—operators inspect two-year NAV trajectories, actual-vs-target allocations, LangGraph agent traces, live market regime signals, stress-test shock results, and filterable CSV/JSON audit trails.

4. System Architecture & Technical Approach
Portfolio accounting is formulated in exact `decimal.Decimal` (`ROUND_HALF_UP`) so Net Asset Value ($\text{NAV}_t = C_t + \sum_i q_{i,t} P_{i,t}$) and weights ($w_{i,t} = q_{i,t} P_{i,t} / \text{NAV}_t$) reconcile without floating-point drift.
- **Pydantic v2 (`ConfigDict(extra="forbid")`)** enforces schema and policy invariants at construction ($\text{min\_cash} + \text{max\_equity} \le 1$, disjoint allowed/restricted tickers).
- **LangGraph `StateGraph`** orchestrates typed transitions (`market_intel` $\rightarrow$ `portfolio_manager` $\rightarrow$ `risk_analyst` $\rightarrow$ `execution_agent`) with conditional error exits.
- **FastAPI + SQLAlchemy 2.0** exposes REST endpoints (including chunked 30-day batch execution for cloud timeouts) and persists clients, policies, holdings, orders, transactions, and audit logs across SQLite or PostgreSQL.

5. Invariants, Concurrency & Edge Conditions
Non-negotiable invariants enforced in code and verified in `tests/`:
- **Zero Executed Compliance Violations:** Post-trade cash, equity weight, single-position cap, daily turnover, and restricted tickers are verified prior to fill, while permitting strictly risk-reducing sells during market drift.
- **Non-Negative Cash & Holdings:** Cash and share quantities never drop below zero; failed settlements roll back atomically.
- **Order Idempotency:** Duplicate `idempotency_key` or `order_id` submissions are suppressed and audit-logged without double-fills.
- **Client Isolation:** Deep-copied per-client state prevents cross-mandate mutation.
- **Adversarial Edge Cases:** Tested against burst duplicate orders, restricted-ticker injection, oversized cash-drain orders, NaN/duplicate market bars, and missing price snapshots.

6. Empirical Benchmarks & Performance Metrics
Evaluated on Python 3.12 with deterministic seed `42` across a 10-asset universe (`SPY`, `QQQ`, `TLT`, `GLD`, `AAPL`, `MSFT`, `NVDA`, `JPM`, `XOM`, `VNQ`) and 50 mandates:
- **Throughput & Latency:** The 50-client × 120-day benchmark runs within a strict `< 30s` test budget, scaling linearly across the 504-day horizon well inside the 3-minute evaluation ceiling.
- **Invariant Parity:** `0` executed compliance violations, `0` duplicate fills, and exact `total_nav == cash_balance + positions_value` parity across all evaluated snapshots.

7. Trade-Off Analysis & Scalability Limits
Sequential per-client execution per trading day guarantees deterministic state isolation and trivial rollback semantics at 50 clients, at the cost of single-core CPU utilization. At 10× scale (500+ clients or tick-level bars), sequential LangGraph invocations and single-process memory become bottlenecks. Remediation: shard clients across worker processes by `client_id` (mandates share zero mutable state), vectorize indicator computation in NumPy/Polars, and batch asynchronous PostgreSQL writes per day.

8. AI Assistance Audit Log (Mandatory)
- **Tools Utilized:** AI coding assistants (Gemini / LLM) were used for architectural scaffolding, Pydantic/SQLAlchemy boilerplate, and test-case design.
- **Diagnosed & Fixed Flaw:** Early generated code had two subtle bugs: (1) `AccountingEngine` and `ComplianceEngine` classified all ETFs—including commodity/bond ETFs (`GLD`, `TLT`)—as equity, inflating equity weights (`0.85` vs `0.65`); and (2) `ComplianceEngine` blocked partial de-risking `SELL` orders when price appreciation pushed weights slightly over policy ceilings. Diagnosed via unit/invariant testing and fixed by restricting `equity_tickers` to equity/tech ETFs and allowing strictly risk-reducing sells.
