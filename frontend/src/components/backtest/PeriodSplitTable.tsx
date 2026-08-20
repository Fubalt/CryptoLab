"use client";

import React from "react";
import { PeriodSplitMetrics } from "@/types/backtest";
import { formatCurrency, formatPercent } from "@/lib/formatters";

interface PeriodSplitTableProps {
  splits: Record<string, PeriodSplitMetrics> | null;
}

export function PeriodSplitTable({ splits }: PeriodSplitTableProps) {
  if (!splits || Object.keys(splits).length === 0) {
    return (
      <div className="rounded-xl border border-[#2a2a3d] bg-[#12121a] p-6 text-center text-xs text-[#8b8b9e]">
        Aucun découpage par période Train/Val/Test disponible.
      </div>
    );
  }

  const periodLabels: Record<string, string> = {
    train: "1. Train (Apprentissage)",
    validation: "2. Validation (Sélection)",
    test: "3. Test (Évaluation Hors-Échantillon)",
  };

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-xs font-bold uppercase tracking-wider text-[#8b8b9e]">
          ⏳ Performance Séparée par Période (Train / Validation / Test)
        </h3>
        <span className="text-xs text-[#5a5a78]">Zéro fuite temporelle</span>
      </div>

      <div className="overflow-x-auto rounded-xl border border-[#2a2a3d] bg-[#12121a]">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-[#2a2a3d] bg-[#0a0a0f] text-[#8b8b9e]">
            <tr>
              <th className="px-4 py-3 font-semibold">Période</th>
              <th className="px-4 py-3 font-semibold">Dates</th>
              <th className="px-4 py-3 font-semibold">Durée</th>
              <th className="px-4 py-3 font-semibold">Rendement Net</th>
              <th className="px-4 py-3 font-semibold">Rendement Brut</th>
              <th className="px-4 py-3 font-semibold">Benchmark BTC</th>
              <th className="px-4 py-3 font-semibold">Sharpe</th>
              <th className="px-4 py-3 font-semibold">Max DD</th>
              <th className="px-4 py-3 font-semibold">Cost Drag</th>
              <th className="px-4 py-3 font-semibold text-right">Trades</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#1e1e2d]">
            {Object.entries(splits).map(([key, sp]) => {
              const label = periodLabels[key] || key.toUpperCase();
              const isNetPos = sp.net_return >= 0;
              return (
                <tr key={key} className="hover:bg-[#161622] transition-colors">
                  <td className="px-4 py-3 font-bold text-white">{label}</td>
                  <td className="px-4 py-3 font-mono text-[#8b8b9e]">
                    {sp.start_date} → {sp.end_date}
                  </td>
                  <td className="px-4 py-3 text-[#c0c0d0]">{sp.days} jours</td>
                  <td className={`px-4 py-3 font-mono font-bold ${isNetPos ? "text-emerald-400" : "text-red-400"}`}>
                    {formatPercent(sp.net_return)}
                  </td>
                  <td className="px-4 py-3 font-mono text-[#c0c0d0]">
                    {formatPercent(sp.gross_return)}
                  </td>
                  <td className="px-4 py-3 font-mono text-amber-400 font-medium">
                    {formatPercent(sp.benchmark_btc_return)}
                  </td>
                  <td className="px-4 py-3 font-mono text-white">
                    {sp.sharpe ? sp.sharpe.toFixed(2) : "—"}
                  </td>
                  <td className="px-4 py-3 font-mono text-red-400">
                    {formatPercent(sp.max_drawdown)}
                  </td>
                  <td className="px-4 py-3 font-mono text-amber-300">
                    {formatCurrency(sp.cost_drag_usdt)}
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-white">
                    {sp.trade_count}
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
