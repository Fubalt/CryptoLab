"use client";

import React from "react";

interface LimitationsCardProps {
  limitations?: string[];
}

export function LimitationsCard({ limitations }: LimitationsCardProps) {
  const defaultLimitations = [
    "1. Biais du Survivant (Univers Survivor-Only) : Les actifs délistés dans le passé ne font pas partie de l'échantillon Coinbase actuel.",
    "2. Données Journalières EOD : L'ordre temporel intrajournalier entre l'atteinte du High et du Low n'est pas modélisé.",
    "3. Hypothèse de Slippage Directionnel : Modélisé forfaitairement (0.20% standard) sans accès au carnet d'ordres historique.",
    "4. Hypothèse de Frais Forfaitaires : Barème retail standard (0.60% taker / 0.40% maker).",
    "5. Absence de Carnet d'Ordres L2/L3 : L'impact de liquidité réel sur les ordres volumineux n'est pas simulé.",
    "6. Historique Limité des Actifs Récents : Certains tokens ont moins de 180 jours d'historique.",
    "7. Risque d'Overfitting Statistique : Les paramètres de sélection et stop-loss ont été calibrés sur ces séries passées.",
    "8. Résultat Non Prédictif : Tout backtest constitue une simulation rétrospective éducative sans garantie de gain futur.",
  ];

  const items = limitations && limitations.length > 0 ? limitations : defaultLimitations;

  return (
    <div className="space-y-3 rounded-xl border border-[#2a2a3d] bg-[#12121a] p-6 shadow-sm">
      <div className="flex items-center gap-2 border-b border-[#2a2a3d] pb-3">
        <span className="text-base">⚠️</span>
        <h3 className="text-xs font-bold uppercase tracking-wider text-[#8b8b9e]">
          Limites Méthodologiques & Avertissements Institutionnels
        </h3>
      </div>

      <ul className="grid gap-2 sm:grid-cols-2 text-xs text-[#a0a0b8]">
        {items.map((item, idx) => (
          <li key={idx} className="flex items-start gap-2 rounded-lg bg-[#0a0a0f] p-2.5 border border-[#1e1e2d]">
            <span className="text-amber-400 font-bold">•</span>
            <span>{item}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
