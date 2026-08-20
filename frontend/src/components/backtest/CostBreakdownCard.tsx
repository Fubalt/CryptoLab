"use client";

import React from "react";
import { BacktestMetricsResponse } from "@/types/backtest";
import { formatCurrency, formatPercent } from "@/lib/formatters";

interface CostBreakdownCardProps {
  metrics: BacktestMetricsResponse | null;
  initialCapital: number;
}

export function CostBreakdownCard({
  metrics,
  initialCapital,
}: CostBreakdownCardProps) {
  if (!metrics) return null;

  const totalFees = metrics.total_fees_usdt ?? 0;
  const totalSlippage = metrics.total_slippage_usdt ?? 0;
  const totalFriction = (metrics.cost_drag_usdt ?? (totalFees + totalSlippage));
  const costDragPct = metrics.cost_drag_pct ?? (totalFriction / (initialCapital || 1));

  return (
    <div className="rounded-xl border border-[#2a2a3d] bg-[#12121a] p-6 shadow-sm">
      <div className="flex items-center justify-between border-b border-[#2a2a3d] pb-3">
        <h3 className="text-xs font-bold uppercase tracking-wider text-amber-400">
          💸 Décomposition des Coûts & Frictions (Cost Drag)
        </h3>
        <span className="font-mono text-xs font-bold text-amber-400">
          Total : {formatCurrency(totalFriction)} ({formatPercent(costDragPct)})
        </span>
      </div>

      <div className="mt-4 grid gap-4 sm:grid-cols-3">
        <div className="rounded-lg border border-[#1e1e2d] bg-[#0a0a0f] p-3.5">
          <span className="text-xs text-[#8b8b9e]">Frais de Courtage (Taker/Maker)</span>
          <div className="mt-1 font-mono text-base font-bold text-white">
            {formatCurrency(totalFees)}
          </div>
          <span className="text-[11px] text-[#5a5a78]">
            {formatPercent(metrics.total_fees_pct)} du capital
          </span>
        </div>

        <div className="rounded-lg border border-[#1e1e2d] bg-[#0a0a0f] p-3.5">
          <span className="text-xs text-[#8b8b9e]">Slippage Directionnel Exécuté</span>
          <div className="mt-1 font-mono text-base font-bold text-white">
            {formatCurrency(totalSlippage)}
          </div>
          <span className="text-[11px] text-[#5a5a78]">
            {formatPercent(metrics.total_slippage_pct)} du capital
          </span>
        </div>

        <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3.5">
          <span className="text-xs text-amber-300">Poids des Frictions sur la Performance</span>
          <div className="mt-1 font-mono text-base font-bold text-amber-400">
            -{formatPercent(costDragPct)}
          </div>
          <span className="text-[11px] text-amber-300/70">
            Écart Rendement Brut vs Net
          </span>
        </div>
      </div>
    </div>
  );
}
