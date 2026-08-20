"use client";

import React from "react";
import { ScoreBreakdown } from "@/types/asset";
import { ScoreBadge } from "./ScoreBadge";
import { ConfidenceBadge } from "./ConfidenceBadge";
import { WarningBanner } from "./WarningBanner";

interface ScoreBreakdownCardProps {
  breakdown: ScoreBreakdown | null;
  symbol: string;
}

export const ScoreBreakdownCard: React.FC<ScoreBreakdownCardProps> = ({
  breakdown,
  symbol,
}) => {
  if (!breakdown) {
    return (
      <div className="p-4 bg-zinc-900 border border-zinc-800 rounded-lg text-zinc-400 text-sm">
        Aucun détail de score disponible pour {symbol}.
      </div>
    );
  }

  const rewards = [
    { label: "Ratio de Sharpe 30d", value: breakdown.reward_sharpe, max: 25, desc: "Rendement ajusté du risque global" },
    { label: "Ratio de Sortino 30d", value: breakdown.reward_sortino, max: 15, desc: "Protection contre la baisse" },
    { label: "Momentum 30d", value: breakdown.reward_momentum, max: 10, desc: "Dynamique positive récente" },
    { label: "Liquidité / Volume", value: breakdown.reward_volume, max: 10, desc: "Capacité d'absorption sans impact de prix" },
  ];

  const penalties = [
    { label: "Maximum Drawdown", value: breakdown.penalty_drawdown, max: -25, desc: "Pénalise les pertes historiques sévères" },
    { label: "Volatilité excessive (>60%)", value: breakdown.penalty_volatility, max: -15, desc: "Pénalise le risque de fluctuation extrême" },
    { label: "Qualité des données", value: breakdown.penalty_data_quality, max: -10, desc: "Pénalise le manque d'historique ou trous temporels" },
    { label: "Corrélation BTC (>0.85)", value: breakdown.penalty_btc_correlation, max: -5, desc: "Pénalise la forte dépendance au Bitcoin" },
  ];

  return (
    <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-5 space-y-5" data-testid="score-breakdown-card">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-zinc-800 pb-4">
        <div>
          <h3 className="text-base font-bold text-zinc-100">
            Décomposition du Score — {symbol}
          </h3>
          <p className="text-xs text-zinc-400 mt-0.5">
            Formule mathématique 100% déterministe et explicable (sans modèle boîte noire).
          </p>
        </div>
        <div className="flex items-center gap-3">
          <ConfidenceBadge confidence={breakdown.score_confidence} size="md" />
          <ScoreBadge score={breakdown.final_score} size="lg" showLabel />
        </div>
      </div>

      {/* Avertissement éventuel */}
      {breakdown.warning_message && (
        <WarningBanner
          message={breakdown.warning_message}
          type={breakdown.score_confidence === "low" ? "warning" : "info"}
        />
      )}

      {/* Score de base */}
      <div className="flex items-center justify-between p-3 rounded-lg bg-zinc-800/60 border border-zinc-700/60 text-sm">
        <span className="font-medium text-zinc-200">Score de Base Neutre</span>
        <span className="font-bold text-zinc-100">+{breakdown.base_score.toFixed(1)} pts</span>
      </div>

      {/* Grille Récompenses et Pénalités */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Récompenses */}
        <div className="space-y-3 p-4 rounded-lg bg-emerald-950/20 border border-emerald-900/40">
          <div className="flex items-center justify-between border-b border-emerald-800/40 pb-2">
            <h4 className="text-xs font-bold uppercase tracking-wider text-emerald-400">
              🟢 Récompenses (+{breakdown.total_rewards.toFixed(1)} pts)
            </h4>
          </div>
          <div className="space-y-2.5">
            {rewards.map((r, idx) => (
              <div key={idx} className="flex justify-between items-start text-xs">
                <div>
                  <span className="text-zinc-200 font-medium">{r.label}</span>
                  <p className="text-[11px] text-zinc-400">{r.desc}</p>
                </div>
                <span className="font-bold text-emerald-300 ml-2">
                  +{r.value.toFixed(1)} <span className="text-[10px] text-emerald-500 font-normal">/ +{r.max}</span>
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Pénalités */}
        <div className="space-y-3 p-4 rounded-lg bg-red-950/20 border border-red-900/40">
          <div className="flex items-center justify-between border-b border-red-800/40 pb-2">
            <h4 className="text-xs font-bold uppercase tracking-wider text-red-400">
              🔴 Pénalités ({breakdown.total_penalties.toFixed(1)} pts)
            </h4>
          </div>
          <div className="space-y-2.5">
            {penalties.map((p, idx) => (
              <div key={idx} className="flex justify-between items-start text-xs">
                <div>
                  <span className="text-zinc-200 font-medium">{p.label}</span>
                  <p className="text-[11px] text-zinc-400">{p.desc}</p>
                </div>
                <span className="font-bold text-red-300 ml-2">
                  {p.value.toFixed(1)} <span className="text-[10px] text-red-500 font-normal">/ {p.max}</span>
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Résumé arithmétique */}
      <div className="p-3.5 bg-zinc-950/60 rounded-lg border border-zinc-800 text-xs font-mono flex flex-wrap items-center justify-between text-zinc-300 gap-2">
        <span>
          50.0 (Base) + {breakdown.total_rewards.toFixed(1)} (Récompenses) {breakdown.total_penalties.toFixed(1)} (Pénalités)
        </span>
        <span className="font-bold text-sm text-emerald-400">
          = {breakdown.final_score.toFixed(1)} / 100
        </span>
      </div>
    </div>
  );
};
