"use client";

import React, { useState } from "react";
import { PaperCycleStatus, PaperLogItem } from "@/types/paperTrading";
import { PaperCycleDetailModal } from "./PaperCycleDetailModal";

interface PaperLogsTableProps {
  logs: PaperLogItem[];
  total: number;
  limit: number;
  offset: number;
  onPageChange: (newOffset: number) => void;
  isLoading?: boolean;
}

export const PaperLogsTable: React.FC<PaperLogsTableProps> = ({
  logs,
  total,
  limit,
  offset,
  onPageChange,
  isLoading = false,
}) => {
  const [selectedLog, setSelectedLog] = useState<PaperLogItem | null>(null);

  const getStatusBadge = (status: PaperCycleStatus | string) => {
    switch (status) {
      case "success":
        return (
          <span className="inline-flex items-center rounded-full bg-emerald-950/60 border border-emerald-700/60 px-2.5 py-0.5 text-[10px] font-bold uppercase text-emerald-400">
            Succès
          </span>
        );
      case "skipped":
        return (
          <span className="inline-flex items-center rounded-full bg-slate-900 border border-slate-700 px-2.5 py-0.5 text-[10px] font-bold uppercase text-slate-400">
            Ignoré
          </span>
        );
      case "already_processed":
        return (
          <span className="inline-flex items-center rounded-full bg-blue-950/60 border border-blue-700/60 px-2.5 py-0.5 text-[10px] font-bold uppercase text-blue-400">
            Déjà Traité
          </span>
        );
      case "degraded":
        return (
          <span className="inline-flex items-center rounded-full bg-amber-950/60 border border-amber-700/60 px-2.5 py-0.5 text-[10px] font-bold uppercase text-amber-400">
            Dégradé
          </span>
        );
      case "error":
        return (
          <span className="inline-flex items-center rounded-full bg-rose-950/60 border border-rose-700/60 px-2.5 py-0.5 text-[10px] font-bold uppercase text-rose-400">
            Erreur
          </span>
        );
      case "aborted":
        return (
          <span className="inline-flex items-center rounded-full bg-red-950/60 border border-red-700/60 px-2.5 py-0.5 text-[10px] font-bold uppercase text-red-400">
            Annulé
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center rounded-full bg-slate-800 px-2 py-0.5 text-[10px] text-slate-300">
            {status}
          </span>
        );
    }
  };

  const totalPages = Math.ceil(total / limit) || 1;
  const currentPage = Math.floor(offset / limit) + 1;

  return (
    <div className="rounded-xl border border-slate-800 bg-[#10101a] p-5 shadow-lg space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 border-b border-slate-800 pb-3">
        <div>
          <h2 className="text-base font-bold text-white tracking-tight flex items-center gap-2">
            <span>📜</span> Journal d'Audit Immuable (Append-Only)
          </h2>
          <p className="text-xs text-slate-400">
            Historique certifié des cycles simulés. Les enregistrements sont en lecture seule et ne peuvent être altérés.
          </p>
        </div>
        <div className="text-xs text-slate-500">
          Total : <span className="font-semibold text-slate-300">{total}</span> entrée{total > 1 ? "s" : ""}
        </div>
      </div>

      {logs.length === 0 ? (
        <div className="py-8 text-center text-xs text-slate-500">
          Aucun journal d'exécution enregistré pour le moment.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-300" data-testid="paper-logs-table">
            <thead className="border-b border-slate-800 bg-slate-950/60 text-[11px] uppercase tracking-wider text-slate-500">
              <tr>
                <th className="py-2.5 px-3">Date Exécution (UTC)</th>
                <th className="py-2.5 px-3">Bougie Signal</th>
                <th className="py-2.5 px-3">Type</th>
                <th className="py-2.5 px-3">Statut</th>
                <th className="py-2.5 px-3">Ordres Simulés</th>
                <th className="py-2.5 px-3">Cash Fictif</th>
                <th className="py-2.5 px-3">Valeur Fictive</th>
                <th className="py-2.5 px-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {logs.map((log) => (
                <tr key={log.id} className="hover:bg-slate-800/30 transition">
                  <td className="py-2.5 px-3 font-mono text-[11px] text-slate-400">
                    {new Date(log.started_at).toLocaleString("fr-FR", {
                      timeZone: "UTC",
                    })}
                  </td>
                  <td className="py-2.5 px-3 font-mono text-slate-300">
                    {log.candle_timestamp}
                  </td>
                  <td className="py-2.5 px-3">
                    <span className="font-semibold text-slate-400">
                      {log.cycle_type === "scheduled" ? "Automatique" : "Manuel"}
                    </span>
                  </td>
                  <td className="py-2.5 px-3">{getStatusBadge(log.status)}</td>
                  <td className="py-2.5 px-3 font-semibold text-slate-200">
                    {log.orders_simulated_count}
                  </td>
                  <td className="py-2.5 px-3 font-mono text-slate-300">
                    {log.cash_after.toFixed(2)} USDT
                  </td>
                  <td className="py-2.5 px-3 font-mono text-slate-300">
                    {log.portfolio_value_after.toFixed(2)} USDT
                  </td>
                  <td className="py-2.5 px-3 text-right">
                    <button
                      onClick={() => setSelectedLog(log)}
                      className="rounded border border-slate-700 bg-slate-800 px-2.5 py-1 text-[11px] text-slate-300 hover:bg-slate-700 hover:text-white transition"
                    >
                      Détails
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between border-t border-slate-800 pt-3 text-xs">
          <button
            onClick={() => onPageChange(Math.max(0, offset - limit))}
            disabled={offset === 0 || isLoading}
            className="rounded border border-slate-800 bg-slate-900 px-3 py-1.5 text-slate-300 hover:bg-slate-800 disabled:opacity-40"
          >
            ← Précédent
          </button>
          <span className="text-slate-500">
            Page {currentPage} sur {totalPages}
          </span>
          <button
            onClick={() => onPageChange(offset + limit)}
            disabled={offset + limit >= total || isLoading}
            className="rounded border border-slate-800 bg-slate-900 px-3 py-1.5 text-slate-300 hover:bg-slate-800 disabled:opacity-40"
          >
            Suivant →
          </button>
        </div>
      )}

      {/* Modal Détails du Cycle */}
      <PaperCycleDetailModal
        log={selectedLog}
        isOpen={selectedLog !== null}
        onClose={() => setSelectedLog(null)}
      />
    </div>
  );
};
