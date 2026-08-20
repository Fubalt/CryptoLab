"use client";

import React from "react";
import { ExperimentalConclusion } from "@/types/backtest";
import { formatCurrency } from "@/lib/formatters";

interface ExperimentalConclusionCardProps {
  conclusion: ExperimentalConclusion | null;
  universeMode: string;
}

export function ExperimentalConclusionCard({
  conclusion,
  universeMode,
}: ExperimentalConclusionCardProps) {
  if (!conclusion) return null;

  return (
    <div className="space-y-4 rounded-xl border border-[#2a2a3d] bg-[#12121a] p-6 shadow-sm">
      <div className="flex items-center justify-between border-b border-[#2a2a3d] pb-3">
        <div className="flex items-center gap-2">
          <span className="text-base">📑</span>
          <h3 className="text-sm font-bold uppercase tracking-wider text-white">
            Conclusion Expérimentale de l&apos;Évaluation
          </h3>
        </div>
        <span className="rounded bg-amber-500/10 border border-amber-500/30 px-2.5 py-0.5 text-xs font-semibold text-amber-300">
          Mode : {universeMode} (Biais du survivant)
        </span>
      </div>

      {/* 4 Indicateurs Clés de Conclusion */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-lg border border-[#1e1e2d] bg-[#0a0a0f] p-3">
          <span className="text-xs text-[#8b8b9e]">Surperformance vs BTC</span>
          <div className="mt-1 flex items-center gap-2 font-bold">
            {conclusion.outperformed_btc ? (
              <span className="text-emerald-400">✅ Oui</span>
            ) : (
              <span className="text-red-400">❌ Non (Sous-performance)</span>
            )}
          </div>
        </div>

        <div className="rounded-lg border border-[#1e1e2d] bg-[#0a0a0f] p-3">
          <span className="text-xs text-[#8b8b9e]">Rentabilité Nette (Après Frais)</span>
          <div className="mt-1 flex items-center gap-2 font-bold">
            {conclusion.profitable_net ? (
              <span className="text-emerald-400">✅ Positive</span>
            ) : (
              <span className="text-red-400">❌ Négative (Perte Nette)</span>
            )}
          </div>
        </div>

        <div className="rounded-lg border border-[#1e1e2d] bg-[#0a0a0f] p-3">
          <span className="text-xs text-[#8b8b9e]">Rentabilité Brute (Avant Frais)</span>
          <div className="mt-1 flex items-center gap-2 font-bold">
            {conclusion.profitable_gross ? (
              <span className="text-emerald-400">✅ Positive</span>
            ) : (
              <span className="text-red-400">❌ Négative</span>
            )}
          </div>
        </div>

        <div className="rounded-lg border border-[#1e1e2d] bg-[#0a0a0f] p-3">
          <span className="text-xs text-[#8b8b9e]">Frictions Totales Subies</span>
          <div className="mt-1 font-mono font-bold text-amber-400">
            {formatCurrency(conclusion.total_friction_cost_usdt)}
          </div>
        </div>
      </div>

      <p className="text-xs leading-relaxed text-[#c0c0d0]">
        {conclusion.summary_text}
      </p>

      <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-300">
        ⚠️ {conclusion.sample_period_warning}
      </div>
    </div>
  );
}
