/**
 * Types TypeScript pour le moteur de Backtesting Historique CryptoLab.
 *
 * ⚠️ Argent fictif uniquement — simulation rétrospective non prédictive.
 * Strictement aligné sur les schémas FastAPI backend (app/schemas/backtest.py).
 */

import { PortfolioConfig } from "./portfolio";

export type BacktestStatus = "pending" | "running" | "completed" | "failed" | "cancelled";

export interface BacktestRequest {
  name?: string;
  start_date: string;
  end_date: string;
  initial_capital?: number;
  config?: Partial<PortfolioConfig>;
  train_split_pct?: number;
  val_split_pct?: number;
}

export interface BacktestStatusResponse {
  run_id: number;
  name: string;
  status: BacktestStatus;
  progress_pct: number;
  current_simulated_date: string | null;
  universe_mode: string;
  survivorship_warning: string | null;
  started_at: string;
  completed_at: string | null;
  error_message: string | null;
}

export interface BacktestMetricsResponse {
  total_return: number | null;
  net_return: number | null;
  gross_return: number | null;
  cagr: number | null;
  gross_cagr: number | null;
  cost_drag_usdt: number | null;
  cost_drag_pct: number | null;
  total_fees_pct: number | null;
  total_slippage_pct: number | null;
  volatility_ann: number | null;
  sharpe: number | null;
  sortino: number | null;
  calmar: number | null;
  max_drawdown: number | null;
  max_drawdown_duration_days: number | null;
  win_rate: number | null;
  profit_factor: number | null;
  trade_count: number | null;
  total_fees_usdt: number | null;
  total_slippage_usdt: number | null;
  turnover_annual: number | null;

  // Benchmarks
  benchmark_btc_return: number | null;
  benchmark_btc_cagr: number | null;
  benchmark_btc_sharpe: number | null;
  benchmark_btc_max_drawdown: number | null;

  benchmark_equal_weight_return: number | null;
  benchmark_equal_weight_cagr: number | null;
  benchmark_equal_weight_sharpe: number | null;
  benchmark_equal_weight_max_drawdown: number | null;

  alpha_btc: number | null;
  beta_btc: number | null;
}

export interface ExperimentalConclusion {
  outperformed_btc: boolean;
  profitable_net: boolean;
  profitable_gross: boolean;
  total_friction_cost_usdt: number;
  confidence_level: string;
  summary_text: string;
  sample_period_warning: string;
}

export interface PeriodSplitMetrics {
  start_date: string;
  end_date: string;
  days: number;
  net_return: number;
  gross_return: number;
  net_cagr: number;
  gross_cagr: number;
  volatility_ann: number;
  sharpe: number;
  sortino: number;
  max_drawdown: number;
  benchmark_btc_return: number;
  cost_drag_usdt: number;
  cost_drag_pct: number;
  trade_count: number;
}

export interface BacktestDailyEquityPoint {
  date: string;
  total_value: number;
  cash_value: number;
  positions_value: number;
  daily_return: number;
  drawdown_pct: number;
  benchmark_btc_value: number;
  benchmark_equal_weight_value: number;
}

export interface BacktestTradeMetadata {
  realized_pnl?: number;
  stop_loss_threshold?: number;
  trigger_pnl_pct?: number;
  target_weight?: number;
  [key: string]: unknown;
}

export interface BacktestTradeResponse {
  symbol: string;
  side: "buy" | "sell";
  quantity: number;
  signal_timestamp: string;
  signal_price: number;
  execution_timestamp: string;
  execution_reference_price: number;
  execution_price: number;
  fees_usdt: number;
  slippage_usdt: number;
  gross_amount_usdt: number;
  net_cash_impact_usdt: number;
  reason: string | null;
  position_open_timestamp: string | null;
  metadata: BacktestTradeMetadata | null;
}

export interface RobustnessConfigResult {
  rebal_days: number;
  drift: number;
  cost_mode: string;
  net_return: number;
  cagr: number;
  sharpe: number;
  max_dd: number;
  trades: number;
  total_friction: number;
}

export interface BacktestRunResponse {
  id: number;
  name: string;
  start_date: string;
  end_date: string;
  initial_capital: number;
  status: BacktestStatus;
  progress_pct: number;
  universe_mode: string;
  survivorship_warning: string | null;
  warmup_days: number;
  universe_size: number;
  assets_with_data: number;
  rebalance_frequency: string;
  config: PortfolioConfig;
  train_split_pct: number;
  val_split_pct: number;
  test_split_pct: number;
  started_at: string;
  completed_at: string | null;
  error_message: string | null;

  metrics: BacktestMetricsResponse | null;
  experimental_conclusion: ExperimentalConclusion | null;
  limitations: string[];
  equity_curve: BacktestDailyEquityPoint[];
  trades: BacktestTradeResponse[];
  split_metrics: Record<string, PeriodSplitMetrics> | null;
  robustness_matrix?: RobustnessConfigResult[] | null;
}
