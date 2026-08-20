"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { Portfolio } from "@/types/portfolio";
import {
  PaperLogItem,
  PaperStatusResponse,
} from "@/types/paperTrading";
import { PaperStatusBanner } from "@/components/paper/PaperStatusBanner";
import { PaperControlPanel } from "@/components/paper/PaperControlPanel";
import { PaperMetricsCards } from "@/components/paper/PaperMetricsCards";
import { PaperLogsTable } from "@/components/paper/PaperLogsTable";

export default function PaperTradingPage() {
  const [status, setStatus] = useState<PaperStatusResponse | null>(null);
  const [portfolio, setPortfolio] = useState<Portfolio | null>(null);
  const [logs, setLogs] = useState<PaperLogItem[]>([]);
  const [logsTotal, setLogsTotal] = useState(0);
  const [logsOffset, setLogsOffset] = useState(0);
  const [logsLimit] = useState(15);
  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Référence pour éviter les courses asynchrones et réponses obsolètes
  const fetchSeqRef = useRef(0);
  const isMountedRef = useRef(true);

  const fetchStatusAndData = useCallback(async () => {
    const seq = ++fetchSeqRef.current;
    try {
      const [statusRes, portfolioRes, logsRes] = await Promise.all([
        api.paperTrading.getStatus(),
        api.portfolio.get(),
        api.paperTrading.getLogs(logsLimit, logsOffset),
      ]);

      if (!isMountedRef.current || seq !== fetchSeqRef.current) return;

      setStatus(statusRes);
      setPortfolio(portfolioRes);
      setLogs(logsRes.items);
      setLogsTotal(logsRes.total);
    } catch (err) {
      if (!isMountedRef.current || seq !== fetchSeqRef.current) return;
      if (err instanceof ApiError) {
        setErrorMessage(err.detail || err.message);
      } else {
        setErrorMessage("Impossible de joindre le serveur.");
      }
    }
  }, [logsLimit, logsOffset]);

  // Chargement initial
  useEffect(() => {
    isMountedRef.current = true;
    fetchStatusAndData();
    return () => {
      isMountedRef.current = false;
    };
  }, [fetchStatusAndData]);

  // Polling contrôlé : actif UNIQUEMENT en état 'running' ou 'degraded'
  useEffect(() => {
    if (!status) return;

    const isPollingActive =
      status.state === "running" || status.state === "degraded";

    if (!isPollingActive) return;

    const intervalId = setInterval(() => {
      fetchStatusAndData();
    }, 5000);

    return () => {
      clearInterval(intervalId);
    };
  }, [status?.state, fetchStatusAndData]);

  // Handlers de contrôle
  const handleStart = async () => {
    setIsLoading(true);
    setErrorMessage(null);
    try {
      const newStatus = await api.paperTrading.start({
        confirmation: true,
        strategy_id: "baseline_momentum",
        interval_hours: 24,
      });
      setStatus(newStatus);
      await fetchStatusAndData();
    } catch (err) {
      if (err instanceof ApiError) {
        setErrorMessage(`Erreur ${err.status} : ${err.detail}`);
      } else {
        setErrorMessage("Erreur lors du démarrage.");
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleStop = async () => {
    setIsLoading(true);
    setErrorMessage(null);
    try {
      const newStatus = await api.paperTrading.stop();
      setStatus(newStatus);
      await fetchStatusAndData();
    } catch (err) {
      if (err instanceof ApiError) {
        setErrorMessage(`Erreur ${err.status} : ${err.detail}`);
      } else {
        setErrorMessage("Erreur lors de l'arrêt.");
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleEmergencyStop = async () => {
    setIsLoading(true);
    setErrorMessage(null);
    try {
      const newStatus = await api.paperTrading.emergencyStop();
      setStatus(newStatus);
      await fetchStatusAndData();
    } catch (err) {
      if (err instanceof ApiError) {
        setErrorMessage(`Erreur ${err.status} : ${err.detail}`);
      } else {
        setErrorMessage("Erreur lors du déclenchement de l'arrêt d'urgence.");
      }
    } finally {
      setIsLoading(false);
    }
  };

  const handleRunOnce = async () => {
    setIsLoading(true);
    setErrorMessage(null);
    try {
      await api.paperTrading.runOnce({
        confirmation: true,
        strategy_id: "baseline_momentum",
      });
      await fetchStatusAndData();
    } catch (err) {
      if (err instanceof ApiError) {
        setErrorMessage(`Erreur ${err.status} : ${err.detail}`);
      } else {
        setErrorMessage("Erreur lors de l'exécution du cycle unique.");
      }
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="space-y-6 pb-12" data-testid="paper-trading-page">
      {/* En-tête de la Page */}
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight flex items-center gap-3">
          <span>⚡</span> Paper Trading Automatisé en Direct
        </h1>
        <p className="mt-1 text-xs text-slate-400">
          Simulation récurrente déterministe sur bougies UTC clôturées. Portefeuille fictif et journal d'audit immuable.
        </p>
      </div>

      {/* Bannière de Statut & Machine à États */}
      <PaperStatusBanner status={status} isLoading={isLoading} />

      {/* Cartes de Métriques Virtuelles */}
      <PaperMetricsCards portfolio={portfolio} status={status} />

      {/* Panneau de Contrôle & Actions */}
      <PaperControlPanel
        status={status}
        isLoading={isLoading}
        onStart={handleStart}
        onStop={handleStop}
        onEmergencyStop={handleEmergencyStop}
        onRunOnce={handleRunOnce}
        errorMessage={errorMessage}
        onClearError={() => setErrorMessage(null)}
      />

      {/* Table d'Audit Append-Only */}
      <PaperLogsTable
        logs={logs}
        total={logsTotal}
        limit={logsLimit}
        offset={logsOffset}
        onPageChange={(newOffset) => setLogsOffset(newOffset)}
        isLoading={isLoading}
      />
    </div>
  );
}
