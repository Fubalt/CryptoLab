"use client";

import React, { useEffect, useState } from "react";
import { AssetMetrics, OHLCVCandle, ScoreBreakdown } from "@/types/asset";
import { api } from "@/lib/api";
import { ScoreBadge } from "./ScoreBadge";
import { ConfidenceBadge } from "./ConfidenceBadge";
import { WarningBanner } from "./WarningBanner";
import { PriceChart } from "./PriceChart";
import { DrawdownChart } from "./DrawdownChart";
import { MetricsGrid } from "./MetricsGrid";
import { ScoreBreakdownCard } from "./ScoreBreakdownCard";

interface AssetDetailModalProps {
  asset: AssetMetrics | null;
  onClose: () => void;
}

export const AssetDetailModal: React.FC<AssetDetailModalProps> = ({
  asset,
  onClose,
}) => {
  const [candles, setCandles] = useState<OHLCVCandle[]>([]);
  const [breakdown, setBreakdown] = useState<ScoreBreakdown | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!asset) return;

    let isMounted = true;
    setLoading(true);
    setError(null);

    Promise.all([
      api.scanner.getOHLCV(asset.symbol, "1d", 180),
      api.scanner.getScoreBreakdown(asset.symbol),
    ])
      .then(([ohlcvData, breakdownData]) => {
        if (isMounted) {
          setCandles(ohlcvData);
          setBreakdown(breakdownData);
          setLoading(false);
        }
      })
      .catch((err) => {
        if (isMounted) {
          setError(err instanceof Error ? err.message : "Erreur de chargement");
          setLoading(false);
        }
      });

    return () => {
      isMounted = false;
    };
  }, [asset]);

  if (!asset) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 sm:p-6 bg-black/80 backdrop-blur-sm overflow-y-auto"
      role="dialog"
      aria-modal="true"
      aria-labelledby="asset-modal-title"
      data-testid="asset-detail-modal"
    >
      <div
        className="relative w-full max-w-4xl max-h-[90vh] overflow-y-auto bg-zinc-900 border border-zinc-700 rounded-2xl p-6 shadow-2xl space-y-6 text-zinc-100"
      >
        {/* Header */}
        <div className="flex items-center justify-between border-b border-zinc-800 pb-4">
          <div className="flex items-center gap-3">
            <div>
              <h2 id="asset-modal-title" className="text-xl font-bold flex items-center gap-2">
                {asset.symbol}
                <span className="text-xs px-2 py-0.5 rounded bg-zinc-800 text-zinc-400 font-normal">
                  Spot {asset.exchange_id}
                </span>
              </h2>
              <p className="text-xs text-zinc-400 mt-0.5">
                Dernier calcul : {new Date(asset.computed_at).toLocaleString("fr-CA")} UTC
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <ConfidenceBadge confidence={asset.score_confidence} size="md" />
            <ScoreBadge score={asset.score} size="lg" showLabel />
            <button
              onClick={onClose}
              className="p-2 rounded-lg bg-zinc-800 text-zinc-400 hover:text-zinc-100 hover:bg-zinc-700 transition"
              aria-label="Fermer le modal"
            >
              ✕
            </button>
          </div>
        </div>

        {/* Warning Banner */}
        {asset.warning_message && (
          <WarningBanner
            message={asset.warning_message}
            type={asset.score_confidence === "low" ? "warning" : "info"}
          />
        )}

        {/* Loading / Error States */}
        {loading && (
          <div className="py-12 text-center text-xs text-zinc-400 animate-pulse">
            Chargement des graphiques et chandeliers en cours...
          </div>
        )}

        {error && (
          <div className="p-4 rounded-lg bg-red-950/30 border border-red-800 text-xs text-red-300">
            ⚠️ {error}
          </div>
        )}

        {/* Contenu principal */}
        {!loading && (
          <>
            {/* Graphiques */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <PriceChart candles={candles} symbol={asset.symbol} height={180} />
              <DrawdownChart candles={candles} symbol={asset.symbol} height={180} />
            </div>

            {/* Grille de métriques */}
            <MetricsGrid metrics={asset} />

            {/* Décomposition du score */}
            <ScoreBreakdownCard breakdown={breakdown} symbol={asset.symbol} />

            {/* Avertissement éducatif */}
            <div className="p-3.5 bg-zinc-950/60 rounded-xl border border-zinc-800 text-[11px] text-zinc-400 leading-relaxed">
              🎓 <span className="font-semibold text-zinc-300">Note Pédagogique :</span> Ce rapport et ce score sont générés à des fins d'apprentissage et de simulation (Paper Trading). Les performances passées ne préjugent pas des performances futures.
            </div>
          </>
        )}
      </div>
    </div>
  );
};
