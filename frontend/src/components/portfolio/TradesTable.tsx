import React from "react";
import { Trade } from "@/types/portfolio";
import { formatCurrency, formatDateUTC, formatPrice, formatQuantity } from "@/lib/formatters";

interface TradesTableProps {
  trades: Trade[];
}

export function TradesTable({ trades }: TradesTableProps) {
  if (trades.length === 0) {
    return (
      <div className="rounded-xl border border-[#2a2a3d] bg-[#12121c] p-8 text-center text-xs text-[#9898b0]">
        Aucun ordre simulé dans le journal d'audit.
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-xl border border-[#2a2a3d] bg-[#12121c] shadow-sm">
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-[#2a2a3d] bg-[#0a0a0f]/60 text-[#9898b0]">
            <tr>
              <th scope="col" className="px-4 py-3 font-medium">Date (UTC)</th>
              <th scope="col" className="px-4 py-3 font-medium">Symbole</th>
              <th scope="col" className="px-4 py-3 font-medium">Type</th>
              <th scope="col" className="px-4 py-3 font-medium text-right">Quantité</th>
              <th scope="col" className="px-4 py-3 font-medium text-right">Prix Réf.</th>
              <th scope="col" className="px-4 py-3 font-medium text-right">Prix Exécuté</th>
              <th scope="col" className="px-4 py-3 font-medium text-right">Frais</th>
              <th scope="col" className="px-4 py-3 font-medium text-right">Slippage</th>
              <th scope="col" className="px-4 py-3 font-medium text-right">Impact Cash Net</th>
              <th scope="col" className="px-4 py-3 font-medium">Motif</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#2a2a3d]/50">
            {trades.map((trade) => {
              const isBuy = trade.side === "buy";

              return (
                <tr
                  key={trade.id}
                  className="transition-colors hover:bg-[#1a1a26]/50"
                >
                  <td className="px-4 py-3 font-mono text-[11px] text-[#9898b0]">
                    {formatDateUTC(trade.executed_at)}
                  </td>
                  <td className="px-4 py-3 font-semibold text-white">
                    {trade.symbol}
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`inline-flex rounded px-2 py-0.5 text-[10px] font-bold uppercase ${
                        isBuy
                          ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"
                          : "bg-rose-500/10 text-rose-400 border border-rose-500/20"
                      }`}
                    >
                      {trade.side}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-[#e8e8f0]">
                    {formatQuantity(trade.quantity)}
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-[#9898b0]">
                    {formatPrice(trade.price_reference)}
                  </td>
                  <td className="px-4 py-3 text-right font-mono font-semibold text-white">
                    {formatPrice(trade.price)}
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-amber-400">
                    {formatCurrency(trade.fees_usdt)}
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-[#9898b0]">
                    {formatCurrency(trade.slippage_usdt)}
                  </td>
                  <td className="px-4 py-3 text-right font-mono font-semibold">
                    <span className={trade.net_cash_impact_usdt >= 0 ? "text-emerald-400" : "text-rose-400"}>
                      {trade.net_cash_impact_usdt >= 0 ? "+" : ""}
                      {formatCurrency(trade.net_cash_impact_usdt)}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-xs text-[#9898b0]">
                    <span className="rounded bg-[#1a1a26] px-2 py-0.5 text-[11px]">
                      {trade.reason || "—"}
                    </span>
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
