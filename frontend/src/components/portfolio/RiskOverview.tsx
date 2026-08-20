import React from "react";
import { PortfolioConfig } from "@/types/portfolio";
import { formatPct } from "@/lib/formatters";

interface RiskOverviewProps {
  config: PortfolioConfig;
}

export function RiskOverview({ config }: RiskOverviewProps) {
  const activeFeePct =
    config.execution_fee_mode === "taker" ? config.taker_fee_pct : config.maker_fee_pct;

  return (
    <div className="rounded-xl border border-[#2a2a3d] bg-[#12121c] p-5 shadow-sm">
      <div className="flex items-center justify-between border-b border-[#2a2a3d] pb-3">
        <h3 className="text-sm font-semibold text-white">Paramètres de Gestion du Risque</h3>
        <span className="rounded bg-indigo-500/10 px-2 py-0.5 text-[11px] font-semibold text-indigo-300">
          Actif
        </span>
      </div>

      <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6 text-xs">
        <div>
          <span className="text-[#9898b0]">Stop-Loss Fixe</span>
          <p className="mt-1 font-mono text-base font-bold text-rose-400">
            -{formatPct(config.stop_loss_pct)}
          </p>
          <span className="text-[10px] text-[#5a5a78]">Clôtures journalières</span>
        </div>

        <div>
          <span className="text-[#9898b0]">Plafond par Actif</span>
          <p className="mt-1 font-mono text-base font-bold text-indigo-300">
            {formatPct(config.max_weight_pct)}
          </p>
          <span className="text-[10px] text-[#5a5a78]">Redistribution plafonnée</span>
        </div>

        <div>
          <span className="text-[#9898b0]">Réserve Minimale Cash</span>
          <p className="mt-1 font-mono text-base font-bold text-emerald-400">
            {formatPct(config.cash_reserve_pct)}
          </p>
          <span className="text-[10px] text-[#5a5a78]">Toujours liquide</span>
        </div>

        <div>
          <span className="text-[#9898b0]">Max Positions</span>
          <p className="mt-1 font-mono text-base font-bold text-white">
            {config.max_positions}
          </p>
          <span className="text-[10px] text-[#5a5a78]">Diversification</span>
        </div>

        <div>
          <span className="text-[#9898b0]">Frais Simulés</span>
          <p className="mt-1 font-mono text-base font-bold text-amber-400">
            {formatPct(activeFeePct, 2)}
          </p>
          <span className="text-[10px] text-[#5a5a78]">Mode {config.execution_fee_mode}</span>
        </div>

        <div>
          <span className="text-[#9898b0]">Seuil de Dérive</span>
          <p className="mt-1 font-mono text-base font-bold text-purple-300">
            {formatPct(config.rebalance_drift_pct)}
          </p>
          <span className="text-[10px] text-[#5a5a78]">Anti-surtrading</span>
        </div>
      </div>
    </div>
  );
}
