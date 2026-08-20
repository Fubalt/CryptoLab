"use client";

import React, { useState } from "react";
import { BacktestTradeResponse } from "@/types/backtest";
import { formatCurrency } from "@/lib/formatters";

interface BacktestTradesTableProps {
  trades: BacktestTradeResponse[];
}

export function BacktestTradesTable({ trades }: BacktestTradesTableProps) {
  const [currentPage, setCurrentPage] = useState(1);
  const pageSize = 15;

  if (!trades || trades.length === 0) {
    return (
      <div className="rounded-xl border border-[#2a2a3d] bg-[#12121a] p-6 text-center text-xs text-[#8b8b9e]">
        Aucune transaction enregistrée pour ce run.
      </div>
    );
  }

  const totalPages = Math.ceil(trades.length / pageSize);
  const currentTrades = trades.slice((currentPage - 1) * pageSize, currentPage * pageSize);

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-xs font-bold uppercase tracking-wider text-[#8b8b9e]">
          📋 Journal d&apos;Audit des Ordres Exécutés ({trades.length} trades)
        </h3>
        <span className="text-xs text-[#5a5a78]">Zéro Look-Ahead (Signal à Close[t] → Exécution à Open[t+1])</span>
      </div>

      <div className="overflow-x-auto rounded-xl border border-[#2a2a3d] bg-[#12121a]">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-[#2a2a3d] bg-[#0a0a0f] text-[#8b8b9e]">
            <tr>
              <th className="px-4 py-3 font-semibold">Symbole</th>
              <th className="px-4 py-3 font-semibold">Sens</th>
              <th className="px-4 py-3 font-semibold">Quantité</th>
              <th className="px-4 py-3 font-semibold">Date Signal</th>
              <th className="px-4 py-3 font-semibold">Prix Signal</th>
              <th className="px-4 py-3 font-semibold">Date Exécution</th>
              <th className="px-4 py-3 font-semibold">Prix Réf (Open)</th>
              <th className="px-4 py-3 font-semibold">Prix Exécuté</th>
              <th className="px-4 py-3 font-semibold">Frais</th>
              <th className="px-4 py-3 font-semibold">Slippage</th>
              <th className="px-4 py-3 font-semibold">Motif</th>
              <th className="px-4 py-3 font-semibold text-right">Impact Net</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#1e1e2d]">
            {currentTrades.map((t, idx) => {
              const isBuy = t.side === "buy";
              return (
                <tr key={idx} className="hover:bg-[#161622] transition-colors">
                  <td className="px-4 py-3 font-bold text-white">{t.symbol}</td>
                  <td className="px-4 py-3">
                    <span
                      className={`inline-flex rounded px-2 py-0.5 text-[10px] font-bold uppercase ${
                        isBuy
                          ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/30"
                          : "bg-red-500/10 text-red-400 border border-red-500/30"
                      }`}
                    >
                      {t.side}
                    </span>
                  </td>
                  <td className="px-4 py-3 font-mono text-[#c0c0d0]">{t.quantity.toFixed(4)}</td>
                  <td className="px-4 py-3 font-mono text-[#8b8b9e]">{t.signal_timestamp}</td>
                  <td className="px-4 py-3 font-mono text-[#8b8b9e]">{formatCurrency(t.signal_price)}</td>
                  <td className="px-4 py-3 font-mono text-white font-medium">{t.execution_timestamp}</td>
                  <td className="px-4 py-3 font-mono text-[#c0c0d0]">{formatCurrency(t.execution_reference_price)}</td>
                  <td className="px-4 py-3 font-mono font-bold text-white">{formatCurrency(t.execution_price)}</td>
                  <td className="px-4 py-3 font-mono text-amber-300">{formatCurrency(t.fees_usdt)}</td>
                  <td className="px-4 py-3 font-mono text-amber-300">{formatCurrency(t.slippage_usdt)}</td>
                  <td className="px-4 py-3 font-mono text-xs text-[#8b8b9e]">{t.reason || "—"}</td>
                  <td className={`px-4 py-3 text-right font-mono font-bold ${t.net_cash_impact_usdt >= 0 ? "text-emerald-400" : "text-red-400"}`}>
                    {formatCurrency(t.net_cash_impact_usdt)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between px-2 pt-2 text-xs">
          <span className="text-[#8b8b9e]">
            Page {currentPage} sur {totalPages}
          </span>
          <div className="flex gap-2">
            <button
              onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
              disabled={currentPage === 1}
              className="rounded bg-[#1e1e2d] px-3 py-1 text-white hover:bg-[#2a2a3d] disabled:opacity-40"
            >
              Précédent
            </button>
            <button
              onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
              disabled={currentPage === totalPages}
              className="rounded bg-[#1e1e2d] px-3 py-1 text-white hover:bg-[#2a2a3d] disabled:opacity-40"
            >
              Suivant
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
