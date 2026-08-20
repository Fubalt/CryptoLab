import { describe, it, expect } from "vitest";
import {
  formatCurrency,
  formatPrice,
  formatPct,
  formatQuantity,
  formatDateUTC,
} from "@/lib/formatters";

describe("formatters utils", () => {
  it("formatCurrency formats correctly and handles null/undefined with '—'", () => {
    expect(formatCurrency(1234.56)).toContain("1");
    expect(formatCurrency(1234.56)).toContain("234,56");
    expect(formatCurrency(1234.56)).toContain("USDT");
    expect(formatCurrency(null)).toBe("—");
    expect(formatCurrency(undefined)).toBe("—");
    expect(formatCurrency(NaN)).toBe("—");
  });

  it("formatPrice formats micro and macro prices cleanly", () => {
    expect(formatPrice(50000.5)).toContain("50");
    expect(formatPrice(50000.5)).toContain("USDT");
    expect(formatPrice(0.005432)).toContain("0,005432");
    expect(formatPrice(null)).toBe("—");
  });

  it("formatPct formats percentages with and without sign", () => {
    expect(formatPct(0.15)).toBe("15,00%");
    expect(formatPct(0.15, 2, true)).toBe("+15,00%");
    expect(formatPct(-0.05, 2, true)).toBe("-5,00%");
    expect(formatPct(null)).toBe("—");
  });

  it("formatQuantity formats token amounts correctly", () => {
    expect(formatQuantity(10.5)).toContain("10,5");
    expect(formatQuantity(null)).toBe("—");
  });

  it("formatDateUTC formats valid dates and handles null/invalid with '—'", () => {
    const iso = "2026-08-20T03:00:00.000Z";
    expect(formatDateUTC(iso)).toBe("2026-08-20 03:00:00 UTC");
    expect(formatDateUTC(iso, false)).toBe("2026-08-20 UTC");
    expect(formatDateUTC(null)).toBe("—");
    expect(formatDateUTC("invalid-date")).toBe("—");
  });
});
