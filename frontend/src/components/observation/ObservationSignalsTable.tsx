"use client";

import React from "react";
import { ObservationSignal, ObservationConfidence } from "@/types/observation";
import { formatCurrency, formatPercent } from "@/lib/formatters";

interface ObservationSignalsTableProps {
  signals: ObservationSignal[];
}

export function ObservationSignalsTable({ signals }: ObservationSignalsTableProps) {
  if (!signals || signals.length === 0) {
    return null;
  }

  const getConfidenceBadge = (conf: ObservationConfidence) => {
    switch (conf) {
      case "high":
        return <span className="rounded bg-emerald-500/10 px-2 py-0.5 text-[10px] font-bold text-emerald-400 border border-emerald-500/20">HIGH</span>;
      case "medium":
        return <span className="rounded bg-amber-500/10 px-2 py-0.5 text-[10px] font-bold text-amber-400 border border-amber-500/20">MEDIUM</span>;
      case "low":
        return <span className="rounded bg-red-500/10 px-2 py-0.5 text-[10px] font-bold text-red-400 border border-red-500/20">LOW</span>;
    }
  };

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-xs font-bold uppercase tracking-wider text-[#8b8b9e]">
          📊 Signaux Théoriques &amp; Scoring Déterministe ({signals.length} actifs analysés)
        </h3>
        <span className="text-xs text-[#5a5a78]">
          Bougie quotidienne en cours exclue (Données clôturées uniquement)
        </span>
      </div>

      <div className="overflow-x-auto rounded-xl border border-[#2a2a3d] bg-[#12121a]">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-[#2a2a3d] bg-[#0a0a0f] text-[#8b8b9e]">
            <tr>
              <th className="px-4 py-3 font-semibold">Symbole</th>
              <th className="px-4 py-3 font-semibold">Dernier Prix (Close)</th>
              <th className="px-4 py-3 font-semibold">Score (0-100)</th>
              <th className="px-4 py-3 font-semibold">Confiance</th>
              <th className="px-4 py-3 font-semibold">Rendement 7j</th>
              <th className="px-4 py-3 font-semibold">Rendement 30j</th>
              <th className="px-4 py-3 font-semibold">Volatilité 30j</th>
              <th className="px-4 py-3 font-semibold">Max DD</th>
              <th className="px-4 py-3 font-semibold">Corr. BTC</th>
              <th className="px-4 py-3 font-semibold text-right">Qualité Données</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#1e1e2d]">
            {signals.map((s, idx) => {
              const isEligible = s.score >= 40.0;
              return (
                <tr key={idx} className="hover:bg-[#161622] transition-colors">
                  <td className="px-4 py-3 font-bold text-white flex items-center gap-2">
                    <span className={`h-2 w-2 rounded-full ${isEligible ? "bg-emerald-400" : "bg-red-400"}`} />
                    <span>{s.symbol}</span>
                  </td>
                  <td className="px-4 py-3 font-mono text-white">{formatCurrency(s.last_price)}</td>
                  <td className="px-4 py-3 font-mono font-bold text-indigo-400">{s.score.toFixed(1)}/100</td>
                  <td className="px-4 py-3">{getConfidenceBadge(s.score_confidence)}</td>
                  <td className={`px-4 py-3 font-mono ${(s.return_7d ?? 0) >= 0 ? "text-emerald-400" : "text-red-400"}`}>
                    {formatPercent(s.return_7d, 2, true)}
                  </td>
                  <td className={`px-4 py-3 font-mono ${(s.return_30d ?? 0) >= 0 ? "text-emerald-400" : "text-red-400"}`}>
                    {formatPercent(s.return_30d, 2, true)}
                  </td>
                  <td className="px-4 py-3 font-mono text-[#c0c0d0]">{formatPercent(s.volatility)}</td>
                  <td className="px-4 py-3 font-mono text-red-400">{s.max_drawdown !== null ? `-${formatPercent(Math.abs(s.max_drawdown))}` : "—"}</td>
                  <td className="px-4 py-3 font-mono text-[#8b8b9e]">
                    {s.btc_correlation !== null ? s.btc_correlation.toFixed(2) : "—"}
                  </td>
                  <td className="px-4 py-3 font-mono text-right text-emerald-400">
                    {(s.data_quality * 100).toFixed(0)}% <span className="text-[#5a5a78]">({s.candles_used}j)</span>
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
