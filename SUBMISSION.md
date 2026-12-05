Submission Header: Problem 05 – Autonomous Portfolio Management System (50-Client Multi-Agent Simulation)
Candidate Name: Akanksha Tripathi
Institution & Roll Identifier: VIT Bhopal University | [Your Roll Number]
GitHub Repository Link: https://github.com/akanksha303/yubi-challenge-
Target Commit Hash: [Exact 7-to-40 character SHA]

1. Problem Definition
Autonomous wealth management requires generating personalized portfolio decisions across heterogeneous client mandates while guaranteeing zero compliance breaches. When probabilistic agents propose trades across volatile markets, subtle errors—such as look-ahead price leakage, floating-point rounding drift, duplicate order execution, or policy overrides—can corrupt client balances or violate regulatory constraints. The objective is to manage 50 independent client accounts over a simulated two-year (504-trading-day) horizon with deterministic policy enforcement, full auditability, and reproducible sub-three-minute execution.

2. Solution Approach with Use Case
From an operator's perspective, the system initializes 50 distinct client accounts with validated risk profiles (Conservative, Moderate, Aggressive), capital bases, cash floors, equity ceilings, and restricted asset lists:
1. Point-in-time historical market bars and indicators (SMA-20, SMA-50, 20-day annualized volatility) are loaded without future data leakage.
2. On each virtual trading day, a LangGraph workflow runs per client: Market Intelligence classifies the market regime, Portfolio Manager computes drift-triggered rebalance proposals, Risk Analyst evaluates pre-trade exposure, and Execution Agent submits orders.
3. Every proposed trade passes through deterministic `RiskEngine` and `ComplianceEngine` gates before atomic `ExecutionEngine` settlement.
Trade-off & Rationale: Decoupling agent reasoning from deterministic compliance sacrifices agent autonomy over final execution but guarantees 100% policy enforcement even under adversarial or malformed proposals.

3. User Interface Design
A React, TypeScript, Tailwind CSS, and Recharts operational application connects to FastAPI endpoints. Operators inspect individual client mandates, plot two-year NAV trajectories and target-vs-actual allocations, monitor all 50 accounts with live filtering and mandate creation, view real-time market regime signals, step/pause/reset the simulation clock, and run live adversarial order and idempotency tests against the audit ledger.

4. System Architecture & Technical Approach
Portfolio accounting uses exact `decimal.Decimal` arithmetic (`ROUND_HALF_UP`) so Net Asset Value ($\text{NAV}_t = C_t + \sum_i q_{i,t} P_{i,t}$) and portfolio weights ($w_{i,t} = q_{i,t} P_{i,t} / \text{NAV}_t$) reconcile without binary floating-point drift.
- **Pydantic v2 (`extra="forbid"`)** enforces schema and policy consistency at construction (e.g., $\text{min\_cash} + \text{max\_equity} \le 1$, no overlap between allowed and restricted tickers).
- **LangGraph `StateGraph`** manages explicit typed transitions (`market_intel` $\rightarrow$ `portfolio_manager` $\rightarrow$ `risk_analyst` $\rightarrow$ `execution_agent`) with conditional error exits.
- **SQLAlchemy 2.0** models clients, policies, holdings, orders, transactions, and audit logs cleanly across PostgreSQL or local SQLite.

5. Invariants, Concurrency & Edge Conditions
Non-negotiable system invariants enforced by code and verified in `tests/`:
- **Zero Executed Compliance Violations:** Post-trade projected cash, equity weight, single-position cap, daily turnover, and restricted tickers are verified deterministically prior to fill, while permitting strictly risk-reducing sells when drift occurs.
- **Non-Negative Cash & Holdings:** Cash and share quantities never drop below zero; failed settlements roll back atomically.
- **Order Idempotency:** Duplicate `idempotency_key` or `order_id` submissions are suppressed and logged without double fills.
- **Client Isolation:** Deep-copied per-client state ensures one mandate never mutates another.
- **Adversarial Edge Cases:** Tested against burst duplicate orders, restricted-ticker injection, oversized cash-drain orders, NaN/duplicate market bars, and missing price snapshots.

6. Empirical Benchmarks & Performance Metrics
Evaluated on Python 3.12 with deterministic seed `42` across a 10-asset universe (`SPY`, `QQQ`, `TLT`, `GLD`, `AAPL`, `MSFT`, `NVDA`, `JPM`, `XOM`, `VNQ`) and 50 heterogeneous mandates:
- **Execution Speed:** The 50-client × 120-day benchmark runs inside a strict `< 30s` test budget, scaling linearly across the 504-day two-year horizon well within the 3-minute evaluation ceiling.
- **Compliance & Accounting Invariants:** `0` executed compliance violations, `0` duplicate fills, and exact `total_nav == cash_balance + positions_value` parity verified across every client snapshot.

7. Trade-Off Analysis & Scalability Limits
Processing clients sequentially per trading day guarantees deterministic state isolation and trivial rollback semantics at 50 clients, at the cost of single-core CPU utilization. At 10× scale (500+ clients or intraday tick bars), sequential per-client LangGraph invocations and single-process memory become the primary bottleneck. Remediation: shard clients across worker processes by `client_id` (since mandates share zero mutable state), vectorize technical indicator computation in NumPy/Polars, and batch asynchronous PostgreSQL writes per trading day.

8. AI Assistance Audit Log (Mandatory)
- **Tools Utilized:** AI coding assistants (Gemini / LLM) were used for architectural scaffolding, Pydantic/SQLAlchemy boilerplate generation, and test-case brainstorming.
- **Diagnosed & Fixed Flaw:** Early generated code introduced two critical mismatches: (1) `RiskEngine` and `models/audit.py` diverged into incompatible dataclass/enum signatures from `RiskAssessment`, `ComplianceVerdict`, and `AuditLogEntry`, which broke agent and compliance integration; and (2) `ComplianceEngine` blocked partial de-risking `SELL` orders whenever price appreciation pushed equity or position weights slightly over policy ceilings. Diagnosed via end-to-end contract inspection and resolved by unifying Pydantic models, supporting risk-reducing sells, and calibrating portfolio-manager sector targets.
