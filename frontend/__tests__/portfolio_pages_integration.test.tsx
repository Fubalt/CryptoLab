import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor, fireEvent } from "@testing-library/react";
import PortfolioPage from "@/app/portfolio/page";
import TradesPage from "@/app/portfolio/trades/page";
import PortfolioHistoryPage from "@/app/portfolio/history/page";
import { api, ApiError } from "@/lib/api";
import { Portfolio, PortfolioSnapshot, Trade } from "@/types/portfolio";

const mockPortfolio: Portfolio = {
  id: 1,
  name: "Portefeuille Virtuel",
  initial_capital: 10000.0,
  current_cash: 5000.0,
  positions_value: 5000.0,
  total_value: 10000.0,
  total_pnl: 0.0,
  total_pnl_pct: 0.0,
  is_active: true,
  config: {
    max_positions: 5,
    cash_reserve_pct: 0.10,
    max_weight_pct: 0.25,
    stop_loss_pct: 0.15,
    maker_fee_pct: 0.004,
    taker_fee_pct: 0.006,
    execution_fee_mode: "taker",
    min_score: 60.0,
    allow_low_confidence: false,
    rebalance_drift_pct: 0.05,
  },
  positions: [
    {
      id: 1,
      symbol: "ETH/USDT",
      quantity: 2.0,
      avg_entry_price: 2500.0,
      current_price: 2500.0,
      market_value: 5000.0,
      unrealized_pnl: 0.0,
      unrealized_pnl_pct: 0.0,
      is_closed: false,
      opened_at: "2026-08-19T10:00:00Z",
      closed_at: null,
    },
  ],
  created_at: "2026-08-19T10:00:00Z",
  updated_at: "2026-08-19T10:00:00Z",
};

describe("Portfolio Pages Integration", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("PortfolioPage fetches and displays portfolio data", async () => {
    vi.spyOn(api.portfolio, "get").mockResolvedValue(mockPortfolio);

    render(<PortfolioPage />);

    await waitFor(() => {
      expect(screen.getAllByText("ETH/USDT").length).toBeGreaterThan(0);
    });
  });

  it("PortfolioPage handles API error and retry", async () => {
    vi.spyOn(api.portfolio, "get")
      .mockRejectedValueOnce(new ApiError(500, "Erreur interne", "Erreur"))
      .mockResolvedValueOnce(mockPortfolio);

    render(<PortfolioPage />);

    await waitFor(() => {
      expect(screen.getByText("Erreur de chargement")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText(/Réessayer/i));

    await waitFor(() => {
      expect(screen.getAllByText("ETH/USDT").length).toBeGreaterThan(0);
    });
  });

  it("TradesPage fetches and displays paginated trade audit journal", async () => {
    const mockTrade: Trade = {
      id: 1,
      portfolio_id: 1,
      symbol: "LINK/USDT",
      side: "buy",
      quantity: 50.0,
      price_reference: 10.0,
      price: 10.02,
      fees_usdt: 3.0,
      slippage_usdt: 1.0,
      gross_amount_usdt: 501.0,
      net_cash_impact_usdt: -504.0,
      status: "simulated",
      reason: "signal_rebalance",
      metadata: null,
      executed_at: "2026-08-19T10:00:00Z",
    };

    vi.spyOn(api.portfolio, "listTrades").mockResolvedValue({
      items: [mockTrade],
      total: 1,
      page: 1,
      page_size: 20,
      total_pages: 1,
    });

    render(<TradesPage />);

    await waitFor(() => {
      expect(screen.getByText(/Journal d'Audit des Ordres Simulés/i)).toBeInTheDocument();
      expect(screen.getByText("LINK/USDT")).toBeInTheDocument();
      expect(screen.getByText("signal_rebalance")).toBeInTheDocument();
    });
  });

  it("PortfolioHistoryPage fetches and displays equity snapshots", async () => {
    const snapshots: PortfolioSnapshot[] = [
      {
        id: 1,
        snapshot_at: "2026-08-19T10:00:00Z",
        total_value: 10000.0,
        cash_value: 10000.0,
        positions_value: 0.0,
        realized_pnl: 0.0,
        unrealized_pnl: 0.0,
        positions_count: 0,
      },
    ];

    vi.spyOn(api.portfolio, "getHistory").mockResolvedValue(snapshots);

    render(<PortfolioHistoryPage />);

    await waitFor(() => {
      expect(screen.getByText(/Historique & Performance/i)).toBeInTheDocument();
      expect(screen.getByText("Instantanés :")).toBeInTheDocument();
    });
  });
});
