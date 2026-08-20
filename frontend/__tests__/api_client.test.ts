import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api, ApiError } from "@/lib/api";

describe("Frontend API Client", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn());
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("fetches scanned assets with query params", async () => {
    const mockResponse = {
      items: [{ symbol: "BTC/USDT", score: 92.5 }],
      total: 1,
      page: 1,
      page_size: 20,
      total_pages: 1,
    };

    (fetch as any).mockResolvedValueOnce({
      ok: true,
      json: async () => mockResponse,
    });

    const res = await api.scanner.list({ page: 1, min_score: 50, search: "BTC" });
    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining("/api/scanner/assets?page=1&search=BTC&min_score=50"),
      expect.any(Object)
    );
    expect(res.items[0].symbol).toBe("BTC/USDT");
  });

  it("fetches single asset metrics", async () => {
    const mockMetric = { symbol: "ETH/USDT", score: 85.0 };
    (fetch as any).mockResolvedValueOnce({
      ok: true,
      json: async () => mockMetric,
    });

    const res = await api.scanner.getAsset("ETH/USDT");
    expect(fetch).toHaveBeenCalledWith(
      expect.stringContaining("/api/scanner/assets/ETH-USDT"),
      expect.any(Object)
    );
    expect(res.score).toBe(85.0);
  });

  it("throws ApiError when HTTP status is not ok", async () => {
    (fetch as any).mockResolvedValueOnce({
      ok: false,
      status: 404,
      json: async () => ({ detail: "Actif non trouvé" }),
    });

    await expect(api.scanner.getAsset("UNKNOWN/USDT")).rejects.toThrow(ApiError);
  });
});
