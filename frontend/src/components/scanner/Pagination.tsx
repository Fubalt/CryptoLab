"use client";

import React from "react";

interface PaginationProps {
  page: number;
  totalPages: number;
  totalItems: number;
  pageSize: number;
  onPageChange: (newPage: number) => void;
}

export const Pagination: React.FC<PaginationProps> = ({
  page,
  totalPages,
  totalItems,
  pageSize,
  onPageChange,
}) => {
  if (totalPages <= 1) return null;

  const startItem = (page - 1) * pageSize + 1;
  const endItem = Math.min(page * pageSize, totalItems);

  return (
    <div className="flex flex-wrap items-center justify-between gap-4 py-3 text-xs text-zinc-400" data-testid="pagination">
      <span>
        Affichage de <span className="font-semibold text-zinc-200">{startItem}</span> à{" "}
        <span className="font-semibold text-zinc-200">{endItem}</span> sur{" "}
        <span className="font-semibold text-zinc-200">{totalItems}</span> actifs
      </span>

      <div className="flex items-center gap-2">
        <button
          onClick={() => onPageChange(page - 1)}
          disabled={page <= 1}
          className="px-3 py-1.5 rounded-lg border border-zinc-700 bg-zinc-800 text-zinc-200 hover:bg-zinc-700 disabled:opacity-40 disabled:cursor-not-allowed transition"
          aria-label="Page précédente"
        >
          ← Précédent
        </button>

        <span className="px-2 font-medium text-zinc-300">
          Page {page} / {totalPages}
        </span>

        <button
          onClick={() => onPageChange(page + 1)}
          disabled={page >= totalPages}
          className="px-3 py-1.5 rounded-lg border border-zinc-700 bg-zinc-800 text-zinc-200 hover:bg-zinc-700 disabled:opacity-40 disabled:cursor-not-allowed transition"
          aria-label="Page suivante"
        >
          Suivant →
        </button>
      </div>
    </div>
  );
};
