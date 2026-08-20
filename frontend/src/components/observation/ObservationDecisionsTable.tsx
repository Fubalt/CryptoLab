"use client";

import React, { useState } from "react";
import { ObservationDecision, ObservationAction } from "@/types/observation";
import { formatCurrency, formatPercent } from "@/lib/formatters";

interface ObservationDecisionsTableProps {
  decisions: ObservationDecision[];
}

export function ObservationDecisionsTable({ decisions }: ObservationDecisionsTableProps) {
  const [selectedDecision, setSelectedDecision] = useState<ObservationDecision | null>(null);

  if (!decisions || decisions.length === 0) {
    return (
      <div className="rounded-xl border border-[#2a2a3d] bg-[#12121a] p-8 text-center text-xs text-[#8b8b9e]">
        <p className="text-sm font-semibold text-white">Aucune décision simulée disponible</p>
        <p className="mt-1 text-[#5a5a78]">
          Cliquez sur &laquo; Rafraîchir les données de marché &raquo; pour actualiser les signaux théoriques.
        </p>
      </div>
    );
  }

  const getActionBadge = (action: ObservationAction) => {
    switch (action) {
      case "BUY_SIGNAL":
        return (
          <span className="inline-flex rounded px-2 py-0.5 text-[10px] font-bold uppercase bg-emerald-500/10 text-emerald-400 border border-emerald-500/30">
            BUY_SIGNAL (Théorique)
          </span>
        );
      case "SELL_SIGNAL":
        return (
          <span className="inline-flex rounded px-2 py-0.5 text-[10px] font-bold uppercase bg-blue-500/10 text-blue-400 border border-blue-500/30">
            SELL_SIGNAL (Allégement)
          </span>
        );
      case "STOP_LOSS_WARNING":
        return (
          <span className="inline-flex rounded px-2 py-0.5 text-[10px] font-bold uppercase bg-red-500/10 text-red-400 border border-red-500/30">
            STOP_LOSS_WARNING (Alerte)
          </span>
        );
      case "HOLD":
        return (
          <span className="inline-flex rounded px-2 py-0.5 text-[10px] font-bold uppercase bg-[#2a2a3d] text-[#8b8b9e]">
            HOLD (Aligné)
          </span>
        );
      case "DATA_UNAVAILABLE":
        return (
          <span className="inline-flex rounded px-2 py-0.5 text-[10px] font-bold uppercase bg-amber-500/10 text-amber-400 border border-amber-500/30">
            DATA_UNAVAILABLE
          </span>
        );
      default:
        return <span className="rounded bg-[#2a2a3d] px-2 py-0.5 text-[10px] text-[#8b8b9e]">{action}</span>;
    }
  };

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-xs font-bold uppercase tracking-wider text-[#8b8b9e]">
          🧭 Décisions Simulées & Dérives d&apos;Allocation ({decisions.length} actifs)
        </h3>
        <span className="text-xs text-[#5a5a78]">
          Signal théorique non exécuté — aucune recommandation financière
        </span>
      </div>

      <div className="overflow-x-auto rounded-xl border border-[#2a2a3d] bg-[#12121a]">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-[#2a2a3d] bg-[#0a0a0f] text-[#8b8b9e]">
            <tr>
              <th className="px-4 py-3 font-semibold">Symbole</th>
              <th className="px-4 py-3 font-semibold">Action Théorique</th>
              <th className="px-4 py-3 font-semibold">Poids Actuel</th>
              <th className="px-4 py-3 font-semibold">Poids Cible</th>
              <th className="px-4 py-3 font-semibold">Dérive (Δw)</th>
              <th className="px-4 py-3 font-semibold">Montant Théorique</th>
              <th className="px-4 py-3 font-semibold">Frais &amp; Slippage Estimés</th>
              <th className="px-4 py-3 font-semibold">Statut</th>
              <th className="px-4 py-3 font-semibold text-right">Détails</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#1e1e2d]">
            {decisions.map((d, idx) => {
              const isPositiveDrift = d.drift_pct > 0;
              return (
                <tr key={idx} className="hover:bg-[#161622] transition-colors">
                  <td className="px-4 py-3 font-bold text-white">{d.symbol}</td>
                  <td className="px-4 py-3">{getActionBadge(d.action)}</td>
                  <td className="px-4 py-3 font-mono text-[#c0c0d0]">{d.current_weight_pct.toFixed(1)}%</td>
                  <td className="px-4 py-3 font-mono text-indigo-300 font-medium">{d.target_weight_pct.toFixed(1)}%</td>
                  <td className="px-4 py-3 font-mono font-bold">
                    <span className={isPositiveDrift ? "text-emerald-400" : d.drift_pct < 0 ? "text-red-400" : "text-[#8b8b9e]"}>
                      {isPositiveDrift ? `+${d.drift_pct.toFixed(1)}%` : `${d.drift_pct.toFixed(1)}%`}
                    </span>
                  </td>
                  <td className="px-4 py-3 font-mono text-white">
                    {d.estimated_trade_amount_usdt > 0 ? formatCurrency(d.estimated_trade_amount_usdt) : "—"}
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-amber-300/80">
                    {d.estimated_fees_usdt > 0 ? (
                      <span>
                        {formatCurrency(d.estimated_fees_usdt)} <span className="text-[#5a5a78]">(non débité)</span>
                      </span>
                    ) : (
                      "—"
                    )}
                  </td>
                  <td className="px-4 py-3">
                    <span className="rounded bg-indigo-500/10 px-2 py-0.5 text-[10px] font-medium text-indigo-300 border border-indigo-500/20">
                      Non exécuté
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right">
                    <button
                      onClick={() => setSelectedDecision(d)}
                      className="rounded bg-[#1e1e2d] px-2.5 py-1 text-[11px] font-semibold text-[#8b8b9e] hover:bg-[#2a2a3d] hover:text-white transition-colors"
                    >
                      Détails
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Modal Détails du Signal */}
      {selectedDecision && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
          <div className="w-full max-w-lg rounded-xl border border-[#2a2a3d] bg-[#12121a] p-6 shadow-xl space-y-4">
            <div className="flex items-center justify-between border-b border-[#2a2a3d] pb-3">
              <div>
                <h4 className="text-base font-bold text-white">Détail du Signal : {selectedDecision.symbol}</h4>
                <p className="text-xs text-[#8b8b9e]">Généré le {new Date(selectedDecision.generated_at_utc).toLocaleString()} UTC</p>
              </div>
              <button
                onClick={() => setSelectedDecision(null)}
                className="rounded-lg p-1.5 text-[#8b8b9e] hover:bg-[#2a2a3d] hover:text-white"
              >
                ✕
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-[#8b8b9e]">Action Théorique :</span>
                <span>{getActionBadge(selectedDecision.action)}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-[#8b8b9e]">Niveau de Confiance :</span>
                <span className="font-semibold uppercase text-indigo-400">{selectedDecision.confidence}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-[#8b8b9e]">Poids Actuel vs Cible :</span>
                <span className="font-mono text-white">{selectedDecision.current_weight_pct.toFixed(1)}% → {selectedDecision.target_weight_pct.toFixed(1)}%</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-[#8b8b9e]">Montant Théorique d&apos;Arbitrage :</span>
                <span className="font-mono font-bold text-white">{formatCurrency(selectedDecision.estimated_trade_amount_usdt)}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-[#8b8b9e]">Frais &amp; Slippage Estimés (Non Débités) :</span>
                <span className="font-mono text-amber-300">{formatCurrency(selectedDecision.estimated_fees_usdt + selectedDecision.estimated_slippage_usdt)}</span>
              </div>
              <div className="rounded-lg border border-[#1e1e2d] bg-[#0a0a0f] p-3 text-[#c0c0d0]">
                <strong className="text-white block mb-1">Motif Algorithmique :</strong>
                {selectedDecision.reason}
              </div>
            </div>

            <div className="pt-2 text-right">
              <button
                onClick={() => setSelectedDecision(null)}
                className="rounded-lg bg-[#2a2a3d] px-4 py-2 text-xs font-semibold text-white hover:bg-[#3a3a4d]"
              >
                Fermer
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
