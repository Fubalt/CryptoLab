/**
 * PaperTradingBadge — Badge visible en permanence dans l'interface.
 *
 * Ce composant est OBLIGATOIRE dans le layout principal.
 * Il garantit que l'utilisateur ne confond jamais CryptoLab
 * avec une application de trading réel.
 */
export function PaperTradingBadge() {
  return (
    <div
      className="paper-badge"
      role="status"
      aria-label="Mode paper trading activé — argent fictif uniquement"
      data-testid="paper-trading-badge"
    >
      {/* Indicateur animé */}
      <span
        className="inline-block h-1.5 w-1.5 rounded-full bg-[#7c6af7] animate-pulse"
        aria-hidden="true"
      />
      <span className="font-semibold tracking-wide text-[#7c6af7]">
        PAPER TRADING
      </span>
    </div>
  );
}

/**
 * PaperTradingBanner — Version étendue pour les pages sensibles.
 *
 * À utiliser sur la page Paper Trading et la page Backtest.
 */
export function PaperTradingBanner() {
  return (
    <div
      className="flex items-center gap-3 rounded-lg border border-[#7c6af7]/40 bg-[#7c6af7]/10 px-4 py-3"
      role="alert"
      data-testid="paper-trading-banner"
    >
      <span className="text-xl" aria-hidden="true">
        🧪
      </span>
      <div>
        <p className="text-sm font-semibold text-[#7c6af7]">
          Mode Paper Trading — Simulation uniquement
        </p>
        <p className="text-xs text-[#9898b0]">
          Toutes les valeurs affichées sont fictives.{" "}
          <strong className="text-[#e8e8f0]">
            Aucun ordre réel, aucun argent réel.
          </strong>{" "}
          Cet outil est éducatif et ne garantit aucun profit.
        </p>
      </div>
    </div>
  );
}
