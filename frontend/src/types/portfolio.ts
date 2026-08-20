/**
 * Types TypeScript pour le portefeuille fictif CryptoLab.
 *
 * ⚠️ Argent fictif uniquement — aucun ordre réel, aucune clé privée.
 * Strictement aligné sur les schémas FastAPI backend (app/schemas/portfolio.py).
 */

export interface PortfolioConfig {
  max_positions: number;
  cash_reserve_pct: number;
  max_weight_pct: number;
  stop_loss_pct: number;
  maker_fee_pct: number;
  taker_fee_pct: number;
  execution_fee_mode: "taker" | "maker";
  min_score: number;
  allow_low_confidence: boolean;
  rebalance_drift_pct: number;
  rebalance_interval_days?: number;
  min_trade_amount_usdt?: number;
  cost_filter_enabled?: boolean;
}

export interface Position {
  id: number;
  symbol: string;
  quantity: number;
  avg_entry_price: number;
  current_price: number | null;
  market_value: number;
  unrealized_pnl: number;
  unrealized_pnl_pct: number;
  is_closed: boolean;
  opened_at: string;        // ISO 8601 UTC
  closed_at: string | null;  // ISO 8601 UTC ou null
}

export type TradeSide = "buy" | "sell";

export interface TradeMetadata {
  target_weight?: number;
  score?: number;
  trigger_pnl_pct?: number;
  stop_loss_threshold?: number;
  reason?: string;
  [key: string]: unknown;
}

export interface Trade {
  id: number;
  portfolio_id: number;
  symbol: string;
  side: TradeSide;
  quantity: number;
  price_reference: number | null;
  price: number;
  fees_usdt: number;
  slippage_usdt: number;
  gross_amount_usdt: number;
  net_cash_impact_usdt: number;
  status: string;
  reason: string | null;
  metadata: TradeMetadata | null;
  executed_at: string;      // ISO 8601 UTC
}

export interface PortfolioSnapshot {
  id: number;
  snapshot_at: string;      // ISO 8601 UTC
  total_value: number;
  cash_value: number;
  positions_value: number;
  realized_pnl: number;
  unrealized_pnl: number;
  positions_count: number;
}

export interface Portfolio {
  id: number;
  name: string;
  initial_capital: number;
  current_cash: number;
  positions_value: number;
  total_value: number;
  total_pnl: number;
  total_pnl_pct: number;
  is_active: boolean;
  config: PortfolioConfig;
  positions: Position[];
  created_at: string;
  updated_at: string;
}

export interface ResetPortfolioRequest {
  initial_capital: number;
}

export interface UpdatePortfolioConfigRequest {
  config: PortfolioConfig;
}

export type RebalanceAction = "buy" | "sell" | "hold" | "exclude";

export interface RebalanceDecision {
  symbol: string;
  action: RebalanceAction;
  target_weight_pct: number;
  current_weight_pct: number;
  target_value_usdt: number;
  trade_quantity: number;
  estimated_price: number;
  estimated_fee_usdt: number;
  estimated_slippage_usdt: number;
  reason: string;
  score: number | null;
  score_confidence: string | null;
}

export interface RebalanceResponse {
  portfolio_id: number;
  executed_at: string;
  total_value_before: number;
  total_value_after: number;
  cash_before: number;
  cash_after: number;
  trades_executed: Trade[];
  decisions: RebalanceDecision[];
  summary: string;
}
