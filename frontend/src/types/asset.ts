/**
 * Types TypeScript pour les actifs, métriques du scanner et bougies OHLCV.
 * Strictement alignés sur les schémas Pydantic du backend FastAPI.
 */

export type ScoreConfidence = "low" | "medium" | "high";

/**
 * Décomposition détaillée et explicable du score risque/rendement.
 */
export interface ScoreBreakdown {
  base_score: number;
  reward_sharpe: number;
  reward_sortino: number;
  reward_momentum: number;
  reward_volume: number;
  penalty_drawdown: number;
  penalty_volatility: number;
  penalty_data_quality: number;
  penalty_btc_correlation: number;
  total_rewards: number;
  total_penalties: number;
  final_score: number;
  score_confidence: ScoreConfidence;
  warning_message: string | null;
  eligibility: string;
  reason: string | null;
}

/**
 * Métriques quantitatives et score pour un actif du scanner.
 */
export interface AssetMetrics {
  symbol: string;
  exchange_id: string;
  computed_at: string; // ISO 8601

  // Rendements
  return_7d: number | null;
  return_30d: number | null;
  return_90d: number | null;
  return_180d: number | null;

  // Risque
  volatility_30d: number | null;
  max_drawdown: number | null;
  sharpe_30d: number | null;
  sortino_30d: number | null;

  // Liquidité & Volume
  avg_volume_usdt: number | null;
  volume_trend: number | null;
  slippage_est: number | null;

  // Corrélation
  btc_correlation: number | null;

  // Qualité des données
  data_quality: number | null;
  data_completeness_pct: number | null;

  // Score & Confiance
  score: number | null;
  score_confidence: ScoreConfidence;
  warning_message: string | null;
  score_breakdown: ScoreBreakdown | null;

  // Statut
  is_eligible: boolean;
  exclusion_reason: string | null;
}

/**
 * Chandelier OHLCV individuel.
 */
export interface OHLCVCandle {
  timestamp: number; // UNIX ms
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

/**
 * Paramètres de requête pour l'endpoint /api/scanner/assets.
 */
export interface ScannerQueryParams {
  page?: number;
  page_size?: number;
  search?: string;
  min_score?: number;
  is_eligible?: boolean;
  score_confidence?: ScoreConfidence;
  recalculate?: boolean;
}
