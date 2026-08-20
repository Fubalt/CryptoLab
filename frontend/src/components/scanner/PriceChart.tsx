"use client";

import React, { useMemo } from "react";
import { OHLCVCandle } from "@/types/asset";

interface PriceChartProps {
  candles: OHLCVCandle[];
  symbol: string;
  height?: number;
}

export const PriceChart: React.FC<PriceChartProps> = ({
  candles,
  symbol,
  height = 200,
}) => {
  const chartData = useMemo(() => {
    if (!candles || candles.length < 2) return null;

    const sorted = [...candles].sort((a, b) => a.timestamp - b.timestamp);
    const closes = sorted.map((c) => c.close);
    const minPrice = Math.min(...closes);
    const maxPrice = Math.max(...closes);
    const priceRange = maxPrice - minPrice || 1;

    const width = 600;
    const padding = { top: 20, right: 30, bottom: 25, left: 60 };
    const innerWidth = width - padding.left - padding.right;
    const innerHeight = height - padding.top - padding.bottom;

    const points = sorted.map((c, idx) => {
      const x = padding.left + (idx / (sorted.length - 1)) * innerWidth;
      const y = padding.top + innerHeight - ((c.close - minPrice) / priceRange) * innerHeight;
      return { x, y, close: c.close, ts: c.timestamp };
    });

    const pathD = points.reduce((acc, p, idx) => {
      return idx === 0 ? `M ${p.x} ${p.y}` : `${acc} L ${p.x} ${p.y}`;
    }, "");

    const areaD = `${pathD} L ${points[points.length - 1].x} ${height - padding.bottom} L ${points[0].x} ${height - padding.bottom} Z`;

    const startPrice = closes[0];
    const endPrice = closes[closes.length - 1];
    const isPositive = endPrice >= startPrice;
    const strokeColor = isPositive ? "#10b981" : "#ef4444";
    const fillColor = isPositive ? "rgba(16, 185, 129, 0.15)" : "rgba(239, 68, 68, 0.15)";

    const startDate = new Date(sorted[0].timestamp).toLocaleDateString("fr-CA", {
      month: "short",
      day: "numeric",
    });
    const endDate = new Date(sorted[sorted.length - 1].timestamp).toLocaleDateString("fr-CA", {
      month: "short",
      day: "numeric",
    });

    return {
      points,
      pathD,
      areaD,
      minPrice,
      maxPrice,
      startPrice,
      endPrice,
      strokeColor,
      fillColor,
      startDate,
      endDate,
      width,
      height,
      padding,
    };
  }, [candles, height]);

  if (!chartData) {
    return (
      <div
        className="flex items-center justify-center bg-zinc-950/60 rounded-lg border border-zinc-800 text-zinc-500 text-xs p-6"
        style={{ height }}
      >
        Historique de chandeliers insuffisant pour tracer le graphique de {symbol}.
      </div>
    );
  }

  return (
    <div className="w-full bg-zinc-950/80 rounded-xl border border-zinc-800 p-4 space-y-2">
      <div className="flex justify-between items-center text-xs text-zinc-400">
        <span className="font-semibold text-zinc-200">
          Cours de Clôture — {symbol} ({candles.length} bougies journalières)
        </span>
        <span className={chartData.endPrice >= chartData.startPrice ? "text-emerald-400 font-bold" : "text-red-400 font-bold"}>
          Dernier: ${chartData.endPrice.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 4 })}
        </span>
      </div>

      <div className="relative w-full overflow-hidden">
        <svg
          viewBox={`0 0 ${chartData.width} ${chartData.height}`}
          className="w-full h-auto max-h-[220px]"
          preserveAspectRatio="none"
          role="img"
          aria-label={`Graphique d'évolution des prix de ${symbol}`}
        >
          {/* Lignes de repère */}
          <line
            x1={chartData.padding.left}
            y1={chartData.padding.top}
            x2={chartData.width - chartData.padding.right}
            y2={chartData.padding.top}
            stroke="#27272a"
            strokeDasharray="4"
          />
          <line
            x1={chartData.padding.left}
            y1={chartData.height - chartData.padding.bottom}
            x2={chartData.width - chartData.padding.right}
            y2={chartData.height - chartData.padding.bottom}
            stroke="#27272a"
          />

          {/* Remplissage dégradé */}
          <path d={chartData.areaD} fill={chartData.fillColor} />

          {/* Ligne de cours */}
          <path
            d={chartData.pathD}
            fill="none"
            stroke={chartData.strokeColor}
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          />

          {/* Textes axe Y */}
          <text
            x={chartData.padding.left - 8}
            y={chartData.padding.top + 4}
            fill="#71717a"
            fontSize="10"
            textAnchor="end"
          >
            ${chartData.maxPrice.toLocaleString("en-US", { maximumSignificantDigits: 4 })}
          </text>
          <text
            x={chartData.padding.left - 8}
            y={chartData.height - chartData.padding.bottom}
            fill="#71717a"
            fontSize="10"
            textAnchor="end"
          >
            ${chartData.minPrice.toLocaleString("en-US", { maximumSignificantDigits: 4 })}
          </text>

          {/* Textes axe X */}
          <text
            x={chartData.padding.left}
            y={chartData.height - 6}
            fill="#71717a"
            fontSize="10"
            textAnchor="start"
          >
            {chartData.startDate}
          </text>
          <text
            x={chartData.width - chartData.padding.right}
            y={chartData.height - 6}
            fill="#71717a"
            fontSize="10"
            textAnchor="end"
          >
            {chartData.endDate}
          </text>
        </svg>
      </div>
    </div>
  );
};
