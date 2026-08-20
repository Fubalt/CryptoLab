import React from "react";
import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { ObservationHeader } from "@/components/observation/ObservationHeader";
import { ObservationDecisionsTable } from "@/components/observation/ObservationDecisionsTable";
import { ObservationSignalsTable } from "@/components/observation/ObservationSignalsTable";
import { ObservationTopTargetsCard } from "@/components/observation/ObservationTopTargetsCard";
import {
  ObservationDecision,
  ObservationSignal,
  ObservationStatusResponse,
} from "@/types/observation";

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
  {
    symbol: "ETH/USDT",
    action: "STOP_LOSS_WARNING",
    current_weight_pct: 20.0,
    target_weight_pct: 0.0,
    drift_pct: -20.0,
    estimated_trade_amount_usdt: 2000.0,
    estimated_fees_usdt: 12.0,
    estimated_slippage_usdt: 4.0,
    reason: "Prix sous le seuil stop (-15%)",
    confidence: "high",
    generated_at_utc: "2026-08-20T12:00:00Z",
    no_execution: true,
    disclaimer: "Signal théorique non exécuté — aucune recommandation financière.",
  },
];

describe("Observation UI Components", () => {
  it("ObservationHeader affiche le badge permanent et gère le rafraîchissement", async () => {
    const onRefresh = vi.fn().mockResolvedValue(undefined);
    render(
      <ObservationHeader
        status={mockStatus}
        onRefresh={onRefresh}
        isRefreshing={false}
        serverCooldown={0}
      />
    );

    expect(screen.getByText(/MODE OBSERVATION PURE — AUCUNE TRANSACTION AUTOMATIQUE/i)).toBeInTheDocument();
    expect(screen.getByText(/Avertissement Légal :/i)).toBeInTheDocument();

    const refreshBtn = screen.getByRole("button", { name: /Rafraîchir les données de marché/i });
    fireEvent.click(refreshBtn);
    expect(onRefresh).toHaveBeenCalledTimes(1);
  });

  it("ObservationHeader désactive le bouton en cas de cooldown", () => {
    render(
      <ObservationHeader
        status={mockStatus}
        onRefresh={vi.fn()}
        isRefreshing={false}
        serverCooldown={10}
      />
    );

    const btn = screen.getByRole("button");
    expect(btn).toBeDisabled();
    expect(screen.getByText(/Cooldown \(10s\)/i)).toBeInTheDocument();
  });

  it("ObservationDecisionsTable affiche les décisions et ouvre la modale de détails", () => {
    render(<ObservationDecisionsTable decisions={mockDecisions} />);
    expect(screen.getByText("BTC/USDT")).toBeInTheDocument();
    expect(screen.getByText(/BUY_SIGNAL/i)).toBeInTheDocument();
    expect(screen.getByText(/STOP_LOSS_WARNING/i)).toBeInTheDocument();

    const detailButtons = screen.getAllByRole("button", { name: /Détails/i });
    fireEvent.click(detailButtons[0]);

    expect(screen.getByText(/Détail du Signal : BTC\/USDT/i)).toBeInTheDocument();
    expect(screen.getByText(/Motif Algorithmique :/i)).toBeInTheDocument();

    const closeBtn = screen.getByRole("button", { name: /Fermer/i });
    fireEvent.click(closeBtn);
    expect(screen.queryByText(/Détail du Signal : BTC\/USDT/i)).not.toBeInTheDocument();
  });

  it("ObservationSignalsTable affiche la liste des signaux et le scoring", () => {
    render(<ObservationSignalsTable signals={mockSignals} />);
    expect(screen.getByText("BTC/USDT")).toBeInTheDocument();
    expect(screen.getByText("82.5/100")).toBeInTheDocument();
    expect(screen.getByText("HIGH")).toBeInTheDocument();
  });

  it("ObservationTopTargetsCard affiche les 5 meilleurs actifs cibles", () => {
    render(<ObservationTopTargetsCard decisions={mockDecisions} />);
    expect(screen.getByText(/Top 5 Actifs Cibles Théoriques/i)).toBeInTheDocument();
    expect(screen.getByText("BTC/USDT")).toBeInTheDocument();
    expect(screen.getByText("25.0%")).toBeInTheDocument();
  });
});
