/**
 * Client HTTP centralisé pour communiquer avec le backend FastAPI CryptoLab.
 *
 * Règles de sécurité :
 * - L'URL de l'API est lue depuis NEXT_PUBLIC_API_URL (variable publique uniquement).
 * - Aucune clé API secrète ne passe par le frontend.
 * - Mode PAPER_TRADING uniquement.
 */

import { AssetMetrics, OHLCVCandle, ScannerQueryParams, ScoreBreakdown } from "@/types/asset";
import { PaginatedResponse } from "@/types/common";
import {
  BacktestRequest,
  BacktestRunResponse,
  BacktestStatusResponse,
} from "@/types/backtest";
import {
  ObservationDecision,
  ObservationHistoryResponse,
  ObservationSignal,
  ObservationStatusResponse,
} from "@/types/observation";
import {
  Portfolio,
  PortfolioConfig,
  PortfolioSnapshot,
  Position,
  RebalanceResponse,
  Trade,
} from "@/types/portfolio";
import {
  StrategyComparisonItem,
  StrategyComparisonRequest,
  StrategyComparisonResponse,
  StrategyComparisonSession,
  StrategyVariantInfo,
} from "@/types/strategy_lab";
import {
  PaperLogItem,
  PaperLogsResponse,
  PaperRunOnceRequest,
  PaperRunOnceResponse,
  PaperStartRequest,
  PaperStatusResponse,
} from "@/types/paperTrading";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    public status: number,
    public detail: string,
    message: string
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const url = `${API_BASE_URL}${path}`;

  try {
    const response = await fetch(url, {
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      ...options,
    });

    if (!response.ok) {
      let detail = `HTTP ${response.status}`;
      try {
        const body = await response.json();
        detail = body.detail ?? detail;
      } catch {
        // Ignorer si le corps n'est pas du JSON
      }
      throw new ApiError(response.status, detail, `Erreur API: ${detail}`);
    }

    return (await response.json()) as T;
  } catch (err) {
    if (err instanceof ApiError) {
      throw err;
    }
    const message = err instanceof Error ? err.message : "Erreur réseau inconnue";
    throw new ApiError(0, message, `Erreur de connexion au serveur: ${message}`);
  }
}

// ─── Endpoints ───────────────────────────────────────────────

export interface HealthResponse {
  status: string;
  version: string;
  mode: string;
  exchange_id: string;
  database: string;
  timestamp: string;
}

