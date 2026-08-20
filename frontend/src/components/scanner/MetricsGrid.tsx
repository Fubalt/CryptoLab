"use client";

import React from "react";
import { AssetMetrics } from "@/types/asset";

interface MetricsGridProps {
  metrics: AssetMetrics;
}

export const MetricsGrid: React.FC<MetricsGridProps> = ({ metrics }) => {
  const formatPct = (val: number | null, withSign = true) => {
    if (val === null || val === undefined) return "N/A";
    const sign = withSign && val > 0 ? "+" : "";
    return `${sign}${(val * 100).toFixed(2)}%`;
  };

  const formatNum = (val: number | null, decimals = 2) => {
    if (val === null || val === undefined) return "N/A";
    return val.toFixed(decimals);
  };

  const formatUsdt = (val: number | null) => {
    if (val === null || val === undefined) return "N/A";
    if (val >= 1_000_000) return `$${(val / 1_000_000).toFixed(2)}M`;
    if (val >= 1_000) return `$${(val / 1_000).toFixed(1)}k`;
    return `$${val.toFixed(0)}`;
  };

  const cards = [
    {
      title: "Rendements",
      items: [
        { label: "7 jours", val: formatPct(metrics.return_7d), color: (metrics.return_7d ?? 0) >= 0 ? "text-emerald-400" : "text-red-400" },
        { label: "30 jours", val: formatPct(metrics.return_30d), color: (metrics.return_30d ?? 0) >= 0 ? "text-emerald-400" : "text-red-400" },
        { label: "90 jours", val: formatPct(metrics.return_90d), color: (metrics.return_90d ?? 0) >= 0 ? "text-emerald-400" : "text-red-400" },
        { label: "180 jours", val: formatPct(metrics.return_180d), color: (metrics.return_180d ?? 0) >= 0 ? "text-emerald-400" : "text-red-400" },
      ],
      desc: "Variations de cours clôturées",
    },
    {
      title: "Risque & Volatilité",
      items: [
        { label: "Volatilité 30d (ann.)", val: formatPct(metrics.volatility_30d, false), color: "text-zinc-200" },
        { label: "Max Drawdown", val: formatPct(metrics.max_drawdown, false), color: "text-red-400" },
        { label: "Slippage estimé", val: formatPct(metrics.slippage_est, false), color: "text-zinc-300" },
        { label: "Corrélation BTC", val: formatNum(metrics.btc_correlation), color: "text-blue-300" },
      ],
      desc: "Mesures de risque déterministes",
    },
    {
      title: "Performance Ajustée",
      items: [
        { label: "Ratio de Sharpe (30d)", val: formatNum(metrics.sharpe_30d), color: (metrics.sharpe_30d ?? 0) >= 1 ? "text-emerald-400" : "text-zinc-200" },
        { label: "Ratio de Sortino (30d)", val: formatNum(metrics.sortino_30d), color: (metrics.sortino_30d ?? 0) >= 1.5 ? "text-emerald-400" : "text-zinc-200" },
        { label: "Volume moyen", val: formatUsdt(metrics.avg_volume_usdt), color: "text-zinc-200" },
        { label: "Tendance Volume", val: formatPct(metrics.volume_trend), color: (metrics.volume_trend ?? 0) >= 0 ? "text-emerald-400" : "text-amber-400" },
      ],
      desc: "Rendement corrigé de la volatilité",
    },
    {
      title: "Qualité des Données",
      items: [
        { label: "Score Qualité", val: `${(metrics.data_quality ?? 0).toFixed(2)} / 1.0`, color: (metrics.data_quality ?? 0) >= 0.8 ? "text-emerald-400" : "text-amber-400" },
        { label: "Complétude", val: `${(metrics.data_completeness_pct ?? 0).toFixed(1)}%`, color: "text-zinc-200" },
        { label: "Confiance", val: metrics.score_confidence?.toUpperCase() ?? "LOW", color: metrics.score_confidence === "high" ? "text-emerald-400" : metrics.score_confidence === "medium" ? "text-blue-400" : "text-amber-400" },
        { label: "Statut", val: metrics.is_eligible ? "Éligible" : "Exclu", color: metrics.is_eligible ? "text-emerald-400" : "text-zinc-500" },
      ],
      desc: "Continuité temporelle et régularité",
    },
  ];

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4" data-testid="metrics-grid">
      {cards.map((card, idx) => (
        <div
          key={idx}
          className="bg-zinc-900/90 border border-zinc-800 rounded-xl p-4 space-y-3"
        >
          <div className="border-b border-zinc-800 pb-2">
            <h4 className="text-xs font-bold uppercase tracking-wider text-zinc-300">
              {card.title}
            </h4>
            <p className="text-[10px] text-zinc-500">{card.desc}</p>
          </div>
          <div className="space-y-2">
            {card.items.map((item, itemIdx) => (
              <div key={itemIdx} className="flex justify-between items-center text-xs">
                <span className="text-zinc-400">{item.label}</span>
                <span className={`font-semibold ${item.color}`}>{item.val}</span>
              </div>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
};
