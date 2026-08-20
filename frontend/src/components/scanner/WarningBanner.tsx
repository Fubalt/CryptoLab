"use client";

import React from "react";

interface WarningBannerProps {
  message?: string | null;
  type?: "warning" | "info" | "disclaimer";
  className?: string;
}

export const WarningBanner: React.FC<WarningBannerProps> = ({
  message,
  type = "warning",
  className = "",
}) => {
  if (!message) return null;

  const typeConfig = {
    warning: {
      bg: "bg-amber-950/30 border-amber-800/60 text-amber-200",
      icon: "⚠️",
      title: "Avertissement de fiabilité",
    },
    info: {
      bg: "bg-blue-950/30 border-blue-800/60 text-blue-200",
      icon: "ℹ️",
      title: "Information",
    },
    disclaimer: {
      bg: "bg-zinc-900/80 border-zinc-700/80 text-zinc-300",
      icon: "🎓",
      title: "Avertissement Pédagogique",
    },
  }[type];

  return (
    <div
      role="alert"
      className={`flex items-start gap-2.5 p-3 rounded-lg border text-xs leading-relaxed ${typeConfig.bg} ${className}`}
      data-testid="warning-banner"
    >
      <span className="text-base flex-shrink-0" aria-hidden="true">
        {typeConfig.icon}
      </span>
      <div className="flex-1">
        <p className="font-semibold text-zinc-100">{typeConfig.title}</p>
        <p className="mt-0.5 opacity-90">{message}</p>
      </div>
    </div>
  );
};
