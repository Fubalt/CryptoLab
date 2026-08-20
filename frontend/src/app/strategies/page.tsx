'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import { api } from '@/lib/api';
import { StrategyVariantInfo } from '@/types/strategy_lab';
import { StrategyCatalogCard } from '@/components/strategies/StrategyCatalogCard';

export default function StrategiesCatalogPage() {
  const [variants, setVariants] = useState<StrategyVariantInfo[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function loadVariants() {
      setIsLoading(true);
      setError(null);
      try {
        const data = await api.strategies.getVariants();
        setVariants(data);
      } catch (err: unknown) {
        const msg = err instanceof Error ? err.message : 'Erreur lors du chargement des stratégies';
        setError(msg);
      } finally {
        setIsLoading(false);
      }
    }
    loadVariants();
  }, []);

  return (
    <div className="container mx-auto px-4 py-8 max-w-7xl">
      {/* Header & Introduction Méthodologique */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-indigo-950 text-indigo-300 border border-indigo-500/30">
              Étape 10 • Recherche Quantitative
            </span>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-slate-800 text-slate-300 border border-slate-700">
              9 Variantes Déterministes
            </span>
          </div>
          <h1 className="text-2xl font-bold text-slate-100">Strategy Lab & Comparateur Quantitatif</h1>
          <p className="text-sm text-slate-400 mt-1 max-w-3xl">
            Catalogue des variantes de stratégie déterministes. Analyse rigoureuse des sous-performances, réduction des frictions et évaluation multi-critères sur données historiques réelles.
          </p>
        </div>

        <Link
          href="/strategies/compare"
          className="inline-flex items-center justify-center px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-sm font-semibold shadow-lg shadow-indigo-950/40 transition-all text-center"
        >
          Accéder au Comparateur Multi-Critères →
        </Link>
      </div>

      {/* État Loading */}
      {isLoading && (
        <div className="flex flex-col items-center justify-center p-16 bg-slate-900/40 border border-slate-800 rounded-2xl">
          <div className="w-8 h-8 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin mb-3" />
          <p className="text-slate-400 text-sm">Chargement du registre des variantes...</p>
        </div>
      )}

      {/* État Error */}
      {error && (
        <div className="p-6 bg-rose-950/60 border border-rose-500/40 rounded-2xl text-rose-200 mb-8">
          <h3 className="font-semibold text-rose-100 text-sm mb-1">Erreur de chargement</h3>
          <p className="text-xs text-rose-300">{error}</p>
        </div>
      )}

      {/* État Empty */}
      {!isLoading && !error && variants.length === 0 && (
        <div className="p-12 text-center bg-slate-900/40 border border-slate-800 rounded-2xl text-slate-400">
          <p className="text-sm">Aucune variante de stratégie enregistrée dans le backend.</p>
        </div>
      )}

      {/* Grille des Variantes */}
      {!isLoading && !error && variants.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {variants.map((v) => (
            <StrategyCatalogCard key={v.variant_id} variant={v} />
          ))}
        </div>
      )}
    </div>
  );
}
