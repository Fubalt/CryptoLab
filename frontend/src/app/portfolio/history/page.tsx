"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { api, ApiError } from "@/lib/api";
import { PortfolioSnapshot } from "@/types/portfolio";
import { PortfolioEquityChart } from "@/components/portfolio/PortfolioEquityChart";
import { PortfolioHistoryTable } from "@/components/portfolio/PortfolioHistoryTable";
import { SimulationWarning } from "@/components/portfolio/SimulationWarning";
import { LoadingState } from "@/components/portfolio/LoadingState";
import { ErrorState } from "@/components/portfolio/ErrorState";

export default function PortfolioHistoryPage() {
  const [snapshots, setSnapshots] = useState<PortfolioSnapshot[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const fetchHistory = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.portfolio.getHistory(90);
      setSnapshots(data);
    } catch (err) {
      const msg = err instanceof ApiError ? err.detail : "Impossible de charger l'historique";
      setError(msg);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchHistory();
  }, [fetchHistory]);

  return (
    <div className="space-y-6">
      {/* ── En-tête ── */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2">
            <Link
              href="/portfolio"
              className="text-xs text-indigo-400 hover:underline"
            >
              ← Retour au Portefeuille
            </Link>
          </div>
          <h1 className="mt-1 text-xl font-bold tracking-tight text-white sm:text-2xl">
            📈 Historique & Performance
          </h1>
          <p className="text-xs text-[#9898b0]">
            Évolution de la valeur totale, du cash et des plus ou moins-values au fil des rééquilibrages.
          </p>
        </div>

        {snapshots.length > 0 && (
          <div className="text-xs text-[#9898b0]">
            Instantanés : <strong className="text-white">{snapshots.length}</strong>
          </div>
        )}
      </div>

      <SimulationWarning />

      {loading && <LoadingState message="Chargement de l'historique des valorisations..." />}
      {error && <ErrorState message={error} onRetry={fetchHistory} />}

      {!loading && !error && (
        <div className="space-y-6">
          <PortfolioEquityChart snapshots={snapshots} />
          <PortfolioHistoryTable snapshots={snapshots} />
        </div>
      )}
    </div>
  );
}
