"use client";

import React from "react";

export type ModalType = "start" | "run_once" | "emergency_stop" | "stop";

interface PaperConfirmationModalProps {
  isOpen: boolean;
  type: ModalType;
  isLoading?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

export const PaperConfirmationModal: React.FC<PaperConfirmationModalProps> = ({
  isOpen,
  type,
  isLoading = false,
  onConfirm,
  onCancel,
}) => {
  if (!isOpen) return null;

  const modalDetails: Record<
    ModalType,
    {
      title: string;
      description: string;
      consequences: string[];
      confirmLabel: string;
      confirmBg: string;
      confirmBorder: string;
      confirmText: string;
    }
  > = {
    start: {
      title: "Démarrer la Simulation Automatisée en Direct",
      description:
        "Vous vous apprêtez à lancer la boucle périodique de paper trading. Le système évaluera automatiquement les bougies clôturées à chaque intervalle et exécutera des ordres simulés sur votre portefeuille virtuel.",
      consequences: [
        "Uniquement sur des fonds fictifs (aucun ordre réel n'est possible).",
        "Modifie la composition et le solde cash de votre portefeuille virtuel.",
        "Chaque cycle sera consigné dans le journal d'audit immuable.",
        "Vous pourrez interrompre ou forcer l'arrêt à tout moment.",
      ],
      confirmLabel: "Confirmer et Démarrer la Simulation",
      confirmBg: "bg-emerald-600 hover:bg-emerald-500",
      confirmBorder: "border-emerald-500",
      confirmText: "text-white",
    },
    run_once: {
      title: "Exécuter un Cycle Fictif Unique (Run-Once)",
      description:
        "Vous demandez l'exécution immédiate et manuelle d'un cycle de calcul complet sur la dernière bougie UTC clôturée disponible.",
      consequences: [
        "Met à jour le portefeuille fictif selon les signaux théoriques du jour.",
        "En cas de cycle déjà traité pour la même date, l'action sera ignorée (idempotence).",
        "Opère sous verrou exclusif sans interférer avec les calculs historiques.",
      ],
      confirmLabel: "Confirmer l'Exécution du Cycle Fictif",
      confirmBg: "bg-blue-600 hover:bg-blue-500",
      confirmBorder: "border-blue-500",
      confirmText: "text-white",
    },
    emergency_stop: {
      title: "🚨 DÉCLENCHER L'ARRÊT D'URGENCE (KILL SWITCH)",
      description:
        "Cette action interrompt immédiatement toute exécution de simulation en cours et verrouille le système dans un état protégé.",
      consequences: [
        "Annule toute tâche d'attente asynchrone.",
        "Bloque tout nouveau cycle de calcul ou ordre simulé.",
        "Nécessite une confirmation de réinitialisation avant tout redémarrage.",
      ],
      confirmLabel: "CONFIRMER L'ARRÊT D'URGENCE",
      confirmBg: "bg-red-600 hover:bg-red-500",
      confirmBorder: "border-red-500",
      confirmText: "text-white font-bold",
    },
    stop: {
      title: "Arrêter la Simulation Automatisée",
      description:
        "Voulez-vous suspendre la boucle périodique de simulation ? Le système terminera proprement toute opération en cours avant de passer à l'état Arrêté.",
      consequences: [
        "Le portefeuille fictif reste dans son état actuel.",
        "Aucun nouveau cycle ne sera planifié.",
      ],
      confirmLabel: "Confirmer l'Arrêt",
      confirmBg: "bg-amber-600 hover:bg-amber-500",
      confirmBorder: "border-amber-500",
      confirmText: "text-white",
    },
  };

  const current = modalDetails[type];

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4 backdrop-blur-sm"
      data-testid="paper-confirmation-modal"
    >
      <div className="w-full max-w-lg rounded-2xl border border-slate-700 bg-[#12121e] p-6 shadow-2xl">
        <h3 className="text-lg font-bold text-white tracking-tight">
          {current.title}
        </h3>

        <p className="mt-3 text-sm text-slate-300 leading-relaxed">
          {current.description}
        </p>

        <div className="mt-4 rounded-xl border border-slate-800 bg-slate-900/60 p-4 text-xs text-slate-400 space-y-2">
          <span className="font-semibold text-slate-300">Rappels de sécurité :</span>
          <ul className="list-disc pl-4 space-y-1">
            {current.consequences.map((c, i) => (
              <li key={i}>{c}</li>
            ))}
          </ul>
        </div>

        <div className="mt-6 flex flex-col-reverse sm:flex-row sm:items-center sm:justify-end gap-3">
          <button
            type="button"
            onClick={onCancel}
            disabled={isLoading}
            className="rounded-lg border border-slate-700 bg-slate-800/80 px-4 py-2.5 text-sm font-medium text-slate-300 hover:bg-slate-700 transition disabled:opacity-50"
            data-testid="modal-cancel-btn"
          >
            Annuler
          </button>
          <button
            type="button"
            onClick={onConfirm}
            disabled={isLoading}
            className={`rounded-lg border px-5 py-2.5 text-sm font-medium shadow-md transition disabled:opacity-50 flex items-center justify-center gap-2 ${current.confirmBg} ${current.confirmBorder} ${current.confirmText}`}
            data-testid="modal-confirm-btn"
          >
            {isLoading ? (
              <>
                <span className="h-4 w-4 rounded-full border-2 border-white border-t-transparent animate-spin" />
                Traitement en cours...
              </>
            ) : (
              current.confirmLabel
            )}
          </button>
        </div>
      </div>
    </div>
  );
};
