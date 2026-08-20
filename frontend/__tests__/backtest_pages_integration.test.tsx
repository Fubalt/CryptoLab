import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import BacktestPage from "@/app/backtest/page";
import BacktestRunsPage from "@/app/backtest/runs/page";
import BacktestDetailPage from "@/app/backtest/runs/[id]/page";
import { api, ApiError } from "@/lib/api";
import { BacktestRunResponse, BacktestStatusResponse } from "@/types/backtest";

// Mock next/navigation
const mockPush = vi.fn();
vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: mockPush,
  }),
  useParams: () => ({
    id: "1",
  }),
}));

// Mock API
vi.mock("@/lib/api", () => ({
  api: {
    backtest: {
      run: vi.fn(),
      listRuns: vi.fn(),
      getStatus: vi.fn(),
      getReport: vi.fn(),
      cancel: vi.fn(),
      delete: vi.fn(),
    },
  },
  ApiError: class ApiError extends Error {
    constructor(public status: number, public detail: string, message: string) {
      super(message);
    }
  },
}));

const mockFullReport: BacktestRunResponse = {
  id: 1,
  name: "Run Test Intégration",
  start_date: "2026-02-22",
  end_date: "2026-08-19",
  initial_capital: 10000.0,
  status: "completed",
  progress_pct: 100.0,
  universe_mode: "survivor_only",
  survivorship_warning: "Biais du survivant",
  warmup_days: 30,
  universe_size: 20,
  assets_with_data: 20,
  rebalance_frequency: "monthly",
  config: {
    max_positions: 5,
    cash_reserve_pct: 0.1,
    max_weight_pct: 0.25,
    stop_loss_pct: 0.15,
    maker_fee_pct: 0.004,
    taker_fee_pct: 0.006,
    execution_fee_mode: "taker",
    min_score: 40.0,
    allow_low_confidence: true,
    rebalance_drift_pct: 0.05,
    rebalance_interval_days: 30,
  },
  train_split_pct: 0.6,
  val_split_pct: 0.2,
  test_split_pct: 0.2,
  started_at: "2026-08-20T10:00:00Z",
  completed_at: "2026-08-20T10:02:00Z",
  error_message: null,
  metrics: {
    total_return: -0.0485,
    net_return: -0.0485,
    gross_return: -0.0095,
    cagr: -0.0964,
    gross_cagr: -0.0193,
    cost_drag_usdt: 554.85,
    cost_drag_pct: 0.0555,
    total_fees_pct: 0.0376,
    total_slippage_pct: 0.0179,
    volatility_ann: 0.4012,
    sharpe: -0.24,
    sortino: -0.38,
    calmar: -0.34,
    max_drawdown: 0.2814,
    max_drawdown_duration_days: 42,
    win_rate: 0.25,
    profit_factor: 0.52,
    trade_count: 36,
    total_fees_usdt: 376.09,
    total_slippage_usdt: 178.76,
    turnover_annual: 13.5,
    benchmark_btc_return: 0.0757,
    benchmark_btc_cagr: 0.1593,
    benchmark_btc_sharpe: 0.28,
    benchmark_btc_max_drawdown: 0.2412,
    benchmark_equal_weight_return: -0.2106,
    benchmark_equal_weight_cagr: -0.3816,
    benchmark_equal_weight_sharpe: -0.84,
    benchmark_equal_weight_max_drawdown: 0.354,
    alpha_btc: -0.12,
    beta_btc: 0.85,
  },
  experimental_conclusion: {
    outperformed_btc: false,
    profitable_net: false,
    profitable_gross: false,
    total_friction_cost_usdt: 554.85,
    confidence_level: "limited_survivor_only",
    summary_text: "Synthèse de test.",
    sample_period_warning: "Attention pas de prédiction.",
  },
  limitations: ["Limitation 1"],
  equity_curve: [
    {
      date: "2026-02-22",
      total_value: 10000.0,
      cash_value: 10000.0,
      positions_value: 0.0,
      daily_return: 0.0,
      drawdown_pct: 0.0,
      benchmark_btc_value: 10000.0,
      benchmark_equal_weight_value: 10000.0,
    },
  ],
  trades: [],
  split_metrics: null,
};

describe("Backtest Pages Integration", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("/backtest affiche le formulaire et gère le lancement avec 409", async () => {
    vi.mocked(api.backtest.run).mockRejectedValueOnce(
      new ApiError(409, "Run en cours", "Conflict")
    );

    render(<BacktestPage />);
    expect(screen.getByText(/Moteur de Backtesting Historique/i)).toBeInTheDocument();

    const submitBtn = screen.getByRole("button", { name: /Lancer le Backtest Historique/i });
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(api.backtest.run).toHaveBeenCalledTimes(1);
    });
  });

  it("/backtest/runs affiche la liste des simulations et gère la vue", async () => {
    const mockList: BacktestStatusResponse[] = [
      {
        run_id: 1,
        name: "Simulation Multi-Actifs",
        status: "completed",
        progress_pct: 100.0,
        current_simulated_date: "2026-08-19",
        universe_mode: "survivor_only",
        survivorship_warning: "Warning",
        started_at: "2026-08-20T10:00:00Z",
        completed_at: "2026-08-20T10:02:00Z",
        error_message: null,
      },
    ];
    vi.mocked(api.backtest.listRuns).mockResolvedValueOnce(mockList);

    render(<BacktestRunsPage />);
    expect(screen.getByText(/Chargement des simulations/i)).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText("Simulation Multi-Actifs")).toBeInTheDocument();
    });
  });

  it("/backtest/runs/[id] affiche le rapport complet", async () => {
    vi.mocked(api.backtest.getReport).mockResolvedValueOnce(mockFullReport);

    render(<BacktestDetailPage />);
    expect(screen.getByText(/Génération du rapport d'analyse/i)).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText(/Rapport de Backtest #1/i)).toBeInTheDocument();
      expect(screen.getByText(/Conclusion Expérimentale/i)).toBeInTheDocument();
      expect(screen.getByText(/Rendement Net/i)).toBeInTheDocument();
    });
  });
});
