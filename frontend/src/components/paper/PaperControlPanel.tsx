"use client";

import React, { useState } from "react";
import { PaperSchedulerState, PaperStatusResponse } from "@/types/paperTrading";
import { ModalType, PaperConfirmationModal } from "./PaperConfirmationModal";

interface PaperControlPanelProps {
  status: PaperStatusResponse | null;
  isLoading?: boolean;
  onStart: () => Promise<void>;
  onStop: () => Promise<void>;
  onEmergencyStop: () => Promise<void>;
  onRunOnce: () => Promise<void>;
  errorMessage?: string | null;
  onClearError?: () => void;
}

export const PaperControlPanel: React.FC<PaperControlPanelProps> = ({
  status,
  isLoading = false,
  onStart,
  onStop,
  onEmergencyStop,
  onRunOnce,
  errorMessage,
  onClearError,
}) => {
  const [activeModal, setActiveModal] = useState<ModalType | null>(null);
  const [actionLoading, setActionLoading] = useState(false);

  const state: PaperSchedulerState = status?.state ?? "stopped";
  const isEmergency = state === "emergency_stopped";
  const isRunning = state === "running";
  const isStarting = state === "starting";
  const isStopping = state === "stopping";
  const isTransitioning = isStarting || isStopping || isLoading || actionLoading;

  const handleOpenModal = (type: ModalType) => {
    if (isTransitioning && type !== "emergency_stop") return;
    setActiveModal(type);
  };

  const handleConfirmAction = async () => {
    if (!activeModal) return;
    setActionLoading(true);
    try {
      if (activeModal === "start") {
        await onStart();
      } else if (activeModal === "stop") {
        await onStop();
      } else if (activeModal === "emergency_stop") {
        await onEmergencyStop();
      } else if (activeModal === "run_once") {
        await onRunOnce();
      }
      setActiveModal(null);
    } finally {
      setActionLoading(false);
    }
  };

  return (
    <div className="rounded-xl border border-slate-800 bg-[#10101a] p-5 shadow-lg space-y-4">
      {/* En-tête du Panneau */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 border-b border-slate-800 pb-3">
        <div>
          <h2 className="text-base font-bold text-white tracking-tight flex items-center gap-2">
            <span>🎮</span> Panneau de Contrôle de la Simulation
          </h2>
          <p className="text-xs text-slate-400">
            Gestion du cycle de vie du scheduler et déclenchement manuel de cycles fictifs.
          </p>
        </div>
      </div>

      {/* Message d'erreur HTTP explicite */}
      {errorMessage && (
        <div
          className="flex items-center justify-between rounded-lg border border-red-500/50 bg-red-950/30 p-3 text-xs text-red-300"
          data-testid="paper-error-alert"
        >
          <div className="flex items-center gap-2">
            <span className="text-base">⚠️</span>
            <span>{errorMessage}</span>
          </div>
          {onClearError && (
            <button
              onClick={onClearError}
              className="text-red-400 hover:text-red-200 font-bold ml-2"
              title="Fermer l'alerte"
            >
              ✕
            </button>
          )}
        </div>
      )}

      {/* Boutons d'Action Principaux */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        {/* Bouton Démarrer */}
        <button
          type="button"
          onClick={() => handleOpenModal("start")}
          disabled={isTransitioning || isRunning || isEmergency}
          className={`flex items-center justify-center gap-2 rounded-lg border px-4 py-3 text-xs font-semibold shadow transition ${
            isRunning
              ? "border-emerald-800/40 bg-emerald-950/20 text-emerald-600 opacity-50 cursor-not-allowed"
              : isEmergency
              ? "border-slate-800 bg-slate-900/40 text-slate-600 cursor-not-allowed"
              : "border-emerald-600/60 bg-emerald-950/40 text-emerald-300 hover:bg-emerald-900/60"
          }`}
          data-testid="start-simulation-btn"
        >
          <span>▶</span> Démarrer la Simulation
        </button>

        {/* Bouton Arrêter */}
        <button
          type="button"
          onClick={() => handleOpenModal("stop")}
          disabled={isTransitioning || (!isRunning && !isEmergency && state !== "degraded" && state !== "error")}
          className={`flex items-center justify-center gap-2 rounded-lg border px-4 py-3 text-xs font-semibold shadow transition ${
            !isRunning && !isEmergency && state !== "degraded" && state !== "error"
              ? "border-slate-800 bg-slate-900/40 text-slate-600 cursor-not-allowed"
              : "border-amber-600/60 bg-amber-950/40 text-amber-300 hover:bg-amber-900/60"
          }`}
          data-testid="stop-simulation-btn"
        >
          <span>⏹</span> {isEmergency ? "Réinitialiser vers Arrêté" : "Arrêter la Simulation"}
        </button>

        {/* Bouton Cycle Fictif Unique (Run-Once) */}
        <button
          type="button"
          onClick={() => handleOpenModal("run_once")}
          disabled={isTransitioning || isEmergency}
          className={`flex items-center justify-center gap-2 rounded-lg border px-4 py-3 text-xs font-semibold shadow transition ${
            isEmergency
              ? "border-slate-800 bg-slate-900/40 text-slate-600 cursor-not-allowed"
              : "border-blue-600/60 bg-blue-950/40 text-blue-300 hover:bg-blue-900/60"
          }`}
          data-testid="run-once-btn"
        >
          <span>⚡</span> Cycle Fictif Unique (Run-Once)
        </button>

        {/* Bouton Arrêt d'Urgence (Kill Switch) — Priorité absolue, jamais bloqué par une transition */}
        <button
          type="button"
          onClick={() => handleOpenModal("emergency_stop")}
          disabled={isEmergency}
          className={`flex items-center justify-center gap-2 rounded-lg border px-4 py-3 text-xs font-bold uppercase tracking-wider shadow transition ${
            isEmergency
              ? "border-red-900 bg-red-950/20 text-red-700 opacity-60 cursor-not-allowed"
              : "border-red-500 bg-red-600 text-white hover:bg-red-500 active:scale-95 shadow-red-950/50"
          }`}
          data-testid="emergency-stop-btn"
        >
          <span>🚨</span> ARRÊT D'URGENCE
        </button>
      </div>

      {/* Modal de Confirmation Contextuel */}
      <PaperConfirmationModal
        isOpen={activeModal !== null}
        type={activeModal || "start"}
        isLoading={actionLoading}
        onConfirm={handleConfirmAction}
        onCancel={() => setActiveModal(null)}
      />
    </div>
  );
};
