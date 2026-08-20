"use client";

import React from "react";
import { RobustnessConfigResult } from "@/types/backtest";
import { formatCurrency, formatPercent } from "@/lib/formatters";

interface RobustnessMatrixTableProps {
  robustnessMatrix?: RobustnessConfigResult[] | null;
}

export function RobustnessMatrixTable({
  robustnessMatrix,
}: RobustnessMatrixTableProps) {
  if (!robustnessMatrix || robustnessMatrix.length === 0) {
    return (
      <div className="rounded-xl border border-[#2a2a3d] bg-[#12121a] p-6 text-center text-xs text-[#8b8b9e]">
        ℹ️ Robustesse non disponible pour ce run.
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-xs font-bold uppercase tracking-wider text-[#8b8b9e]">
            🔬 Matrice de Robustesse Paramétrique (Sans Sur-Ajustement)
          </h3>
          <p className="text-[11px] text-[#5a5a78]">
            Évaluation comparative neutre de 8 variantes d&apos;intervalles, dérives et coûts.
          </p>
        </div>
      </div>

      <div className="overflow-x-auto rounded-xl border border-[#2a2a3d] bg-[#12121a]">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-[#2a2a3d] bg-[#0a0a0f] text-[#8b8b9e]">
            <tr>
              <th className="px-4 py-3 font-semibold">Configuration</th>
              <th className="px-4 py-3 font-semibold">Intervalle</th>
              <th className="px-4 py-3 font-semibold">Dérive</th>
              <th className="px-4 py-3 font-semibold">Régime Frais</th>
              <th className="px-4 py-3 font-semibold">Rendement Net</th>
              <th className="px-4 py-3 font-semibold">CAGR</th>
              <th className="px-4 py-3 font-semibold">Sharpe</th>
              <th className="px-4 py-3 font-semibold">Max DD</th>
              <th className="px-4 py-3 font-semibold">Trades</th>
              <th className="px-4 py-3 font-semibold text-right">Friction</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#1e1e2d]">
            {robustnessMatrix.map((item, idx) => {
              const isPos = item.net_return >= 0;
              return (
                <tr key={idx} className="hover:bg-[#161622] transition-colors">
                  <td className="px-4 py-3 font-medium text-white">
                    Variante #{idx + 1}
                  </td>
                  <td className="px-4 py-3 text-[#c0c0d0]">{item.rebal_days} jours</td>
                  <td className="px-4 py-3 text-[#c0c0d0]">{(item.drift * 100).toFixed(0)}%</td>
                  <td className="px-4 py-3 text-[#8b8b9e]">{item.cost_mode}</td>
                  <td className={`px-4 py-3 font-mono font-bold ${isPos ? "text-emerald-400" : "text-red-400"}`}>
                    {formatPercent(item.net_return)}
                  </td>
                  <td className="px-4 py-3 font-mono text-[#c0c0d0]">
                    {formatPercent(item.cagr)}
                  </td>
                  <td className="px-4 py-3 font-mono text-white">
                    {item.sharpe.toFixed(2)}
                  </td>
                  <td className="px-4 py-3 font-mono text-red-400">
                    {formatPercent(item.max_dd)}
                  </td>
                  <td className="px-4 py-3 font-mono text-white">
                    {item.trades}
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-amber-300">
                    {formatCurrency(item.total_friction)}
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
