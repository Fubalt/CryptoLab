import React from 'react';
import { StrategyComparisonResponse } from '@/types/strategy_lab';

interface StrategyMethodologyAlertsProps {
  response: StrategyComparisonResponse;
}

export function StrategyMethodologyAlerts({ response }: StrategyMethodologyAlertsProps) {
  return (
    <div className="space-y-3 mb-8 text-xs">
      {/* Alerte Critique si données synthétiques */}
      {response.synthetic_data_used && (
        <div className="p-4 rounded-xl bg-rose-950/90 border border-rose-500/80 text-rose-200">
          <div className="flex items-center gap-2 font-bold text-sm text-rose-100 mb-1">
            <svg className="w-5 h-5 text-rose-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
            ALERTE CRITIQUE : DONNÉES SYNTHÉTIQUES DÉTECTÉES
          </div>
          <p className="leading-relaxed">
            Ces résultats proviennent de simulations ou de données synthétiques / aléatoires. Les scores, rangs et verdicts financiers sont <strong>neutralisés</strong> et <strong>inutilisables pour une comparaison historique réelle</strong>. Aucun verdict de type <em>robust_candidate</em> ne peut être considéré comme exploitable.
          </p>
        </div>
      )}

      {/* Traçabilité des Données Réelles */}
      <div className="p-3.5 rounded-xl bg-slate-900/80 border border-slate-800 flex flex-wrap items-center justify-between gap-3 text-slate-300">
        <div className="flex items-center gap-2">
          <span className="w-2 h-2 rounded-full bg-emerald-400" />
          <span>Source de données : <strong className="text-slate-100 font-mono">{response.data_source}</strong></span>
          <span className="text-slate-500">•</span>
          <span>Bougies réelles : <strong className="text-slate-100 font-mono">{response.candles_used.toLocaleString('fr-FR')}</strong> bougies</span>
          <span className="text-slate-500">•</span>
          <span>Période : <strong className="text-slate-100 font-mono">{response.data_start}</strong> au <strong className="text-slate-100 font-mono">{response.data_end}</strong> ({response.total_candles_in_dataset} jours)</span>
        </div>
        <div className="text-slate-400 font-mono text-[11px]">
          Moteur : {response.execution_engine_id}
        </div>
      </div>

      {/* Avertissements Scientifiques & Méthodologiques */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
        <div className="p-3 rounded-lg bg-slate-900/60 border border-slate-800 text-slate-400">
          <span className="font-semibold text-slate-300 block mb-1">⚠️ Biais du Survivant ({response.universe_mode})</span>
          {response.survivorship_warning}
        </div>

        <div className="p-3 rounded-lg bg-slate-900/60 border border-slate-800 text-slate-400">
          <span className="font-semibold text-slate-300 block mb-1">⚠️ Risque de Tests Multiples (Data Snooping)</span>
          {response.multiple_testing_warning}
        </div>

        <div className="p-3 rounded-lg bg-slate-900/60 border border-slate-800 text-slate-400">
          <span className="font-semibold text-slate-300 block mb-1">ℹ️ Statut Deflated Sharpe Ratio</span>
          Non implémenté dans ce prototype ({response.deflated_sharpe_status}). Toute surperformance reste conditionnelle.
        </div>
      </div>

      {/* Mention Légale Obligatoire */}
      <div className="p-2.5 rounded-lg bg-indigo-950/30 border border-indigo-500/20 text-indigo-300/80 text-[11px] text-center">
        {response.disclaimer} • Aucune sélection automatique de stratégie pour du trading réel.
      </div>
    </div>
  );
}
