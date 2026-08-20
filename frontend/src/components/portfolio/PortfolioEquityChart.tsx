import React from "react";
import { PortfolioSnapshot } from "@/types/portfolio";
import { formatCurrency, formatDateUTC } from "@/lib/formatters";

interface PortfolioEquityChartProps {
  snapshots: PortfolioSnapshot[];
}

export function PortfolioEquityChart({ snapshots }: PortfolioEquityChartProps) {
  if (snapshots.length === 0) {
    return (
      <div className="flex h-56 items-center justify-center rounded-xl border border-[#2a2a3d] bg-[#12121c] p-6 text-center text-xs text-[#9898b0]">
        Aucun instantané historique enregistré pour le moment.
      </div>
    );
  }

  // Tri par date chronologique
  const sorted = [...snapshots].sort(
    (a, b) => new Date(a.snapshot_at).getTime() - new Date(b.snapshot_at).getTime()
  );

  const values = sorted.map((s) => s.total_value);
  const minVal = Math.min(...values);
  const maxVal = Math.max(...values);
  const range = maxVal - minVal === 0 ? 1 : maxVal - minVal;

  const width = 800;
  const height = 240;
  const padX = 40;
  const padY = 30;

  // Calcul des coordonnées des points SVG
  const points = sorted.map((s, idx) => {
    const x = padX + (idx / Math.max(1, sorted.length - 1)) * (width - 2 * padX);
    const y = height - padY - ((s.total_value - minVal) / range) * (height - 2 * padY);
    return { x, y, snapshot: s };
  });

  const pathD = points.reduce(
    (acc, pt, idx) => `${acc} ${idx === 0 ? "M" : "L"} ${pt.x.toFixed(1)} ${pt.y.toFixed(1)}`,
    ""
  );

  const areaD = `${pathD} L ${points[points.length - 1].x.toFixed(1)} ${height - padY} L ${points[0].x.toFixed(1)} ${height - padY} Z`;

  const isProfitable = (sorted[sorted.length - 1]?.total_value ?? 0) >= (sorted[0]?.total_value ?? 0);
  const strokeColor = isProfitable ? "#10b981" : "#ef4444";
  const fillColor = isProfitable ? "rgba(16, 185, 129, 0.15)" : "rgba(239, 68, 68, 0.15)";

  return (
    <div className="space-y-3 rounded-xl border border-[#2a2a3d] bg-[#12121c] p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-white">
          Courbe de Valorisation du Portefeuille (Equity Curve)
        </h3>
        <span className="text-xs text-[#9898b0]">
          Dernier point :{" "}
          <strong className={isProfitable ? "text-emerald-400" : "text-rose-400"}>
            {formatCurrency(sorted[sorted.length - 1]?.total_value)}
          </strong>
        </span>
      </div>

      <div className="relative w-full overflow-hidden">
        <svg
          viewBox={`0 0 ${width} ${height}`}
          className="h-56 w-full overflow-visible"
          role="img"
          aria-label="Courbe de valorisation du portefeuille"
        >
          {/* Lignes de repère */}
          <line
            x1={padX}
            y1={padY}
            x2={width - padX}
            y2={padY}
            stroke="#2a2a3d"
            strokeDasharray="4 4"
          />
          <line
            x1={padX}
            y1={height - padY}
            x2={width - padX}
            y2={height - padY}
            stroke="#2a2a3d"
          />

          {/* Remplissage sous la courbe */}
          <path d={areaD} fill={fillColor} />

          {/* Ligne principale */}
          <path
            d={pathD}
            fill="none"
            stroke={strokeColor}
            strokeWidth="2.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />

          {/* Points individuels */}
          {points.map((pt, idx) => (
            <circle
              key={idx}
              cx={pt.x}
              cy={pt.y}
              r="3.5"
              fill={strokeColor}
              className="transition-all hover:r-5"
            >
              <title>{`${formatDateUTC(pt.snapshot.snapshot_at)}: ${formatCurrency(pt.snapshot.total_value)}`}</title>
            </circle>
          ))}
        </svg>
      </div>

      <div className="flex items-center justify-between text-[11px] text-[#5a5a78]">
        <span>Début : {formatDateUTC(sorted[0]?.snapshot_at, false)}</span>
        <span>Fin : {formatDateUTC(sorted[sorted.length - 1]?.snapshot_at, false)}</span>
      </div>
    </div>
  );
}
