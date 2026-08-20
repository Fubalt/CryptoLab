"use client";

import React from "react";
import { PaperLogItem } from "@/types/paperTrading";

interface PaperCycleDetailModalProps {
  log: PaperLogItem | null;
  isOpen: boolean;
  onClose: () => void;
}

export const PaperCycleDetailModal: React.FC<PaperCycleDetailModalProps> = ({
  log,
  isOpen,
  onClose,
}) => {
  if (!isOpen || !log) return null;

  let metadata: Record<string, unknown> = {};
  if (log.metadata_json) {
    try {
      metadata = JSON.parse(log.metadata_json);
    } catch {
      metadata = {};
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4 backdrop-blur-sm"
      data-testid="paper-cycle-detail-modal"
    >
      <div className="w-full max-w-2xl rounded-2xl border border-slate-700 bg-[#12121e] p-6 shadow-2xl space-y-4 max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between border-b border-slate-800 pb-3">
          <div>
            <h3 className="text-base font-bold text-white tracking-tight flex items-center gap-2">
              <span>📋</span> Détails du Cycle Simulée : <span className="font-mono text-xs text-slate-400">{log.cycle_id}</span>
            </h3>
            <div className="text-xs text-slate-500">
              Type : <span className="font-semibold text-slate-300">{log.cycle_type}</span> • Date Bougie :{" "}
              <span className="font-mono text-slate-300">{log.candle_timestamp}</span>
            </div>
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            ✕
          </button>
        </div>

        {/* Métriques Clés */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs">
          <div className="rounded-lg bg-slate-900/80 p-3 border border-slate-800">
            <span className="text-slate-500">Statut :</span>
            <div className="font-bold text-slate-200 uppercase mt-0.5">{log.status}</div>
          </div>
          <div className="rounded-lg bg-slate-900/80 p-3 border border-slate-800">
            <span className="text-slate-500">Ordres Simulés :</span>
            <div className="font-bold text-slate-200 mt-0.5">{log.orders_simulated_count}</div>
          </div>
          <div className="rounded-lg bg-slate-900/80 p-3 border border-slate-800">
            <span className="text-slate-500">Frais Estimés :</span>
            <div className="font-bold text-slate-200 mt-0.5">{log.fees_usdt.toFixed(4)} USDT</div>
          </div>
          <div className="rounded-lg bg-slate-900/80 p-3 border border-slate-800">
            <span className="text-slate-500">Slippage Estimé :</span>
            <div className="font-bold text-slate-200 mt-0.5">{log.slippage_usdt.toFixed(4)} USDT</div>
          </div>
        </div>

        {/* Variations Comptables Fictives */}
        <div className="rounded-xl border border-slate-800 bg-black/40 p-4 space-y-2 text-xs">
          <span className="font-semibold text-slate-300">Évolution du Portefeuille Virtuel :</span>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-slate-400">
            <div>
              Cash Fictif : <span className="font-mono text-slate-200">{log.cash_before.toFixed(2)}</span> →{" "}
              <span className="font-mono text-emerald-400">{log.cash_after.toFixed(2)} USDT</span>
            </div>
            <div>
              Valeur Totale : <span className="font-mono text-slate-200">{log.portfolio_value_before.toFixed(2)}</span> →{" "}
              <span className="font-mono text-emerald-400">{log.portfolio_value_after.toFixed(2)} USDT</span>
            </div>
          </div>
        </div>

        {/* Motif d'omission ou erreur si présent */}
        {log.skip_reason && (
          <div className="rounded-lg border border-amber-800/40 bg-amber-950/20 p-3 text-xs text-amber-300">
            <span className="font-semibold">Motif d'omission : </span>
            {log.skip_reason}
          </div>
        )}

        {log.error_message && (
          <div className="rounded-lg border border-red-800/40 bg-red-950/20 p-3 text-xs text-red-300">
            <span className="font-semibold">Erreur consignée : </span>
            {log.error_message}
          </div>
        )}

        {/* Métadonnées JSON complètes */}
        <div className="space-y-1">
          <span className="text-xs font-semibold text-slate-400">Métadonnées d'exécution & signaux :</span>
          <pre className="rounded-lg border border-slate-800 bg-black/60 p-3 text-[11px] font-mono text-slate-300 overflow-x-auto max-h-48">
            {JSON.stringify(metadata, null, 2)}
          </pre>
        </div>

        <div className="flex justify-end pt-2">
          <button
            onClick={onClose}
            className="rounded-lg bg-slate-800 px-4 py-2 text-xs font-medium text-slate-200 hover:bg-slate-700"
          >
            Fermer
          </button>
        </div>
      </div>
    </div>
  );
};
