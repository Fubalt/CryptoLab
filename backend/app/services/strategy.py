"""
Moteur de stratégie de sélection quantitative déterministe.

Règles de sélection :
1. Éligibilité de base (is_eligible == True).
2. Filtrage de confiance (medium/high requis par défaut, low exclu).
3. Seuil de score minimal (score >= min_score).
4. Filtre anti-corrélation par paires (élimination des redondances avec rho >= 0.85).
5. Sélection des N <= max_positions meilleurs actifs.
6. Calcul déterministe des poids via le module d'allocation itératif.
"""

from dataclasses import dataclass
from typing import Any

from app.schemas.portfolio import PortfolioConfig
from app.services.allocation import compute_portfolio_weights


@dataclass
class StrategyCandidate:
    symbol: str
    score: float | None
    score_confidence: str
    is_eligible: bool
    btc_correlation: float | None = None
    sharpe_30d: float | None = None
    sortino_30d: float | None = None
    volatility_30d: float | None = None
    avg_volume_usdt: float | None = None
    slippage_est: float | None = None
    last_price: float | None = None


@dataclass
class StrategySelectionResult:
    selected_symbols: list[str]
    target_weights: dict[str, float]
    decisions: list[dict[str, Any]]


def select_portfolio_assets(
    candidates: list[StrategyCandidate],
    correlation_pairs: dict[tuple[str, str], float] | None,
    config: PortfolioConfig,
) -> StrategySelectionResult:
    """
    Sélectionne les actifs du portefeuille et calcule leurs poids d'allocation cibles.
    """
    decisions: list[dict[str, Any]] = []

    # 1. Élimination des actifs non éligibles ou sans score
    eligible_pool: list[StrategyCandidate] = []
    for c in candidates:
        if not c.is_eligible or c.score is None:
            decisions.append(
                {
                    "symbol": c.symbol,
                    "action": "exclude",
                    "reason": "Actif inéligible ou historique insuffisant (< 7j)",
                    "score": c.score,
                    "score_confidence": c.score_confidence,
                }
            )
            continue

        if c.score < config.min_score:
            decisions.append(
                {
                    "symbol": c.symbol,
                    "action": "exclude",
                    "reason": f"Score insuffisant ({c.score:.1f} < {config.min_score:.1f})",
                    "score": c.score,
                    "score_confidence": c.score_confidence,
                }
            )
            continue

        if c.score_confidence == "low" and not config.allow_low_confidence:
            decisions.append(
                {
                    "symbol": c.symbol,
                    "action": "exclude",
                    "reason": "Niveau de confiance faible (données dégradées ou < 30j)",
                    "score": c.score,
                    "score_confidence": c.score_confidence,
                }
            )
            continue

        eligible_pool.append(c)

    # 2. Tri des candidats par score décroissant
    eligible_pool.sort(key=lambda x: x.score or 0.0, reverse=True)

    # 3. Filtrage anti-corrélation par paires
    accepted: list[StrategyCandidate] = []
    pairs = correlation_pairs or {}

    for cand in eligible_pool:
        if len(accepted) >= config.max_positions:
            decisions.append(
                {
                    "symbol": cand.symbol,
                    "action": "exclude",
                    "reason": f"Plafond maximal de positions atteint ({config.max_positions})",
                    "score": cand.score,
                    "score_confidence": cand.score_confidence,
                }
            )
            continue

        # Vérifier la corrélation avec chaque actif déjà retenu
        is_correlated = False
        correlated_with = ""
        for acc in accepted:
            pair_key = (cand.symbol, acc.symbol)
            rev_key = (acc.symbol, cand.symbol)
            corr = pairs.get(pair_key, pairs.get(rev_key, None))

            # Si corrélation directe entre les deux actifs >= 0.85
            if corr is not None and corr >= 0.85:
                is_correlated = True
                correlated_with = f"{acc.symbol} (corr: {corr:.2f})"
                break

        if is_correlated:
            decisions.append(
                {
                    "symbol": cand.symbol,
                    "action": "exclude",
                    "reason": f"Forte corrélation avec {correlated_with} — priorité au meilleur score",
                    "score": cand.score,
                    "score_confidence": cand.score_confidence,
                }
            )
            continue

        accepted.append(cand)

    # 4. Calcul déterministe des allocations de poids
    candidate_scores = {c.symbol: (c.score or 0.0) for c in accepted}
    target_weights = compute_portfolio_weights(candidate_scores, config)

    # Enregistrer les décisions d'inclusion
    selected_symbols: list[str] = []
    for c in accepted:
        weight = target_weights.get(c.symbol, 0.0)
        selected_symbols.append(c.symbol)
        decisions.append(
            {
                "symbol": c.symbol,
                "action": "include",
                "reason": f"Sélectionné avec un score de {c.score:.1f} (confiance: {c.score_confidence})",
                "score": c.score,
                "score_confidence": c.score_confidence,
                "target_weight_pct": weight,
            }
        )

    return StrategySelectionResult(
        selected_symbols=selected_symbols,
        target_weights=target_weights,
        decisions=decisions,
    )
