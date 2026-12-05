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
  created_at: string;
}