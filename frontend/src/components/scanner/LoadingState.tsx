"use client";

import React from "react";

interface LoadingStateProps {
  message?: string;
}

export const LoadingState: React.FC<LoadingStateProps> = ({
  message = "Analyse et calcul des métriques en cours...",
}) => {
  return (
    <div
      className="flex flex-col items-center justify-center p-12 text-center bg-zinc-900/50 border border-zinc-800 rounded-xl space-y-4"
      role="status"
      aria-live="polite"
      data-testid="loading-state"
    >
      <div className="w-8 h-8 border-2 border-emerald-500 border-t-transparent rounded-full animate-spin" />
      <div>
        <p className="text-sm font-semibold text-zinc-200">{message}</p>
        <p className="text-xs text-zinc-500 mt-1">
          Récupération des chandeliers OHLCV clôturés et scoring mathématique
        </p>
      </div>
    </div>
  );
};
