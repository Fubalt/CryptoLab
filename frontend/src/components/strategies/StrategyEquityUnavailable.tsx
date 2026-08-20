import React from 'react';

interface StrategyEquityUnavailableProps {
  title?: string;
}

export function StrategyEquityUnavailable({
  title = "Courbe d'Equity",
}: StrategyEquityUnavailableProps) {
  return (
    <div className="bg-slate-900/40 border border-slate-800/80 rounded-xl p-5 text-center text-xs text-slate-400">
      <div className="flex items-center justify-center gap-2 mb-1.5 font-semibold text-slate-300">
        <svg className="w-4 h-4 text-slate-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
        <span>{title}</span>
      </div>
      <p className="text-slate-500">
        Courbe d’equity non incluse dans cette réponse d’audit. Ce rapport comparatif agrège les métriques de risque et de rendement sans transmettre les séries temporelles complètes.
      </p>
    </div>
  );
}
