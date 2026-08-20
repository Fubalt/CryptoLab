import { render, screen, fireEvent } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import React from "react";
import { PaperStatusBanner } from "@/components/paper/PaperStatusBanner";
import { PaperControlPanel } from "@/components/paper/PaperControlPanel";
import { PaperMetricsCards } from "@/components/paper/PaperMetricsCards";
import { PaperLogsTable } from "@/components/paper/PaperLogsTable";
import { PaperStatusResponse, PaperLogItem } from "@/types/paperTrading";
import { Portfolio } from "@/types/portfolio";

const mockStatusStopped: PaperStatusResponse = {
  mode: "PAPER_TRADING_STRICT_SIMULATION",
  state: "stopped",
  strategy_id: "baseline_momentum",
  portfolio_id: 1,
  interval_hours: 24,
  last_cycle_at_utc: null,
  last_cycle_status: null,
  last_candle_timestamp: null,
  next_cycle_estimated_utc: null,
  success_count: 0,
  skipped_count: 0,
  degraded_count: 0,
  error_count: 0,
  is_emergency_stopped: false,
  lock_active: false,
};

const mockStatusRunning: PaperStatusResponse = {
  ...mockStatusStopped,
  state: "running",
  last_cycle_at_utc: "2024-02-04T00:00:00Z",
  last_candle_timestamp: "2024-02-03",
  next_cycle_estimated_utc: "2024-02-05T00:00:00Z",
  success_count: 3,
};

const mockPortfolio: Portfolio = {
  id: 1,
  name: "Portefeuille Virtuel",
  initial_capital: 10000,
  current_cash: 9500,
  positions_value: 750,
  total_value: 10250,
  total_pnl: 250,
  total_pnl_pct: 2.5,
  is_active: true,
  config: {
    max_positions: 5,
    cash_reserve_pct: 0.1,
    max_weight_pct: 0.25,
    stop_loss_pct: 0.08,
    maker_fee_pct: 0.001,
    taker_fee_pct: 0.002,
    execution_fee_mode: "taker",
    min_score: 50,
    allow_low_confidence: false,
    rebalance_drift_pct: 0.05,
  },
  positions: [],
  created_at: "2024-01-01T00:00:00Z",
  updated_at: "2024-02-04T00:00:00Z",
};

const mockLogs: PaperLogItem[] = [
  {
    id: 1,
    cycle_id: "cycle_12345",
    portfolio_id: 1,
    strategy_id: "baseline_momentum",
    cycle_type: "scheduled",
    candle_timestamp: "2024-02-03",
    signal_timestamp: "2024-02-03",
    execution_timestamp: "2024-02-04",
    started_at: "2024-02-04T00:00:00Z",
    completed_at: "2024-02-04T00:00:01Z",
    status: "success",
    skip_reason: null,
    data_source: "coinbase_public_rest",
    candle_count: 35,
    orders_simulated_count: 2,
    fees_usdt: 1.25,
    slippage_usdt: 0.5,
    cash_before: 10000,
    cash_after: 9500,
    portfolio_value_before: 10000,
    portfolio_value_after: 10250,
    error_code: null,
    error_message: null,
    metadata_json: JSON.stringify({ note: "test" }),
    created_at: "2024-02-04T00:00:01Z",
  },
];

