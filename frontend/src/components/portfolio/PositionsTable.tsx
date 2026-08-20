import React from "react";
import { Position } from "@/types/portfolio";
import { formatCurrency, formatDateUTC, formatPct, formatPrice, formatQuantity } from "@/lib/formatters";

interface PositionsTableProps {
  positions: Position[];
  totalPortfolioValue: number;
}

export function PositionsTable({ positions, totalPortfolioValue }: PositionsTableProps) {
  if (positions.length === 0) {
    return (
      <div className="rounded-xl border border-[#2a2a3d] bg-[#12121c] p-8 text-center text-xs text-[#9898b0]">
        Aucune position active. Cliquez sur{" "}
        <strong className="text-indigo-400">« Rééquilibrer le portefeuille »</strong> pour sélectionner
        automatiquement les meilleurs actifs du scanner de marché.
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-xl border border-[#2a2a3d] bg-[#12121c] shadow-sm">
      <div className="border-b border-[#2a2a3d] px-5 py-3.5">
        <h3 className="text-sm font-semibold text-white">
          Positions Actives ({positions.length})
        </h3>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-[#2a2a3d] bg-[#0a0a0f]/60 text-[#9898b0]">
            <tr>
              <th scope="col" className="px-4 py-3 font-medium">Actif</th>
              <th scope="col" className="px-4 py-3 font-medium text-right">Quantité</th>
              <th scope="col" className="px-4 py-3 font-medium text-right">Prix d'Entrée</th>
              <th scope="col" className="px-4 py-3 font-medium text-right">Prix Actuel (Mark)</th>
              <th scope="col" className="px-4 py-3 font-medium text-right">Valeur de Marché</th>
              <th scope="col" className="px-4 py-3 font-medium text-right">P&L Latent</th>
              <th scope="col" className="px-4 py-3 font-medium text-right">Poids</th>
              <th scope="col" className="px-4 py-3 font-medium text-right">Ouverture (UTC)</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#2a2a3d]/50">
            {positions.map((pos) => {
              const isPnlPositive = pos.unrealized_pnl >= 0;
              const weightPct = totalPortfolioValue > 0 ? pos.market_value / totalPortfolioValue : 0;

              return (
                <tr
                  key={pos.id || pos.symbol}
                  className="transition-colors hover:bg-[#1a1a26]/50"
                >
                  <td className="px-4 py-3.5 font-semibold text-white">
                    {pos.symbol}
                  </td>
                  <td className="px-4 py-3.5 text-right font-mono text-[#e8e8f0]">
                    {formatQuantity(pos.quantity)}
                  </td>
                  <td className="px-4 py-3.5 text-right font-mono text-[#9898b0]">
                    {formatPrice(pos.avg_entry_price)}
                  </td>
                  <td className="px-4 py-3.5 text-right font-mono text-white">
                    {formatPrice(pos.current_price)}
                  </td>
                  <td className="px-4 py-3.5 text-right font-semibold text-white">
                    {formatCurrency(pos.market_value)}
                  </td>
                  <td className="px-4 py-3.5 text-right font-mono">
                    <span
                      className={`font-semibold ${
                        isPnlPositive ? "text-emerald-400" : "text-rose-400"
                      }`}
                    >
                      {isPnlPositive ? "+" : ""}
                      {formatCurrency(pos.unrealized_pnl)} ({formatPct(pos.unrealized_pnl_pct, 2, true)})
                    </span>
                  </td>
                  <td className="px-4 py-3.5 text-right font-medium text-indigo-300">
                    {formatPct(weightPct)}
                  </td>
                  <td className="px-4 py-3.5 text-right text-[11px] text-[#5a5a78]">
                    {formatDateUTC(pos.opened_at, false)}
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
