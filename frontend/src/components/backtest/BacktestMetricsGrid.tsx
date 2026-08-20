"use client";

import React from "react";
import { BacktestMetricsResponse } from "@/types/backtest";
import { formatPercent } from "@/lib/formatters";

interface BacktestMetricsGridProps {
  metrics: BacktestMetricsResponse | null;
}

export function BacktestMetricsGrid({ metrics }: BacktestMetricsGridProps) {
  if (!metrics) {
    return (
      <div className="rounded-xl border border-[#2a2a3d] bg-[#12121a] p-6 text-center text-xs text-[#8b8b9e]">
        Aucune métrique disponible pour ce run.
      </div>
    );
  }

  const items = [
    {
      label: "Rendement Net",
      value: formatPercent(metrics.net_return ?? metrics.total_return),
      isPositive: (metrics.net_return ?? metrics.total_return ?? 0) >= 0,
      sub: "Après frais & slippage",
    },
    {
      label: "Rendement Brut",
      value: formatPercent(metrics.gross_return),
      isPositive: (metrics.gross_return ?? 0) >= 0,
      sub: "Hors commissions",
    },
    {
      label: "CAGR Net (Annualisé)",
      value: formatPercent(metrics.cagr),
      isPositive: (metrics.cagr ?? 0) >= 0,
      sub: "Taux de croissance annuel",
    },
    {
      label: "Sharpe Ratio (Rf=0)",
      value: metrics.sharpe !== null && metrics.sharpe !== undefined ? metrics.sharpe.toFixed(2) : "—",
      isPositive: (metrics.sharpe ?? 0) > 0,
      sub: "Rendement / Volatilité",
    },
    {
      label: "Sortino Ratio",
      value: metrics.sortino !== null && metrics.sortino !== undefined ? metrics.sortino.toFixed(2) : "—",
      isPositive: (metrics.sortino ?? 0) > 0,
      sub: "Downside deviation",
    },
    {
      label: "Calmar Ratio",
      value: metrics.calmar !== null && metrics.calmar !== undefined ? metrics.calmar.toFixed(2) : "—",
      isPositive: (metrics.calmar ?? 0) > 0,
      sub: "CAGR / Max Drawdown",
    },
    {
      label: "Max Drawdown",
      value: metrics.max_drawdown !== null && metrics.max_drawdown !== undefined ? formatPercent(Math.abs(metrics.max_drawdown)) : "—",
      isPositive: false,
      sub: metrics.max_drawdown_duration_days
        ? `Perte max (${metrics.max_drawdown_duration_days}j de creux)`
        : "Perte maximale depuis le pic",
    },
    {
      label: "Volatilité Annualisée",
      value: formatPercent(metrics.volatility_ann),
      isPositive: null,
      sub: "Dispersion quotidienne (365j)",
    },
    {
      label: "Win Rate (Trades)",
      value: formatPercent(metrics.win_rate),
      isPositive: (metrics.win_rate ?? 0) >= 0.5,
      sub: `${metrics.trade_count ?? 0} transactions`,
    },
    {
      label: "Profit Factor",
      value: metrics.profit_factor !== null && metrics.profit_factor !== undefined ? metrics.profit_factor.toFixed(2) : "—",
      isPositive: (metrics.profit_factor ?? 0) >= 1.0,
      sub: "Gains bruts / Pertes brutes",
    },
    {
      label: "Turnover Annualisé",
      value: metrics.turnover_annual !== null && metrics.turnover_annual !== undefined ? `${metrics.turnover_annual.toFixed(1)}x` : "—",
      isPositive: null,
      sub: "Rotation du capital / an",
    },
    {
      label: "Bêta / Alpha vs BTC",
      value: `${metrics.beta_btc?.toFixed(2) ?? "—"} / ${metrics.alpha_btc?.toFixed(2) ?? "—"}`,
      isPositive: (metrics.alpha_btc ?? 0) > 0,
      sub: "Sensibilité (β) & Alpha (α)",
    },
  ];

  return (
    <div className="space-y-3">
      <h3 className="text-xs font-bold uppercase tracking-wider text-[#8b8b9e]">
        📊 Métriques Financières & Ratios de Risque
      </h3>
      <div className="grid gap-3 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4">
        {items.map((item, idx) => (
          <div
            key={idx}
            className="rounded-xl border border-[#2a2a3d] bg-[#12121a] p-4 transition-all hover:border-[#3a3a52]"
          >
            <span className="text-xs font-medium text-[#8b8b9e]">{item.label}</span>
            <div
              className={`mt-1 font-mono text-lg font-bold ${
                item.isPositive === true
                  ? "text-emerald-400"
                  : item.isPositive === false
                  ? "text-red-400"
                  : "text-white"
              }`}
            >
              {item.value}
            </div>
            <span className="text-[11px] text-[#5a5a78]">{item.sub}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
