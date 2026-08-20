/**
 * Dashboard — Page principale de CryptoLab.
 *
 * Cette page est un placeholder pour l'Étape 1.
 * Le dashboard complet sera implémenté à l'Étape 6.
 */
export default function DashboardPage() {
  return (
    <div className="space-y-6">
      {/* ── En-tête ── */}
      <div>
        <h1 className="text-2xl font-bold text-white">Dashboard</h1>
        <p className="mt-1 text-sm text-[#9898b0]">
          Vue d&apos;ensemble de votre portefeuille fictif
        </p>
      </div>

      {/* ── Avertissement paper trading ── */}
      <div className="rounded-lg border border-[#7c6af7]/30 bg-[#7c6af7]/10 p-4">
        <div className="flex items-start gap-3">
          <span className="text-xl">🧪</span>
          <div>
            <h2 className="font-semibold text-[#7c6af7]">
              Mode Paper Trading Activé
            </h2>
            <p className="mt-1 text-sm text-[#9898b0]">
              Toutes les opérations utilisent de l&apos;argent fictif.{" "}
              <strong className="text-[#e8e8f0]">Aucun ordre réel</strong> ne
              sera jamais passé. Il s&apos;agit d&apos;un outil éducatif de simulation.
            </p>
          </div>
        </div>
      </div>

      {/* ── Cartes de résumé (placeholders) ── */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <PlaceholderCard
          label="Valeur du portefeuille"
          value="10 000,00 USDT"
          sublabel="Capital fictif initial"
          color="text-white"
        />
        <PlaceholderCard
          label="P&L Total"
          value="+0,00 USDT"
          sublabel="0,00%"
          color="text-[#00d68f]"
        />
        <PlaceholderCard
          label="Liquidités"
          value="10 000,00 USDT"
          sublabel="100% du portefeuille"
          color="text-[#9898b0]"
        />
        <PlaceholderCard
          label="Positions ouvertes"
          value="0"
          sublabel="Max 5 positions"
          color="text-[#9898b0]"
        />
      </div>

      {/* ── Prochaines étapes ── */}
      <div className="rounded-lg border border-[#2a2a3d] bg-[#1a1a26] p-4">
        <h3 className="mb-3 font-semibold text-white">
          🚀 Étapes de développement
        </h3>
        <div className="space-y-2 text-sm">
          <StepItem step={1} label="Fondations du projet" done />
          <StepItem step={2} label="Données de marché (CCXT + cache)" />
          <StepItem step={3} label="Analyse et scoring risque/rendement" />
          <StepItem step={4} label="Market Scanner (interface)" />
          <StepItem step={5} label="Portefeuille et stratégie" />
          <StepItem step={6} label="Dashboard complet" />
          <StepItem step={7} label="Moteur de backtest" />
          <StepItem step={8} label="Interface backtest" />
          <StepItem step={9} label="Paper trading temps réel" />
          <StepItem step={10} label="Documentation finale" />
        </div>
      </div>
    </div>
  );
}

function PlaceholderCard({
  label,
  value,
  sublabel,
  color,
}: {
  label: string;
  value: string;
  sublabel: string;
  color: string;
}) {
  return (
    <div className="rounded-lg border border-[#2a2a3d] bg-[#1a1a26] p-4">
      <p className="text-xs text-[#9898b0]">{label}</p>
      <p className={`mt-1 text-xl font-bold font-mono ${color}`}>{value}</p>
      <p className="mt-0.5 text-xs text-[#5a5a78]">{sublabel}</p>
    </div>
  );
}

function StepItem({ step, label, done = false }: { step: number; label: string; done?: boolean }) {
  return (
    <div className="flex items-center gap-2">
      <span
        className={`flex h-5 w-5 items-center justify-center rounded-full text-xs font-bold ${
          done
            ? "bg-[#00d68f]/20 text-[#00d68f]"
            : "bg-[#2a2a3d] text-[#5a5a78]"
        }`}
      >
        {done ? "✓" : step}
      </span>
      <span className={done ? "text-[#e8e8f0]" : "text-[#5a5a78]"}>{label}</span>
      {done && (
        <span className="ml-auto text-xs text-[#00d68f]">Complété</span>
      )}
    </div>
  );
}
