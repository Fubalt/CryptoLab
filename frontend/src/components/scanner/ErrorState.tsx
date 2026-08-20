"use client";

import React from "react";

interface ErrorStateProps {
  title?: string;
  message?: string;
  onRetry?: () => void;
}

export const ErrorState: React.FC<ErrorStateProps> = ({
  title = "Erreur de chargement",
  message = "Impossible de récupérer les données du scanner. Vérifiez que le backend FastAPI est démarré.",
  onRetry,
}) => {
  return (
    <div
      className="flex flex-col items-center justify-center p-10 text-center bg-red-950/20 border border-red-900/50 rounded-xl space-y-4"
      role="alert"
      data-testid="error-state"
    >
      <div className="w-12 h-12 rounded-full bg-red-950/60 border border-red-800 flex items-center justify-center text-xl text-red-400">
        ⚠️
      </div>
      <div className="max-w-md space-y-1">
        <h3 className="text-sm font-bold text-red-300">{title}</h3>
        <p className="text-xs text-zinc-400">{message}</p>
      </div>
      {onRetry && (
        <button
          onClick={onRetry}
          className="px-4 py-2 rounded-lg bg-red-900/40 border border-red-700/60 text-red-200 text-xs font-semibold hover:bg-red-900/60 transition"
        >
          🔄 Réessayer
        </button>
      )}
    </div>
  );
};
