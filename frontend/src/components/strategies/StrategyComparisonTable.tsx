'use client';

import React, { useState } from 'react';
import { BacktestMetricsResponse, StrategyComparisonItem } from '@/types/strategy_lab';
import { MetricValue } from './MetricValue';
import { StrategyVerdictBadge } from './StrategyVerdictBadge';

interface StrategyComparisonTableProps {
  variants: StrategyComparisonItem[];
  benchmarkBtc?: BacktestMetricsResponse | null;
  syntheticDataUsed?: boolean;
  onSelectVariant?: (variant: StrategyComparisonItem) => void;
}

type SortField = 'rank' | 'net_return' | 'gross_return' | 'cost_drag' | 'turnover' | 'score';
type SortOrder = 'asc' | 'desc';

export function StrategyComparisonTable({
  variants,
  benchmarkBtc,
  syntheticDataUsed = false,
  onSelectVariant,
}: StrategyComparisonTableProps) {
  const [sortField, setSortField] = useState<SortField>('rank');
  const [sortOrder, setSortOrder] = useState<SortOrder>('asc');

  const handleSort = (field: SortField) => {
    if (sortField === field) {
      setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc');
    } else {
      setSortField(field);
      setSortOrder(field === 'rank' ? 'asc' : 'desc');
    }
  };

  // Tri rigoureux : les variantes not_comparable sont TOUJOURS placées à la fin
  const sortedVariants = [...variants].sort((a, b) => {
    // 1. Priorité aux variantes éligibles
    if (a.comparison_eligibility && !b.comparison_eligibility) return -1;
    if (!a.comparison_eligibility && b.comparison_eligibility) return 1;
    if (!a.comparison_eligibility && !b.comparison_eligibility) return 0;

    let aVal: number = 0;
    let bVal: number = 0;

    switch (sortField) {
      case 'rank':
        aVal = a.multi_criteria_rank ?? 999;
        bVal = b.multi_criteria_rank ?? 999;
        return sortOrder === 'asc' ? aVal - bVal : bVal - aVal;
      case 'net_return':
        aVal = a.metrics_total?.net_return ?? -999;
        bVal = b.metrics_total?.net_return ?? -999;
        break;
      case 'gross_return':
        aVal = a.metrics_total?.gross_return ?? -999;
        bVal = b.metrics_total?.gross_return ?? -999;
        break;
      case 'cost_drag':
        aVal = a.cost_drag_pct ?? 999;
        bVal = b.cost_drag_pct ?? 999;
        break;
      case 'turnover':
        aVal = a.turnover_annualized ?? 999;
        bVal = b.turnover_annualized ?? 999;
        break;
      case 'score':
        aVal = a.multi_criteria_score ?? -999;
        bVal = b.multi_criteria_score ?? -999;
        break;
    }

    return sortOrder === 'asc' ? aVal - bVal : bVal - aVal;
  });

  return (
    <div className="bg-slate-900/60 border border-slate-800 rounded-xl overflow-hidden mb-8">
      <div className="p-4 border-b border-slate-800 flex items-center justify-between">
        <div>
          <h3 className="font-semibold text-slate-100 text-sm">Matrice Comparative des Variantes Quantitatives</h3>
          <p className="text-xs text-slate-400">Classées par rang de validation multi-critères. Les variantes inéligibles (warm-up insuffisant) sont isolées en fin de tableau.</p>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-950/80 text-slate-400 border-b border-slate-800 font-medium">
            <tr>
              <th className="p-3 cursor-pointer hover:text-slate-200" onClick={() => handleSort('rank')}>
                Rang Val. {sortField === 'rank' && (sortOrder === 'asc' ? '↑' : '↓')}
              </th>
              <th className="p-3">Variante / Stratégie</th>
              <th className="p-3">Verdict Scientifique</th>
              <th className="p-3 cursor-pointer hover:text-slate-200 text-right" onClick={() => handleSort('score')}>
                Score Validation {sortField === 'score' && (sortOrder === 'asc' ? '↑' : '↓')}
              </th>
              <th className="p-3 cursor-pointer hover:text-slate-200 text-right" onClick={() => handleSort('net_return')}>
                Rendement Net {sortField === 'net_return' && (sortOrder === 'asc' ? '↑' : '↓')}
              </th>
              <th className="p-3 cursor-pointer hover:text-slate-200 text-right" onClick={() => handleSort('gross_return')}>
                Rendement Brut {sortField === 'gross_return' && (sortOrder === 'asc' ? '↑' : '↓')}
              </th>
              <th className="p-3 cursor-pointer hover:text-slate-200 text-right" onClick={() => handleSort('cost_drag')}>
                Cost Drag {sortField === 'cost_drag' && (sortOrder === 'asc' ? '↑' : '↓')}
              </th>
              <th className="p-3 cursor-pointer hover:text-slate-200 text-right" onClick={() => handleSort('turnover')}>
                Turnover Annuel {sortField === 'turnover' && (sortOrder === 'asc' ? '↑' : '↓')}
              </th>
              <th className="p-3 text-right">Max Drawdown</th>
              <th className="p-3 text-center">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60 font-mono">
            {/* Ligne Benchmark BTC Buy & Hold */}
            <tr className="bg-amber-950/20 text-amber-300 font-sans border-b border-amber-500/20">
              <td className="p-3 text-slate-400 font-mono">—</td>
              <td className="p-3 font-semibold flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-amber-400" />
                Benchmark BTC Buy & Hold
              </td>
              <td className="p-3 font-mono text-slate-400 text-xs">
                {benchmarkBtc ? 'BENCHMARK' : 'NON ARCHIVÉ'}
              </td>
              <td className="p-3 text-right text-slate-400 font-mono">—</td>
              <td className="p-3 text-right">
                {benchmarkBtc ? (
                  <MetricValue value={benchmarkBtc.net_return} type="percent" colored showSign digits={2} />
                ) : (
                  <span className="text-slate-500 font-mono">—</span>
                )}
              </td>
              <td className="p-3 text-right">
                {benchmarkBtc ? (
                  <MetricValue value={benchmarkBtc.gross_return ?? benchmarkBtc.net_return} type="percent" colored showSign digits={2} />
                ) : (
                  <span className="text-slate-500 font-mono">—</span>
                )}
              </td>
              <td className="p-3 text-right text-slate-400">
                {benchmarkBtc ? '0,00 %' : '—'}
              </td>
              <td className="p-3 text-right text-slate-400">
                {benchmarkBtc ? '0,00 x' : '—'}
              </td>
              <td className="p-3 text-right">
                {benchmarkBtc ? (
                  <MetricValue value={benchmarkBtc.max_drawdown} type="percent" digits={2} className="text-rose-400" />
                ) : (
                  <span className="text-slate-500 font-mono">—</span>
                )}
              </td>
              <td className="p-3 text-center text-slate-500 text-xs">—</td>
            </tr>

            {/* Liste des variantes */}
            {sortedVariants.map((v) => {
              const isNotComparable = !v.comparison_eligibility;

              return (
                <tr
                  key={v.variant_id}
                  className={`hover:bg-slate-800/40 transition-colors ${
                    v.is_baseline
                      ? 'bg-indigo-950/20 font-medium'
                      : isNotComparable
                      ? 'opacity-60 bg-slate-950/40'
                      : ''
                  }`}
                >
                  <td className="p-3 font-bold text-slate-300">
                    {syntheticDataUsed ? (
                      <span className="text-slate-500 font-normal">—</span>
                    ) : isNotComparable ? (
                      <span className="text-slate-500 font-normal">Exclue</span>
                    ) : (
                      `#${v.multi_criteria_rank ?? '—'}`
                    )}
                  </td>
                  <td className="p-3 font-sans">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-slate-100">{v.name}</span>
                      {v.is_baseline && (
                        <span className="px-1.5 py-0.5 text-[9px] font-bold bg-indigo-500/30 text-indigo-200 border border-indigo-500/50 rounded">
                          BASELINE
                        </span>
                      )}
                    </div>
                    <span className="text-[11px] text-slate-500 font-mono block">{v.variant_id}</span>
                  </td>
                  <td className="p-3 font-sans">
                    {syntheticDataUsed ? (
                      <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-rose-950/80 text-rose-300 border border-rose-500/30">
                        NON EXPLOITABLE (SYNTHÉTIQUE)
                      </span>
                    ) : (
                      <StrategyVerdictBadge verdict={v.selection_verdict} />
                    )}
                  </td>
                  <td className="p-3 text-right font-bold text-slate-200">
                    {syntheticDataUsed ? (
                      <span className="text-slate-500">—</span>
                    ) : (
                      <MetricValue value={v.multi_criteria_score} type="number" digits={2} />
                    )}
                  </td>
                  <td className="p-3 text-right">
                    <MetricValue
                      value={v.metrics_total?.net_return}
                      type="percent"
                      colored
                      showSign
                      digits={2}
                    />
                  </td>
                  <td className="p-3 text-right">
                    <MetricValue
                      value={v.metrics_total?.gross_return}
                      type="percent"
                      digits={2}
                      className="text-slate-300"
                    />
                  </td>
                  <td className="p-3 text-right">
                    <MetricValue
                      value={v.cost_drag_pct}
                      type="percent"
                      digits={2}
                      className={v.cost_drag_pct > 0.03 ? 'text-amber-400' : 'text-slate-400'}
                    />
                  </td>
                  <td className="p-3 text-right">
                    <MetricValue
                      value={v.turnover_annualized}
                      type="number"
                      digits={1}
                      className="text-slate-300"
                    />
                  </td>
                  <td className="p-3 text-right">
                    <MetricValue
                      value={v.metrics_total?.max_drawdown}
                      type="percent"
                      digits={2}
                      className="text-rose-400"
                    />
                  </td>
                  <td className="p-3 text-center font-sans">
                    {onSelectVariant && (
                      <button
                        onClick={() => onSelectVariant(v)}
                        className="px-2.5 py-1 text-xs rounded bg-slate-800 hover:bg-slate-700 text-indigo-300 hover:text-indigo-200 border border-slate-700 transition-colors"
                      >
                        Détails
                      </button>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
