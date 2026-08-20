"use client";

import React, { useState } from "react";
import { BacktestDailyEquityPoint } from "@/types/backtest";
import { formatCurrency } from "@/lib/formatters";

interface BacktestEquityChartProps {
  data: BacktestDailyEquityPoint[];
  initialCapital: number;
}

export function BacktestEquityChart({
  data,
  initialCapital,
}: BacktestEquityChartProps) {
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);
  const [showBTC, setShowBTC] = useState(true);
  const [showEW, setShowEW] = useState(true);

  if (!data || data.length === 0) {
    return (
      <div className="flex h-64 items-center justify-center rounded-xl border border-[#2a2a3d] bg-[#12121a] text-xs text-[#8b8b9e]">
        Aucune donnée de valorisation historique disponible.
      </div>
    );
  }

  const width = 800;
  const height = 280;
  const padL = 60;
  const padR = 20;
  const padT = 20;
  const padB = 40;

  // Calcul des bornes min et max pour l'échelle Y
  const allValues: number[] = [];
  data.forEach((d) => {
    if (d.total_value) allValues.push(d.total_value);
    if (showBTC && d.benchmark_btc_value) allValues.push(d.benchmark_btc_value);
    if (showEW && d.benchmark_equal_weight_value) allValues.push(d.benchmark_equal_weight_value);
  });
  allValues.push(initialCapital);

  const minY = Math.min(...allValues) * 0.95;
  const maxY = Math.max(...allValues) * 1.05;
  const rangeY = maxY - minY || 1;

  const getX = (idx: number) => padL + (idx / Math.max(1, data.length - 1)) * (width - padL - padR);
  const getY = (val: number) => height - padB - ((val - minY) / rangeY) * (height - padT - padB);

  // Construction des chemins SVG
  const portPoints = data.map((d, i) => `${getX(i).toFixed(1)},${getY(d.total_value).toFixed(1)}`).join(" ");
  const btcPoints = showBTC
    ? data.map((d, i) => `${getX(i).toFixed(1)},${getY(d.benchmark_btc_value).toFixed(1)}`).join(" ")
    : "";
  const ewPoints = showEW
    ? data.map((d, i) => `${getX(i).toFixed(1)},${getY(d.benchmark_equal_weight_value).toFixed(1)}`).join(" ")
    : "";

  const activePoint = hoveredIdx !== null && hoveredIdx >= 0 && hoveredIdx < data.length ? data[hoveredIdx] : data[data.length - 1];

  return (
    <div className="space-y-3 rounded-xl border border-[#2a2a3d] bg-[#12121a] p-6 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#2a2a3d] pb-3">
        <div>
          <h3 className="text-xs font-bold uppercase tracking-wider text-white">
            📈 Évolution de la Valeur du Portefeuille vs Benchmarks
          </h3>
          <p className="text-[11px] text-[#8b8b9e]">
            Simulation basée sur les cours quotidiens avec frais et slippage directionnel
          </p>
        </div>

        {/* Filtres de Séries */}
        <div className="flex items-center gap-4 text-xs">
          <div className="flex items-center gap-1.5 font-semibold text-indigo-400">
            <span className="h-2.5 w-2.5 rounded-full bg-indigo-500"></span>
            <span>Portefeuille (Net)</span>
          </div>

          <label className="flex cursor-pointer items-center gap-1.5 text-amber-400">
            <input
              type="checkbox"
              checked={showBTC}
              onChange={(e) => setShowBTC(e.target.checked)}
              className="rounded border-[#2a2a3d] bg-[#0a0a0f] text-amber-500"
            />
            <span>BTC Buy & Hold</span>
          </label>

          <label className="flex cursor-pointer items-center gap-1.5 text-purple-400">
            <input
              type="checkbox"
              checked={showEW}
              onChange={(e) => setShowEW(e.target.checked)}
              className="rounded border-[#2a2a3d] bg-[#0a0a0f] text-purple-500"
            />
            <span>Equal-Weight (1/N)</span>
          </label>
        </div>
      </div>

      {/* Info-Bulle Point Actif */}
      {activePoint && (
        <div className="flex flex-wrap items-center gap-6 rounded-lg border border-[#1e1e2d] bg-[#0a0a0f] px-4 py-2 text-xs">
          <div>
            <span className="text-[#8b8b9e]">Date :</span>{" "}
            <span className="font-mono font-bold text-white">{activePoint.date}</span>
          </div>
          <div>
            <span className="text-indigo-400">Portefeuille Net :</span>{" "}
            <span className="font-mono font-bold text-white">{formatCurrency(activePoint.total_value)}</span>
          </div>
          {showBTC && (
            <div>
              <span className="text-amber-400">BTC Hold :</span>{" "}
              <span className="font-mono font-bold text-white">{formatCurrency(activePoint.benchmark_btc_value)}</span>
            </div>
          )}
          {showEW && (
            <div>
              <span className="text-purple-400">Equal-Weight :</span>{" "}
              <span className="font-mono font-bold text-white">{formatCurrency(activePoint.benchmark_equal_weight_value)}</span>
            </div>
          )}
          <div>
            <span className="text-[#8b8b9e]">Drawdown :</span>{" "}
            <span className="font-mono font-bold text-red-400">
              -{Math.abs(activePoint.drawdown_pct * 100).toFixed(2)}%
            </span>
          </div>
        </div>
      )}

      {/* Graphique SVG */}
      <div className="relative w-full overflow-hidden">
        <svg
          viewBox={`0 0 ${width} ${height}`}
          className="w-full h-auto"
          onMouseMove={(e) => {
            const rect = e.currentTarget.getBoundingClientRect();
            const mouseX = e.clientX - rect.left;
            const svgX = (mouseX / rect.width) * width;
            const clampedX = Math.max(padL, Math.min(width - padR, svgX));
            const pct = (clampedX - padL) / (width - padL - padR);
            const idx = Math.round(pct * (data.length - 1));
            setHoveredIdx(idx);
          }}
          onMouseLeave={() => setHoveredIdx(null)}
        >
          {/* Lignes de repère horizontales */}
          {[0, 0.25, 0.5, 0.75, 1].map((ratio, i) => {
            const val = minY + ratio * rangeY;
            const y = getY(val);
            return (
              <g key={i}>
                <line x1={padL} y1={y} x2={width - padR} y2={y} stroke="#1e1e2d" strokeWidth="1" />
                <text x={padL - 8} y={y + 4} fill="#5a5a78" fontSize="10" textAnchor="end" fontFamily="monospace">
                  ${Math.round(val).toLocaleString()}
                </text>
              </g>
            );
          })}

          {/* Ligne repère du Capital Initial */}
          <line
            x1={padL}
            y1={getY(initialCapital)}
            x2={width - padR}
            y2={getY(initialCapital)}
            stroke="#4a4a60"
            strokeDasharray="4 4"
            strokeWidth="1"
          />

          {/* Courbe Benchmark BTC */}
          {showBTC && btcPoints && (
            <polyline
              points={btcPoints}
              fill="none"
              stroke="#f59e0b"
              strokeWidth="2"
              strokeDasharray="3 2"
              opacity="0.85"
            />
          )}

          {/* Courbe Benchmark Equal-Weight */}
          {showEW && ewPoints && (
            <polyline
              points={ewPoints}
              fill="none"
              stroke="#a855f7"
              strokeWidth="1.5"
              strokeDasharray="2 2"
              opacity="0.8"
            />
          )}

          {/* Courbe Portefeuille Net */}
          <polyline
            points={portPoints}
            fill="none"
            stroke="#6366f1"
            strokeWidth="2.5"
          />

          {/* Curseur vertical interactif */}
          {hoveredIdx !== null && (
            <line
              x1={getX(hoveredIdx)}
              y1={padT}
              x2={getX(hoveredIdx)}
              y2={height - padB}
              stroke="#818cf8"
              strokeWidth="1"
              strokeDasharray="2 2"
            />
          )}
        </svg>
      </div>
    </div>
  );
}
