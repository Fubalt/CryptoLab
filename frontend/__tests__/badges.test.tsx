import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ScoreBadge } from "@/components/scanner/ScoreBadge";
import { ConfidenceBadge } from "@/components/scanner/ConfidenceBadge";
import { WarningBanner } from "@/components/scanner/WarningBanner";

describe("ScoreBadge", () => {
  it("renders numerical score formatted to 1 decimal", () => {
    render(<ScoreBadge score={82.45} />);
    expect(screen.getByText("82.5")).toBeDefined();
    expect(screen.getByText("/100")).toBeDefined();
  });

  it("renders N/A when score is null", () => {
    render(<ScoreBadge score={null} />);
    expect(screen.getByText("N/A")).toBeDefined();
  });

  it("shows label when showLabel is true", () => {
    render(<ScoreBadge score={85} showLabel />);
    expect(screen.getByText("Excellent")).toBeDefined();
  });
});

describe("ConfidenceBadge", () => {
  it("renders low confidence badge with alert icon", () => {
    render(<ConfidenceBadge confidence="low" />);
    expect(screen.getByText("Confiance Faible")).toBeDefined();
    expect(screen.getByText("⚠️")).toBeDefined();
  });

  it("renders medium confidence badge", () => {
    render(<ConfidenceBadge confidence="medium" />);
    expect(screen.getByText("Confiance Modérée")).toBeDefined();
    expect(screen.getByText("ℹ️")).toBeDefined();
  });

  it("renders high confidence badge", () => {
    render(<ConfidenceBadge confidence="high" />);
    expect(screen.getByText("Confiance Élevée")).toBeDefined();
    expect(screen.getByText("✅")).toBeDefined();
  });
});

describe("WarningBanner", () => {
  it("renders warning banner with message and alert role", () => {
    render(<WarningBanner message="Historique court (9j < 30j)" type="warning" />);
    expect(screen.getByRole("alert")).toBeDefined();
    expect(screen.getByText("Historique court (9j < 30j)")).toBeDefined();
    expect(screen.getByText("Avertissement de fiabilité")).toBeDefined();
  });

  it("returns null when message is empty", () => {
    const { container } = render(<WarningBanner message={null} />);
    expect(container.firstChild).toBeNull();
  });
});
