import React, { useState } from "react";
import { api, ApiError } from "@/lib/api";
import { RebalanceResponse } from "@/types/portfolio";

interface RebalanceButtonProps {
  onSuccess: (result: RebalanceResponse) => void;
  onError: (errorMsg: string) => void;
}

export function RebalanceButton({ onSuccess, onError }: RebalanceButtonProps) {
  const [loading, setLoading] = useState(false);

  const handleRebalance = async () => {
    if (loading) return; // Anti-double clic
    setLoading(true);

    try {
      const res = await api.portfolio.rebalance();
      onSuccess(res);
    } catch (err) {
      const msg = err instanceof ApiError ? err.detail : "Erreur lors du rééquilibrage";
      onError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <button
      onClick={handleRebalance}
      disabled={loading}
      className={`inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow transition-all ${
        loading
          ? "cursor-not-allowed opacity-50"
          : "hover:bg-indigo-500 active:scale-95"
      }`}
    >
      {loading ? (
        <>
          <div className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-white border-t-transparent" />
          <span>Calcul & Rééquilibrage...</span>
        </>
      ) : (
        <>
          <span>⚖️</span>
          <span>Rééquilibrer le portefeuille</span>
        </>
      )}
    </button>
  );
}
