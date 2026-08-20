"use client";

import React from "react";
import { ScoreConfidence } from "@/types/asset";

interface ConfidenceBadgeProps {
  confidence: ScoreConfidence;
  size?: "sm" | "md";
  showIcon?: boolean;
}

export const ConfidenceBadge: React.FC<ConfidenceBadgeProps> = ({
  confidence,
  size = "md",
  showIcon = true,
}) => {
  const config = {
    low: {
      label: "Confiance Faible",
      shortLabel: "Faible",
      icon: "⚠️",
      className:
        "bg-amber-500/10 text-amber-300 border-amber-500/40 hover:bg-amber-500/20",
      tooltip:
        "Historique < 30 jours ou données dégradées. Ce score n'est pas statistiquement robuste.",
    },
    medium: {
      label: "Confiance Modérée",
      shortLabel: "Moyenne",
      icon: "ℹ️",
      className:
        "bg-blue-500/10 text-blue-300 border-blue-500/40 hover:bg-blue-500/20",
      tooltip:
        "Historique >= 30 jours mais < 180 jours. Données adaptées pour le court/moyen terme.",
    },
    high: {
      label: "Confiance Élevée",
      shortLabel: "Élevée",
      icon: "✅",
      className:
        "bg-emerald-500/10 text-emerald-300 border-emerald-500/40 hover:bg-emerald-500/20",
      tooltip:
        "Historique complet (>= 180 jours) et qualité optimale (>= 95%). Données solides.",
    },
  }[confidence] ?? {
    label: "Inconnue",
    shortLabel: "N/A",
    icon: "❓",
    className: "bg-zinc-800 text-zinc-400 border-zinc-700",
    tooltip: "Niveau de confiance non déterminé",
  };

  const sizeClasses = {
    sm: "text-[11px] px-2 py-0.5 font-medium",
    md: "text-xs px-2.5 py-1 font-semibold",
  }[size];

  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border transition-colors ${config.className} ${sizeClasses}`}
      title={config.tooltip}
      data-testid={`confidence-badge-${confidence}`}
    >
      {showIcon && <span aria-hidden="true">{config.icon}</span>}
      <span>{config.label}</span>
    </span>
  );
};
