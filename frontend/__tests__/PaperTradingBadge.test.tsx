/**
 * Tests du composant PaperTradingBadge.
 *
 * Ce composant est critique : il garantit que l'utilisateur
 * ne confond jamais CryptoLab avec une application de trading réel.
 */
import { render, screen } from "@testing-library/react";
import { describe, it, expect } from "vitest";
import {
  PaperTradingBadge,
  PaperTradingBanner,
} from "@/components/shared/PaperTradingBadge";

describe("PaperTradingBadge", () => {
  it("doit se rendre sans erreur", () => {
    expect(() => render(<PaperTradingBadge />)).not.toThrow();
  });

  it("doit afficher le texte PAPER TRADING", () => {
    render(<PaperTradingBadge />);
    expect(screen.getByText("PAPER TRADING")).toBeInTheDocument();
  });

  it("doit avoir le bon data-testid", () => {
    render(<PaperTradingBadge />);
    expect(screen.getByTestId("paper-trading-badge")).toBeInTheDocument();
  });

  it("doit avoir un rôle d'accessibilité status", () => {
    render(<PaperTradingBadge />);
    expect(screen.getByRole("status")).toBeInTheDocument();
  });

  it("doit avoir un aria-label descriptif", () => {
    render(<PaperTradingBadge />);
    const badge = screen.getByRole("status");
    expect(badge).toHaveAttribute(
      "aria-label",
      expect.stringContaining("paper trading")
    );
  });
});

describe("PaperTradingBanner", () => {
  it("doit se rendre sans erreur", () => {
    expect(() => render(<PaperTradingBanner />)).not.toThrow();
  });

  it("doit avoir le bon data-testid", () => {
    render(<PaperTradingBanner />);
    expect(screen.getByTestId("paper-trading-banner")).toBeInTheDocument();
  });

  it("doit afficher le message de simulation", () => {
    render(<PaperTradingBanner />);
    expect(screen.getByText(/Simulation uniquement/i)).toBeInTheDocument();
  });

  it("doit mentionner l'absence d'ordre réel", () => {
    render(<PaperTradingBanner />);
    expect(screen.getByText(/Aucun ordre réel/i)).toBeInTheDocument();
  });

  it("doit avoir un rôle alert", () => {
    render(<PaperTradingBanner />);
    expect(screen.getByRole("alert")).toBeInTheDocument();
  });
});
