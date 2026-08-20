"use client";

import React, { useMemo } from "react";
import { OHLCVCandle } from "@/types/asset";

interface DrawdownChartProps {
  candles: OHLCVCandle[];
  symbol: string;
  height?: number;
}

export const DrawdownChart: React.FC<DrawdownChartProps> = ({
  candles,
  symbol,
  height = 140,
}) => {
  const chartData = useMemo(() => {
    if (!candles || candles.length < 2) return null;

    const sorted = [...candles].sort((a, b) => a.timestamp - b.timestamp);
    const closes = sorted.map((c) => c.close);

    let peak = closes[0];
    const drawdowns: number[] = [];
    for (const p of closes) {
      if (p > peak) peak = p;
      const dd = peak > 0 ? (p - peak) / peak : 0;
      drawdowns.push(dd); // <= 0 (ex: -0.25 pour -25%)
    }

    const minDD = Math.min(...drawdowns, -0.05); // min drawdown (ex: -0.40)
    const maxDD = 0.0; // max drawdown is always 0%
    const ddRange = Math.abs(minDD) || 0.01;

    const width = 600;
    const padding = { top: 15, right: 30, bottom: 20, left: 60 };
    const innerWidth = width - padding.left - padding.right;
    const innerHeight = height - padding.top - padding.bottom;

    const points = drawdowns.map((dd, idx) => {
      const x = padding.left + (idx / (drawdowns.length - 1)) * innerWidth;
      const y = padding.top + (Math.abs(dd) / ddRange) * innerHeight;
      return { x, y, dd };
    });

    const pathD = points.reduce((acc, p, idx) => {
      return idx === 0 ? `M ${p.x} ${p.y}` : `${acc} L ${p.x} ${p.y}`;
    }, "");

    const zeroY = padding.top;
    const areaD = `${pathD} L ${points[points.length - 1].x} ${zeroY} L ${points[0].x} ${zeroY} Z`;

    const maxObservedDD = Math.min(...drawdowns);

    return {
      points,
      pathD,
      areaD,
      minDD,
      maxObservedDD,
      width,
      height,
      padding,
    };
  }, [candles, height]);

  if (!chartData) {
    return null;
  }

  return (
    <div className="w-full bg-zinc-950/80 rounded-xl border border-zinc-800 p-4 space-y-2">
      <div className="flex justify-between items-center text-xs text-zinc-400">
        <span className="font-semibold text-zinc-200">
          Profil de Drawdown (Underwater Chart) — {symbol}
        </span>
        <span className="text-red-400 font-bold">
          Max Drawdown: {(Math.abs(chartData.maxObservedDD) * 100).toFixed(2)}%
        </span>
      </div>

      <div className="relative w-full overflow-hidden">
        <svg
          viewBox={`0 0 ${chartData.width} ${chartData.height}`}
          className="w-full h-auto max-h-[140px]"
          preserveAspectRatio="none"
          role="img"
          aria-label={`Graphique de drawdown pour ${symbol}`}
        >
          {/* Ligne de niveau 0% */}
          <line
            x1={chartData.padding.left}
            y1={chartData.padding.top}
            x2={chartData.width - chartData.padding.right}
            y2={chartData.padding.top}
            stroke="#52525b"
            strokeWidth="1.5"
          />

          {/* Remplissage rouge du drawdown */}
          <path d={chartData.areaD} fill="rgba(239, 68, 68, 0.2)" />

          {/* Ligne de drawdown */}
          <path
            d={chartData.pathD}
            fill="none"
            stroke="#ef4444"
            strokeWidth="1.5"
            strokeLinecap="round"
          />

          {/* Textes axe Y */}
          <text
            x={chartData.padding.left - 8}
            y={chartData.padding.top + 3}
            fill="#a1a1aa"
            fontSize="10"
            textAnchor="end"
          >
            0.0%
          </text>
          <text
            x={chartData.padding.left - 8}
            y={chartData.height - chartData.padding.bottom}
            fill="#ef4444"
            fontSize="10"
            textAnchor="end"
          >
            {(chartData.minDD * 100).toFixed(0)}%
          </text>
        </svg>
      </div>
    </div>
  );
};
