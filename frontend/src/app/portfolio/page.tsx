"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { api, ApiError } from "@/lib/api";
import { Portfolio, PortfolioConfig, RebalanceResponse } from "@/types/portfolio";
import { SimulationWarning } from "@/components/portfolio/SimulationWarning";
import { PortfolioSummary } from "@/components/portfolio/PortfolioSummary";
import { AllocationChart } from "@/components/portfolio/AllocationChart";
import { PositionsTable } from "@/components/portfolio/PositionsTable";
import { RiskOverview } from "@/components/portfolio/RiskOverview";
import { PortfolioConfigForm } from "@/components/portfolio/PortfolioConfigForm";
import { RebalanceButton } from "@/components/portfolio/RebalanceButton";
import { ResetPortfolioDialog } from "@/components/portfolio/ResetPortfolioDialog";
import { LoadingState } from "@/components/portfolio/LoadingState";
import { ErrorState } from "@/components/portfolio/ErrorState";

export default function PortfolioPage() {
  const [portfolio, setPortfolio] = useState<Portfolio | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [rebalanceSummary, setRebalanceSummary] = useState<string | null>(null);
  const [isResetOpen, setIsResetOpen] = useState<boolean>(false);

  const fetchPortfolio = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.portfolio.get();
      setPortfolio(data);
    } catch (err) {
      const message =
        err instanceof ApiError ? err.detail : "Impossible de charger le portefeuille";
      setError(message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchPortfolio();
  }, [fetchPortfolio]);

  const handleRebalanceSuccess = (result: RebalanceResponse) => {
    setRebalanceSummary(result.summary);
    fetchPortfolio();
  };

  const handleResetSuccess = (updated: Portfolio) => {
    setPortfolio(updated);
    setRebalanceSummary("Portefeuille réinitialisé avec succès.");
  };

  const handleConfigSuccess = (updatedConfig: PortfolioConfig) => {
    if (portfolio) {
      setPortfolio({ ...portfolio, config: updatedConfig });
    }
    setRebalanceSummary("Configuration du risque mise à jour.");
  };

  return (
    <div className="space-y-6">
      {/* ── En-tête & Actions ── */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-white sm:text-2xl">
            💼 Portefeuille Virtuel
          </h1>
          <p className="text-xs text-[#9898b0]">
            Suivi des positions fictives, allocation quantitative déterministe et gestion du risque.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Link
            href="/portfolio/trades"
            className="rounded-lg border border-[#2a2a3d] bg-[#12121c] px-3 py-2 text-xs font-semibold text-[#9898b0] transition-colors hover:bg-[#1a1a26] hover:text-white"
          >
            📜 Journal des Trades
          </Link>
          <Link
            href="/portfolio/history"
            className="rounded-lg border border-[#2a2a3d] bg-[#12121c] px-3 py-2 text-xs font-semibold text-[#9898b0] transition-colors hover:bg-[#1a1a26] hover:text-white"
          >
            📈 Historique Equity
          </Link>
          <button
            onClick={() => setIsResetOpen(true)}
            className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs font-semibold text-rose-300 transition-colors hover:bg-rose-500/20"
          >
            🔄 Reset
          </button>
          <RebalanceButton
            onSuccess={handleRebalanceSuccess}
            onError={(msg) => setError(msg)}
          />
        </div>
      </div>

      {/* ── Avertissement Paper Trading ── */}
      <SimulationWarning />

      {/* ── Message de confirmation rééquilibrage ── */}
      {rebalanceSummary && (
        <div
          role="status"
          className="flex items-center justify-between rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-xs text-emerald-300"
        >
          <div className="flex items-center gap-2">
            <span>✅</span>
            <span>{rebalanceSummary}</span>
          </div>
          <button
            onClick={() => setRebalanceSummary(null)}
            className="text-emerald-400 hover:text-white"
            aria-label="Fermer la notification"
          >
            ✕
          </button>
        </div>
      )}

      {/* ── États Loading & Error ── */}
      {loading && <LoadingState />}
      {error && <ErrorState message={error} onRetry={fetchPortfolio} />}

      {/* ── Contenu du Portefeuille ── */}
      {!loading && !error && portfolio && (
        <>
          {/* 1. KPIs majeurs */}
          <PortfolioSummary portfolio={portfolio} />

          {/* 2. Graphique d'allocation */}
          <AllocationChart portfolio={portfolio} />

          {/* 3. Table des positions actives */}
          <PositionsTable
            positions={portfolio.positions}
            totalPortfolioValue={portfolio.total_value}
          />

          {/* 4. Synthèse du risque */}
          <RiskOverview config={portfolio.config} />

          {/* 5. Formulaire de configuration pliable */}
          <PortfolioConfigForm
            initialConfig={portfolio.config}
            onSuccess={handleConfigSuccess}
            onError={(msg) => setError(msg)}
          />
        </>
      )}

      {/* ── Modale de Reset ── */}
      <ResetPortfolioDialog
        isOpen={isResetOpen}
        onClose={() => setIsResetOpen(false)}
        onSuccess={handleResetSuccess}
        onError={(msg) => setError(msg)}
      />
    </div>
  );
}
