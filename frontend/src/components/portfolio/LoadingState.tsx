import React from "react";

export function LoadingState({ message = "Chargement du portefeuille..." }: { message?: string }) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="flex flex-col items-center justify-center gap-4 rounded-xl border border-[#2a2a3d] bg-[#12121c] p-12 text-center"
    >
      <div className="h-8 w-8 animate-spin rounded-full border-2 border-indigo-500 border-t-transparent" />
      <p className="text-sm text-[#9898b0]">{message}</p>
    </div>
  );
}
