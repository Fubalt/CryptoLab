"""
Moteur d'allocation de portefeuille purement déterministe.

Règles strictes :
- Réserve minimale de cash garantie (défaut : 10%).
- Plafond d'allocation par actif (défaut : 25%).
- Redistribution itérative des poids excédentaires sans jamais dépasser le plafond.
- Le capital non alloué reste intégralement en cash liquide.
- Aucun modèle boîte noire, aucun aléa, aucun LLM.
"""

from app.schemas.portfolio import PortfolioConfig


def compute_portfolio_weights(
    candidate_scores: dict[str, float],
    config: PortfolioConfig,
) -> dict[str, float]:
    """
    Calcule l'allocation cible des poids du portefeuille pour un ensemble d'actifs candidats.

    Paramètres :
    - candidate_scores : Dictionnaire {symbol: score} des actifs sélectionnés (score > 50).
    - config : Configuration du portefeuille (max_positions, cash_reserve_pct, max_weight_pct).

    Retourne :
    - Dictionnaire {symbol: target_weight_pct} où la somme des poids <= (1.0 - cash_reserve_pct)
      et chaque poids <= max_weight_pct.
    """
    if not candidate_scores:
        return {}

    # Limiter au nombre maximal de positions
    sorted_candidates = sorted(candidate_scores.items(), key=lambda item: item[1], reverse=True)[
        : config.max_positions
    ]

    if not sorted_candidates:
        return {}

    # Budget investissable total (ex: 1.0 - 0.10 = 0.90)
    investable_budget = 1.0 - config.cash_reserve_pct
    max_cap = config.max_weight_pct

    # Écart positif par rapport au score neutre de 50.0
    # On garantit une surperformance minimale de 0.01 pour éviter division par zéro
    excess_scores = {sym: max(score - 50.0, 0.01) for sym, score in sorted_candidates}
    total_excess = sum(excess_scores.values())

    if total_excess <= 0:
        return {}

    # 1. Poids bruts initiaux proportionnels à la surperformance
    weights = {
        sym: (excess / total_excess) * investable_budget for sym, excess in excess_scores.items()
    }

    # 2. Redistribution itérative avec plafonnement à max_weight_pct
    capped_symbols: set[str] = set()

    for _ in range(len(sorted_candidates) * 2):
        # Identifier les actifs dépassant le plafond non encore verrouillés
        newly_capped = {
            sym for sym, w in weights.items() if w > max_cap and sym not in capped_symbols
        }

        if not newly_capped:
            break

        # Verrouiller les actifs au plafond
        for sym in newly_capped:
            weights[sym] = max_cap
            capped_symbols.add(sym)

        # Calculer le budget restant pour les actifs non plafonnés
        budget_used = sum(weights[sym] for sym in capped_symbols)
        remaining_budget = investable_budget - budget_used
        uncapped_symbols = [sym for sym in excess_scores if sym not in capped_symbols]

        if not uncapped_symbols or remaining_budget <= 0:
            # Tous les actifs sont plafonnés ou plus de budget restant
            break

        uncapped_excess_sum = sum(excess_scores[sym] for sym in uncapped_symbols)
        if uncapped_excess_sum > 0:
            for sym in uncapped_symbols:
                weights[sym] = (excess_scores[sym] / uncapped_excess_sum) * remaining_budget

    # 3. Validation et arrondi rigoureux (4 décimales)
    final_weights: dict[str, float] = {}
    for sym, w in weights.items():
        clamped_w = min(max_cap, max(0.0, w))
        final_weights[sym] = round(clamped_w, 4)

    return final_weights
