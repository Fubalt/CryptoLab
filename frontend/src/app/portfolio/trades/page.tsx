"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { api, ApiError } from "@/lib/api";
import { Trade } from "@/types/portfolio";
import { PaginatedResponse } from "@/types/common";
import { TradesTable } from "@/components/portfolio/TradesTable";
import { Pagination } from "@/components/scanner/Pagination";
import { SimulationWarning } from "@/components/portfolio/SimulationWarning";
import { LoadingState } from "@/components/portfolio/LoadingState";
import { ErrorState } from "@/components/portfolio/ErrorState";

export default function TradesPage() {
  const [data, setData] = useState<PaginatedResponse<Trade> | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState<number>(1);
  const pageSize = 20;

  const fetchTrades = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.portfolio.listTrades({ page, page_size: pageSize });
      setData(res);
    } catch (err) {
      const msg = err instanceof ApiError ? err.detail : "Impossible de charger les trades";
      setError(msg);
    } finally {
      setLoading(false);
    }
  }, [page]);

  useEffect(() => {
    fetchTrades();
  }, [fetchTrades]);

  return (
    <div className="space-y-6">
      {/* ── En-tête ── */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2">
            <Link
              href="/portfolio"
              className="text-xs text-indigo-400 hover:underline"
            >
              ← Retour au Portefeuille
            </Link>
          </div>
          <h1 className="mt-1 text-xl font-bold tracking-tight text-white sm:text-2xl">
            📜 Journal d'Audit des Ordres Simulés
          </h1>
          <p className="text-xs text-[#9898b0]">
            Traçabilité complète des transactions, prix d'exécution, frais réels et slippage.
          </p>
        </div>

        {data && (
          <div className="text-xs text-[#9898b0]">
            Total trades : <strong className="text-white">{data.total}</strong>
          </div>
        )}
      </div>

      <SimulationWarning />

      {loading && <LoadingState message="Chargement des ordres simulés..." />}
      {error && <ErrorState message={error} onRetry={fetchTrades} />}

      {!loading && !error && data && (
        <div className="space-y-4">
          <TradesTable trades={data.items} />
          {data.total_pages > 1 && (
            <Pagination
              page={page}
              totalPages={data.total_pages}
              totalItems={data.total}
              pageSize={pageSize}
              onPageChange={(p) => setPage(p)}
            />
          )}
        </div>
      )}
    </div>
  );
}
