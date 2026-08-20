import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import ObservationPage from "@/app/observation/page";
import { api, ApiError } from "@/lib/api";
import {
  ObservationDecision,
  ObservationSignal,
  ObservationStatusResponse,
} from "@/types/observation";

// Mock API
vi.mock("@/lib/api", () => ({
  api: {
    observation: {
      getStatus: vi.fn(),
      getSignals: vi.fn(),
      getDecisions: vi.fn(),
      refresh: vi.fn(),
      getHistory: vi.fn(),
    },
  },
  ApiError: class ApiError extends Error {
    constructor(public status: number, public detail: string, message: string) {
      super(message);
    }
  },
}));

const mockStatus: ObservationStatusResponse = {
  mode: "OBSERVATION_PURE",
  is_refreshing: false,
  cooldown_seconds: 15,
  retry_after_seconds: 0,
  last_refresh_at_utc: "2026-08-20T12:00:00Z",
  markets_analyzed_count: 20,
  universe_mode: "survivor_only",
  survivorship_warning: "Univers survivor_only",
  disclaimer: "Aucune recommandation financière.",
};

const mockSignals: ObservationSignal[] = [
  {
    symbol: "BTC/USDT",
    last_price: 65000.0,
    timestamp_utc: "2026-08-20T12:00:00Z",
    score: 82.5,
    score_confidence: "high",
    warning_message: null,
    return_7d: 0.05,
    return_30d: 0.15,
    volatility: 0.4,
    max_drawdown: 0.12,
    sharpe: 1.45,
    sortino: 2.1,
    btc_correlation: 1.0,
    data_quality: 1.0,
    candles_used: 180,
  },
];

const mockDecisions: ObservationDecision[] = [
  {
    symbol: "BTC/USDT",
    action: "BUY_SIGNAL",
    current_weight_pct: 0.0,
    target_weight_pct: 25.0,
    drift_pct: 25.0,
    estimated_trade_amount_usdt: 2500.0,
    estimated_fees_usdt: 15.0,
    estimated_slippage_usdt: 5.0,
    reason: "Score élevé (82.5) et sous-pondéré",
    confidence: "high",
    generated_at_utc: "2026-08-20T12:00:00Z",
    no_execution: true,
    disclaimer: "Signal théorique non exécuté — aucune recommandation financière.",
  },
];

describe("Observation Page Integration", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("Charge et affiche la page /observation avec les données initiales", async () => {
    vi.mocked(api.observation.getStatus).mockResolvedValueOnce(mockStatus);
    vi.mocked(api.observation.getSignals).mockResolvedValueOnce(mockSignals);
    vi.mocked(api.observation.getDecisions).mockResolvedValueOnce(mockDecisions);

    render(<ObservationPage />);
    expect(screen.getByText(/Connexion aux flux de marché publics/i)).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText(/Radar de Marché & Signaux Théoriques/i)).toBeInTheDocument();
      expect(screen.getAllByText("BTC/USDT").length).toBeGreaterThan(0);
      expect(screen.getByText(/BUY_SIGNAL/i)).toBeInTheDocument();
    });
  });

  it("Gère le rafraîchissement avec succès", async () => {
    vi.mocked(api.observation.getStatus).mockResolvedValue(mockStatus);
    vi.mocked(api.observation.getSignals).mockResolvedValue(mockSignals);
    vi.mocked(api.observation.getDecisions).mockResolvedValue(mockDecisions);
    vi.mocked(api.observation.refresh).mockResolvedValueOnce({
      status: "success",
      message: "Actualisé",
      signals_count: 1,
      decisions_count: 1,
      no_execution: true,
    });

    render(<ObservationPage />);
    await waitFor(() => {
      expect(screen.getByText(/Radar de Marché & Signaux Théoriques/i)).toBeInTheDocument();
    });

    const refreshBtn = screen.getByRole("button", { name: /Rafraîchir les données de marché/i });
    fireEvent.click(refreshBtn);

    await waitFor(() => {
      expect(api.observation.refresh).toHaveBeenCalledTimes(1);
    });
  });

  it("Gère l'erreur 429 de cooldown serveur", async () => {
    vi.mocked(api.observation.getStatus).mockResolvedValue(mockStatus);
    vi.mocked(api.observation.getSignals).mockResolvedValue(mockSignals);
    vi.mocked(api.observation.getDecisions).mockResolvedValue(mockDecisions);
    vi.mocked(api.observation.refresh).mockRejectedValueOnce(
      new ApiError(429, JSON.stringify({ retry_after_seconds: 12 }), "Too Many Requests")
    );

    render(<ObservationPage />);
    await waitFor(() => {
      expect(screen.getByText(/Radar de Marché & Signaux Théoriques/i)).toBeInTheDocument();
    });

    const refreshBtn = screen.getByRole("button", { name: /Rafraîchir les données de marché/i });
    fireEvent.click(refreshBtn);

    await waitFor(() => {
      expect(screen.getByText(/Cooldown actif : veuillez patienter 12 secondes/i)).toBeInTheDocument();
    });
  });
});
