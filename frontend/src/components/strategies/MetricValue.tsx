import React from 'react';

interface MetricValueProps {
  value: number | null | undefined;
  type?: 'percent' | 'currency' | 'number' | 'ratio';
  digits?: number;
  showSign?: boolean;
  className?: string;
  colored?: boolean;
}

export function MetricValue({
  value,
  type = 'number',
  digits = 2,
  showSign = false,
  className = '',
  colored = false,
}: MetricValueProps) {
  if (value === null || value === undefined || isNaN(value)) {
    return <span className={`text-slate-400 font-mono ${className}`}>—</span>;
  }

  let formatted = '';
  let colorClass = '';

  if (colored) {
    if (value > 0.0001) colorClass = 'text-emerald-400 font-semibold';
    else if (value < -0.0001) colorClass = 'text-rose-400 font-semibold';
    else colorClass = 'text-slate-300';
  }

  const sign = showSign && value > 0 ? '+' : '';

  switch (type) {
    case 'percent': {
      const pct = (value * 100).toLocaleString('fr-FR', {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      });
      formatted = `${sign}${pct} %`;
      break;
    }
    case 'currency': {
      const curr = value.toLocaleString('fr-FR', {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      });
      formatted = `${sign}${curr} USDT`;
      break;
    }
    case 'ratio':
    case 'number':
    default: {
      const num = value.toLocaleString('fr-FR', {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      });
      formatted = `${sign}${num}`;
      break;
    }
  }

  return <span className={`font-mono ${colorClass} ${className}`}>{formatted}</span>;
}