export const api = {
  /** Vérifier l'état de santé du backend */
  health: (): Promise<HealthResponse> => request<HealthResponse>("/api/health"),

  /** Endpoints du Scanner de Marché */
  scanner: {
    /** Liste paginée des actifs classés par score */
    list: (params?: ScannerQueryParams): Promise<PaginatedResponse<AssetMetrics>> => {
      const searchParams = new URLSearchParams();
      if (params?.page) searchParams.set("page", params.page.toString());
      if (params?.page_size) searchParams.set("page_size", params.page_size.toString());
      if (params?.search) searchParams.set("search", params.search);
      if (params?.min_score !== undefined) searchParams.set("min_score", params.min_score.toString());
      if (params?.is_eligible !== undefined) searchParams.set("is_eligible", params.is_eligible.toString());
      if (params?.recalculate) searchParams.set("recalculate", "true");

      const queryStr = searchParams.toString();
      const path = `/api/scanner/assets${queryStr ? `?${queryStr}` : ""}`;
      return request<PaginatedResponse<AssetMetrics>>(path);
    },

    /** Métriques détaillées d'un actif */
    getAsset: (symbol: string): Promise<AssetMetrics> => {
      const cleanSym = symbol.replace("/", "-");
      return request<AssetMetrics>(`/api/scanner/assets/${encodeURIComponent(cleanSym)}`);
    },

    /** Chandeliers OHLCV clôturés en cache */
    getOHLCV: (symbol: string, timeframe: string = "1d", limit: number = 100): Promise<OHLCVCandle[]> => {
      const cleanSym = symbol.replace("/", "-");
      return request<OHLCVCandle[]>(
        `/api/scanner/assets/${encodeURIComponent(cleanSym)}/ohlcv?timeframe=${timeframe}&limit=${limit}`
      );
    },

    /** Décomposition du score risque/rendement */
    getScoreBreakdown: (symbol: string): Promise<ScoreBreakdown> => {
      const cleanSym = symbol.replace("/", "-");
      return request<ScoreBreakdown>(`/api/scanner/assets/${encodeURIComponent(cleanSym)}/score-breakdown`);
    },
  },

  /** Endpoints du Portefeuille Fictif (Paper Trading) */
  portfolio: {
    /** Récupérer l'état complet du portefeuille */
    get: (): Promise<Portfolio> => request<Portfolio>("/api/portfolio"),

    /** Réinitialiser le portefeuille au capital spécifié */
    reset: (initialCapital: number = 10000.0): Promise<Portfolio> =>
      request<Portfolio>("/api/portfolio/reset", {
        method: "POST",
        body: JSON.stringify({ initial_capital: initialCapital }),
      }),

    /** Mettre à jour la configuration du portefeuille */
    updateConfig: (config: PortfolioConfig): Promise<Portfolio> =>
      request<Portfolio>("/api/portfolio/config", {
        method: "PUT",
        body: JSON.stringify({ config }),
      }),

    /** Lister les positions (actives par défaut) */
    listPositions: (includeClosed: boolean = false): Promise<Position[]> =>
      request<Position[]>(`/api/portfolio/positions?include_closed=${includeClosed}`),

    /** Déclencher une sélection et un rééquilibrage automatisé */
    rebalance: (): Promise<RebalanceResponse> =>
      request<RebalanceResponse>("/api/portfolio/rebalance", {
        method: "POST",
      }),

    /** Journal d'audit paginé des ordres simulés */
    listTrades: (params?: {
      page?: number;
      page_size?: number;
      symbol?: string;
    }): Promise<PaginatedResponse<Trade>> => {
      const searchParams = new URLSearchParams();
      if (params?.page) searchParams.set("page", params.page.toString());
      if (params?.page_size) searchParams.set("page_size", params.page_size.toString());
      if (params?.symbol) searchParams.set("symbol", params.symbol);

      const queryStr = searchParams.toString();
      const path = `/api/portfolio/trades${queryStr ? `?${queryStr}` : ""}`;
      return request<PaginatedResponse<Trade>>(path);
    },

    /** Historique des snapshots de valorisation */
    getHistory: (limit: number = 90): Promise<PortfolioSnapshot[]> =>
      request<PortfolioSnapshot[]>(`/api/portfolio/history?limit=${limit}`),
  },

  /** Endpoints du Moteur de Backtesting Historique */
  backtest: {
    /** Lancer une simulation historique (asynchrone) */
    run: (payload: BacktestRequest): Promise<BacktestStatusResponse> =>
      request<BacktestStatusResponse>("/api/backtest/run", {
        method: "POST",
        body: JSON.stringify(payload),
      }),

    /** Lister tous les runs de backtest */
    listRuns: (limit: number = 50): Promise<BacktestStatusResponse[]> =>
      request<BacktestStatusResponse[]>(`/api/backtest/runs?limit=${limit}`),

    /** Consulter le statut et la progression d'un run */
    getStatus: (runId: number): Promise<BacktestStatusResponse> =>
      request<BacktestStatusResponse>(`/api/backtest/runs/${runId}/status`),

    /** Obtenir le rapport détaillé d'un run */
    getReport: (runId: number): Promise<BacktestRunResponse> =>
      request<BacktestRunResponse>(`/api/backtest/runs/${runId}`),

    /** Annuler une simulation en cours */
    cancel: (runId: number): Promise<BacktestStatusResponse> =>
      request<BacktestStatusResponse>(`/api/backtest/runs/${runId}/cancel`, {
        method: "POST",
      }),

    /** Supprimer un run de backtest */
    delete: (runId: number): Promise<void> =>
      request<void>(`/api/backtest/runs/${runId}`, {
        method: "DELETE",
      }),
  },

  /** Mode Observation Pure (Étape 9) */
  observation: {
    /** Obtenir le statut et le cooldown */
    getStatus: (): Promise<ObservationStatusResponse> =>
      request<ObservationStatusResponse>("/api/observation/status"),

    /** Obtenir les signaux théoriques */
    getSignals: (): Promise<ObservationSignal[]> =>
      request<ObservationSignal[]>("/api/observation/signals"),

    /** Obtenir les décisions simulées */
    getDecisions: (): Promise<ObservationDecision[]> =>
      request<ObservationDecision[]>("/api/observation/decisions"),

    /** Déclencher un rafraîchissement manuel */
    refresh: (): Promise<{ status: string; message: string; signals_count: number; decisions_count: number; no_execution: boolean }> =>
      request<{ status: string; message: string; signals_count: number; decisions_count: number; no_execution: boolean }>("/api/observation/refresh", {
        method: "POST",
      }),

    /** Obtenir l'historique paginé d'observation */
    getHistory: (limit: number = 20, offset: number = 0): Promise<ObservationHistoryResponse> =>
      request<ObservationHistoryResponse>(`/api/observation/history?limit=${limit}&offset=${offset}`),
  },

  /** Strategy Lab & Comparaison des Stratégies Quantitatives (Étape 10) */
  strategies: {
    /** Liste des 9 variantes de stratégie disponibles */
    getVariants: (): Promise<StrategyVariantInfo[]> =>
      request<StrategyVariantInfo[]>("/api/strategies/variants"),

    /** Lancer l'évaluation comparative des stratégies */
    compare: (payload?: StrategyComparisonRequest): Promise<StrategyComparisonResponse> =>
      request<StrategyComparisonResponse>("/api/strategies/compare", {
        method: "POST",
        body: JSON.stringify(payload || {}),
      }),

    /** Récupérer une session d'évaluation archivée */
    getSession: (sessionId: number): Promise<StrategyComparisonSession> =>
      request<StrategyComparisonSession>(`/api/strategies/sessions/${sessionId}`),
  },

  /** Paper Trading Automatisé en Direct (Étape 11) */
  paperTrading: {
    /** Consulter l'état de la machine à états et les compteurs */
    getStatus: (): Promise<PaperStatusResponse> =>
      request<PaperStatusResponse>("/api/paper-trading/status"),

    /** Démarrer la boucle de simulation périodique (confirmation requise) */
    start: (payload: PaperStartRequest): Promise<PaperStatusResponse> =>
      request<PaperStatusResponse>("/api/paper-trading/start", {
        method: "POST",
        body: JSON.stringify(payload),
      }),

    /** Arrêter proprement la simulation périodique */
    stop: (): Promise<PaperStatusResponse> =>
      request<PaperStatusResponse>("/api/paper-trading/stop", {
        method: "POST",
      }),

    /** Déclencher l'Arrêt d'Urgence immédiat (Kill Switch) */
    emergencyStop: (): Promise<PaperStatusResponse> =>
      request<PaperStatusResponse>("/api/paper-trading/emergency-stop", {
        method: "POST",
      }),

    /** Exécuter un cycle unique manuel (confirmation requise) */
    runOnce: (payload: PaperRunOnceRequest): Promise<PaperRunOnceResponse> =>
      request<PaperRunOnceResponse>("/api/paper-trading/run-once", {
        method: "POST",
        body: JSON.stringify(payload),
      }),

    /** Consulter les journaux d'audit immuables (paginés) */
    getLogs: (limit = 20, offset = 0, status?: string): Promise<PaperLogsResponse> => {
      const params = new URLSearchParams({
        limit: String(limit),
        offset: String(offset),
      });
      if (status) {
        params.set("status", status);
      }
      return request<PaperLogsResponse>(`/api/paper-trading/logs?${params.toString()}`);
    },

    /** Détail complet d'un cycle par cycle_id */
    getLogByCycleId: (cycleId: string): Promise<PaperLogItem> =>
      request<PaperLogItem>(`/api/paper-trading/logs/${cycleId}`),
  },

  /** Requêtes génériques */
  get: <T>(path: string): Promise<T> => request<T>(path),
  post: <T>(path: string, body: unknown): Promise<T> =>
    request<T>(path, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  put: <T>(path: string, body: unknown): Promise<T> =>
    request<T>(path, {
      method: "PUT",
      body: JSON.stringify(body),
    }),
  delete: <T>(path: string): Promise<T> =>
    request<T>(path, {
      method: "DELETE",
    }),
};
