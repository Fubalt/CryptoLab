"use client";

import React, { useState } from "react";
import { BacktestRequest } from "@/types/backtest";

interface BacktestFormProps {
  onSubmit: (payload: BacktestRequest) => Promise<void>;
  isLoading: boolean;
}

export function BacktestForm({ onSubmit, isLoading }: BacktestFormProps) {
  const [name, setName] = useState("Simulation Historique Multi-Actifs");
  const [startDate, setStartDate] = useState("2023-01-01");
  const [endDate, setEndDate] = useState("2026-08-19");
  const [initialCapital, setInitialCapital] = useState(10000.0);
  const [maxPositions, setMaxPositions] = useState(5);
  const [maxWeightPct, setMaxWeightPct] = useState(25);
  const [cashReservePct, setCashReservePct] = useState(10);
  const [stopLossPct, setStopLossPct] = useState(15);
  const [minScore, setMinScore] = useState(40.0);
  const [allowLowConfidence, setAllowLowConfidence] = useState(true);
  const [rebalanceIntervalDays, setRebalanceIntervalDays] = useState(30);
  const [rebalanceDriftPct, setRebalanceDriftPct] = useState(5);
  const [minTradeAmountUsdt, setMinTradeAmountUsdt] = useState(50.0);
  const [takerFeePct, setTakerFeePct] = useState(0.60);
  const [makerFeePct, setMakerFeePct] = useState(0.40);
  const [trainSplitPct, setTrainSplitPct] = useState(60);
  const [valSplitPct, setValSplitPct] = useState(20);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    // Validations strictes
    if (!startDate || !endDate) {
      setError("Les dates de début et de fin sont obligatoires.");
      return;
    }
    if (new Date(startDate) >= new Date(endDate)) {
      setError("La date de début doit être strictement antérieure à la date de fin.");
      return;
    }
    if (initialCapital <= 0) {
      setError("Le capital initial fictif doit être supérieur à zéro.");
      return;
    }
    if (trainSplitPct + valSplitPct >= 100) {
      setError("La somme Train + Validation doit être inférieure à 100% pour laisser une part au Test.");
      return;
    }

    const payload: BacktestRequest = {
      name: name.trim() || "Simulation Historique",
      start_date: startDate,
      end_date: endDate,
      initial_capital: initialCapital,
      train_split_pct: trainSplitPct / 100.0,
      val_split_pct: valSplitPct / 100.0,
      config: {
        max_positions: maxPositions,
        max_weight_pct: maxWeightPct / 100.0,
        cash_reserve_pct: cashReservePct / 100.0,
        stop_loss_pct: stopLossPct / 100.0,
        min_score: minScore,
        allow_low_confidence: allowLowConfidence,
        rebalance_interval_days: rebalanceIntervalDays,
        rebalance_drift_pct: rebalanceDriftPct / 100.0,
        min_trade_amount_usdt: minTradeAmountUsdt,
        taker_fee_pct: takerFeePct / 100.0,
        maker_fee_pct: makerFeePct / 100.0,
        execution_fee_mode: "taker",
      },
    };

    await onSubmit(payload);
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="space-y-6 rounded-xl border border-[#2a2a3d] bg-[#12121a] p-6 shadow-sm"
    >
      <div className="flex items-center justify-between border-b border-[#2a2a3d] pb-4">
        <div>
          <h2 className="text-lg font-bold text-white">⚙️ Configuration de la Simulation Historique</h2>
          <p className="text-xs text-[#8b8b9e]">
            Paramètres stricts avec timing anti-look-ahead et convention stop-loss conservatrice.
          </p>
        </div>
        <span className="rounded bg-[#2a2a3d] px-2.5 py-1 text-xs font-semibold text-[#8b8b9e]">
          Mode : survivor_only
        </span>
      </div>

      {error && (
        <div className="rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-xs text-red-400">
          ⚠️ {error}
        </div>
      )}

      {/* ── Section 1 : Période et Capital ── */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <label className="mb-1.5 block text-xs font-semibold text-[#8b8b9e]">
            Nom de la simulation
          </label>
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-2 text-sm text-white focus:border-indigo-500 focus:outline-none"
            placeholder="Ex: Test Stratégie Mensuelle"
          />
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-semibold text-[#8b8b9e]">
            Capital Initial Fictif (USDT)
          </label>
          <input
            type="number"
            min="100"
            max="1000000"
            step="100"
            value={initialCapital}
            onChange={(e) => setInitialCapital(Number(e.target.value))}
            className="w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-2 text-sm text-white focus:border-indigo-500 focus:outline-none"
          />
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-semibold text-[#8b8b9e]">
            Date de début (YYYY-MM-DD)
          </label>
          <input
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-2 text-sm text-white focus:border-indigo-500 focus:outline-none"
          />
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-semibold text-[#8b8b9e]">
            Date de fin (YYYY-MM-DD)
          </label>
          <input
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-2 text-sm text-white focus:border-indigo-500 focus:outline-none"
          />
        </div>
      </div>

      {/* ── Section 2 : Stratégie & Anti-Churning ── */}
      <div className="rounded-lg border border-[#1e1e2d] bg-[#0d0d14] p-4">
        <h3 className="mb-3 text-xs font-bold uppercase tracking-wider text-indigo-400">
          🛡️ Stratégie de Sélection & Anti-Surtrading
        </h3>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label className="mb-1 block text-xs text-[#8b8b9e]">
              Intervalle rééquilibrage
            </label>
            <select
              value={rebalanceIntervalDays}
              onChange={(e) => setRebalanceIntervalDays(Number(e.target.value))}
              className="w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-2 text-sm text-white focus:outline-none"
            >
              <option value={7}>Hebdomadaire (7 jours)</option>
              <option value={14}>Bi-mensuel (14 jours)</option>
              <option value={30}>Mensuel recommandé (30 jours)</option>
              <option value={60}>Bi-mensuel lent (60 jours)</option>
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs text-[#8b8b9e]">
              Seuil de dérive toléré (%)
            </label>
            <input
              type="number"
              min="1"
              max="20"
              value={rebalanceDriftPct}
              onChange={(e) => setRebalanceDriftPct(Number(e.target.value))}
              className="w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-2 text-sm text-white focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs text-[#8b8b9e]">
              Seuil minimal d&apos;ordre (USDT)
            </label>
            <input
              type="number"
              min="5"
              max="500"
              value={minTradeAmountUsdt}
              onChange={(e) => setMinTradeAmountUsdt(Number(e.target.value))}
              className="w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-2 text-sm text-white focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs text-[#8b8b9e]">
              Score composite minimum
            </label>
            <input
              type="number"
              min="0"
              max="100"
              value={minScore}
              onChange={(e) => setMinScore(Number(e.target.value))}
              className="w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-2 text-sm text-white focus:outline-none"
            />
          </div>
        </div>
      </div>

      {/* ── Section 3 : Allocation & Risque ── */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <label className="mb-1 block text-xs text-[#8b8b9e]">
            Positions maximales
          </label>
          <input
            type="number"
            min="1"
            max="10"
            value={maxPositions}
            onChange={(e) => setMaxPositions(Number(e.target.value))}
            className="w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-2 text-sm text-white focus:outline-none"
          />
        </div>

        <div>
          <label className="mb-1 block text-xs text-[#8b8b9e]">
            Poids max par actif (%)
          </label>
          <input
            type="number"
            min="5"
            max="50"
            value={maxWeightPct}
            onChange={(e) => setMaxWeightPct(Number(e.target.value))}
            className="w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-2 text-sm text-white focus:outline-none"
          />
        </div>

        <div>
          <label className="mb-1 block text-xs text-[#8b8b9e]">
            Réserve Cash minimale (%)
          </label>
          <input
            type="number"
            min="5"
            max="50"
            value={cashReservePct}
            onChange={(e) => setCashReservePct(Number(e.target.value))}
            className="w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-2 text-sm text-white focus:outline-none"
          />
        </div>

        <div>
          <label className="mb-1 block text-xs text-[#8b8b9e]">
            Seuil Stop-Loss (%)
          </label>
          <input
            type="number"
            min="5"
            max="50"
            value={stopLossPct}
            onChange={(e) => setStopLossPct(Number(e.target.value))}
            className="w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-2 text-sm text-white focus:outline-none"
          />
        </div>
      </div>

      {/* ── Section 4 : Frais & Split Temporel ── */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <label className="mb-1 block text-xs text-[#8b8b9e]">
            Frais Taker simules (%)
          </label>
          <input
            type="number"
            min="0"
            max="5"
            step="0.05"
            value={takerFeePct}
            onChange={(e) => setTakerFeePct(Number(e.target.value))}
            className="w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-2 text-sm text-white focus:outline-none"
          />
        </div>

        <div>
          <label className="mb-1 block text-xs text-[#8b8b9e]">
            Frais Maker simules (%)
          </label>
          <input
            type="number"
            min="0"
            max="5"
            step="0.05"
            value={makerFeePct}
            onChange={(e) => setMakerFeePct(Number(e.target.value))}
            className="w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-2 text-sm text-white focus:outline-none"
          />
        </div>

        <div>
          <label className="mb-1 block text-xs text-[#8b8b9e]">
            Split Train (%)
          </label>
          <input
            type="number"
            min="30"
            max="80"
            value={trainSplitPct}
            onChange={(e) => setTrainSplitPct(Number(e.target.value))}
            className="w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-2 text-sm text-white focus:outline-none"
          />
        </div>

        <div>
          <label className="mb-1 block text-xs text-[#8b8b9e]">
            Split Validation (%)
          </label>
          <input
            type="number"
            min="10"
            max="40"
            value={valSplitPct}
            onChange={(e) => setValSplitPct(Number(e.target.value))}
            className="w-full rounded-lg border border-[#2a2a3d] bg-[#0a0a0f] px-3 py-2 text-sm text-white focus:outline-none"
          />
        </div>
      </div>

      {/* Affichage du split Test calculé */}
      <div className="rounded-lg border border-[#1e1e2d] bg-[#0a0a0f] px-3.5 py-2.5 text-xs text-[#8b8b9e] flex items-center justify-between">
        <span>Découpage temporel effectif :</span>
        <span className="font-mono font-medium text-white">
          Train : <strong className="text-indigo-400">{trainSplitPct}%</strong> | Validation : <strong className="text-indigo-400">{valSplitPct}%</strong> | Test (calculé) : <strong className="text-emerald-400">{Math.max(0, 100 - trainSplitPct - valSplitPct)}%</strong>
        </span>
      </div>

      <div className="flex items-center gap-3 pt-1">
        <input
          type="checkbox"
          id="allow_low_conf"
          checked={allowLowConfidence}
          onChange={(e) => setAllowLowConfidence(e.target.checked)}
          className="h-4 w-4 rounded border-[#2a2a3d] bg-[#0a0a0f] text-indigo-600 focus:ring-indigo-500"
        />
        <label htmlFor="allow_low_conf" className="text-xs text-[#c0c0d0]">
          Autoriser les actifs à faible confiance — historique court ou données partielles
        </label>
      </div>

      {/* Bouton de Soumission */}
      <div className="flex justify-end pt-2">
        <button
          type="submit"
          disabled={isLoading}
          className="flex items-center gap-2 rounded-lg bg-indigo-600 px-6 py-2.5 text-sm font-semibold text-white transition-all hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {isLoading ? (
            <>
              <svg className="h-4 w-4 animate-spin text-white" viewBox="0 0 24 24" fill="none">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
              </svg>
              <span>Lancement en cours...</span>
            </>
          ) : (
            <>
              <span>🚀</span>
              <span>Lancer le Backtest Historique</span>
            </>
          )}
        </button>
      </div>
    </form>
  );
}
