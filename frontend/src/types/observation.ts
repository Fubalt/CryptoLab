/**
 * Types TypeScript pour le Mode Observation Pure (Étape 9).
 *
 * ⚠️ Mode Observation Pure :
 * - Signaux théoriques et décisions simulées.
 * - Aucun ordre réel, aucune clé privée, aucun débit.
 * - no_execution: true permanent.
 */

export type ObservationAction =
  | "BUY_SIGNAL"
  | "SELL_SIGNAL"
  | "STOP_LOSS_WARNING"
  | "HOLD"
  | "DATA_UNAVAILABLE";

export type ObservationConfidence = "low" | "medium" | "high";

export interface ObservationSignal {
  symbol: string;
  last_price: number;
  timestamp_utc: string;
  score: number;
  score_confidence: ObservationConfidence;
  warning_message: string | null;
  return_7d: number | null;
  return_30d: number | null;
  volatility: number | null;
  max_drawdown: number | null;
  sharpe: number | null;
  sortino: number | null;
  btc_correlation: number | null;
  data_quality: number;
  candles_used: number;
}

export interface ObservationDecision {
  symbol: string;
  action: ObservationAction;
  current_weight_pct: number;
  target_weight_pct: number;
  drift_pct: number;
  estimated_trade_amount_usdt: number;
  estimated_fees_usdt: number;
  estimated_slippage_usdt: number;
  reason: string;
  confidence: ObservationConfidence;
  generated_at_utc: string;
  no_execution: true;
  disclaimer: string;
}

export interface ObservationStatusResponse {
  mode: string;
  is_refreshing: boolean;
  cooldown_seconds: number;
  retry_after_seconds: number;
  last_refresh_at_utc: string | null;
  markets_analyzed_count: number;
  universe_mode: string;
  survivorship_warning: string;
  disclaimer: string;
}

export interface ObservationSnapshotItem {
  id: number;
  timestamp_utc: string;
  markets_analyzed_count: number;
  universe_mode: string;
  signals: ObservationSignal[];
  decisions: ObservationDecision[];
  created_at: string;
}

export interface ObservationHistoryResponse {
  total: number;
  limit: number;
  offset: number;
  snapshots: ObservationSnapshotItem[];
}
