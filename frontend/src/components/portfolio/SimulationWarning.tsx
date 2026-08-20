"useRef";
import React from "react";

export function SimulationWarning() {
  return (
    <div
      role="alert"
      className="flex items-center gap-3 rounded-lg border border-[#f59e0b]/30 bg-[#f59e0b]/10 px-4 py-3 text-xs text-[#f59e0b]"
    >
      <span className="text-base" aria-hidden="true">
        ⚠️
      </span>
      <div>
        <p className="font-semibold">Environnement de simulation éducative (Paper Trading)</p>
        <p className="text-[#f59e0b]/80">
          Les ordres, les cours d'exécution, le slippage et les frais sont simulés. Aucun ordre
          réel n'est transmis à un exchange. Ne constitue en aucun cas un conseil en investissement.
        </p>
      </div>
    </div>
  );
}
