"use client";

import React, { useCallback, useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import {
  ObservationDecision,
  ObservationSignal,
  ObservationStatusResponse,
} from "@/types/observation";
import { ObservationHeader } from "@/components/observation/ObservationHeader";
import { ObservationDecisionsTable } from "@/components/observation/ObservationDecisionsTable";
import { ObservationSignalsTable } from "@/components/observation/ObservationSignalsTable";
import { ObservationTopTargetsCard } from "@/components/observation/ObservationTopTargetsCard";

export default function ObservationPage() {
  const [status, setStatus] = useState<ObservationStatusResponse | null>(null);
  const [signals, setSignals] = useState<ObservationSignal[]>([]);
  const [decisions, setDecisions] = useState<ObservationDecision[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [serverCooldown, setServerCooldown] = useState(0);

  const fetchData = useCallback(async () => {
    try {
      setError(null);
      const [st, sigs, decs] = await Promise.all([
        api.observation.getStatus(),
        api.observation.getSignals(),
        api.observation.getDecisions(),
      ]);
      setStatus(st);
      setSignals(sigs);
      setDecisions(decs);
      setServerCooldown(st.retry_after_seconds);
    } catch (err) {
      console.error("Erreur de chargement de l'observation :", err);
      setError("Impossible de charger les données du mode observation.");
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const handleRefresh = async () => {
    setIsRefreshing(true);
    setError(null);
    try {
      await api.observation.refresh();
      await fetchData();
    } catch (err) {
      console.error("Erreur de rafraîchissement :", err);
      if (err instanceof ApiError && err.status === 429) {
        try {
          const detail = typeof err.detail === "string" ? JSON.parse(err.detail) : err.detail;
          const retrySec = detail?.retry_after_seconds ?? 15;
          setServerCooldown(retrySec);
          setError(`Cooldown actif : veuillez patienter ${retrySec} secondes.`);
        } catch {
          setError("Veuillez patienter avant le prochain rafraîchissement.");
        }
      } else if (err instanceof ApiError && err.status === 409) {
        setError("Un rafraîchissement est déjà en cours d'exécution sur le serveur.");
      } else {
        setError("Échec de l'actualisation des données de marché.");
      }
    } finally {
      setIsRefreshing(false);
    }
  };

  if (isLoading) {
    return (
      <div className="rounded-xl border border-[#2a2a3d] bg-[#12121a] p-16 text-center text-xs text-[#8b8b9e]">
        <div className="inline-block h-8 w-8 animate-spin rounded-full border-2 border-indigo-500 border-t-transparent mb-3" />
        <p className="text-sm font-semibold text-white">Connexion aux flux de marché publics...</p>
        <p className="mt-1 text-[#5a5a78]">Analyse des indicateurs et calcul des dérives théoriques</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* ── En-tête avec Bannière et Bouton Refresh ── */}
      <ObservationHeader
        status={status}
        onRefresh={handleRefresh}
        isRefreshing={isRefreshing}
        serverCooldown={serverCooldown}
      />

      {error && (
        <div className="rounded-lg border border-red-500/40 bg-red-500/10 p-4 text-xs text-red-400">
          ⚠️ {error}
        </div>
      )}

      {/* ── Carte Top 5 Cibles Théoriques ── */}
      <ObservationTopTargetsCard decisions={decisions} />

      {/* ── Tableau des Décisions Simulées ── */}
      <ObservationDecisionsTable decisions={decisions} />

      {/* ── Tableau des Signaux Théoriques ── */}
      <ObservationSignalsTable signals={signals} />
    </div>
  );
}
