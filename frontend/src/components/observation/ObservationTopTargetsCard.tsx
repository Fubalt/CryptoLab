"use client";

import React from "react";
import { ObservationDecision } from "@/types/observation";
import { formatCurrency } from "@/lib/formatters";

interface ObservationTopTargetsCardProps {
  decisions: ObservationDecision[];
}

export function ObservationTopTargetsCard({ decisions }: ObservationTopTargetsCardProps) {
  const topTargets = decisions
    .filter((d) => d.target_weight_pct > 0)
    .sort((a, b) => b.target_weight_pct - a.target_weight_pct)
    .slice(0, 5);

  if (topTargets.length === 0) {
    return null;
  }

  return (
    <div className="space-y-3 rounded-xl border border-[#2a2a3d] bg-[#12121a] p-6 shadow-sm">
      <div className="flex items-center justify-between border-b border-[#2a2a3d] pb-3">
        <div>
          <h3 className="text-xs font-bold uppercase tracking-wider text-white">
            🎯 Top 5 Actifs Cibles Théoriques (Stratégie &amp; Anti-Corrélation)
          </h3>
          <p className="text-[11px] text-[#8b8b9e]">
            Pondération cible optimale calculée sans ordre exécuté
          </p>
        </div>
        <span className="rounded bg-indigo-500/10 px-2.5 py-1 text-xs font-bold text-indigo-400 border border-indigo-500/20">
          Sélection Théorique
        </span>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-5">
        {topTargets.map((t, idx) => (
          <div
            key={idx}
            className="rounded-lg border border-[#1e1e2d] bg-[#0a0a0f] p-3.5 space-y-2 hover:border-indigo-500/30 transition-all"
          >
            <div className="flex items-center justify-between">
              <span className="font-bold text-white text-sm">{t.symbol}</span>
              <span className="font-mono text-xs font-bold text-indigo-400">
                {t.target_weight_pct.toFixed(1)}%
              </span>
            </div>
            <div className="text-[11px] text-[#8b8b9e] space-y-1">
              <div className="flex justify-between">
                <span>Poids actuel :</span>
                <span className="font-mono text-white">{t.current_weight_pct.toFixed(1)}%</span>
              </div>
              <div className="flex justify-between">
                <span>Montant cible :</span>
                <span className="font-mono text-emerald-400">
                  {formatCurrency(t.estimated_trade_amount_usdt)}
                </span>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
