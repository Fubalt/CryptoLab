"use client";

import React from "react";
import { Portfolio } from "@/types/portfolio";
import { PaperStatusResponse } from "@/types/paperTrading";

interface PaperMetricsCardsProps {
  portfolio: Portfolio | null;
  status: PaperStatusResponse | null;
}

export const PaperMetricsCards: React.FC<PaperMetricsCardsProps> = ({
  portfolio,
  status,
}) => {
  const isLoaded = portfolio !== null;
  const initialCapital = portfolio?.initial_capital;
  const currentCash = portfolio?.current_cash;
  const totalValue = portfolio?.total_value;
  const pnlUsdt =
    isLoaded && totalValue !== undefined && initialCapital !== undefined
      ? totalValue - initialCapital
      : null;
  const pnlPct =
    isLoaded && pnlUsdt !== null && initialCapital && initialCapital > 0
      ? (pnlUsdt / initialCapital) * 100
      : null;
  const activePositionsCount =
    portfolio?.positions?.filter((p) => !p.is_closed).length ?? 0;

  return (
    <div className="grid grid-cols-2 sm:grid-cols-2 md:grid-cols-4 gap-3">
      {/* Valeur Totale Virtuelle */}
      <div className="rounded-xl border border-slate-800 bg-[#12121e] p-4">
        <span className="text-xs text-slate-400 font-medium">
          Valeur Totale Simulée
        </span>
        <div className="mt-1 text-lg sm:text-xl font-bold font-mono text-white" data-testid="metric-total-value">
          {isLoaded && totalValue !== undefined ? (
            <>
              {totalValue.toLocaleString("fr-FR", {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2,
              })}{" "}
              <span className="text-xs text-slate-500 font-normal">USDT</span>
            </>
          ) : (
            <span className="text-slate-500 font-normal">—</span>
          )}
        </div>
        <div className="mt-1 text-xs text-slate-500">
          {isLoaded && initialCapital !== undefined ? (
            `Capital initial : ${initialCapital.toLocaleString("fr-FR")} USDT`
          ) : (
            "En attente des données..."
          )}
        </div>
      </div>

      {/* Cash Fictif Disponible */}
      <div className="rounded-xl border border-slate-800 bg-[#12121e] p-4">
        <span className="text-xs text-slate-400 font-medium">
          Solde Cash Fictif
        </span>
        <div className="mt-1 text-lg sm:text-xl font-bold font-mono text-emerald-400" data-testid="metric-cash">
          {isLoaded && currentCash !== undefined ? (
            <>
              {currentCash.toLocaleString("fr-FR", {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2,
              })}{" "}
              <span className="text-xs text-slate-500 font-normal">USDT</span>
            </>
          ) : (
            <span className="text-slate-500 font-normal">—</span>
          )}
        </div>
        <div className="mt-1 text-xs text-slate-500">
          Fonds de réserve & liquidité
        </div>
      </div>

      {/* P&L Fictif Réalisé */}
      <div className="rounded-xl border border-slate-800 bg-[#12121e] p-4">
        <span className="text-xs text-slate-400 font-medium">
          P&L Théorique Total
        </span>
        <div
          className={`mt-1 text-lg sm:text-xl font-bold font-mono ${
            pnlUsdt !== null && pnlUsdt >= 0 ? "text-emerald-400" : "text-rose-400"
          }`}
          data-testid="metric-pnl"
        >
          {isLoaded && pnlUsdt !== null && pnlPct !== null ? (
            <>
              {pnlUsdt >= 0 ? "+" : ""}
              {pnlUsdt.toLocaleString("fr-FR", {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2,
              })}{" "}
              <span className="text-xs font-normal">
                ({pnlPct >= 0 ? "+" : ""}
                {pnlPct.toFixed(2)}%)
              </span>
            </>
          ) : (
            <span className="text-slate-500 font-normal">—</span>
          )}
        </div>
        <div className="mt-1 text-xs text-slate-500">
          {isLoaded ? (
            `${activePositionsCount} position${activePositionsCount > 1 ? "s" : ""} active${activePositionsCount > 1 ? "s" : ""}`
          ) : (
            "—"
          )}
        </div>
      </div>

      {/* Compteurs d'Audit des Cycles */}
      <div className="rounded-xl border border-slate-800 bg-[#12121e] p-4">
        <span className="text-xs text-slate-400 font-medium">
          Statistiques des Cycles
        </span>
        <div className="mt-2 grid grid-cols-4 gap-1 text-center font-mono">
          <div className="rounded bg-emerald-950/40 p-1 border border-emerald-800/40">
            <div className="text-xs font-bold text-emerald-400">
              {status?.success_count ?? 0}
            </div>
            <div className="text-[9px] text-emerald-300/70">Succès</div>
          </div>
          <div className="rounded bg-slate-900 p-1 border border-slate-800">
            <div className="text-xs font-bold text-slate-300">
              {status?.skipped_count ?? 0}
            </div>
            <div className="text-[9px] text-slate-400">Ignorés</div>
          </div>
          <div className="rounded bg-amber-950/40 p-1 border border-amber-800/40">
            <div className="text-xs font-bold text-amber-400">
              {status?.degraded_count ?? 0}
            </div>
            <div className="text-[9px] text-amber-300/70">Dégradés</div>
          </div>
          <div className="rounded bg-rose-950/40 p-1 border border-rose-800/40">
            <div className="text-xs font-bold text-rose-400">
              {status?.error_count ?? 0}
            </div>
            <div className="text-[9px] text-rose-300/70">Erreurs</div>
          </div>
        </div>
      </div>
    </div>
  );
};
