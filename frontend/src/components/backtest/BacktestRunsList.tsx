"use client";

import React, { useState } from "react";
import Link from "next/link";
import { BacktestStatusResponse } from "@/types/backtest";

interface BacktestRunsListProps {
  runs: BacktestStatusResponse[];
  onDelete: (runId: number) => Promise<void>;
}

export function BacktestRunsList({ runs, onDelete }: BacktestRunsListProps) {
  const [deletingId, setDeletingId] = useState<number | null>(null);

  if (!runs || runs.length === 0) {
    return (
      <div className="rounded-xl border border-[#2a2a3d] bg-[#12121a] p-8 text-center">
        <p className="text-sm font-semibold text-[#8b8b9e]">
          Aucun run de backtest historique enregistré pour l&apos;instant.
        </p>
        <Link
          href="/backtest"
          className="mt-4 inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-500"
        >
          🚀 Lancer une nouvelle simulation
        </Link>
      </div>
    );
  }

  const handleDelete = async (runId: number) => {
    if (confirm(`Confirmez-vous la suppression du run de backtest #${runId} ?`)) {
      setDeletingId(runId);
      try {
        await onDelete(runId);
      } finally {
        setDeletingId(null);
      }
    }
  };

  return (
    <div className="overflow-x-auto rounded-xl border border-[#2a2a3d] bg-[#12121a]">
      <table className="w-full text-left text-xs">
        <thead className="border-b border-[#2a2a3d] bg-[#0a0a0f] text-[#8b8b9e]">
          <tr>
            <th className="px-4 py-3 font-semibold">ID</th>
            <th className="px-4 py-3 font-semibold">Nom de la simulation</th>
            <th className="px-4 py-3 font-semibold">Mode Univers</th>
            <th className="px-4 py-3 font-semibold">Statut</th>
            <th className="px-4 py-3 font-semibold">Progression</th>
            <th className="px-4 py-3 font-semibold">Date de début</th>
            <th className="px-4 py-3 font-semibold text-right">Actions</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-[#1e1e2d]">
          {runs.map((r) => {
            const isDone = r.status === "completed";
            return (
              <tr key={r.run_id} className="hover:bg-[#161622] transition-colors">
                <td className="px-4 py-3 font-mono font-bold text-white">#{r.run_id}</td>
                <td className="px-4 py-3 font-semibold text-white">
                  <Link href={`/backtest/runs/${r.run_id}`} className="hover:text-indigo-400">
                    {r.name}
                  </Link>
                </td>
                <td className="px-4 py-3">
                  <span className="rounded bg-[#1e1e2d] px-2 py-0.5 text-[11px] text-[#8b8b9e]">
                    {r.universe_mode}
                  </span>
                </td>
                <td className="px-4 py-3">
                  <span
                    className={`inline-flex rounded px-2 py-0.5 text-[10px] font-bold uppercase ${
                      r.status === "completed"
                        ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/30"
                        : r.status === "running"
                        ? "bg-indigo-500/10 text-indigo-400 border border-indigo-500/30 animate-pulse"
                        : r.status === "cancelled"
                        ? "bg-amber-500/10 text-amber-400 border border-amber-500/30"
                        : "bg-red-500/10 text-red-400 border border-red-500/30"
                    }`}
                  >
                    {r.status}
                  </span>
                </td>
                <td className="px-4 py-3 font-mono text-[#c0c0d0]">
                  {r.progress_pct.toFixed(1)}%
                </td>
                <td className="px-4 py-3 font-mono text-[#8b8b9e]">
                  {new Date(r.started_at).toLocaleString("fr-FR")}
                </td>
                <td className="px-4 py-3 text-right space-x-2">
                  <Link
                    href={`/backtest/runs/${r.run_id}`}
                    className="rounded bg-indigo-600/20 px-2.5 py-1 text-xs font-semibold text-indigo-300 hover:bg-indigo-600/30"
                  >
                    {isDone ? "Consulter" : "Détails"}
                  </Link>
                  <button
                    onClick={() => handleDelete(r.run_id)}
                    disabled={deletingId === r.run_id}
                    className="rounded bg-red-500/10 px-2.5 py-1 text-xs font-semibold text-red-400 hover:bg-red-500/20 disabled:opacity-40"
                  >
                    {deletingId === r.run_id ? "..." : "Supprimer"}
                  </button>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
