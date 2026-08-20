/**
 * Test smoke — vérifie que le composant principal se rend sans erreur.
 */
import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";

// Smoke test minimal pour la page Dashboard
// On importe directement le composant de page (server component)
// Note : Pour les server components Next.js, on extrait les parties testables

describe("Dashboard Page — Smoke Test", () => {
  it("doit exporter une fonction React valide", async () => {
    const { default: DashboardPage } = await import("@/app/page");
    expect(typeof DashboardPage).toBe("function");
  });

  it("doit se rendre sans erreur", async () => {
    const { default: DashboardPage } = await import("@/app/page");
    expect(() => render(<DashboardPage />)).not.toThrow();
  });

  it("doit afficher le titre Dashboard", async () => {
    const { default: DashboardPage } = await import("@/app/page");
    render(<DashboardPage />);
    expect(screen.getByText("Dashboard")).toBeInTheDocument();
  });

  it("doit afficher l'avertissement paper trading", async () => {
    const { default: DashboardPage } = await import("@/app/page");
    render(<DashboardPage />);
    expect(screen.getByText(/Paper Trading Activé/i)).toBeInTheDocument();
  });

  it("doit afficher le capital fictif initial", async () => {
    const { default: DashboardPage } = await import("@/app/page");
    render(<DashboardPage />);
    // Plusieurs cartes affichent "10 000,00 USDT" (valeur + liquidités)
    const elements = screen.getAllByText("10 000,00 USDT");
    expect(elements.length).toBeGreaterThanOrEqual(1);
  });
});
