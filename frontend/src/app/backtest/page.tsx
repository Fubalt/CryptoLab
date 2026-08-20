"use client";

import React, { useState, useEffect, useRef } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { api, ApiError } from "@/lib/api";
import { BacktestRequest, BacktestStatusResponse } from "@/types/backtest";
import { BacktestForm } from "@/components/backtest/BacktestForm";
import { BacktestProgressCard } from "@/components/backtest/BacktestProgressCard";

export default function BacktestPage() {
  const router = useRouter();
  const [activeRun, setActiveRun] = useState<BacktestStatusResponse | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isCancelling, setIsCancelling] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const pollingRef = useRef<NodeJS.Timeout | null>(null);

  // Nettoyage du polling
  useEffect(() => {
    return () => {
      if (pollingRef.current) clearInterval(pollingRef.current);
    };
  }, []);

  const startPolling = (runId: number) => {
    if (pollingRef.current) clearInterval(pollingRef.current);

    pollingRef.current = setInterval(async () => {
      try {
        const st = await api.backtest.getStatus(runId);
        setActiveRun(st);

        if (st.status === "completed") {
          if (pollingRef.current) clearInterval(pollingRef.current);
          setIsLoading(false);
          // Redirection vers le rapport complet
          router.push(`/backtest/runs/${runId}`);
        } else if (st.status === "failed" || st.status === "cancelled") {
          if (pollingRef.current) clearInterval(pollingRef.current);
          setIsLoading(false);
        }
      } catch (err) {
        console.error("Erreur de polling backtest :", err);
      }
    }, 800);
  };

  const handleLaunch = async (payload: BacktestRequest) => {
    setIsLoading(true);
    setErrorMessage(null);

    try {
      const resp = await api.backtest.run(payload);
      setActiveRun(resp);
      startPolling(resp.run_id);
    } catch (err) {
      setIsLoading(false);
      if (err instanceof ApiError) {
        if (err.status === 409) {
          setErrorMessage(
            "⚠️ Une simulation historique est déjà en cours d'exécution. Veuillez patienter ou l'annuler avant d'en lancer une nouvelle."
          );
        } else {
          setErrorMessage(`Erreur (${err.status}) : ${err.detail || err.message}`);
        }
      } else {
        setErrorMessage("Une erreur réseau inattendue est survenue.");
      }
    }
  };

  const handleCancel = async () => {
    if (!activeRun) return;
    setIsCancelling(true);
    try {
      const resp = await api.backtest.cancel(activeRun.run_id);
      setActiveRun(resp);
      if (pollingRef.current) clearInterval(pollingRef.current);
      setIsLoading(false);
    } catch (err) {
      console.error("Erreur d'annulation :", err);
    } finally {
      setIsCancelling(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* ── En-tête Institutionnel ── */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#2a2a3d] pb-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold text-white">🧪 Moteur de Backtesting Historique</h1>
            <span className="rounded bg-amber-500/10 border border-amber-500/30 px-2 py-0.5 text-[10px] font-bold uppercase text-amber-300">
              Simulation Éducative
            </span>
          </div>
          <p className="mt-1 text-xs text-[#8b8b9e]">
            Évaluation rétrospective rigoureuse avec Zéro Look-Ahead, exécution à l&apos;ouverture t+1 et benchmark BTC.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Link
            href="/backtest/runs"
            className="flex items-center gap-1.5 rounded-lg border border-[#2a2a3d] bg-[#12121a] px-3 py-2 text-xs font-semibold text-white hover:bg-[#1e1e2d]"
          >
            <span>📜</span>
            <span>Historique des Runs</span>
          </Link>
        </div>
      </div>

      {/* Avertissement Global Survivor-Only */}
      <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-xs text-amber-200">
        <div className="flex items-start gap-2.5">
          <span className="text-base">⚠️</span>
          <div>
            <strong className="font-semibold text-amber-300">Avertissement Méthodologique (Biais du Survivant) :</strong>
            <p className="mt-0.5 text-amber-200/90 leading-relaxed">
              Cette simulation utilise uniquement les actifs actuellement cotés sur Coinbase (mode <code>survivor_only</code>).
              Les résultats sont à visée purement expérimentale et ne constituent en aucun cas une promesse ou un conseil en investissement.
            </p>
          </div>
        </div>
      </div>

      {errorMessage && (
        <div className="rounded-lg border border-red-500/40 bg-red-500/10 p-4 text-xs font-semibold text-red-400">
          {errorMessage}
        </div>
      )}

      {/* Progression en direct si un run est actif */}
      {activeRun && (
        <BacktestProgressCard
          status={activeRun}
          onCancel={handleCancel}
          isCancelling={isCancelling}
        />
      )}

      {/* Formulaire de paramétrage */}
      <BacktestForm onSubmit={handleLaunch} isLoading={isLoading} />
    </div>
  );
}
