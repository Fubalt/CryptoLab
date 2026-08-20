'use client';

import React, { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import Link from 'next/link';
import { api } from '@/lib/api';
import { StrategyComparisonItem, StrategyComparisonSession } from '@/types/strategy_lab';
import { StrategyComparisonTable } from '@/components/strategies/StrategyComparisonTable';
import { StrategySplitMetricsTable } from '@/components/strategies/StrategySplitMetricsTable';

export default function StrategySessionDetailPage() {
  const params = useParams();
  const sessionId = Number(params?.id);

  const [session, setSession] = useState<StrategyComparisonSession | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [isNotFound, setIsNotFound] = useState<boolean>(false);
  const [selectedVariant, setSelectedVariant] = useState<StrategyComparisonItem | null>(null);

  useEffect(() => {
    if (!sessionId || isNaN(sessionId)) {
      setIsNotFound(true);
      setIsLoading(false);
      return;
    }

    async function fetchSession() {
      setIsLoading(true);
      setError(null);
      setIsNotFound(false);

      try {
        const data = await api.strategies.getSession(sessionId);
        if (!data || !data.id) {
          setIsNotFound(true);
        } else {
          setSession(data);
          if (data.results && data.results.length > 0) {
            setSelectedVariant(data.results[0]);
          }
        }
      } catch (err: unknown) {
        const errObj = err as { status?: number; message?: string };
        if (errObj.status === 404) {
          setIsNotFound(true);
        } else {
          setError(errObj.message || 'Erreur lors du chargement de la session');
        }
      } finally {
        setIsLoading(false);
      }
    }

    fetchSession();
  }, [sessionId]);

  if (isNotFound) {
    return (
      <div className="container mx-auto px-4 py-16 max-w-4xl text-center">
        <div className="p-8 bg-slate-900/60 border border-slate-800 rounded-2xl">
          <span className="text-4xl font-mono text-slate-600 block mb-2">404</span>
          <h2 className="text-lg font-bold text-slate-200 mb-2">Session d'Audit Introuvable</h2>
          <p className="text-xs text-slate-400 mb-6">
            La session #{sessionId} n'existe pas ou a été purgée de la base de données.
          </p>
          <Link
            href="/strategies/compare"
            className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-lg text-xs font-semibold"
          >
            Retourner au Laboratoire de Comparaison
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8 max-w-7xl">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6">
        <div>
          <Link href="/strategies/compare" className="text-xs text-indigo-400 hover:underline mb-1 inline-block">
            ← Retourner au Laboratoire
          </Link>
          <h1 className="text-2xl font-bold text-slate-100">
            Archive Session d'Audit #{sessionId}
          </h1>
          {session && (
            <p className="text-xs text-slate-400 font-mono mt-0.5">
              Exécutée le {session.created_at ? new Date(session.created_at).toLocaleString('fr-FR') : '—'} • Période : {session.start_date || '—'} au {session.end_date || '—'} • Mode : {session.universe_mode || 'survivor_only'}
            </p>
          )}
        </div>
      </div>

      {isLoading && (
        <div className="flex flex-col items-center justify-center p-16 bg-slate-900/40 border border-slate-800 rounded-2xl">
          <div className="w-8 h-8 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin mb-3" />
          <p className="text-slate-400 text-sm">Chargement de l'archive...</p>
        </div>
      )}

      {error && (
        <div className="p-6 bg-rose-950/60 border border-rose-500/40 rounded-2xl text-rose-200 mb-8">
          <h3 className="font-semibold text-rose-100 text-sm mb-1">Erreur de chargement</h3>
          <p className="text-xs text-rose-300">{error}</p>
        </div>
      )}

      {session && !isLoading && !error && (
        <>
          {(!session.results || session.results.length === 0) ? (
            <div className="p-8 text-center bg-slate-900/40 border border-slate-800 rounded-2xl text-slate-400">
              <p className="text-sm">Cette session ne contient aucun résultat de variante archivé.</p>
            </div>
          ) : (
            <>
              {/* Matrice des résultats archivés */}
              <StrategyComparisonTable
                variants={session.results}
                benchmarkBtc={session.benchmark_btc || null}
                onSelectVariant={(v) => setSelectedVariant(v)}
              />

              {/* Détail de la variante sélectionnée */}
              {selectedVariant && selectedVariant.metrics_splits && (
                <div>
                  <h3 className="text-sm font-bold text-slate-200 mb-2">
                    Décomposition de la variante : {selectedVariant.name}
                  </h3>
                  <StrategySplitMetricsTable
                    splits={selectedVariant.metrics_splits}
                    variantName={selectedVariant.name}
                  />
                </div>
              )}
            </>
          )}
        </>
      )}
    </div>
  );
}
