import React from "react";
import { Portfolio } from "@/types/portfolio";
import { formatCurrency, formatPct } from "@/lib/formatters";

interface AllocationChartProps {
  portfolio: Portfolio;
}

const PALETTE = [
  "#6366f1", // Indigo
  "#10b981", // Emerald
  "#3b82f6", // Blue
  "#f59e0b", // Amber
  "#ec4899", // Pink
  "#8b5cf6", // Purple
  "#14b8a6", // Teal
  "#f97316", // Orange
];

export function AllocationChart({ portfolio }: AllocationChartProps) {
  const total = portfolio.total_value;
  if (total <= 0) {
    return (
      <div className="rounded-xl border border-[#2a2a3d] bg-[#12121c] p-6 text-center text-xs text-[#9898b0]">
        Aucune valeur à allouer.
      </div>
    );
  }

  const items = [
    {
      symbol: "Cash (USDT)",
      value: portfolio.current_cash,
      pct: portfolio.current_cash / total,
      color: "#64748b", // Slate
    },
    ...portfolio.positions.map((p, idx) => ({
      symbol: p.symbol,
      value: p.market_value,
      pct: p.market_value / total,
      color: PALETTE[idx % PALETTE.length],
    })),
  ];

  return (
    <div className="space-y-4 rounded-xl border border-[#2a2a3d] bg-[#12121c] p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-white">Répartition du Capital</h3>
        <span className="text-xs text-[#9898b0]">
          Total : <strong className="text-white">{formatCurrency(total)}</strong>
        </span>
      </div>

      {/* Barre segmentée horizontale */}
      <div
        className="flex h-4 w-full overflow-hidden rounded-full bg-[#1a1a26]"
        role="progressbar"
        aria-label="Répartition du portefeuille"
      >
        {items.map((item) => (
          <div
            key={item.symbol}
            style={{
              width: `${Math.max(0, item.pct * 100)}%`,
              backgroundColor: item.color,
            }}
            title={`${item.symbol}: ${formatCurrency(item.value)} (${formatPct(item.pct)})`}
            className="h-full transition-all duration-300 first:rounded-l-full last:rounded-r-full"
          />
        ))}
      </div>

      {/* Légende détaillée */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
        {items.map((item) => (
          <div
            key={item.symbol}
            className="flex items-center gap-2 rounded-lg border border-[#2a2a3d]/50 bg-[#0a0a0f]/40 p-2 text-xs"
          >
            <span
              className="h-3 w-3 shrink-0 rounded-full"
              style={{ backgroundColor: item.color }}
              aria-hidden="true"
            />
            <div className="min-w-0 flex-1">
              <p className="truncate font-semibold text-white">{item.symbol}</p>
              <p className="text-[10px] text-[#9898b0]">
                {formatCurrency(item.value)} ({formatPct(item.pct)})
              </p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
