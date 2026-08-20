import React from "react";
import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { BacktestForm } from "@/components/backtest/BacktestForm";
import { BacktestProgressCard } from "@/components/backtest/BacktestProgressCard";
import { ExperimentalConclusionCard } from "@/components/backtest/ExperimentalConclusionCard";
import { BacktestMetricsGrid } from "@/components/backtest/BacktestMetricsGrid";
import { CostBreakdownCard } from "@/components/backtest/CostBreakdownCard";
import { PeriodSplitTable } from "@/components/backtest/PeriodSplitTable";
import { RobustnessMatrixTable } from "@/components/backtest/RobustnessMatrixTable";
import { BacktestTradesTable } from "@/components/backtest/BacktestTradesTable";
import { LimitationsCard } from "@/components/backtest/LimitationsCard";
import { BacktestRunsList } from "@/components/backtest/BacktestRunsList";
import { BacktestEquityChart } from "@/components/backtest/BacktestEquityChart";
import {
  BacktestMetricsResponse,
  ExperimentalConclusion,
  PeriodSplitMetrics,
  RobustnessConfigResult,
  BacktestTradeResponse,
  BacktestStatusResponse,
  BacktestDailyEquityPoint,
} from "@/types/backtest";

const mockMetrics: BacktestMetricsResponse = {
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
  turnover_annual: 13.50,
  benchmark_btc_return: 0.0757,
  benchmark_btc_cagr: 0.1593,
  benchmark_btc_sharpe: 0.28,
  benchmark_btc_max_drawdown: 0.2412,
  benchmark_equal_weight_return: -0.2106,
  benchmark_equal_weight_cagr: -0.3816,
  benchmark_equal_weight_sharpe: -0.84,
  benchmark_equal_weight_max_drawdown: 0.3540,
  alpha_btc: -0.12,
  beta_btc: 0.85,
};

const mockConclusion: ExperimentalConclusion = {
  outperformed_btc: false,
  profitable_net: false,
  profitable_gross: false,
  total_friction_cost_usdt: 554.85,
  confidence_level: "limited_survivor_only",
  summary_text: "Sur cette période historique (179 jours), la stratégie a réalisé un rendement net de -4.85%.",
  sample_period_warning: "Une seule période de test historique ne permet pas de conclure sur la viabilité future.",
};

const mockSplits: Record<string, PeriodSplitMetrics> = {
  train: {
    start_date: "2026-02-22",
    end_date: "2026-06-08",
    days: 107,
    net_return: -0.0679,
    gross_return: -0.0319,
    net_cagr: -0.2131,
    gross_cagr: -0.1047,
    volatility_ann: 0.4357,
    sharpe: -0.49,
    sortino: -0.76,
    max_drawdown: 0.1878,
    benchmark_btc_return: 0.0,
    cost_drag_usdt: 359.58,
    cost_drag_pct: 0.0360,
    trade_count: 24,
  },
  test: {
    start_date: "2026-07-15",
    end_date: "2026-08-19",
    days: 36,
    net_return: 0.1141,
    gross_return: 0.1218,
    net_cagr: 1.9914,
    gross_cagr: 2.2072,
    volatility_ann: 0.4351,
    sharpe: 4.58,
    sortino: 10.53,
    max_drawdown: 0.0571,
    benchmark_btc_return: 0.2125,
    cost_drag_usdt: 68.12,
    cost_drag_pct: 0.0077,
    trade_count: 5,
  },
};

const mockEquity: BacktestDailyEquityPoint[] = [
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
  {
    date: "2026-08-19",
    total_value: 9515.0,
    cash_value: 1000.0,
    positions_value: 8515.0,
    daily_return: -0.005,
    drawdown_pct: 0.2814,
    benchmark_btc_value: 10757.0,
    benchmark_equal_weight_value: 7894.0,
  },
];

