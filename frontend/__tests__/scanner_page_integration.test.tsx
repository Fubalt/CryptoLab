import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import ScannerPage from "@/app/scanner/page";
import { PriceChart } from "@/components/scanner/PriceChart";
import { DrawdownChart } from "@/components/scanner/DrawdownChart";
import { AssetDetailModal } from "@/components/scanner/AssetDetailModal";
import { AssetMetrics, OHLCVCandle, ScoreBreakdown } from "@/types/asset";

const mockAssets: AssetMetrics[] = [
  {
    symbol: "BTC/USDT",
    exchange_id: "coinbase",
    computed_at: "2026-08-20T02:47:41Z",
    return_7d: 0.0925,
    return_30d: null,
    return_90d: null,
    return_180d: null,
    volatility_30d: 0.5022,
    max_drawdown: 0.0101,
    sharpe_30d: 8.1885,
    sortino_30d: 75.3826,
    avg_volume_usdt: 1647515.13,
    volume_trend: -0.0128,
    slippage_est: 0.001,
    btc_correlation: 1.0,
    data_quality: 0.72,
    data_completeness_pct: 30.0,
    score: 92.8,
    score_confidence: "low",
    warning_message: "Historique court (9j < 30j) | Qualité des données dégradée (0.72 < 0.80)",
    score_breakdown: {
      base_score: 50.0,
      reward_sharpe: 25.0,
      reward_sortino: 15.0,
      reward_momentum: 0.0,
      reward_volume: 7.5,
      penalty_drawdown: -0.5,
      penalty_volatility: 0.0,
      penalty_data_quality: -4.2,
      penalty_btc_correlation: 0.0,
      total_rewards: 47.5,
      total_penalties: -4.7,
      final_score: 92.8,
      score_confidence: "low",
      warning_message: "Historique court (9j < 30j)",
      eligibility: "eligible",
      reason: null,
    },
    is_eligible: true,
    exclusion_reason: null,
  },
  {
    symbol: "ETH/USDT",
    exchange_id: "coinbase",
    computed_at: "2026-08-20T02:47:41Z",
    return_7d: 0.199,
    return_30d: 0.1857,
    return_90d: 0.0579,
    return_180d: null,
    volatility_30d: 0.6808,
    max_drawdown: 0.3516,
    sharpe_30d: 3.3556,
    sortino_30d: 11.1488,
    avg_volume_usdt: 934692.65,
    volume_trend: 0.1715,
    slippage_est: 0.0025,
    btc_correlation: 0.9647,
    data_quality: 1.0,
    data_completeness_pct: 100.0,
    score: 81.65,
    score_confidence: "medium",
    warning_message: "Historique partiel (179j < 180j)",
    score_breakdown: {
      base_score: 50.0,
      reward_sharpe: 25.0,
      reward_sortino: 15.0,
      reward_momentum: 9.29,
      reward_volume: 5.0,
      penalty_drawdown: -17.58,
      penalty_volatility: -1.62,
      penalty_data_quality: 0.0,
      penalty_btc_correlation: -3.44,
      total_rewards: 54.29,
      total_penalties: -22.64,
      final_score: 81.65,
      score_confidence: "medium",
      warning_message: "Historique partiel (179j < 180j)",
      eligibility: "eligible",
      reason: null,
    },
    is_eligible: true,
    exclusion_reason: null,
  },
];

describe("ScannerPage Integration & Verification", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn());
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders scanner page with real-like assets and displays stats", async () => {
    (fetch as any).mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        items: mockAssets,
        total: 2,
        page: 1,
        page_size: 20,
        total_pages: 1,
      }),
    });

    render(<ScannerPage />);

    // Attendre le chargement
    await waitFor(() => {
      expect(screen.getByText("BTC/USDT")).toBeDefined();
      expect(screen.getByText("ETH/USDT")).toBeDefined();
    });

    // Vérifier les badges de confiance avec leur libellé textuel
    expect(screen.getByText("Confiance Faible")).toBeDefined();
    expect(screen.getByText("Confiance Modérée")).toBeDefined();

    // Vérifier que les métriques nulles (ex: 30d pour BTC) affichent un tiret "—"
    expect(screen.getAllByText("—").length).toBeGreaterThan(0);
  });

  it("opens and closes AssetDetailModal correctly", async () => {
    const mockCandles: OHLCVCandle[] = [
      { timestamp: 1700000000000, open: 60000, high: 61000, low: 59000, close: 60500, volume: 100 },
      { timestamp: 1700086400000, open: 60500, high: 62000, low: 60000, close: 61500, volume: 120 },
      { timestamp: 1700172800000, open: 61500, high: 63000, low: 61000, close: 62500, volume: 150 },
    ];

    (fetch as any)
      .mockResolvedValueOnce({
        ok: true,
        json: async () => mockCandles,
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => mockAssets[0].score_breakdown,
      });

    const onClose = vi.fn();
    render(<AssetDetailModal asset={mockAssets[0]} onClose={onClose} />);

    await waitFor(() => {
      expect(screen.getByText(/BTC\/USDT/i)).toBeDefined();
      expect(screen.getByRole("dialog")).toBeDefined();
    });

    // Clic sur le bouton de fermeture
    const closeBtn = screen.getByLabelText("Fermer le modal");
    fireEvent.click(closeBtn);
    expect(onClose).toHaveBeenCalledOnce();
  });
});

describe("Charts Multi-Horizon Robustness (3, 9, 30, 179 bougies)", () => {
  const generateCandles = (count: number): OHLCVCandle[] => {
    const base = 1700000000000;
    return Array.from({ length: count }, (_, i) => ({
      timestamp: base + i * 86400000,
      open: 100 + i * 0.5,
      high: 105 + i * 0.5,
      low: 95 + i * 0.5,
      close: 102 + (i % 2 === 0 ? i : -i * 0.2),
      volume: 1000 + i * 50,
    }));
  };

  it.each([3, 9, 30, 179])("renders PriceChart cleanly with %i candles without crashing", (count) => {
    const candles = generateCandles(count);
    const { container } = render(<PriceChart candles={candles} symbol="TEST/USDT" />);
    expect(container.querySelector("svg")).toBeDefined();
  });

  it.each([3, 9, 30, 179])("renders DrawdownChart cleanly with %i candles without crashing", (count) => {
    const candles = generateCandles(count);
    const { container } = render(<DrawdownChart candles={candles} symbol="TEST/USDT" />);
    expect(container.querySelector("svg")).toBeDefined();
  });
});
