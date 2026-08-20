"use client";

import React from "react";
import { AssetMetrics } from "@/types/asset";
import { ScoreBadge } from "./ScoreBadge";
import { ConfidenceBadge } from "./ConfidenceBadge";

export type SortKey = "score" | "return_30d" | "return_7d" | "volatility_30d" | "max_drawdown" | "sharpe_30d";

interface ScannerTableProps {
  assets: AssetMetrics[];
  onSelectAsset: (asset: AssetMetrics) => void;
  sortKey: SortKey;
  sortOrder: "asc" | "desc";
  onSortChange: (key: SortKey) => void;
}

export const ScannerTable: React.FC<ScannerTableProps> = ({
  assets,
  onSelectAsset,
  sortKey,
  sortOrder,
  onSortChange,
}) => {
  const formatPct = (val: number | null, withSign = true) => {
    if (val === null || val === undefined) return <span className="text-zinc-600">—</span>;
    const sign = withSign && val > 0 ? "+" : "";
    const color = !withSign ? "text-zinc-300" : val >= 0 ? "text-emerald-400" : "text-red-400";
    return <span className={`font-semibold ${color}`}>{sign}{(val * 100).toFixed(1)}%</span>;
  };

  const formatNum = (val: number | null, decimals = 2) => {
    if (val === null || val === undefined) return <span className="text-zinc-600">—</span>;
    return <span className="font-semibold text-zinc-200">{val.toFixed(decimals)}</span>;
  };

  const formatVol = (val: number | null) => {
    if (val === null || val === undefined) return <span className="text-zinc-600">—</span>;
    if (val >= 1_000_000) return `$${(val / 1_000_000).toFixed(1)}M`;
    if (val >= 1_000) return `$${(val / 1_000).toFixed(0)}k`;
    return `$${val.toFixed(0)}`;
  };

  const renderSortHeader = (label: string, key: SortKey) => {
    const isActive = sortKey === key;
    const arrow = isActive ? (sortOrder === "desc" ? " ↓" : " ↑") : "";
    return (
      <button
        onClick={() => onSortChange(key)}
        className={`flex items-center gap-1 uppercase tracking-wider font-bold text-[11px] hover:text-zinc-100 transition ${
          isActive ? "text-emerald-400" : "text-zinc-400"
        }`}
        title={`Trier par ${label}`}
      >
        {label}
        {arrow && <span className="text-xs">{arrow}</span>}
      </button>
    );
  };

  if (assets.length === 0) {
    return (
      <div className="p-12 text-center bg-zinc-900/40 border border-zinc-800 rounded-xl space-y-2">
        <p className="text-sm font-semibold text-zinc-300">Aucun actif ne correspond aux filtres actuels</p>
        <p className="text-xs text-zinc-500">Essayez de réinitialiser la recherche ou d'ajuster le score minimum.</p>
      </div>
    );
  }

  return (
    <div className="w-full overflow-x-auto rounded-xl border border-zinc-800 bg-zinc-900/60 shadow-xl" data-testid="scanner-table">
      <table className="w-full text-left text-xs border-collapse">
        <thead>
          <tr className="border-b border-zinc-800 bg-zinc-950/80 text-zinc-400">
            <th className="py-3 px-3 w-10 text-center font-bold">#</th>
            <th className="py-3 px-4 font-bold">Actif</th>
            <th className="py-3 px-4">{renderSortHeader("Score", "score")}</th>
            <th className="py-3 px-4">Confiance</th>
            <th className="py-3 px-3 text-right">{renderSortHeader("7d", "return_7d")}</th>
            <th className="py-3 px-3 text-right">{renderSortHeader("30d", "return_30d")}</th>
            <th className="py-3 px-3 text-right">{renderSortHeader("Volatilité", "volatility_30d")}</th>
            <th className="py-3 px-3 text-right">{renderSortHeader("Max DD", "max_drawdown")}</th>
            <th className="py-3 px-3 text-right">{renderSortHeader("Sharpe", "sharpe_30d")}</th>
            <th className="py-3 px-3 text-right">Volume</th>
            <th className="py-3 px-3 text-right">Corr. BTC</th>
            <th className="py-3 px-4 text-center">Action</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-zinc-800/60">
          {assets.map((asset, idx) => {
            const isLowConfidence = asset.score_confidence === "low";
            return (
              <tr
                key={asset.symbol}
                className={`hover:bg-zinc-800/40 transition-colors cursor-pointer ${
                  isLowConfidence ? "bg-amber-950/5" : ""
                }`}
                onClick={() => onSelectAsset(asset)}
                data-testid={`row-${asset.symbol.replace("/", "-")}`}
              >
                {/* Rang */}
                <td className="py-3.5 px-3 text-center text-zinc-500 font-mono font-medium">
                  {idx + 1}
                </td>

                {/* Actif */}
                <td className="py-3.5 px-4">
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-zinc-100 text-sm">{asset.symbol}</span>
                    {asset.warning_message && (
                      <span
                        className="text-xs cursor-help"
                        title={`Avertissement: ${asset.warning_message}`}
                        aria-label="Avertissement sur cet actif"
                      >
                        ⚠️
                      </span>
                    )}
                  </div>
                  <span className="text-[10px] text-zinc-500 uppercase">{asset.exchange_id}</span>
                </td>

                {/* Score */}
                <td className="py-3.5 px-4">
                  <ScoreBadge score={asset.score} size="sm" />
                </td>

                {/* Confiance */}
                <td className="py-3.5 px-4">
                  <ConfidenceBadge confidence={asset.score_confidence} size="sm" />
                </td>

                {/* Rendements */}
                <td className="py-3.5 px-3 text-right font-mono">{formatPct(asset.return_7d)}</td>
                <td className="py-3.5 px-3 text-right font-mono">{formatPct(asset.return_30d)}</td>

                {/* Risque */}
                <td className="py-3.5 px-3 text-right font-mono">{formatPct(asset.volatility_30d, false)}</td>
                <td className="py-3.5 px-3 text-right font-mono text-red-400">
                  {asset.max_drawdown !== null ? `${(asset.max_drawdown * 100).toFixed(1)}%` : "—"}
                </td>

                {/* Sharpe */}
                <td className="py-3.5 px-3 text-right font-mono">{formatNum(asset.sharpe_30d)}</td>

                {/* Volume */}
                <td className="py-3.5 px-3 text-right font-mono text-zinc-400">{formatVol(asset.avg_volume_usdt)}</td>

                {/* Corrélation BTC */}
                <td className="py-3.5 px-3 text-right font-mono text-blue-300">
                  {asset.btc_correlation !== null ? asset.btc_correlation.toFixed(2) : "—"}
                </td>

                {/* Action */}
                <td className="py-3.5 px-4 text-center">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      onSelectAsset(asset);
                    }}
                    className="px-2.5 py-1 rounded bg-zinc-800 hover:bg-emerald-900/40 hover:text-emerald-300 border border-zinc-700 text-zinc-300 text-[11px] font-medium transition"
                  >
                    Détails ↗
                  </button>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
};
