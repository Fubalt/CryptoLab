"use client";

import React from "react";
import { PaperSchedulerState, PaperStatusResponse } from "@/types/paperTrading";

interface PaperStatusBannerProps {
  status: PaperStatusResponse | null;
  isLoading?: boolean;
}

export const PaperStatusBanner: React.FC<PaperStatusBannerProps> = ({
  status,
  isLoading = false,
}) => {
  const state: PaperSchedulerState = status?.state ?? "stopped";

  const stateConfig: Record<
    PaperSchedulerState,
    { label: string; bg: string; border: string; text: string; dot: string; desc: string }
  > = {
    stopped: {
      label: "ARRÊTÉ",
      bg: "bg-slate-900/60",
      border: "border-slate-700",
      text: "text-slate-300",
      dot: "bg-slate-500",
      desc: "La boucle automatisée est inactive. Aucun cycle récurrent n'est planifié.",
    },
    starting: {
      label: "DÉMARRAGE EN COURS",
      bg: "bg-amber-950/40",
      border: "border-amber-700/60",
      text: "text-amber-300",
      dot: "bg-amber-400 animate-ping",
      desc: "Initialisation des paramètres et lancement de la tâche récurrente.",
    },
    running: {
      label: "EN COURS D'EXÉCUTION",
      bg: "bg-emerald-950/40",
      border: "border-emerald-700/60",
      text: "text-emerald-300",
      dot: "bg-emerald-400 animate-pulse",
      desc: "Boucle active : évaluation périodique des bougies UTC clôturées.",
    },
    stopping: {
      label: "ARRÊT EN COURS",
      bg: "bg-amber-950/40",
      border: "border-amber-700/60",
      text: "text-amber-300",
      dot: "bg-amber-400 animate-ping",
      desc: "Finalisation du cycle en cours avant passage à l'arrêt complet.",
    },
    emergency_stopped: {
      label: "ARRÊT D'URGENCE (KILL SWITCH)",
      bg: "bg-red-950/60",
      border: "border-red-600",
      text: "text-red-300",
      dot: "bg-red-500 animate-ping",
      desc: "Le système est verrouillé en sécurité maximale. Tout cycle est bloqué.",
    },
    degraded: {
      label: "MODE DÉGRADÉ",
      bg: "bg-orange-950/40",
      border: "border-orange-700/60",
      text: "text-orange-300",
      dot: "bg-orange-400 animate-pulse",
      desc: "Données publiques partielles ou retries réseau. Cycles conservateurs uniquement.",
    },
    error: {
      label: "ERREUR FATALE",
      bg: "bg-rose-950/50",
      border: "border-rose-700",
      text: "text-rose-300",
      dot: "bg-rose-500",
      desc: "Incident d'exécution ou anomalie comptable détectée. Rollback effectué.",
    },
  };

  const currentConfig = stateConfig[state] || stateConfig.stopped;

  return (
    <div className="space-y-4">
      {/* ⚠️ Bannière Permanente de Non-Responsabilité & Mode Fictif */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-amber-500/40 bg-amber-950/20 px-4 py-3 text-sm text-amber-200">
        <div className="flex items-center gap-2">
          <span className="text-lg">⚠️</span>
          <div>
            <span className="font-bold tracking-wide">
              SIMULATION FICTIVE — AUCUN ORDRE RÉEL
            </span>{" "}
            <span className="text-xs text-amber-300/80">
              (Données publiques Coinbase Spot uniquement — Portefeuille virtuel local)
            </span>
          </div>
        </div>
        <div className="text-xs text-amber-400/90 font-mono">
          Strictement zéro clé privée • Aucun levier • Aucune marge
        </div>
      </div>

      {/* Carte d'État de la Machine à États */}
      <div
        className={`rounded-xl border p-5 ${currentConfig.bg} ${currentConfig.border} transition-all`}
        data-testid="paper-status-banner"
      >
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
          <div>
            <div className="flex items-center gap-3">
              <span className="text-xs uppercase font-semibold text-slate-400 tracking-wider">
                Machine à États Automatisée
              </span>
              <div className="flex items-center gap-2">
                <span className={`h-2.5 w-2.5 rounded-full ${currentConfig.dot}`} />
                <span
                  className={`text-sm font-bold tracking-wide uppercase ${currentConfig.text}`}
                  data-testid="paper-state-label"
                >
                  {currentConfig.label}
                </span>
              </div>
              {isLoading && (
                <span className="text-xs text-slate-400 animate-spin">⟳</span>
              )}
            </div>
            <p className="mt-1 text-xs text-slate-400">{currentConfig.desc}</p>
          </div>

          <div className="flex flex-wrap items-center gap-4 text-xs">
            <div className="rounded-lg bg-black/40 px-3 py-2 border border-slate-800">
              <span className="text-slate-400">Stratégie : </span>
              <span className="font-semibold text-slate-200">
                {status?.strategy_id ?? "baseline_momentum"}
              </span>
            </div>
            <div className="rounded-lg bg-black/40 px-3 py-2 border border-slate-800">
              <span className="text-slate-400">Intervalle : </span>
              <span className="font-semibold text-slate-200">
                {status?.interval_hours ?? 24}h
              </span>
            </div>
            <div className="rounded-lg bg-black/40 px-3 py-2 border border-slate-800">
              <span className="text-slate-400">Verrou : </span>
              <span
                className={`font-semibold ${
                  status?.lock_active ? "text-amber-400" : "text-slate-400"
                }`}
              >
                {status?.lock_active ? "Actif (occupé)" : "Libre"}
              </span>
            </div>
          </div>
        </div>

        {/* Ligne d'horodatages des cycles */}
        <div className="mt-4 grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3 border-t border-slate-800/80 pt-3 text-xs">
          <div>
            <span className="text-slate-500">Dernier cycle exécuté : </span>
            <span className="font-mono text-slate-300">
              {status?.last_cycle_at_utc
                ? new Date(status.last_cycle_at_utc).toLocaleString("fr-FR", {
                    timeZone: "UTC",
                  }) + " UTC"
                : "—"}
            </span>
          </div>
          <div>
            <span className="text-slate-500">Dernière bougie UTC : </span>
            <span className="font-mono text-slate-300">
              {status?.last_candle_timestamp ?? "—"}
            </span>
          </div>
          <div>
            <span className="text-slate-500">Prochain passage estimé : </span>
            <span className="font-mono text-slate-300">
              {status?.next_cycle_estimated_utc
                ? new Date(status.next_cycle_estimated_utc).toLocaleString("fr-FR", {
                    timeZone: "UTC",
                  }) + " UTC"
                : "— (en attente de démarrage)"}
            </span>
          </div>
        </div>
      </div>
    </div>
  );
};
