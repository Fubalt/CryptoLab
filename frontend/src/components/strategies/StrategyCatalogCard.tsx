import React from 'react';
import { StrategyVariantInfo } from '@/types/strategy_lab';

interface StrategyCatalogCardProps {
  variant: StrategyVariantInfo;
}

export function StrategyCatalogCard({ variant }: StrategyCatalogCardProps) {
  const isBaseline = variant.variant_id === 'baseline_momentum';

  return (
    <div className={`rounded-xl border p-5 transition-all ${
      isBaseline
        ? 'bg-gradient-to-b from-indigo-950/40 to-slate-900/60 border-indigo-500/40 shadow-lg shadow-indigo-950/20'
        : 'bg-slate-900/60 border-slate-800/80 hover:border-slate-700/80'
    }`}>
      <div className="flex items-start justify-between gap-3 mb-3">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="font-semibold text-slate-100 text-base">{variant.name}</h3>
            {isBaseline && (
              <span className="px-2 py-0.5 text-[10px] font-bold bg-indigo-500/20 text-indigo-300 border border-indigo-500/40 rounded">
                BASELINE (RÉFÉRENCE)
              </span>
            )}
          </div>
          <span className="text-xs font-mono text-slate-400">{variant.variant_id}</span>
        </div>
        <span className="text-xs font-medium px-2.5 py-1 rounded bg-slate-800 text-slate-300 border border-slate-700">
          Warm-up: <strong className="text-slate-100 font-mono">{variant.warmup_days_required} j</strong>
        </span>
      </div>

      <p className="text-sm text-slate-300 leading-relaxed mb-4">
        {variant.description}
      </p>

      <div className="bg-slate-950/60 rounded-lg p-3 border border-slate-800/60 text-xs">
        <span className="text-slate-400 font-medium block mb-1.5 uppercase tracking-wider text-[10px]">Paramètres de la variante</span>
        <div className="grid grid-cols-2 gap-x-4 gap-y-1 font-mono text-slate-300">
          {Object.entries(variant.params).map(([k, v]) => (
            <div key={k} className="flex justify-between border-b border-slate-800/40 py-0.5">
              <span className="text-slate-400">{k}:</span>
              <span className="font-semibold text-slate-200">{String(v)}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
