import type { Metadata } from "next";
import "./globals.css";
import { PaperTradingBadge } from "@/components/shared/PaperTradingBadge";

export const metadata: Metadata = {
  title: "CryptoLab — Paper Trading Éducatif",
  description:
    "Application éducative de simulation de trading crypto. " +
    "Argent fictif uniquement. Aucun ordre réel.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="fr" className="dark">
      <body className="min-h-screen bg-[#0a0a0f] text-[#e8e8f0] antialiased">
        {/* ── En-tête global ── */}
        <header className="sticky top-0 z-50 border-b border-[#2a2a3d] bg-[#0a0a0f]/95 backdrop-blur-sm">
          <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-4">
            {/* Logo */}
            <div className="flex items-center gap-3">
              <span className="text-lg font-bold tracking-tight text-white">
                🧪 CryptoLab
              </span>
              <span className="hidden text-xs text-[#5a5a78] sm:block">
                Simulation éducative
              </span>
            </div>

            {/* Navigation */}
            <nav className="hidden items-center gap-1 md:flex">
              <NavLink href="/">Dashboard</NavLink>
              <NavLink href="/scanner">Scanner</NavLink>
              <NavLink href="/portfolio">Portefeuille</NavLink>
              <NavLink href="/backtest">Backtest</NavLink>
              <NavLink href="/observation">Observation</NavLink>
              <NavLink href="/strategies">Stratégies</NavLink>
              <NavLink href="/paper-trading">Live Paper</NavLink>
            </nav>

            {/* Badge paper trading — toujours visible */}
            <PaperTradingBadge />
          </div>
        </header>

        {/* ── Contenu principal ── */}
        <main className="mx-auto max-w-7xl px-4 py-6">{children}</main>

        {/* ── Pied de page ── */}
        <footer className="mt-12 border-t border-[#2a2a3d] py-4 text-center text-xs text-[#5a5a78]">
          ⚠️ CryptoLab est un outil éducatif uniquement. Argent fictif.{" "}
          <strong>Aucune garantie de profit. Aucun ordre réel.</strong>
        </footer>
      </body>
    </html>
  );
}

function NavLink({
  href,
  children,
}: {
  href: string;
  children: React.ReactNode;
}) {
  return (
    <a
      href={href}
      className="rounded px-3 py-1.5 text-sm text-[#9898b0] transition-colors hover:bg-[#1a1a26] hover:text-[#e8e8f0]"
    >
      {children}
    </a>
  );
}
