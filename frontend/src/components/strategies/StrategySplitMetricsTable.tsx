import React from 'react';
import { PeriodSplitMetrics } from '@/types/strategy_lab';
import { MetricValue } from './MetricValue';

interface StrategySplitMetricsTableProps {
  splits: Record<string, PeriodSplitMetrics>;
  variantName: string;
}

export function StrategySplitMetricsTable({ splits, variantName }: StrategySplitMetricsTableProps) {
  const splitKeys = ['train', 'validation', 'test'];

  return (
    <div className="bg-slate-900/60 border border-slate-800 rounded-xl overflow-hidden mb-6">
      <div className="p-3.5 border-b border-slate-800 bg-slate-950/40 flex items-center justify-between">
        <h4 className="text-xs font-semibold text-slate-200">
          Décomposition Temporelle Étanchée : <span className="text-indigo-300">{variantName}</span>
        </h4>
        <span className="text-[10px] text-slate-500 font-mono">Train (In-sample) • Validation (Sélection) • Test (Out-of-sample)</span>
      </div>

      <table className="w-full text-left text-xs font-mono">
        <thead className="bg-slate-950/80 text-slate-400 border-b border-slate-800 font-medium">
          <tr>
            <th className="p-2.5 font-sans">Période (Split)</th>
            <th className="p-2.5">Dates & Jours</th>
            <th className="p-2.5 text-right">Rendement Net</th>
            <th className="p-2.5 text-right">Rendement Brut</th>
            <th className="p-2.5 text-right">Sharpe Net</th>
            <th className="p-2.5 text-right">Sortino</th>
            <th className="p-2.5 text-right">Max Drawdown</th>
            <th className="p-2.5 text-right">Cost Drag</th>
            <th className="p-2.5 text-right">Benchmark BTC</th>
            <th className="p-2.5 text-right">Trades</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-800/50">
          {splitKeys.map((key) => {
            const split = splits[key];
            if (!split) return null;

            const isVal = key === 'validation';
            const isTest = key === 'test';

            return (
              <tr
                key={key}
                className={`hover:bg-slate-800/30 ${
                  isVal ? 'bg-indigo-950/20' : isTest ? 'bg-amber-950/10' : ''
                }`}
              >
                <td className="p-2.5 font-sans font-semibold capitalize text-slate-200 flex items-center gap-1.5">
                  <span className={`w-1.5 h-1.5 rounded-full ${
                    key === 'train' ? 'bg-slate-400' : isVal ? 'bg-indigo-400' : 'bg-amber-400'
                  }`} />
                  {key}
                  {isVal && <span className="text-[9px] px-1 bg-indigo-500/20 text-indigo-300 rounded">Sélection</span>}
                  {isTest && <span className="text-[9px] px-1 bg-amber-500/20 text-amber-300 rounded">Scellé</span>}
                </td>
                <td className="p-2.5 text-slate-400 text-[11px]">
                  {split.start_date} $\to$ {split.end_date} ({split.days}j)
                </td>
                <td className="p-2.5 text-right">
                  <MetricValue value={split.net_return} type="percent" colored showSign digits={2} />
                </td>
                <td className="p-2.5 text-right text-slate-300">
                  <MetricValue value={split.gross_return} type="percent" digits={2} />
                </td>
                <td className="p-2.5 text-right text-slate-200">
                  <MetricValue value={split.sharpe} type="ratio" digits={2} />
                </td>
                <td className="p-2.5 text-right text-slate-300">
                  <MetricValue value={split.sortino} type="ratio" digits={2} />
                </td>
                <td className="p-2.5 text-right text-rose-400">
                  <MetricValue value={split.max_drawdown} type="percent" digits={2} />
                </td>
                <td className="p-2.5 text-right text-slate-400">
                  <MetricValue value={split.cost_drag_pct} type="percent" digits={2} />
                </td>
                <td className="p-2.5 text-right">
                  <MetricValue value={split.benchmark_btc_return} type="percent" showSign digits={2} className="text-amber-400" />
                </td>
                <td className="p-2.5 text-right text-slate-300">
                  {split.trade_count}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
