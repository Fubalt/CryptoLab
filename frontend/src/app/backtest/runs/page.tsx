"use client";

import React, { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { BacktestStatusResponse } from "@/types/backtest";
import { BacktestRunsList } from "@/components/backtest/BacktestRunsList";

export default function BacktestRunsPage() {
  const [runs, setRuns] = useState<BacktestStatusResponse[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchRuns = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await api.backtest.listRuns(50);
      setRuns(data);
    } catch (err) {
      console.error("Erreur lors de la récupération des runs :", err);
      setError("Impossible de charger la liste des runs historiques.");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchRuns();
  }, [fetchRuns]);

  const handleDelete = async (runId: number) => {
    try {
      await api.backtest.delete(runId);
      setRuns((prev) => prev.filter((r) => r.run_id !== runId));
    } catch (err) {
      console.error("Erreur de suppression :", err);
      alert("Impossible de supprimer ce run.");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#2a2a3d] pb-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold text-white">📜 Historique des Simulations de Backtest</h1>
            <span className="rounded bg-indigo-500/10 border border-indigo-500/30 px-2 py-0.5 text-[10px] font-bold uppercase text-indigo-300">
              Audit Trail
            </span>
          </div>
          <p className="mt-1 text-xs text-[#8b8b9e]">
            Consultez les résultats, comparez les stratégies et auditez les journaux de transactions.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Link
            href="/backtest"
            className="flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-2 text-xs font-semibold text-white hover:bg-indigo-500"
          >
            <span>🚀</span>
            <span>Nouveau Backtest</span>
          </Link>
        </div>
      </div>

      {isLoading ? (
        <div className="rounded-xl border border-[#2a2a3d] bg-[#12121a] p-12 text-center text-xs text-[#8b8b9e]">
          <div className="inline-block h-6 w-6 animate-spin rounded-full border-2 border-indigo-500 border-t-transparent mb-2" />
          <p>Chargement des simulations enregistrées...</p>
        </div>
      ) : error ? (
        <div className="rounded-xl border border-red-500/40 bg-red-500/10 p-6 text-center text-xs text-red-400">
          ⚠️ {error}
          <div className="mt-3">
            <button
              onClick={fetchRuns}
              className="rounded bg-[#1e1e2d] px-3 py-1.5 text-xs text-white hover:bg-[#2a2a3d]"
            >
              Réessayer
            </button>
          </div>
        </div>
      ) : (
        <BacktestRunsList runs={runs} onDelete={handleDelete} />
      )}
    </div>
  );
}
