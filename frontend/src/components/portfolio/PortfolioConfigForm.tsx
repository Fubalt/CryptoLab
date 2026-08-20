import React, { useState } from "react";
import { PortfolioConfig } from "@/types/portfolio";
import { api, ApiError } from "@/lib/api";

interface PortfolioConfigFormProps {
  initialConfig: PortfolioConfig;
  onSuccess: (updatedConfig: PortfolioConfig) => void;
  onError: (errorMsg: string) => void;
}

export function PortfolioConfigForm({
  initialConfig,
  onSuccess,
  onError,
}: PortfolioConfigFormProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [config, setConfig] = useState<PortfolioConfig>(initialConfig);
  const [saving, setSaving] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (saving) return; // Anti-double clic
    setSaving(true);

    try {
      const res = await api.portfolio.updateConfig(config);
      onSuccess(res.config);
      setIsOpen(false);
    } catch (err) {
      const msg = err instanceof ApiError ? err.detail : "Erreur lors de la mise à jour de la configuration";
      onError(msg);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="rounded-xl border border-[#2a2a3d] bg-[#12121c] shadow-sm">
      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        className="flex w-full items-center justify-between px-5 py-4 text-left text-xs font-semibold text-white transition-colors hover:bg-[#1a1a26]"
      >
        <span className="flex items-center gap-2">
          <span>⚙️</span>
          <span>Configuration Avancée & Gestion des Risques</span>
        </span>
        <span className="text-xs text-[#9898b0]">{isOpen ? "▲ Masquer" : "▼ Modifier"}</span>
      </button>

      {isOpen && (
        <form onSubmit={handleSubmit} className="border-t border-[#2a2a3d] p-5 text-xs">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {/* Max Positions */}
            <div>
              <label htmlFor="max-positions-input" className="block font-medium text-[#9898b0]">
                Nombre Max de Positions (1 - 10) :
              </label>
              <input
                id="max-positions-input"
                type="number"
                min={1}
                max={10}
                value={config.max_positions}
                onChange={(e) =>
                  setConfig({ ...config, max_positions: parseInt(e.target.value) || 1 })
                }
                className="mt-1 w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-1.5 font-mono text-white focus:border-indigo-500 focus:outline-none"
              />
            </div>

            {/* Réserve de cash */}
            <div>
              <label htmlFor="cash-reserve-input" className="block font-medium text-[#9898b0]">
                Réserve Minimale de Cash (%) :
              </label>
              <input
                id="cash-reserve-input"
                type="number"
                min={0}
                max={90}
                step={1}
                value={config.cash_reserve_pct * 100}
                onChange={(e) =>
                  setConfig({
                    ...config,
                    cash_reserve_pct: (parseFloat(e.target.value) || 0) / 100,
                  })
                }
                className="mt-1 w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-1.5 font-mono text-white focus:border-indigo-500 focus:outline-none"
              />
            </div>

            {/* Plafond par actif */}
            <div>
              <label htmlFor="max-weight-input" className="block font-medium text-[#9898b0]">
                Plafond Max par Actif (%) :
              </label>
              <input
                id="max-weight-input"
                type="number"
                min={5}
                max={100}
                step={1}
                value={config.max_weight_pct * 100}
                onChange={(e) =>
                  setConfig({
                    ...config,
                    max_weight_pct: (parseFloat(e.target.value) || 5) / 100,
                  })
                }
                className="mt-1 w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-1.5 font-mono text-white focus:border-indigo-500 focus:outline-none"
              />
            </div>

            {/* Stop-Loss */}
            <div>
              <label htmlFor="stop-loss-input" className="block font-medium text-[#9898b0]">
                Seuil de Stop-Loss (%) :
              </label>
              <input
                id="stop-loss-input"
                type="number"
                min={1}
                max={90}
                step={1}
                value={config.stop_loss_pct * 100}
                onChange={(e) =>
                  setConfig({
                    ...config,
                    stop_loss_pct: (parseFloat(e.target.value) || 1) / 100,
                  })
                }
                className="mt-1 w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-1.5 font-mono text-white focus:border-indigo-500 focus:outline-none"
              />
            </div>

            {/* Score Minimal */}
            <div>
              <label htmlFor="min-score-input" className="block font-medium text-[#9898b0]">
                Score Minimal de Sélection (0 - 100) :
              </label>
              <input
                id="min-score-input"
                type="number"
                min={0}
                max={100}
                step={5}
                value={config.min_score}
                onChange={(e) =>
                  setConfig({ ...config, min_score: parseFloat(e.target.value) || 0 })
                }
                className="mt-1 w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-1.5 font-mono text-white focus:border-indigo-500 focus:outline-none"
              />
            </div>

            {/* Seuil de Dérive */}
            <div>
              <label htmlFor="drift-input" className="block font-medium text-[#9898b0]">
                Seuil de Tolérance / Dérive (%) :
              </label>
              <input
                id="drift-input"
                type="number"
                min={1}
                max={25}
                step={1}
                value={config.rebalance_drift_pct * 100}
                onChange={(e) =>
                  setConfig({
                    ...config,
                    rebalance_drift_pct: (parseFloat(e.target.value) || 1) / 100,
                  })
                }
                className="mt-1 w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-1.5 font-mono text-white focus:border-indigo-500 focus:outline-none"
              />
            </div>

            {/* Mode de Frais */}
            <div>
              <label htmlFor="fee-mode-select" className="block font-medium text-[#9898b0]">
                Mode d'Exécution des Frais :
              </label>
              <select
                id="fee-mode-select"
                value={config.execution_fee_mode}
                onChange={(e) =>
                  setConfig({
                    ...config,
                    execution_fee_mode: e.target.value as "taker" | "maker",
                  })
                }
                className="mt-1 w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-1.5 text-white focus:border-indigo-500 focus:outline-none"
              >
                <option value="taker">Taker ({config.taker_fee_pct * 100}%)</option>
                <option value="maker">Maker ({config.maker_fee_pct * 100}%)</option>
              </select>
            </div>

            {/* Checkbox Low Confidence */}
            <div className="flex items-center gap-2 pt-5">
              <input
                type="checkbox"
                id="allow_low_conf"
                checked={config.allow_low_confidence}
                onChange={(e) =>
                  setConfig({ ...config, allow_low_confidence: e.target.checked })
                }
                className="h-4 w-4 rounded border-[#2a2a3d] bg-[#0a0a0f] text-indigo-600 focus:ring-indigo-500"
              />
              <label htmlFor="allow_low_conf" className="text-[#9898b0]">
                Autoriser les actifs à faible confiance (<code className="text-white">low</code>)
              </label>
            </div>
          </div>

          <div className="mt-5 flex justify-end gap-2">
            <button
              type="submit"
              disabled={saving}
              className={`rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white transition-all ${
                saving ? "cursor-not-allowed opacity-50" : "hover:bg-indigo-500 active:scale-95"
              }`}
            >
              {saving ? "Enregistrement..." : "💾 Enregistrer la Configuration"}
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
