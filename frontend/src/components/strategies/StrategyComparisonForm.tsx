'use client';

import React, { useState } from 'react';
import { StrategyComparisonRequest } from '@/types/strategy_lab';

interface StrategyComparisonFormProps {
  onSubmit: (request: StrategyComparisonRequest) => void;
  isLoading: boolean;
}

export function StrategyComparisonForm({ onSubmit, isLoading }: StrategyComparisonFormProps) {
  const [initialCapital, setInitialCapital] = useState<number>(10000);
  const [takerFeePctDisplay, setTakerFeePctDisplay] = useState<number>(0.60);
  const [makerFeePctDisplay, setMakerFeePctDisplay] = useState<number>(0.40);
  const [slippagePctDisplay, setSlippagePctDisplay] = useState<number>(0.20);
  const [trainSplitDisplay, setTrainSplitDisplay] = useState<number>(60);
  const [valSplitDisplay, setValSplitDisplay] = useState<number>(20);

  const testSplitDisplay = Math.max(0, 100 - trainSplitDisplay - valSplitDisplay);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (isLoading) return;

    // Conversion rigoureuse des pourcentages en décimaux pour l'API
    const payload: StrategyComparisonRequest = {
      initial_capital: Number(initialCapital),
      taker_fee_pct: Number(takerFeePctDisplay) / 100,
      maker_fee_pct: Number(makerFeePctDisplay) / 100,
      slippage_pct: Number(slippagePctDisplay) / 100,
      train_split_pct: Number(trainSplitDisplay) / 100,
      val_split_pct: Number(valSplitDisplay) / 100,
    };

    onSubmit(payload);
  };

  return (
    <form onSubmit={handleSubmit} className="bg-slate-900/60 border border-slate-800 rounded-xl p-5 mb-8">
      <div className="flex items-center justify-between mb-4 border-b border-slate-800 pb-3">
        <div>
          <h2 className="text-base font-semibold text-slate-100">Paramètres de l'Évaluation Comparative</h2>
          <p className="text-xs text-slate-400">Simulation événementielle pas-à-pas avec frictions et séparation temporelle étanche.</p>
        </div>
        <button
          type="submit"
          disabled={isLoading || testSplitDisplay < 10}
          className="inline-flex items-center px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:bg-slate-800 disabled:text-slate-500 text-white text-sm font-semibold shadow-md shadow-indigo-950/40 transition-all cursor-pointer disabled:cursor-not-allowed"
        >
          {isLoading ? (
            <>
              <svg className="animate-spin -ml-1 mr-2 h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
              </svg>
              Simulation en cours...
            </>
          ) : (
            'Lancer la Comparaison Multi-Critères'
          )}
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-6 gap-4 text-xs">
        <div>
          <label className="block text-slate-400 mb-1 font-medium">Capital Initial (USDT)</label>
          <input
            type="number"
            min={100}
            max={1000000}
            step={100}
            value={initialCapital}
            onChange={(e) => setInitialCapital(Number(e.target.value))}
            disabled={isLoading}
            className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 font-mono focus:border-indigo-500 focus:outline-none disabled:opacity-50"
          />
        </div>

        <div>
          <label className="block text-slate-400 mb-1 font-medium">Frais Taker (%)</label>
          <input
            type="number"
            min={0}
            max={5}
            step={0.01}
            value={takerFeePctDisplay}
            onChange={(e) => setTakerFeePctDisplay(Number(e.target.value))}
            disabled={isLoading}
            className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 font-mono focus:border-indigo-500 focus:outline-none disabled:opacity-50"
          />
          <span className="text-[10px] text-slate-500 mt-0.5 block">Ex: 0,60 %</span>
        </div>

        <div>
          <label className="block text-slate-400 mb-1 font-medium">Frais Maker (%)</label>
          <input
            type="number"
            min={0}
            max={5}
            step={0.01}
            value={makerFeePctDisplay}
            onChange={(e) => setMakerFeePctDisplay(Number(e.target.value))}
            disabled={isLoading}
            className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 font-mono focus:border-indigo-500 focus:outline-none disabled:opacity-50"
          />
          <span className="text-[10px] text-slate-500 mt-0.5 block">Ex: 0,40 %</span>
        </div>

        <div>
          <label className="block text-slate-400 mb-1 font-medium">Slippage (%)</label>
          <input
            type="number"
            min={0}
            max={5}
            step={0.01}
            value={slippagePctDisplay}
            onChange={(e) => setSlippagePctDisplay(Number(e.target.value))}
            disabled={isLoading}
            className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 font-mono focus:border-indigo-500 focus:outline-none disabled:opacity-50"
          />
          <span className="text-[10px] text-slate-500 mt-0.5 block">Ex: 0,20 %</span>
        </div>

        <div>
          <label className="block text-slate-400 mb-1 font-medium">Train Split (%)</label>
          <input
            type="number"
            min={30}
            max={80}
            step={5}
            value={trainSplitDisplay}
            onChange={(e) => setTrainSplitDisplay(Number(e.target.value))}
            disabled={isLoading}
            className="w-full bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-slate-200 font-mono focus:border-indigo-500 focus:outline-none disabled:opacity-50"
          />
          <span className="text-[10px] text-slate-500 mt-0.5 block">Entraînement / In-sample</span>
        </div>

        <div>
          <label className="block text-slate-400 mb-1 font-medium">Validation / Test (%)</label>
          <div className="flex items-center gap-1.5">
            <input
              type="number"
              min={10}
              max={40}
              step={5}
              value={valSplitDisplay}
              onChange={(e) => setValSplitDisplay(Number(e.target.value))}
              disabled={isLoading}
              className="w-1/2 bg-slate-950 border border-slate-700 rounded-lg px-2 py-2 text-slate-200 font-mono focus:border-indigo-500 focus:outline-none disabled:opacity-50"
            />
            <span className="text-slate-500">/</span>
            <div className="w-1/2 bg-slate-900 border border-slate-800 rounded-lg px-2 py-2 text-slate-400 font-mono text-center">
              {testSplitDisplay}%
            </div>
          </div>
          <span className="text-[10px] text-slate-500 mt-0.5 block">Val: {valSplitDisplay}% | Test scellé: {testSplitDisplay}%</span>
        </div>
      </div>
    </form>
  );
}
