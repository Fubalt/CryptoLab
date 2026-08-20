"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import { AssetMetrics, ScoreConfidence } from "@/types/asset";
import { api, ApiError } from "@/lib/api";
import { ScannerTable, SortKey } from "@/components/scanner/ScannerTable";
import { Pagination } from "@/components/scanner/Pagination";
import { LoadingState } from "@/components/scanner/LoadingState";
import { ErrorState } from "@/components/scanner/ErrorState";
import { AssetDetailModal } from "@/components/scanner/AssetDetailModal";
import { PaperTradingBadge } from "@/components/shared/PaperTradingBadge";
import { WarningBanner } from "@/components/scanner/WarningBanner";

export default function ScannerPage() {
  const [assets, setAssets] = useState<AssetMetrics[]>([]);
  const [totalItems, setTotalItems] = useState<number>(0);
  const [totalPages, setTotalPages] = useState<number>(1);
  const [page, setPage] = useState<number>(1);
  const pageSize = 20;

  // Filtres
  const [search, setSearch] = useState<string>("");
  const [confidenceFilter, setConfidenceFilter] = useState<string>("all");
  const [eligibilityFilter, setEligibilityFilter] = useState<string>("all");
  const [minScore, setMinScore] = useState<string>("");

  // Tri côté client
  const [sortKey, setSortKey] = useState<SortKey>("score");
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">("desc");

  // États
  const [loading, setLoading] = useState<boolean>(true);
  const [recalculating, setRecalculating] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedAsset, setSelectedAsset] = useState<AssetMetrics | null>(null);

  const fetchAssets = useCallback(
    async (forceRecalculate = false) => {
      try {
        if (forceRecalculate) {
          setRecalculating(true);
        } else {
          setLoading(true);
        }
        setError(null);

        const params: Record<string, any> = {
          page,
          page_size: pageSize,
          recalculate: forceRecalculate,
        };

        if (search.trim()) params.search = search.trim();
        if (eligibilityFilter === "eligible") params.is_eligible = true;
        if (eligibilityFilter === "excluded") params.is_eligible = false;
        if (minScore && !isNaN(Number(minScore))) params.min_score = Number(minScore);

        const response = await api.scanner.list(params);
        setAssets(response.items);
        setTotalItems(response.total);
        setTotalPages(response.total_pages);
      } catch (err) {
        if (err instanceof ApiError) {
          setError(err.detail);
        } else {
          setError(err instanceof Error ? err.message : "Erreur de chargement");
        }
      } finally {
        setLoading(false);
        setRecalculating(false);
      }
    },
    [page, search, eligibilityFilter, minScore]
  );

  useEffect(() => {
    fetchAssets();
  }, [fetchAssets]);

  // Filtrage local complémentaire (confiance) et tri
  const filteredAndSortedAssets = useMemo(() => {
    let result = [...assets];

    if (confidenceFilter !== "all") {
      result = result.filter((a) => a.score_confidence === confidenceFilter);
    }

    result.sort((a, b) => {
      let valA: number | null = null;
      let valB: number | null = null;

      switch (sortKey) {
        case "score":
          valA = a.score;
          valB = b.score;
          break;
        case "return_7d":
          valA = a.return_7d;
          valB = b.return_7d;
          break;
        case "return_30d":
          valA = a.return_30d;
          valB = b.return_30d;
          break;
        case "volatility_30d":
          valA = a.volatility_30d;
          valB = b.volatility_30d;
          break;
        case "max_drawdown":
          valA = a.max_drawdown;
          valB = b.max_drawdown;
          break;
        case "sharpe_30d":
          valA = a.sharpe_30d;
          valB = b.sharpe_30d;
          break;
      }

      if (valA === null && valB === null) return 0;
      if (valA === null) return 1;
      if (valB === null) return -1;

      return sortOrder === "asc" ? valA - valB : valB - valA;
    });

    return result;
  }, [assets, confidenceFilter, sortKey, sortOrder]);

  const handleSortChange = (newKey: SortKey) => {
    if (sortKey === newKey) {
      setSortOrder(sortOrder === "asc" ? "desc" : "asc");
    } else {
      setSortKey(newKey);
      setSortOrder("desc");
    }
  };

  // Statistiques rapides
  const stats = useMemo(() => {
    const total = assets.length;
    const eligibleCount = assets.filter((a) => a.is_eligible).length;
    const scores = assets.map((a) => a.score).filter((s): s is number => s !== null);
    const avgScore = scores.length ? scores.reduce((a, b) => a + b, 0) / scores.length : 0;
    const highConf = assets.filter((a) => a.score_confidence === "high").length;
    const lowConf = assets.filter((a) => a.score_confidence === "low").length;

    return { total, eligibleCount, avgScore, highConf, lowConf };
  }, [assets]);

  return (
    <div className="min-h-screen bg-black text-zinc-100 p-4 sm:p-6 lg:p-8 space-y-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-zinc-800 pb-5">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-black tracking-tight text-zinc-100">
              📊 Market Scanner
            </h1>
            <PaperTradingBadge />
          </div>
          <p className="text-xs text-zinc-400 mt-1 max-w-2xl">
            Analyse quantitative déterministe et classement explicable du risque/rendement des marchés spot (Coinbase).
          </p>
        </div>

        {/* Bouton de recalcul */}
        <button
          onClick={() => fetchAssets(true)}
          disabled={recalculating || loading}
          className="flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold shadow-lg shadow-emerald-950/40 transition disabled:opacity-50"
          data-testid="recalculate-button"
        >
          {recalculating ? (
            <>
              <div className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin" />
              Recalcul en cours...
            </>
          ) : (
            <>🔄 Recalculer le Scanner</>
          )}
        </button>
      </div>

      {/* Avertissement Pédagogique */}
      <WarningBanner
        type="disclaimer"
        message="CryptoLab est un outil éducatif de simulation (Paper Trading). Les scores et métriques sont des calculs rétrospectifs basés sur des données publiques clôturées et ne constituent aucune recommandation d'investissement."
      />

      {/* Statistiques Rapides */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="bg-zinc-900/80 border border-zinc-800 rounded-xl p-3.5">
          <span className="text-[11px] text-zinc-400 uppercase font-semibold">Actifs Analysés</span>
          <p className="text-xl font-bold text-zinc-100 mt-0.5">{totalItems}</p>
        </div>
        <div className="bg-zinc-900/80 border border-zinc-800 rounded-xl p-3.5">
          <span className="text-[11px] text-zinc-400 uppercase font-semibold">Actifs Éligibles</span>
          <p className="text-xl font-bold text-emerald-400 mt-0.5">{stats.eligibleCount}</p>
        </div>
        <div className="bg-zinc-900/80 border border-zinc-800 rounded-xl p-3.5">
          <span className="text-[11px] text-zinc-400 uppercase font-semibold">Score Moyen</span>
          <p className="text-xl font-bold text-zinc-100 mt-0.5">{stats.avgScore.toFixed(1)} / 100</p>
        </div>
        <div className="bg-zinc-900/80 border border-zinc-800 rounded-xl p-3.5">
          <span className="text-[11px] text-zinc-400 uppercase font-semibold">Qualité / Confiance</span>
          <p className="text-xs font-semibold text-zinc-300 mt-1.5 flex gap-2">
            <span className="text-emerald-400">{stats.highConf} Élevée</span>
            <span className="text-amber-400">{stats.lowConf} Faible</span>
          </p>
        </div>
      </div>

      {/* Barre de Contrôles & Filtres */}
      <div className="bg-zinc-900/80 border border-zinc-800 rounded-xl p-4 space-y-3 shadow-lg" data-testid="scanner-controls">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {/* Recherche */}
          <div>
            <label htmlFor="search-input" className="block text-[11px] font-semibold text-zinc-400 uppercase mb-1">
              Recherche Symbole
            </label>
            <input
              id="search-input"
              type="text"
              placeholder="Ex: BTC, ETH, SOL..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              className="w-full px-3 py-2 rounded-lg bg-zinc-950 border border-zinc-700 text-xs text-zinc-100 placeholder-zinc-500 focus:outline-none focus:border-emerald-500 transition"
            />
          </div>

          {/* Filtre Confiance */}
          <div>
            <label htmlFor="confidence-select" className="block text-[11px] font-semibold text-zinc-400 uppercase mb-1">
              Niveau de Confiance
            </label>
            <select
              id="confidence-select"
              value={confidenceFilter}
              onChange={(e) => setConfidenceFilter(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-zinc-950 border border-zinc-700 text-xs text-zinc-100 focus:outline-none focus:border-emerald-500 transition"
            >
              <option value="all">Toutes les confiances</option>
              <option value="high">✅ Confiance Élevée (&gt;= 180j)</option>
              <option value="medium">ℹ️ Confiance Modérée (30j - 180j)</option>
              <option value="low">⚠️ Confiance Faible (&lt; 30j)</option>
            </select>
          </div>

          {/* Filtre Éligibilité */}
          <div>
            <label htmlFor="eligibility-select" className="block text-[11px] font-semibold text-zinc-400 uppercase mb-1">
              Statut d'Éligibilité
            </label>
            <select
              id="eligibility-select"
              value={eligibilityFilter}
              onChange={(e) => {
                setEligibilityFilter(e.target.value);
                setPage(1);
              }}
              className="w-full px-3 py-2 rounded-lg bg-zinc-950 border border-zinc-700 text-xs text-zinc-100 focus:outline-none focus:border-emerald-500 transition"
            >
              <option value="all">Tous les actifs</option>
              <option value="eligible">Éligibles uniquement (&gt;= 7j)</option>
              <option value="excluded">Exclus uniquement</option>
            </select>
          </div>

          {/* Score Minimum */}
          <div>
            <label htmlFor="min-score-input" className="block text-[11px] font-semibold text-zinc-400 uppercase mb-1">
              Score Minimum (0-100)
            </label>
            <input
              id="min-score-input"
              type="number"
              min="0"
              max="100"
              placeholder="Ex: 60"
              value={minScore}
              onChange={(e) => {
                setMinScore(e.target.value);
                setPage(1);
              }}
              className="w-full px-3 py-2 rounded-lg bg-zinc-950 border border-zinc-700 text-xs text-zinc-100 placeholder-zinc-500 focus:outline-none focus:border-emerald-500 transition"
            />
          </div>
        </div>
      </div>

      {/* Table et États */}
      {loading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState message={error} onRetry={() => fetchAssets()} />
      ) : (
        <div className="space-y-4">
          <ScannerTable
            assets={filteredAndSortedAssets}
            onSelectAsset={(asset) => setSelectedAsset(asset)}
            sortKey={sortKey}
            sortOrder={sortOrder}
            onSortChange={handleSortChange}
          />

          <Pagination
            page={page}
            totalPages={totalPages}
            totalItems={totalItems}
            pageSize={pageSize}
            onPageChange={(newPage) => setPage(newPage)}
          />
        </div>
      )}

      {/* Modal Détail Actif */}
      <AssetDetailModal
        asset={selectedAsset}
        onClose={() => setSelectedAsset(null)}
      />
    </div>
  );
}
