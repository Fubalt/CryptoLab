"use client";

import React, { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { BacktestRunResponse } from "@/types/backtest";
import { formatCurrency, formatPercent } from "@/lib/formatters";
import { ExperimentalConclusionCard } from "@/components/backtest/ExperimentalConclusionCard";
import { BacktestMetricsGrid } from "@/components/backtest/BacktestMetricsGrid";
import { BacktestEquityChart } from "@/components/backtest/BacktestEquityChart";
import { CostBreakdownCard } from "@/components/backtest/CostBreakdownCard";
import { PeriodSplitTable } from "@/components/backtest/PeriodSplitTable";
import { RobustnessMatrixTable } from "@/components/backtest/RobustnessMatrixTable";
import { BacktestTradesTable } from "@/components/backtest/BacktestTradesTable";
import { LimitationsCard } from "@/components/backtest/LimitationsCard";

export default function BacktestDetailPage() {
  const params = useParams();
  const router = useRouter();
  const runId = Number(params?.id);

  const [report, setReport] = useState<BacktestRunResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchReport = useCallback(async () => {
    if (!runId || isNaN(runId)) {
      setError("Identifiant de simulation invalide.");
      setIsLoading(false);
      return;
    }

    setIsLoading(true);
    setError(null);
    try {
      const data = await api.backtest.getReport(runId);
      setReport(data);
    } catch (err) {
      console.error("Erreur de récupération du rapport :", err);
      setError(`Impossible de charger le rapport de simulation #${runId}.`);
    } finally {
      setIsLoading(false);
    }
  }, [runId]);

  useEffect(() => {
    fetchReport();
  }, [fetchReport]);

  const [isDeleting, setIsDeleting] = useState(false);

  const handleDelete = async () => {
    if (confirm(`Confirmez-vous la suppression définitive du run #${runId} ?`)) {
      setIsDeleting(true);
      try {
        await api.backtest.delete(runId);
        router.push("/backtest/runs");
      } catch (err) {
        console.error("Erreur de suppression :", err);
        alert("Impossible de supprimer ce run.");
        setIsDeleting(false);
      }
    }
  };

  if (isLoading) {
    return (
      <div className="rounded-xl border border-[#2a2a3d] bg-[#12121a] p-16 text-center text-xs text-[#8b8b9e]">
        <div className="inline-block h-8 w-8 animate-spin rounded-full border-2 border-indigo-500 border-t-transparent mb-3" />
        <p className="text-sm font-semibold text-white">Génération du rapport d&apos;analyse...</p>
        <p className="mt-1 text-[#5a5a78]">Récupération des séries chronologiques et calcul des métriques de risque</p>
      </div>
    );
  }

  if (error || !report) {
    return (
      <div className="rounded-xl border border-red-500/40 bg-red-500/10 p-8 text-center text-xs text-red-400">
        <p className="text-sm font-bold">⚠️ {error || "Rapport introuvable"}</p>
        <div className="mt-4 flex justify-center gap-3">
          <button
            onClick={fetchReport}
            className="rounded bg-[#1e1e2d] px-3.5 py-1.5 text-xs text-white hover:bg-[#2a2a3d]"
          >
            Réessayer
          </button>
          <Link
            href="/backtest/runs"
            className="rounded bg-indigo-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-indigo-500"
          >
            Retour à l&apos;historique
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* ── En-tête du Rapport ── */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#2a2a3d] pb-4">
        <div>
          <div className="flex items-center gap-3">
            <Link href="/backtest/runs" className="text-xs text-[#8b8b9e] hover:text-white">
              ← Retour aux runs
            </Link>
            <h1 className="text-xl font-bold text-white">
              Rapport de Backtest #{report.id} : {report.name}
            </h1>
            <span
              className={`rounded px-2 py-0.5 text-[10px] font-bold uppercase ${
                report.status === "completed"
                  ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/30"
                  : "bg-amber-500/10 text-amber-400 border border-amber-500/30"
              }`}
            >
              {report.status}
            </span>
          </div>

          <div className="mt-1 flex flex-wrap items-center gap-3 text-xs text-[#8b8b9e]">
            <span>
              Période : <strong className="text-white font-mono">{report.start_date} → {report.end_date}</strong>
            </span>
            <span>•</span>
            <span>
              Capital Initial : <strong className="text-white font-mono">{formatCurrency(report.initial_capital)}</strong>
            </span>
            <span>•</span>
            <span>
              Univers : <code className="text-amber-300">{report.universe_mode}</code>
            </span>
            <span>•</span>
            <span>
              Rééquilibrage : <strong className="text-indigo-300">{report.config.rebalance_interval_days ?? 30} jours</strong>
            </span>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={handleDelete}
            disabled={isDeleting}
            className="rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-1.5 text-xs font-semibold text-red-400 hover:bg-red-500/20 disabled:cursor-not-allowed disabled:opacity-40"
          >
            {isDeleting ? "Suppression..." : "Supprimer ce run"}
          </button>
        </div>
      </div>

      {/* ── 1. Synthèse Institutionnelle & Conclusion ── */}
      <ExperimentalConclusionCard
        conclusion={report.experimental_conclusion}
        universeMode={report.universe_mode}
      />

      {/* ── 2. Grille des KPIs Financiers ── */}
      <BacktestMetricsGrid metrics={report.metrics} />

      {/* ── 3. Graphique d'Equity vs Benchmarks ── */}
      <BacktestEquityChart
        data={report.equity_curve}
        initialCapital={report.initial_capital}
      />

      {/* ── 4. Décomposition des Frictions ── */}
      <CostBreakdownCard
        metrics={report.metrics}
        initialCapital={report.initial_capital}
      />

      {/* ── 5. Découpage Temporel Train / Validation / Test ── */}
      <PeriodSplitTable splits={report.split_metrics} />

      {/* ── 6. Matrice de Robustesse ── */}
      <RobustnessMatrixTable robustnessMatrix={report.robustness_matrix} />

      {/* ── 7. Journal d'Audit des Trades ── */}
      <BacktestTradesTable trades={report.trades} />

      {/* ── 8. Limites Méthodologiques ── */}
      <LimitationsCard limitations={report.limitations} />
    </div>
  );
}