describe("Composants Paper Trading (Phase 3B)", () => {
  it("affiche la bannière avec le message de simulation fictive permanente", () => {
    render(<PaperStatusBanner status={mockStatusStopped} />);
    expect(
      screen.getByText(/SIMULATION FICTIVE — AUCUN ORDRE RÉEL/i)
    ).toBeInTheDocument();
    expect(screen.getByTestId("paper-state-label")).toHaveTextContent("ARRÊTÉ");
  });

  it("affiche l'état EN COURS D'EXÉCUTION correctement", () => {
    render(<PaperStatusBanner status={mockStatusRunning} />);
    expect(screen.getByTestId("paper-state-label")).toHaveTextContent(
      "EN COURS D'EXÉCUTION"
    );
    expect(screen.getByText("2024-02-03")).toBeInTheDocument();
  });

  it("ouvre la modal de confirmation lors du clic sur Démarrer", () => {
    const onStart = vi.fn().mockResolvedValue(undefined);
    render(
      <PaperControlPanel
        status={mockStatusStopped}
        onStart={onStart}
        onStop={vi.fn()}
        onEmergencyStop={vi.fn()}
        onRunOnce={vi.fn()}
      />
    );

    const startBtn = screen.getByTestId("start-simulation-btn");
    fireEvent.click(startBtn);

    expect(screen.getByTestId("paper-confirmation-modal")).toBeInTheDocument();
    expect(
      screen.getByText(/Démarrer la Simulation Automatisée en Direct/i)
    ).toBeInTheDocument();
  });

  it("ouvre la modal de confirmation pour Run-Once", () => {
    render(
      <PaperControlPanel
        status={mockStatusStopped}
        onStart={vi.fn()}
        onStop={vi.fn()}
        onEmergencyStop={vi.fn()}
        onRunOnce={vi.fn()}
      />
    );

    const runOnceBtn = screen.getByTestId("run-once-btn");
    fireEvent.click(runOnceBtn);

    expect(
      screen.getByText(/Exécuter un Cycle Fictif Unique \(Run-Once\)/i)
    ).toBeInTheDocument();
  });

  it("le bouton Arrêt d'Urgence est prioritaire et cliquable même quand isLoading === true", () => {
    const onEmergencyStop = vi.fn().mockResolvedValue(undefined);
    render(
      <PaperControlPanel
        status={mockStatusRunning}
        isLoading={true}
        onStart={vi.fn()}
        onStop={vi.fn()}
        onEmergencyStop={onEmergencyStop}
        onRunOnce={vi.fn()}
      />
    );

    const emergencyBtn = screen.getByTestId("emergency-stop-btn");
    expect(emergencyBtn).toBeInTheDocument();
    expect(emergencyBtn).not.toBeDisabled();

    // Clic pour ouvrir la confirmation d'arrêt d'urgence pendant une transition/chargement
    fireEvent.click(emergencyBtn);
    expect(
      screen.getByText(/DÉCLENCHER L'ARRÊT D'URGENCE \(KILL SWITCH\)/i)
    ).toBeInTheDocument();
  });

  it("affiche les métriques simulées quand le portefeuille est chargé", () => {
    render(<PaperMetricsCards portfolio={mockPortfolio} status={mockStatusRunning} />);
    expect(screen.getByText(/Valeur Totale Simulée/i)).toBeInTheDocument();
    expect(screen.getByText(/Solde Cash Fictif/i)).toBeInTheDocument();
    expect(screen.getByText(/P&L Théorique Total/i)).toBeInTheDocument();
    expect(screen.getByTestId("metric-pnl")).toHaveTextContent("+250,00");
  });

  it("n'affiche aucune valeur financière fictive (pas de 10 000) quand portfolio === null", () => {
    render(<PaperMetricsCards portfolio={null} status={mockStatusStopped} />);
    expect(screen.getByTestId("metric-total-value")).toHaveTextContent("—");
    expect(screen.getByTestId("metric-cash")).toHaveTextContent("—");
    expect(screen.getByTestId("metric-pnl")).toHaveTextContent("—");
    expect(screen.queryByText(/10 000/)).not.toBeInTheDocument();
  });

  it("affiche les logs en lecture seule avec le bouton détails", () => {
    render(
      <PaperLogsTable
        logs={mockLogs}
        total={1}
        limit={15}
        offset={0}
        onPageChange={vi.fn()}
      />
    );

    expect(screen.getByTestId("paper-logs-table")).toBeInTheDocument();
    expect(screen.getByText("Succès")).toBeInTheDocument();
    expect(screen.getByText("2024-02-03")).toBeInTheDocument();

    const detailBtn = screen.getByText("Détails");
    fireEvent.click(detailBtn);
    expect(screen.getByTestId("paper-cycle-detail-modal")).toBeInTheDocument();
  });
});
