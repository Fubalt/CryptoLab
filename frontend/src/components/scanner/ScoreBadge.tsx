"use client";

import React from "react";

interface ScoreBadgeProps {
  score: number | null;
  size?: "sm" | "md" | "lg";
  showLabel?: boolean;
}

export const ScoreBadge: React.FC<ScoreBadgeProps> = ({
  score,
  size = "md",
  showLabel = false,
}) => {
  if (score === null || score === undefined) {
    return (
      <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-zinc-800 text-zinc-400 border border-zinc-700">
        N/A
      </span>
    );
  }

  let colorClasses = "bg-red-950/60 text-red-400 border-red-800/60";
  let gradeText = "Faible";

  if (score >= 75) {
    colorClasses = "bg-emerald-950/60 text-emerald-300 border-emerald-700/60";
    gradeText = "Excellent";
  } else if (score >= 60) {
    colorClasses = "bg-green-950/60 text-green-300 border-green-700/60";
    gradeText = "Favorable";
  } else if (score >= 50) {
    colorClasses = "bg-amber-950/60 text-amber-300 border-amber-700/60";
    gradeText = "Neutre";
  } else if (score >= 35) {
    colorClasses = "bg-orange-950/60 text-orange-400 border-orange-700/60";
    gradeText = "Prudent";
  }

  const sizeClasses = {
    sm: "text-xs px-2 py-0.5 font-semibold",
    md: "text-sm px-2.5 py-1 font-bold",
    lg: "text-lg px-3.5 py-1.5 font-black",
  }[size];

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-md border ${colorClasses} ${sizeClasses}`}
      title={`Score risque/rendement: ${score.toFixed(1)}/100 (${gradeText})`}
      data-testid="score-badge"
    >
      <span>{score.toFixed(1)}</span>
      <span className="text-[10px] opacity-75 font-normal">/100</span>
      {showLabel && (
        <span className="text-[11px] font-normal uppercase tracking-wider ml-1 opacity-90 border-l border-current/30 pl-1.5">
          {gradeText}
        </span>
      )}
    </span>
  );
};
