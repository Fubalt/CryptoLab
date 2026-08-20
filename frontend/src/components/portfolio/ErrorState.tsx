import React from "react";

interface ErrorStateProps {
  message?: string;
  onRetry?: () => void;
}

export function ErrorState({
  message = "Une erreur est survenue lors de la communication avec le serveur.",
  onRetry,
}: ErrorStateProps) {
  return (
    <div
      role="alert"
      className="flex flex-col items-center justify-center gap-4 rounded-xl border border-red-500/30 bg-red-500/10 p-8 text-center"
    >
      <span className="text-3xl" aria-hidden="true">
        ⚠️
      </span>
      <div className="space-y-1">
        <h3 className="text-sm font-semibold text-red-400">Erreur de chargement</h3>
        <p className="text-xs text-red-300/80">{message}</p>
      </div>
      {onRetry && (
        <button
          onClick={onRetry}
          className="rounded-lg bg-red-500/20 px-4 py-2 text-xs font-semibold text-red-200 transition-colors hover:bg-red-500/30 active:scale-95"
        >
          🔄 Réessayer
        </button>
      )}
    </div>
  );
}
