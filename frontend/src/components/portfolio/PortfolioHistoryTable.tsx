import React from "react";
import { PortfolioSnapshot } from "@/types/portfolio";
import { formatCurrency, formatDateUTC } from "@/lib/formatters";

interface PortfolioHistoryTableProps {
  snapshots: PortfolioSnapshot[];
}

export function PortfolioHistoryTable({ snapshots }: PortfolioHistoryTableProps) {
  if (snapshots.length === 0) {
    return (
      <div className="rounded-xl border border-[#2a2a3d] bg-[#12121c] p-8 text-center text-xs text-[#9898b0]">
        Aucun instantané dans l'historique du portefeuille.
      </div>
    );
  }

  // Du plus récent au plus ancien pour l'affichage tabulaire
  const sorted = [...snapshots].sort(
    (a, b) => new Date(b.snapshot_at).getTime() - new Date(a.snapshot_at).getTime()
  );

  return (
    <div className="overflow-hidden rounded-xl border border-[#2a2a3d] bg-[#12121c] shadow-sm">
      <div className="border-b border-[#2a2a3d] px-5 py-3.5">
        <h3 className="text-sm font-semibold text-white">
          Instantanés de Valorisation ({snapshots.length})
        </h3>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-[#2a2a3d] bg-[#0a0a0f]/60 text-[#9898b0]">
            <tr>
              <th scope="col" className="px-4 py-3 font-medium">Date (UTC)</th>
              <th scope="col" className="px-4 py-3 font-medium text-right">Valeur Totale</th>
              <th scope="col" className="px-4 py-3 font-medium text-right">Cash</th>
              <th scope="col" className="px-4 py-3 font-medium text-right">Positions</th>
              <th scope="col" className="px-4 py-3 font-medium text-right">P&L Réalisé</th>
              <th scope="col" className="px-4 py-3 font-medium text-right">P&L Latent</th>
              <th scope="col" className="px-4 py-3 font-medium text-right">Actifs</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#2a2a3d]/50">
            {sorted.map((s) => (
              <tr
                key={s.id}
                className="transition-colors hover:bg-[#1a1a26]/50"
              >
                <td className="px-4 py-3 font-mono text-[11px] text-[#9898b0]">
                  {formatDateUTC(s.snapshot_at)}
                </td>
                <td className="px-4 py-3 text-right font-semibold text-white">
                  {formatCurrency(s.total_value)}
                </td>
                <td className="px-4 py-3 text-right font-mono text-[#9898b0]">
                  {formatCurrency(s.cash_value)}
                </td>
                <td className="px-4 py-3 text-right font-mono text-[#9898b0]">
                  {formatCurrency(s.positions_value)}
                </td>
                <td className="px-4 py-3 text-right font-mono">
                  <span className={s.realized_pnl >= 0 ? "text-emerald-400" : "text-rose-400"}>
                    {s.realized_pnl >= 0 ? "+" : ""}
                    {formatCurrency(s.realized_pnl)}
                  </span>
                </td>
                <td className="px-4 py-3 text-right font-mono">
                  <span className={s.unrealized_pnl >= 0 ? "text-emerald-400" : "text-rose-400"}>
                    {s.unrealized_pnl >= 0 ? "+" : ""}
                    {formatCurrency(s.unrealized_pnl)}
                  </span>
                </td>
                <td className="px-4 py-3 text-right font-mono text-white">
                  {s.positions_count}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
