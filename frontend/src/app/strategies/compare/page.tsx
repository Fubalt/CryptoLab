'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { api } from '@/lib/api';
import {
  StrategyComparisonItem,
  StrategyComparisonRequest,
  StrategyComparisonResponse,
} from '@/types/strategy_lab';
import { StrategyComparisonForm } from '@/components/strategies/StrategyComparisonForm';
import { StrategyComparisonTable } from '@/components/strategies/StrategyComparisonTable';
import { StrategySplitMetricsTable } from '@/components/strategies/StrategySplitMetricsTable';
import { StrategyMethodologyAlerts } from '@/components/strategies/StrategyMethodologyAlerts';
import { StrategyEquityUnavailable } from '@/components/strategies/StrategyEquityUnavailable';

export default function StrategyComparisonPage() {
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<StrategyComparisonResponse | null>(null);
  const [selectedVariant, setSelectedVariant] = useState<StrategyComparisonItem | null>(null);

  const handleRunComparison = async (request: StrategyComparisonRequest) => {
    setIsLoading(true);
    setError(null);
    try {
      const resp = await api.strategies.compare(request);
      setResult(resp);
      // Sélectionner par défaut la première variante éligible ou la baseline
      const defaultSel = resp.variants.find((v: StrategyComparisonItem) => v.comparison_eligibility) || resp.variants[0] || null;
      setSelectedVariant(defaultSel);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Erreur lors de l\'exécution de la comparaison';
      setError(msg);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="container mx-auto px-4 py-8 max-w-7xl">
      {/* Navigation & Titre */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <Link href="/strategies" className="text-xs text-indigo-400 hover:underline">
              ← Retour au Catalogue des Variantes
            </Link>
          </div>
          <h1 className="text-2xl font-bold text-slate-100">Laboratoire d'Évaluation Comparative</h1>
          <p className="text-xs text-slate-400 mt-0.5">
            Simulation pas-à-pas déterministe sur données 100 % réelles. Zéro data snooping, sélection stricte sur le split Validation.
          </p>
        </div>

        {result && (
          <Link
            href={`/strategies/sessions/${result.session_id}`}
            className="text-xs px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 font-mono"
          >
            Consulter l'archive de session #{result.session_id} →
          </Link>
        )}
      </div>

      {/* Formulaire de Paramétrage */}
      <StrategyComparisonForm onSubmit={handleRunComparison} isLoading={isLoading} />

      {/* État Loading */}
      {isLoading && (
        <div className="flex flex-col items-center justify-center p-12 bg-slate-900/40 border border-slate-800 rounded-2xl mb-8">
          <div className="w-8 h-8 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin mb-3" />
          <p className="text-slate-200 text-sm font-medium">Évaluation des 9 variantes en cours...</p>
          <p className="text-slate-500 text-xs mt-1">Exécution événementielle sur les bougies réelles de l'univers avec comptabilisation des frictions.</p>
        </div>
      )}

      {/* État Error */}
      {error && (
        <div className="p-5 bg-rose-950/60 border border-rose-500/40 rounded-2xl text-rose-200 mb-8">
          <h3 className="font-semibold text-rose-100 text-sm mb-1">Échec de la simulation</h3>
          <p className="text-xs text-rose-300">{error}</p>
        </div>
      )}

      {/* Affichage des Résultats */}
      {result && (
        <>
          {result.candles_used === 0 ? (
            <div className="p-8 text-center bg-slate-900/40 border border-slate-800 rounded-2xl text-slate-400 mb-8">
              <p className="text-sm font-medium text-slate-300">Aucune donnée historique trouvée en base de données.</p>
              <p className="text-xs text-slate-500 mt-1">Veuillez d'abord synchroniser des bougies réelles depuis le Scanner de marché.</p>
            </div>
          ) : (
            <>
              {/* Alertes Méthodologiques & Traçabilité */}
              <StrategyMethodologyAlerts response={result} />

              {/* Matrice Comparative */}
              <StrategyComparisonTable
                variants={result.variants}
                benchmarkBtc={result.benchmark_btc_total}
                syntheticDataUsed={result.synthetic_data_used}
                onSelectVariant={(v) => setSelectedVariant(v)}
              />

              {/* Décomposition par Périodes pour la variante sélectionnée */}
              {selectedVariant && selectedVariant.metrics_splits && (
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <h3 className="text-sm font-bold text-slate-200">
                      Audit Détaillé : {selectedVariant.name}
                    </h3>
                    <span className="text-xs text-slate-500 font-mono">
                      Statut : {selectedVariant.selection_verdict}
                    </span>
                  </div>

                  <StrategySplitMetricsTable
                    splits={selectedVariant.metrics_splits}
                    variantName={selectedVariant.name}
                  />

                  {/* Notice d'indisponibilité de la courbe d'equity */}
                  <StrategyEquityUnavailable title={`Courbe d'Equity • ${selectedVariant.name}`} />
                </div>
              )}
            </>
          )}
        </>
      )}
    </div>
  );
}
