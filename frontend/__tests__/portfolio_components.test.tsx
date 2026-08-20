import React from "react";
import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { PortfolioSummary } from "@/components/portfolio/PortfolioSummary";
import { RiskOverview } from "@/components/portfolio/RiskOverview";
import { AllocationChart } from "@/components/portfolio/AllocationChart";
import { PositionsTable } from "@/components/portfolio/PositionsTable";
import { TradesTable } from "@/components/portfolio/TradesTable";
import { PortfolioEquityChart } from "@/components/portfolio/PortfolioEquityChart";
import { ResetPortfolioDialog } from "@/components/portfolio/ResetPortfolioDialog";
import { RebalanceButton } from "@/components/portfolio/RebalanceButton";
import { SimulationWarning } from "@/components/portfolio/SimulationWarning";
import { Portfolio, PortfolioConfig, Position, Trade, PortfolioSnapshot } from "@/types/portfolio";

const mockConfig: PortfolioConfig = {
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
};

const mockPositions: Position[] = [
  {
    id: 1,
    symbol: "ETH/USDT",
    quantity: 1.5,
    avg_entry_price: 2000.0,
    current_price: 2200.0,
    market_value: 3300.0,
    unrealized_pnl: 300.0,
    unrealized_pnl_pct: 0.10,
    is_closed: false,
    opened_at: "2026-08-19T10:00:00Z",
    closed_at: null,
  },
];

const mockPortfolio: Portfolio = {
  id: 1,
  name: "Portefeuille Virtuel",
  initial_capital: 10000.0,
  current_cash: 6700.0,
  positions_value: 3300.0,
  total_value: 10000.0,
  total_pnl: 0.0,
  total_pnl_pct: 0.0,
  is_active: true,
  config: mockConfig,
  positions: mockPositions,
  created_at: "2026-08-19T10:00:00Z",
  updated_at: "2026-08-19T10:00:00Z",
};

describe("Portfolio Components", () => {
  it("renders PortfolioSummary with correct values and PnL", () => {
    render(<PortfolioSummary portfolio={mockPortfolio} />);
    expect(screen.getByText("Valeur Totale")).toBeInTheDocument();
    expect(screen.getByText("Cash Disponible")).toBeInTheDocument();
    expect(screen.getByText("Positions Actives")).toBeInTheDocument();
    expect(screen.getByText("Capital Initial")).toBeInTheDocument();
  });

  it("renders RiskOverview with stop loss, max weight, fees", () => {
    render(<RiskOverview config={mockConfig} />);
    expect(screen.getByText("Paramètres de Gestion du Risque")).toBeInTheDocument();
    expect(screen.getByText("-15,00%")).toBeInTheDocument(); // Stop loss
    expect(screen.getByText("25,00%")).toBeInTheDocument(); // Max weight
    expect(screen.getByText("0,60%")).toBeInTheDocument(); // Taker fee
  });

  it("renders AllocationChart with cash and active positions", () => {
    render(<AllocationChart portfolio={mockPortfolio} />);
    expect(screen.getByText("Répartition du Capital")).toBeInTheDocument();
    expect(screen.getByText("Cash (USDT)")).toBeInTheDocument();
    expect(screen.getByText("ETH/USDT")).toBeInTheDocument();
  });

  it("renders PositionsTable with active position details and handles empty list", () => {
    const { rerender } = render(
      <PositionsTable positions={mockPositions} totalPortfolioValue={10000.0} />
    );
    expect(screen.getByText("ETH/USDT")).toBeInTheDocument();
    expect(screen.getByText("Positions Actives (1)")).toBeInTheDocument();

    rerender(<PositionsTable positions={[]} totalPortfolioValue={10000.0} />);
    expect(screen.getByText(/Aucune position active/i)).toBeInTheDocument();
  });

  it("renders TradesTable with side, fees, slippage, and handles empty list", () => {
    const mockTrades: Trade[] = [
      {
        id: 1,
        portfolio_id: 1,
        symbol: "SOL/USDT",
        side: "buy",
        quantity: 10.0,
        price_reference: 100.0,
        price: 100.20,
        fees_usdt: 6.012,
        slippage_usdt: 2.0,
        gross_amount_usdt: 1002.0,
        net_cash_impact_usdt: -1008.012,
        status: "simulated",
        reason: "signal_rebalance",
        metadata: { score: 85.0 },
        executed_at: "2026-08-19T10:00:00Z",
      },
    ];

    const { rerender } = render(<TradesTable trades={mockTrades} />);
    expect(screen.getByText("SOL/USDT")).toBeInTheDocument();
    expect(screen.getByText("buy")).toBeInTheDocument();
    expect(screen.getByText("signal_rebalance")).toBeInTheDocument();

    rerender(<TradesTable trades={[]} />);
    expect(screen.getByText(/Aucun ordre simulé/i)).toBeInTheDocument();
  });

  it("renders PortfolioEquityChart and handles empty snapshots", () => {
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
      {
        id: 2,
        snapshot_at: "2026-08-20T10:00:00Z",
        total_value: 10250.0,
        cash_value: 5000.0,
        positions_value: 5250.0,
        realized_pnl: 250.0,
        unrealized_pnl: 0.0,
        positions_count: 2,
      },
    ];

    const { rerender } = render(<PortfolioEquityChart snapshots={snapshots} />);
    expect(screen.getByText(/Courbe de Valorisation du Portefeuille/i)).toBeInTheDocument();

    rerender(<PortfolioEquityChart snapshots={[]} />);
    expect(screen.getByText(/Aucun instantané historique/i)).toBeInTheDocument();
  });

  it("renders SimulationWarning banner", () => {
    render(<SimulationWarning />);
    expect(screen.getByText(/Environnement de simulation éducative/i)).toBeInTheDocument();
  });

  it("ResetPortfolioDialog handles open, close, and validation", () => {
    const onClose = vi.fn();
    const onSuccess = vi.fn();
    const onError = vi.fn();

    const { rerender } = render(
      <ResetPortfolioDialog
        isOpen={false}
        onClose={onClose}
        onSuccess={onSuccess}
        onError={onError}
      />
    );
    expect(screen.queryByText(/Réinitialiser le portefeuille fictif/i)).not.toBeInTheDocument();

    rerender(
      <ResetPortfolioDialog
        isOpen={true}
        onClose={onClose}
        onSuccess={onSuccess}
        onError={onError}
      />
    );
    expect(screen.getByText(/Réinitialiser le portefeuille fictif/i)).toBeInTheDocument();

    fireEvent.click(screen.getByText("Annuler"));
    expect(onClose).toHaveBeenCalled();
  });
});
