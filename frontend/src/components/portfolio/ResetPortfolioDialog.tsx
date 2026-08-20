import React, { useState } from "react";
import { api, ApiError } from "@/lib/api";
import { Portfolio } from "@/types/portfolio";

interface ResetPortfolioDialogProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: (portfolio: Portfolio) => void;
  onError: (errorMsg: string) => void;
}

export function ResetPortfolioDialog({
  isOpen,
  onClose,
  onSuccess,
  onError,
}: ResetPortfolioDialogProps) {
  const [initialCapital, setInitialCapital] = useState<number>(10000);
  const [loading, setLoading] = useState(false);

  if (!isOpen) return null;

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    if (loading) return; // Anti-double clic
    setLoading(true);

    try {
      const updated = await api.portfolio.reset(initialCapital);
      onSuccess(updated);
      onClose();
    } catch (err) {
      const msg = err instanceof ApiError ? err.detail : "Erreur lors de la réinitialisation";
      onError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="reset-dialog-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm"
    >
      <div className="w-full max-w-md rounded-xl border border-[#2a2a3d] bg-[#12121c] p-6 shadow-2xl">
        <div className="flex items-center gap-2 text-rose-400">
          <span className="text-xl" aria-hidden="true">
            ⚠️
          </span>
          <h2 id="reset-dialog-title" className="text-base font-bold text-white">
            Réinitialiser le portefeuille fictif
          </h2>
        </div>

        <div className="mt-3 rounded-lg border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-300">
          <p className="font-semibold">Attention : Cette action clôture immédiatement toutes les positions fictives en cours.</p>
          <p className="mt-1 text-rose-300/80">
            Le solde de trésorerie sera remis au capital initial défini. L'historique d'audit des trades passés restera conservé.
          </p>
        </div>

        <form onSubmit={handleReset} className="mt-4 space-y-4 text-xs">
          <div>
            <label htmlFor="capital-input" className="block font-medium text-[#9898b0]">
              Capital Initial Fictif (USDT) :
            </label>
            <input
              id="capital-input"
              type="number"
              min={100}
              max={10000000}
              step={100}
              value={initialCapital}
              onChange={(e) => setInitialCapital(parseFloat(e.target.value) || 0)}
              required
              className="mt-1.5 w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-2 font-mono text-sm text-white focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div className="flex items-center justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              disabled={loading}
              className="rounded-lg border border-[#2a2a3d] bg-[#1a1a26] px-4 py-2 text-xs font-semibold text-[#9898b0] transition-colors hover:bg-[#2a2a3d] hover:text-white"
            >
              Annuler
            </button>
            <button
              type="submit"
              disabled={loading || initialCapital <= 0}
              className={`inline-flex items-center gap-1.5 rounded-lg bg-rose-600 px-4 py-2 text-xs font-semibold text-white transition-all ${
                loading || initialCapital <= 0
                  ? "cursor-not-allowed opacity-50"
                  : "hover:bg-rose-500 active:scale-95"
              }`}
            >
              {loading ? (
                <>
                  <div className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-white border-t-transparent" />
                  <span>Réinitialisation...</span>
                </>
              ) : (
                <>
                  <span>🔄</span>
                  <span>Confirmer le Reset</span>
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
