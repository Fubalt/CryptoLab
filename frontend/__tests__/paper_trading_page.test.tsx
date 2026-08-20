import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import React from "react";
import PaperTradingPage from "@/app/paper-trading/page";
import { api, ApiError } from "@/lib/api";
import { PaperStatusResponse, PaperLogsResponse } from "@/types/paperTrading";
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

const mockPortfolio: Portfolio = {
  id: 1,
  name: "Portefeuille Virtuel",
  initial_capital: 10000,
  current_cash: 10000,
  positions_value: 0,
  total_value: 10000,
  total_pnl: 0,
  total_pnl_pct: 0,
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
  updated_at: "2024-01-01T00:00:00Z",
};

const mockLogs: PaperLogsResponse = {
  items: [],
  total: 0,
  limit: 15,
  offset: 0,
};

describe("Page Paper Trading Intégration (Phase 3B)", () => {
  beforeEach(() => {
    vi.spyOn(api.paperTrading, "getStatus").mockResolvedValue(mockStatusStopped);
    vi.spyOn(api.paperTrading, "start").mockResolvedValue({
      ...mockStatusStopped,
      state: "running",
    });
    vi.spyOn(api.paperTrading, "stop").mockResolvedValue(mockStatusStopped);
    vi.spyOn(api.paperTrading, "emergencyStop").mockResolvedValue({
      ...mockStatusStopped,
      state: "emergency_stopped",
      is_emergency_stopped: true,
    });
    vi.spyOn(api.paperTrading, "runOnce").mockResolvedValue({
      cycle_id: "cycle_test",
      status: "success",
      executed: true,
      portfolio_modified: true,
      orders_simulated_count: 2,
      cash_before: 10000,
      cash_after: 9000,
      portfolio_value_before: 10000,
      portfolio_value_after: 10100,
      fees_usdt: 1.0,
      slippage_usdt: 0.2,
      message: "Cycle simulé avec succès",
    });
    vi.spyOn(api.portfolio, "get").mockResolvedValue(mockPortfolio);
    vi.spyOn(api.paperTrading, "getLogs").mockResolvedValue(mockLogs);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("s'affiche initialement dans l'état ARRÊTÉ sans modifier le portefeuille", async () => {
    render(<PaperTradingPage />);

    expect(await screen.findByTestId("paper-state-label")).toHaveTextContent("ARRÊTÉ");
    expect(screen.getByTestId("metric-cash")).toHaveTextContent("10 000,00");
    expect(api.paperTrading.start).not.toHaveBeenCalled();
    expect(api.paperTrading.runOnce).not.toHaveBeenCalled();
  });

  it("exécute Start après confirmation explicite", async () => {
    render(<PaperTradingPage />);

    const startBtn = await screen.findByTestId("start-simulation-btn");
    fireEvent.click(startBtn);

    const confirmBtn = screen.getByTestId("modal-confirm-btn");
    fireEvent.click(confirmBtn);

    await waitFor(() => {
      expect(api.paperTrading.start).toHaveBeenCalledWith({
        confirmation: true,
        strategy_id: "baseline_momentum",
        interval_hours: 24,
      });
    });
  });

  it("exécute Run-Once après confirmation explicite", async () => {
    render(<PaperTradingPage />);

    const runOnceBtn = await screen.findByTestId("run-once-btn");
    fireEvent.click(runOnceBtn);

    const confirmBtn = screen.getByTestId("modal-confirm-btn");
    fireEvent.click(confirmBtn);

    await waitFor(() => {
      expect(api.paperTrading.runOnce).toHaveBeenCalledWith({
        confirmation: true,
        strategy_id: "baseline_momentum",
      });
    });
  });

  it("gère l'erreur HTTP 409 et l'affiche à l'utilisateur", async () => {
    vi.spyOn(api.paperTrading, "start").mockRejectedValue(
      new ApiError(409, "Action impossible : le système est en ARRÊT D'URGENCE.", "Erreur 409")
    );

    render(<PaperTradingPage />);

    const startBtn = await screen.findByTestId("start-simulation-btn");
    fireEvent.click(startBtn);

    const confirmBtn = screen.getByTestId("modal-confirm-btn");
    fireEvent.click(confirmBtn);

    expect(await screen.findByTestId("paper-error-alert")).toHaveTextContent(
      "Action impossible : le système est en ARRÊT D'URGENCE."
    );
  });

  it("le polling s'arrête au démontage du composant", async () => {
    const clearIntervalSpy = vi.spyOn(window, "clearInterval");
    vi.spyOn(api.paperTrading, "getStatus").mockResolvedValue({
      ...mockStatusStopped,
      state: "running",
    });

    const { unmount } = render(<PaperTradingPage />);
    await waitFor(() => {
      expect(screen.getByTestId("paper-state-label")).toHaveTextContent("EN COURS D'EXÉCUTION");
    });

    unmount();
    expect(clearIntervalSpy).toHaveBeenCalled();
  });
});
