"use client";

import React, { useEffect, useState } from "react";
import { ObservationStatusResponse } from "@/types/observation";

interface ObservationHeaderProps {
  status: ObservationStatusResponse | null;
  onRefresh: () => Promise<void>;
  isRefreshing: boolean;
  serverCooldown: number;
}

export function ObservationHeader({
  status,
  onRefresh,
  isRefreshing,
  serverCooldown,
}: ObservationHeaderProps) {
  const [countdown, setCountdown] = useState(serverCooldown);

  useEffect(() => {
    setCountdown(serverCooldown);
  }, [serverCooldown]);

  useEffect(() => {
    if (countdown <= 0) return;
    const timer = setInterval(() => {
      setCountdown((prev) => Math.max(0, prev - 1));
    }, 1000);
    return () => clearInterval(timer);
  }, [countdown]);

  const canRefresh = !isRefreshing && countdown === 0;

  return (
    <div className="space-y-4 rounded-xl border border-[#2a2a3d] bg-[#12121a] p-6 shadow-sm">
      {/* Bannière permanente Mode Observation Pure */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#2a2a3d] pb-4">
        <div>
          <div className="flex items-center gap-3">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-500/10 px-3 py-1 text-xs font-bold uppercase tracking-wider text-emerald-400 border border-emerald-500/30">
              <span className="h-2 w-2 animate-pulse rounded-full bg-emerald-400"></span>
              MODE OBSERVATION PURE — AUCUNE TRANSACTION AUTOMATIQUE
            </span>
            <span className="rounded bg-[#2a2a3d] px-2.5 py-1 text-xs font-semibold text-[#8b8b9e]">
              Univers : {status?.universe_mode ?? "survivor_only"}
            </span>
          </div>
          <h1 className="mt-2 text-2xl font-black tracking-tight text-white">
            🔭 Radar de Marché & Signaux Théoriques
          </h1>
          <p className="mt-1 text-xs text-[#8b8b9e]">
            Analyse des flux publics en direct avec comparaison de l&apos;allocation virtuelle. Aucun ordre réel ni transaction automatique.
          </p>
        </div>

        {/* Bouton de rafraîchissement avec compte à rebours */}
        <div className="flex flex-col items-end gap-1.5">
          <button
            onClick={onRefresh}
            disabled={!canRefresh}
            className="flex items-center gap-2 rounded-lg bg-indigo-600 px-5 py-2.5 text-xs font-bold text-white transition-all hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-40 shadow-sm"
          >
            {isRefreshing ? (
              <>
                <svg className="h-4 w-4 animate-spin text-white" viewBox="0 0 24 24" fill="none">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
                </svg>
                <span>Actualisation des flux...</span>
              </>
            ) : countdown > 0 ? (
              <>
                <span>⏳</span>
                <span>Cooldown ({countdown}s)</span>
              </>
            ) : (
              <>
                <span>🔄</span>
                <span>Rafraîchir les données de marché</span>
              </>
            )}
          </button>

          {status?.last_refresh_at_utc && (
            <span className="text-[11px] text-[#5a5a78]">
              Dernier calcul : <strong className="font-mono text-[#8b8b9e]">{new Date(status.last_refresh_at_utc).toLocaleTimeString()}</strong> UTC
            </span>
          )}
        </div>
      </div>

      {/* Mentions institutionnelles & avertissements légaux */}
      <div className="grid gap-3 sm:grid-cols-2 text-xs">
        <div className="rounded-lg border border-amber-500/20 bg-amber-500/5 p-3 text-[#c0c0d0]">
          <strong className="text-amber-400">⚠️ Avertissement Légal :</strong>{" "}
          Ces signaux sont purement algorithmiques et théoriques. Ils ne constituent ni un conseil en investissement ni une recommandation d&apos;achat ou de vente.
        </div>
        <div className="rounded-lg border border-[#1e1e2d] bg-[#0a0a0f] p-3 text-[#8b8b9e]">
          <strong className="text-white">🛡️ Invariance du Portefeuille :</strong>{" "}
          Le portefeuille virtuel est lu en lecture seule. Aucune position n&apos;est ouverte ou clôturée sans action manuelle explicite.
        </div>
      </div>
    </div>
  );
}
