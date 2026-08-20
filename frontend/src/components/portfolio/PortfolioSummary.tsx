import React from "react";
import { Portfolio } from "@/types/portfolio";
import { formatCurrency, formatPct } from "@/lib/formatters";

interface PortfolioSummaryProps {
  portfolio: Portfolio;
}

export function PortfolioSummary({ portfolio }: PortfolioSummaryProps) {
  const isPositivePnl = portfolio.total_pnl >= 0;
  const cashPct = portfolio.total_value > 0 ? portfolio.current_cash / portfolio.total_value : 0;
  const positionsPct = portfolio.total_value > 0 ? portfolio.positions_value / portfolio.total_value : 0;

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {/* 1. Valeur Totale */}
      <div className="rounded-xl border border-[#2a2a3d] bg-[#12121c] p-5 shadow-sm">
        <div className="flex items-center justify-between text-xs text-[#9898b0]">
          <span>Valeur Totale</span>
          <span className="text-base" aria-hidden="true">
            💰
          </span>
        </div>
        <div className="mt-2 text-2xl font-bold tracking-tight text-white">
          {formatCurrency(portfolio.total_value)}
        </div>
        <div className="mt-1 flex items-center gap-1.5 text-xs">
          <span
            className={`font-semibold ${
              isPositivePnl ? "text-emerald-400" : "text-rose-400"
            }`}
          >
            {isPositivePnl ? "+" : ""}
            {formatCurrency(portfolio.total_pnl)} ({formatPct(portfolio.total_pnl_pct, 2, true)})
          </span>
          <span className="text-[#5a5a78]">P&L Total</span>
        </div>
      </div>

      {/* 2. Solde Cash */}
      <div className="rounded-xl border border-[#2a2a3d] bg-[#12121c] p-5 shadow-sm">
        <div className="flex items-center justify-between text-xs text-[#9898b0]">
          <span>Cash Disponible</span>
          <span className="text-base" aria-hidden="true">
            💵
          </span>
        </div>
        <div className="mt-2 text-2xl font-bold tracking-tight text-white">
          {formatCurrency(portfolio.current_cash)}
        </div>
        <div className="mt-1 text-xs text-[#9898b0]">
          <span className="font-medium text-indigo-400">{formatPct(cashPct)}</span> du portefeuille
        </div>
      </div>

      {/* 3. Valeur des Positions */}
      <div className="rounded-xl border border-[#2a2a3d] bg-[#12121c] p-5 shadow-sm">
        <div className="flex items-center justify-between text-xs text-[#9898b0]">
          <span>Positions Actives</span>
          <span className="text-base" aria-hidden="true">
            📊
          </span>
        </div>
        <div className="mt-2 text-2xl font-bold tracking-tight text-white">
          {formatCurrency(portfolio.positions_value)}
        </div>
        <div className="mt-1 text-xs text-[#9898b0]">
          <span className="font-semibold text-white">{portfolio.positions.length}</span> actif(s) (
          {formatPct(positionsPct)})
        </div>
      </div>

      {/* 4. Capital Initial & Risque */}
      <div className="rounded-xl border border-[#2a2a3d] bg-[#12121c] p-5 shadow-sm">
        <div className="flex items-center justify-between text-xs text-[#9898b0]">
          <span>Capital Initial</span>
          <span className="text-base" aria-hidden="true">
            🎯
          </span>
        </div>
        <div className="mt-2 text-2xl font-bold tracking-tight text-white">
          {formatCurrency(portfolio.initial_capital)}
        </div>
        <div className="mt-1 text-xs text-[#9898b0]">
          Réserve cible:{" "}
          <span className="font-medium text-white">
            {formatPct(portfolio.config.cash_reserve_pct)}
          </span>
        </div>
      </div>
    </div>
  );
}
