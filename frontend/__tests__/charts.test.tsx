import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { PriceChart } from "@/components/scanner/PriceChart";
import { DrawdownChart } from "@/components/scanner/DrawdownChart";
import { OHLCVCandle } from "@/types/asset";

const mockCandles: OHLCVCandle[] = [
  { timestamp: 1700000000000, open: 100, high: 105, low: 95, close: 102, volume: 1000 },
  { timestamp: 1700086400000, open: 102, high: 110, low: 100, close: 108, volume: 1200 },
  { timestamp: 1700172800000, open: 108, high: 115, low: 106, close: 112, volume: 1500 },
  { timestamp: 1700259200000, open: 112, high: 114, low: 98, close: 104, volume: 1100 },
];

describe("PriceChart", () => {
  it("renders SVG with role img and price labels", () => {
    render(<PriceChart candles={mockCandles} symbol="BTC/USDT" />);

    expect(screen.getByRole("img")).toBeDefined();
    expect(screen.getByText(/Cours de Clôture — BTC\/USDT/i)).toBeDefined();
    expect(screen.getByText(/Dernier: \$104.00/i)).toBeDefined();
  });

  it("handles empty or insufficient candles gracefully", () => {
    render(<PriceChart candles={[]} symbol="BTC/USDT" />);
    expect(screen.getByText(/Historique de chandeliers insuffisant/i)).toBeDefined();
  });
});

describe("DrawdownChart", () => {
  it("renders drawdown SVG with role img and max DD label", () => {
    render(<DrawdownChart candles={mockCandles} symbol="BTC/USDT" />);

    expect(screen.getByRole("img")).toBeDefined();
    expect(screen.getByText(/Profil de Drawdown/i)).toBeDefined();
    expect(screen.getByText(/Max Drawdown:/i)).toBeDefined();
  });
});
