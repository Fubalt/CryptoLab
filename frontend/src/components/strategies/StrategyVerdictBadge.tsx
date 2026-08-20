import React from 'react';
import { StrategyVerdict } from '@/types/strategy_lab';

interface StrategyVerdictBadgeProps {
  verdict: StrategyVerdict;
  className?: string;
}

export function StrategyVerdictBadge({ verdict, className = '' }: StrategyVerdictBadgeProps) {
  switch (verdict) {
    case 'robust_candidate':
      return (
        <span
          className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-950/80 text-emerald-300 border border-emerald-500/30 ${className}`}
        >
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 mr-1.5 animate-pulse" />
          ROBUST CANDIDATE
        </span>
      );
    case 'promising_on_validation':
      return (
        <span
          className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold bg-blue-950/80 text-blue-300 border border-blue-500/30 ${className}`}
        >
          <span className="w-1.5 h-1.5 rounded-full bg-blue-400 mr-1.5" />
          PROMISING (VALIDATION)
        </span>
      );
    case 'overfitted_candidate':
      return (
        <span
          className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold bg-amber-950/80 text-amber-300 border border-amber-500/30 ${className}`}
        >
          <span className="w-1.5 h-1.5 rounded-full bg-amber-400 mr-1.5" />
          OVERFITTED CANDIDATE
        </span>
      );
    case 'not_comparable':
      return (
        <span
          className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold bg-slate-800/80 text-slate-400 border border-slate-600/30 ${className}`}
        >
          <span className="w-1.5 h-1.5 rounded-full bg-slate-500 mr-1.5" />
          NOT COMPARABLE
        </span>
      );
    case 'rejected':
    default:
      return (
        <span
          className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-semibold bg-rose-950/80 text-rose-300 border border-rose-500/30 ${className}`}
        >
          <span className="w-1.5 h-1.5 rounded-full bg-rose-400 mr-1.5" />
          REJECTED
        </span>
      );
  }
}