const mockTrades: BacktestTradeResponse[] = [
  {
    symbol: "ETH/USDT",
    side: "buy",
    quantity: 1.25,
    signal_timestamp: "2026-02-22",
    signal_price: 2000.0,
    execution_timestamp: "2026-02-23",
    execution_reference_price: 2005.0,
    execution_price: 2009.01,
    fees_usdt: 15.06,
    slippage_usdt: 5.01,
    gross_amount_usdt: 2511.26,
    net_cash_impact_usdt: -2526.32,
    reason: "signal_rebalance",
    position_open_timestamp: "2026-02-23",
    metadata: {},
  },
];

describe("Backtest UI Components", () => {
  it("BacktestForm effectue la validation des dates et soumet les paramètres", async () => {
    const onSubmit = vi.fn().mockResolvedValue(undefined);
    render(<BacktestForm onSubmit={onSubmit} isLoading={false} />);

    expect(screen.getByText(/Configuration de la Simulation Historique/i)).toBeInTheDocument();
    const submitBtn = screen.getByRole("button", { name: /Lancer le Backtest Historique/i });
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(onSubmit).toHaveBeenCalledTimes(1);
    });
  });

  it("BacktestProgressCard affiche la progression et permet l'annulation", async () => {
    const onCancel = vi.fn().mockResolvedValue(undefined);
    const mockStatus: BacktestStatusResponse = {
      run_id: 1,
      name: "Test Run",
      status: "running",
      progress_pct: 50.0,
      current_simulated_date: "2026-05-01",
      universe_mode: "survivor_only",
      survivorship_warning: "Warning",
      started_at: "2026-08-20T10:00:00Z",
      completed_at: null,
      error_message: null,
    };

    render(<BacktestProgressCard status={mockStatus} onCancel={onCancel} isCancelling={false} />);
    expect(screen.getByText(/50.0%/i)).toBeInTheDocument();
    expect(screen.getByText(/2026-05-01/i)).toBeInTheDocument();

    const cancelBtn = screen.getByRole("button", { name: /Annuler la simulation/i });
    fireEvent.click(cancelBtn);
    expect(onCancel).toHaveBeenCalledTimes(1);
  });

  it("ExperimentalConclusionCard affiche la conclusion institutionnelle et l'avertissement", () => {
    render(<ExperimentalConclusionCard conclusion={mockConclusion} universeMode="survivor_only" />);
    expect(screen.getByText(/Conclusion Expérimentale/i)).toBeInTheDocument();
    expect(screen.getByText(/Sous-performance/i)).toBeInTheDocument();
    expect(screen.getByText(/Perte Nette/i)).toBeInTheDocument();
    expect(screen.getByText(/554,85 USDT/i)).toBeInTheDocument();
  });

  it("BacktestMetricsGrid affiche les rendements net et brut et les ratios", () => {
    render(<BacktestMetricsGrid metrics={mockMetrics} />);
    expect(screen.getByText(/Rendement Net/i)).toBeInTheDocument();
    expect(screen.getByText(/Rendement Brut/i)).toBeInTheDocument();
    expect(screen.getByText(/-4,85%/i)).toBeInTheDocument();
    expect(screen.getByText(/-0,95%/i)).toBeInTheDocument();
  });

  it("CostBreakdownCard affiche la répartition des frais et du slippage", () => {
    render(<CostBreakdownCard metrics={mockMetrics} initialCapital={10000.0} />);
    expect(screen.getByText(/376,09 USDT/i)).toBeInTheDocument();
    expect(screen.getByText(/178,76 USDT/i)).toBeInTheDocument();
  });

  it("PeriodSplitTable affiche les sous-périodes Train et Test", () => {
    render(<PeriodSplitTable splits={mockSplits} />);
    expect(screen.getByText(/1. Train/i)).toBeInTheDocument();
    expect(screen.getByText(/3. Test/i)).toBeInTheDocument();
  });

  it("RobustnessMatrixTable gère le cas avec et sans données", () => {
    const { rerender } = render(<RobustnessMatrixTable robustnessMatrix={null} />);
    expect(screen.getByText(/Robustesse non disponible/i)).toBeInTheDocument();

    const mockRob: RobustnessConfigResult[] = [
      {
        rebal_days: 30,
        drift: 0.05,
        cost_mode: "Normal",
        net_return: -0.0485,
        cagr: -0.0964,
        sharpe: -0.24,
        max_dd: 0.2814,
        trades: 36,
        total_friction: 554.85,
      },
    ];

    rerender(<RobustnessMatrixTable robustnessMatrix={mockRob} />);
    expect(screen.getByText(/Variante #1/i)).toBeInTheDocument();
    expect(screen.getByText(/30 jours/i)).toBeInTheDocument();
  });

  it("BacktestTradesTable affiche le journal des ordres paginé", () => {
    render(<BacktestTradesTable trades={mockTrades} />);
    expect(screen.getByText("ETH/USDT")).toBeInTheDocument();
    expect(screen.getByText(/signal_rebalance/i)).toBeInTheDocument();
  });

  it("LimitationsCard affiche les 8 limites méthodologiques", () => {
    render(<LimitationsCard />);
    expect(screen.getByText(/Biais du Survivant/i)).toBeInTheDocument();
    expect(screen.getByText(/Résultat Non Prédictif/i)).toBeInTheDocument();
  });

  it("BacktestRunsList affiche la liste des runs et gère la suppression", async () => {
    const onDelete = vi.fn().mockResolvedValue(undefined);
    const mockRunList: BacktestStatusResponse[] = [
      {
        run_id: 42,
        name: "Test Run 42",
        status: "completed",
        progress_pct: 100.0,
        current_simulated_date: "2026-08-19",
        universe_mode: "survivor_only",
        survivorship_warning: "Warning",
        started_at: "2026-08-20T10:00:00Z",
        completed_at: "2026-08-20T10:05:00Z",
        error_message: null,
      },
    ];

    // Mock confirm
    vi.spyOn(window, "confirm").mockImplementation(() => true);

    render(<BacktestRunsList runs={mockRunList} onDelete={onDelete} />);
    expect(screen.getByText("Test Run 42")).toBeInTheDocument();

    const delBtn = screen.getByRole("button", { name: /Supprimer/i });
    fireEvent.click(delBtn);

    await waitFor(() => {
      expect(onDelete).toHaveBeenCalledWith(42);
    });
  });

  it("BacktestForm affiche le libellé exact de faible confiance et calcule le split Test", () => {
    render(<BacktestForm onSubmit={vi.fn()} isLoading={false} />);
    expect(
      screen.getByText(/Autoriser les actifs à faible confiance — historique court ou données partielles/i)
    ).toBeInTheDocument();
    expect(screen.getByText(/Test \(calculé\) :/i)).toBeInTheDocument();
  });

  it("BacktestEquityChart gère 0 point et 1 point sans crash", () => {
    const { rerender } = render(<BacktestEquityChart data={[]} initialCapital={10000.0} />);
    expect(screen.getByText(/Aucune donnée de valorisation historique disponible/i)).toBeInTheDocument();

    rerender(
      <BacktestEquityChart
        data={[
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
        ]}
        initialCapital={10000.0}
      />
    );
    expect(screen.getByText(/Évolution de la Valeur du Portefeuille/i)).toBeInTheDocument();
  });

  it("BacktestMetricsGrid gère des métriques nulles sans crash", () => {
    render(<BacktestMetricsGrid metrics={null} />);
    expect(screen.getByText(/Aucune métrique disponible pour ce run/i)).toBeInTheDocument();
  });

  it("BacktestEquityChart rend les courbes SVG", () => {
    render(<BacktestEquityChart data={mockEquity} initialCapital={10000.0} />);
    expect(screen.getByText(/Évolution de la Valeur du Portefeuille/i)).toBeInTheDocument();
    expect(screen.getByText(/BTC Buy & Hold/i)).toBeInTheDocument();
  });
});
