import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ScoreBreakdownCard } from "@/components/scanner/ScoreBreakdownCard";
import { MetricsGrid } from "@/components/scanner/MetricsGrid";
import { AssetMetrics, ScoreBreakdown } from "@/types/asset";

const mockBreakdown: ScoreBreakdown = {
  base_score: 50.0,
  reward_sharpe: 25.0,
  reward_sortino: 15.0,
  reward_momentum: 8.5,
  reward_volume: 7.5,
  penalty_drawdown: -12.0,
  penalty_volatility: -3.0,
  penalty_data_quality: 0.0,
  penalty_btc_correlation: -2.0,
  total_rewards: 56.0,
  total_penalties: -17.0,
  final_score: 89.0,
  score_confidence: "medium",
  warning_message: "Historique partiel (< 180j)",
  eligibility: "eligible",
  reason: null,
};

const mockMetrics: AssetMetrics = {
  symbol: "SOL/USDT",
  exchange_id: "coinbase",
  computed_at: "2026-08-20T00:00:00Z",
  return_7d: 0.10,
  return_30d: 0.25,
  return_90d: 0.40,
  return_180d: 0.80,
  volatility_30d: 0.65,
  max_drawdown: 0.22,
  sharpe_30d: 3.1,
  sortino_30d: 8.5,
  avg_volume_usdt: 15000000,
  volume_trend: 0.12,
  slippage_est: 0.0005,
  btc_correlation: 0.78,
  data_quality: 0.95,
  data_completeness_pct: 100.0,
  score: 89.0,
  score_confidence: "medium",
  warning_message: null,
  score_breakdown: mockBreakdown,
  is_eligible: true,
  exclusion_reason: null,
};

describe("ScoreBreakdownCard", () => {
  it("renders base score, rewards, penalties and total", () => {
    render(<ScoreBreakdownCard breakdown={mockBreakdown} symbol="SOL/USDT" />);

    expect(screen.getByText(/Décomposition du Score — SOL\/USDT/i)).toBeDefined();
    expect(screen.getByText("+50.0 pts")).toBeDefined();
    expect(screen.getByText("+25.0")).toBeDefined();
    expect(screen.getByText("-12.0")).toBeDefined();
    expect(screen.getByText("Confiance Modérée")).toBeDefined();
    expect(screen.getByText("Historique partiel (< 180j)")).toBeDefined();
  });
});

describe("MetricsGrid", () => {
  it("renders returns, volatility, drawdown and volume correctly", () => {
    render(<MetricsGrid metrics={mockMetrics} />);

    expect(screen.getByText("+10.00%")).toBeDefined();
    expect(screen.getByText("+25.00%")).toBeDefined();
    expect(screen.getByText("22.00%")).toBeDefined();
    expect(screen.getByText("3.10")).toBeDefined();
    expect(screen.getByText("$15.00M")).toBeDefined();
    expect(screen.getByText("Éligible")).toBeDefined();
  });
});
