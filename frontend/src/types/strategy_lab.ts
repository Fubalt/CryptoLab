/**
 * Types TypeScript pour le Strategy Lab & Comparaison des Stratégies Quantitatives (Étape 10).
 * Alignés exactement sur les schémas Pydantic v2 de FastAPI.
 */

export type StrategyFamily =
  | 'baseline'
  | 'btc_regime_filter'
  | 'core_satellite'
  | 'volatility_filter'
  | 'low_turnover';

export type StrategyVerdict =
  | 'not_comparable'
  | 'rejected'
  | 'promising_on_validation'
  | 'overfitted_candidate'
  | 'robust_candidate';

export interface StrategyVariantInfo {
  variant_id: string;
  family: StrategyFamily;
  name: string;
  description: string;
  warmup_days_required: number;
  params: Record<string, unknown>;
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

export interface BacktestMetricsResponse {
  total_return?: number | null;
  net_return?: number | null;
  gross_return?: number | null;
  cagr?: number | null;
  gross_cagr?: number | null;
  cost_drag_usdt?: number | null;
  cost_drag_pct?: number | null;
  total_fees_pct?: number | null;
  total_slippage_pct?: number | null;
  volatility_ann?: number | null;
  sharpe?: number | null;
  sortino?: number | null;
  calmar?: number | null;
  max_drawdown?: number | null;
  max_drawdown_duration_days?: number | null;
  win_rate?: number | null;
  profit_factor?: number | null;
  trade_count?: number | null;
  total_fees_usdt?: number | null;
  total_slippage_usdt?: number | null;
  turnover_annual?: number | null;
  benchmark_btc_return?: number | null;
  benchmark_btc_cagr?: number | null;
  benchmark_btc_sharpe?: number | null;
  benchmark_btc_max_drawdown?: number | null;
  benchmark_equal_weight_return?: number | null;
  benchmark_equal_weight_cagr?: number | null;
  benchmark_equal_weight_sharpe?: number | null;
  benchmark_equal_weight_max_drawdown?: number | null;
  alpha_btc?: number | null;
  beta_btc?: number | null;
}

export interface StrategyComparisonItem {
  variant_id: string;
  family: StrategyFamily;
  name: string;
  is_baseline: boolean;
  warmup_days: number;
  comparison_eligibility: boolean;
  not_comparable_reason?: string | null;
  evaluated_days_by_split: {
    train: number;
    validation: number;
    test: number;
  };
  not_comparable_splits: string[];
  params: Record<string, unknown>;
  metrics_total?: BacktestMetricsResponse | null;
  metrics_splits?: Record<string, PeriodSplitMetrics> | null;
  turnover_annualized: number;
  cost_drag_pct: number;
  outperformed_btc_train: boolean;
  outperformed_btc_val: boolean;
  outperformed_btc_test: boolean;
  multi_criteria_score?: number | null;
  multi_criteria_rank?: number | null;
  selection_verdict: StrategyVerdict;
  failure_reasons: string[];
  deflated_sharpe_disclaimer?: string | null;
}

export interface StrategyComparisonRequest {
  start_date?: string;
  end_date?: string;
  initial_capital?: number;
  taker_fee_pct?: number;
  maker_fee_pct?: number;
  slippage_pct?: number;
  train_split_pct?: number;
  val_split_pct?: number;
}

export interface StrategyComparisonResponse {
  session_id: number;
  evaluated_at_utc: string;
  data_source: string;
  synthetic_data_used: boolean;
  candles_used: number;
  symbols_used: string[];
  data_start: string;
  data_end: string;
  execution_engine_id: string;
  dataset_period: { start: string; end: string };
  split_dates: Record<string, { start: string; end: string; days: number }>;
  total_candles_in_dataset: number;
  number_of_variants_tested: number;
  number_of_parameter_configurations: number;
  number_of_variants_selected: number;
  selection_method: string;
  selected_on_split: string;
  multiple_testing_warning: string;
  deflated_sharpe_available: boolean;
  deflated_sharpe_status: string;
  universe_mode: string;
  survivorship_warning: string;
  disclaimer: string;
  benchmark_btc_total: BacktestMetricsResponse;
  benchmark_btc_splits: Record<string, PeriodSplitMetrics>;
  variants: StrategyComparisonItem[];
}

export interface StrategyComparisonSession {
  id: number;
  created_at: string;
  start_date: string;
  end_date: string;
  universe_mode: string;
  results: StrategyComparisonItem[];
  benchmark_btc?: BacktestMetricsResponse | null;
}
