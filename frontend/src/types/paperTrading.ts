/**
 * Types TypeScript pour le Paper Trading en direct (Étape 11).
 *
 * ⚠️ Simulation éducative uniquement — aucun ordre réel.
 */

export type PaperSchedulerState =
  | "stopped"
  | "starting"
  | "running"
  | "stopping"
  | "emergency_stopped"
  | "degraded"
  | "error";

export type PaperCycleStatus =
  | "success"
  | "skipped"
  | "degraded"
  | "error"
  | "aborted"
  | "already_processed";

export interface PaperStartRequest {
  confirmation: boolean;
  interval_hours?: number;
  strategy_id?: string;
  portfolio_id?: number;
}

export interface PaperRunOnceRequest {
  confirmation: boolean;
  strategy_id?: string;
  portfolio_id?: number;
}

export interface PaperRunOnceResponse {
  cycle_id: string;
  status: PaperCycleStatus;
  executed: boolean;
  portfolio_modified: boolean;
  orders_simulated_count: number;
  candle_timestamp?: string | null;
  execution_timestamp?: string | null;
  skip_reason?: string | null;
  cash_before: number;
  cash_after: number;
  portfolio_value_before: number;
  portfolio_value_after: number;
  fees_usdt: number;
  slippage_usdt: number;
  message: string;
}

export interface PaperStatusResponse {
  mode: string;
  state: PaperSchedulerState;
  strategy_id: string;
  portfolio_id: number;
  interval_hours: number;
  last_cycle_at_utc: string | null;
  last_cycle_status: string | null;
  last_candle_timestamp: string | null;
  next_cycle_estimated_utc: string | null;
  success_count: number;
  skipped_count: number;
  degraded_count: number;
  error_count: number;
  is_emergency_stopped: boolean;
  lock_active: boolean;
}

export interface PaperLogItem {
  id: number;
  cycle_id: string;
  portfolio_id: number;
  strategy_id: string;
  cycle_type: string;
  candle_timestamp: string;
  signal_timestamp: string;
  execution_timestamp: string | null;
  started_at: string;
  completed_at: string | null;
  status: PaperCycleStatus;
  skip_reason: string | null;
  data_source: string;
  candle_count: number;
  orders_simulated_count: number;
  fees_usdt: number;
  slippage_usdt: number;
  cash_before: number;
  cash_after: number;
  portfolio_value_before: number;
  portfolio_value_after: number;
  error_code: string | null;
  error_message: string | null;
  metadata_json: string | null;
  created_at: string;
}

export interface PaperLogsResponse {
  items: PaperLogItem[];
  total: number;
  limit: number;
  offset: number;
}
