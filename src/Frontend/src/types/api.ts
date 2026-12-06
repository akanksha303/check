export type RiskProfile = "conservative" | "moderate" | "aggressive";

export interface ClientSummary {
  client_id: string;
  name: string;
  risk_profile: RiskProfile;
  policy_id: string;
  initial_cash: string;
  cash_balance: string;
  max_equity_weight: string;
  min_cash_weight: string;
  restricted_tickers: string[];
}

export interface InvestmentPolicy {
  policy_id: string;
  risk_profile: RiskProfile;
  max_equity_weight: string;
  min_cash_weight: string;
  max_single_position_weight: string;
  max_sector_weight: string;
  max_daily_turnover_weight: string;
  target_allocations: Record<string, string>;
  allowed_tickers: string[];
  restricted_tickers: string[];
}

export interface ClientCreatePayload {
  client_id: string;
  name: string;
  initial_cash: string;
  policy: {
    policy_id: string;
    risk_profile: RiskProfile;
    max_equity_weight: string;
    min_cash_weight: string;
    max_single_position_weight: string;
    max_sector_weight: string;
    max_daily_turnover_weight: string;
    allowed_tickers: string[];
    restricted_tickers: string[];
  };
}

export interface AllocationItem {
  ticker: string;
  market_value: string;
  weight: string;
  target_weight: string | null;
  drift: string | null;
}

export interface PortfolioValuation {
  client_id: string;
  as_of_date: string;
  cash_balance: string;
  positions_value: string;
  total_nav: string;
  cash_weight: string;
  equity_weight: string;
  cumulative_return: string;
  allocations: AllocationItem[];
}

export interface FleetPortfolioSummary {
  client_id: string;
  name: string;
  risk_profile: RiskProfile;
  policy_id: string;
  initial_cash: string;
  cash_balance: string;
  positions_value: string;
  total_nav: string;
  cash_weight: string;
  equity_weight: string;
  cumulative_return: string;
  max_drawdown: string;
  annualized_volatility: string | null;
  max_equity_weight: string;
  min_cash_weight: string;
  restricted_tickers: string[];
  positions_count: number;
  risk_score: string | null;
}

export interface HoldingDetail {
  ticker: string;
  sector: string;
  asset_class: string;
  quantity: string;
  avg_cost: string;
  current_price: string;
  market_value: string;
  unrealized_pnl: string;
}

export interface PerformanceSnapshot {
  as_of_date: string;
  client_id: string;
  total_nav: string;
  cash_balance: string;
  cash_weight: string;
  equity_weight: string;
  cumulative_return: string;
  max_drawdown: string;
  annualized_volatility: string | null;
}

export interface RiskWarning {
  code: string;
  severity: string;
  message: string;
}

export interface RiskMetrics {
  client_id: string;
  gross_exposure_weight: string;
  net_exposure_weight: string;
  max_single_asset_weight: string;
  top_concentrated_ticker: string | null;
  sector_exposures: Record<string, string>;
  max_sector_weight: string;
  annualized_volatility: string | null;
  max_drawdown: string;
  max_liquidity_participation: string;
}

export interface RiskAssessment {
  client_id: string;
  passed: boolean;
  risk_score: string;
  metrics: RiskMetrics;
  warnings: RiskWarning[];
  breaches: string[];
}

export interface PortfolioDetailResponse {
  client_id: string;
  name: string;
  policy: InvestmentPolicy;
  valuation: PortfolioValuation;
  holdings: HoldingDetail[];
  history: PerformanceSnapshot[];
  latest_trace: string[];
  risk_assessment: RiskAssessment | null;
}

export interface SimulationSummary {
  simulation_id: string;
  status: "CREATED" | "RUNNING" | "PAUSED" | "COMPLETED";
  client_count: number;
  trading_days_processed: number;
  total_trading_days: number;
  total_orders_evaluated: number;
  total_orders_executed: number;
  total_orders_rejected: number;
  executed_compliance_violations: number;
  mean_cumulative_return: string;
  average_final_nav: string;
}

export interface ComplianceSummary {
  total_orders_evaluated: number;
  total_orders_executed: number;
  total_orders_rejected: number;
  executed_compliance_violations: number;
}

export interface AuditLogEntry {
  audit_id: string;
  client_id: string;
  order_id: string | null;
  event_type: string;
  actor: string;
  approved: boolean | null;
  reason: string;
  metadata?: Record<string, string>;
  created_at: string;
}

export interface MarketAssetItem {
  ticker: string;
  sector: string;
  asset_class: string;
  price: string;
  daily_return: number;
  sma_20: number | null;
  sma_50: number | null;
  volatility_20d: number | null;
  signal: string;
}

export interface MarketLatestResponse {
  as_of_date: string;
  market_regime: string;
  assets: MarketAssetItem[];
}

export interface OrderRecord {
  order_id: string;
  idempotency_key: string;
  client_id: string;
  ticker: string;
  side: "BUY" | "SELL";
  quantity: string;
  price: string;
  notional: string;
  status: string;
  rejection_reasons: string[];
}

export interface TransactionRecord {
  transaction_id: string;
  order_id: string;
  client_id: string;
  ticker: string;
  side: "BUY" | "SELL";
  quantity: string;
  price: string;
  notional: string;
  cash_after: string;
}

export interface ExecutionOutcome {
  order: OrderRecord;
  transaction: TransactionRecord | null;
  duplicate_prevented: boolean;
  audit_events: string[];
}

export interface StressTestResponse {
  shock_pct: number;
  steps_run: number;
  summary: SimulationSummary;
  orders_evaluated_delta: number;
  orders_executed_delta: number;
  orders_rejected_delta: number;
  executed_compliance_violations: number;
}
