import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ScannerTable } from "@/components/scanner/ScannerTable";
import { Pagination } from "@/components/scanner/Pagination";
import { LoadingState } from "@/components/scanner/LoadingState";
import { ErrorState } from "@/components/scanner/ErrorState";
import { AssetMetrics } from "@/types/asset";

const mockAssets: AssetMetrics[] = [
  {
    symbol: "BTC/USDT",
    exchange_id: "coinbase",
    computed_at: "2026-08-20T00:00:00Z",
    return_7d: 0.05,
    return_30d: 0.12,
    return_90d: 0.25,
    return_180d: null,
    volatility_30d: 0.45,
    max_drawdown: 0.08,
    sharpe_30d: 2.1,
    sortino_30d: 4.5,
    avg_volume_usdt: 5000000,
    volume_trend: 0.02,
    slippage_est: 0.001,
    btc_correlation: 1.0,
    data_quality: 0.75,
    data_completeness_pct: 30.0,
    score: 88.5,
    score_confidence: "low",
    warning_message: "Historique court (< 30j)",
    score_breakdown: null,
    is_eligible: true,
    exclusion_reason: null,
  },
  {
    symbol: "ETH/USDT",
    exchange_id: "coinbase",
    computed_at: "2026-08-20T00:00:00Z",
    return_7d: 0.08,
    return_30d: 0.18,
    return_90d: 0.35,
    return_180d: 0.50,
    volatility_30d: 0.55,
    max_drawdown: 0.15,
    sharpe_30d: 2.8,
    sortino_30d: 6.2,
    avg_volume_usdt: 2000000,
    volume_trend: 0.05,
    slippage_est: 0.001,
    btc_correlation: 0.85,
    data_quality: 1.0,
    data_completeness_pct: 100.0,
    score: 92.0,
    score_confidence: "high",
    warning_message: null,
    score_breakdown: null,
    is_eligible: true,
    exclusion_reason: null,
  },
];

describe("ScannerTable", () => {
  it("renders rows with symbols, scores and confidence badges", () => {
    const onSelect = vi.fn();
    const onSort = vi.fn();

    render(
      <ScannerTable
        assets={mockAssets}
        onSelectAsset={onSelect}
        sortKey="score"
        sortOrder="desc"
        onSortChange={onSort}
      />
    );

    expect(screen.getByText("BTC/USDT")).toBeDefined();
    expect(screen.getByText("ETH/USDT")).toBeDefined();
    expect(screen.getByText("Confiance Faible")).toBeDefined();
    expect(screen.getByText("Confiance Élevée")).toBeDefined();
  });

  it("calls onSelectAsset when a row or detail button is clicked", () => {
    const onSelect = vi.fn();
    const onSort = vi.fn();

    render(
      <ScannerTable
        assets={mockAssets}
        onSelectAsset={onSelect}
        sortKey="score"
        sortOrder="desc"
        onSortChange={onSort}
      />
    );

    fireEvent.click(screen.getByTestId("row-BTC-USDT"));
    expect(onSelect).toHaveBeenCalledWith(mockAssets[0]);
  });

  it("renders empty state when assets array is empty", () => {
    render(
      <ScannerTable
        assets={[]}
        onSelectAsset={vi.fn()}
        sortKey="score"
        sortOrder="desc"
        onSortChange={vi.fn()}
      />
    );

    expect(screen.getByText(/Aucun actif ne correspond/i)).toBeDefined();
  });
});

describe("Pagination", () => {
  it("renders page controls and triggers page change", () => {
    const onPageChange = vi.fn();
    render(
      <Pagination
        page={1}
        totalPages={3}
        totalItems={50}
        pageSize={20}
        onPageChange={onPageChange}
      />
    );

    expect(screen.getByText("Page 1 / 3")).toBeDefined();
    const nextBtn = screen.getByText("Suivant →");
    fireEvent.click(nextBtn);
    expect(onPageChange).toHaveBeenCalledWith(2);
  });
});

describe("LoadingState & ErrorState", () => {
  it("renders loading spinner and status role", () => {
    render(<LoadingState message="Calcul en cours..." />);
    expect(screen.getByRole("status")).toBeDefined();
    expect(screen.getByText("Calcul en cours...")).toBeDefined();
  });

  it("renders error state with retry button", () => {
    const onRetry = vi.fn();
    render(<ErrorState message="Erreur réseau" onRetry={onRetry} />);
    expect(screen.getByRole("alert")).toBeDefined();
    expect(screen.getByText("Erreur réseau")).toBeDefined();

    fireEvent.click(screen.getByText("🔄 Réessayer"));
    expect(onRetry).toHaveBeenCalledOnce();
  });
});
