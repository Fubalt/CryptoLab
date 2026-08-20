"use client";

import React from "react";
import { BacktestStatusResponse } from "@/types/backtest";

interface BacktestProgressCardProps {
  status: BacktestStatusResponse;
  onCancel: () => Promise<void>;
  isCancelling: boolean;
}

export function BacktestProgressCard({
  status,
  onCancel,
  isCancelling,
}: BacktestProgressCardProps) {
  const isRunning = status.status === "running" || status.status === "pending";

  return (
    <div className="rounded-xl border border-indigo-500/30 bg-indigo-950/20 p-6 shadow-md backdrop-blur-sm">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="relative flex h-3 w-3">
            {isRunning && (
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-indigo-400 opacity-75"></span>
            )}
            <span
              className={`relative inline-flex h-3 w-3 rounded-full ${
                isRunning
                  ? "bg-indigo-500"
                  : status.status === "completed"
                  ? "bg-emerald-500"
                  : status.status === "cancelled"
                  ? "bg-amber-500"
                  : "bg-red-500"
              }`}
            ></span>
          </div>
          <div>
            <h3 className="text-sm font-bold text-white">
              Simulation #{status.run_id} : {status.name}
            </h3>
            <p className="text-xs text-[#8b8b9e]">
              Statut : <span className="font-semibold uppercase text-indigo-300">{status.status}</span>
              {status.current_simulated_date && (
                <> • Date simulée en cours : <span className="font-mono text-white">{status.current_simulated_date}</span></>
              )}
            </p>
          </div>
        </div>

        {isRunning && (
          <button
            onClick={onCancel}
            disabled={isCancelling}
            className="rounded-lg border border-amber-500/40 bg-amber-500/10 px-4 py-1.5 text-xs font-semibold text-amber-300 hover:bg-amber-500/20 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {isCancelling ? "Annulation..." : "⏹️ Annuler la simulation"}
          </button>
        )}
      </div>

      {/* Barre de progression */}
      <div className="mt-4">
        <div className="flex items-center justify-between text-xs text-[#8b8b9e]">
          <span>Progression chronologique</span>
          <span className="font-mono font-bold text-indigo-400">{status.progress_pct.toFixed(1)}%</span>
        </div>
        <div className="mt-1.5 h-2.5 w-full overflow-hidden rounded-full bg-[#1e1e2d]">
          <div
            className="h-full bg-gradient-to-r from-indigo-500 to-purple-500 transition-all duration-300"
            style={{ width: `${Math.min(100, Math.max(0, status.progress_pct))}%` }}
          />
        </div>
      </div>

      {status.error_message && (
        <div className="mt-3 rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-xs text-red-400">
          ⚠️ {status.error_message}
        </div>
      )}
    </div>
  );
}
