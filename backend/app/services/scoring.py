"""
Module de calcul du score risque/rendement explicable pour CryptoLab.

Principes fondamentaux :
- Totalement déterministe et reproductible (aucun modèle boîte noire, aucun LLM).
- Score normalisé et borné entre 0.0 et 100.0.
- Décomposition transparente en récompenses (+) et pénalités (-).
- Toute pénalité ou récompense est chiffrée dans le score_breakdown.
"""

from typing import Any

from app.services.analysis import AssetAnalysisResult


def clamp(val: float, min_val: float, max_val: float) -> float:
    """Borne une valeur entre un minimum et un maximum."""
    return max(min_val, min(max_val, val))


def compute_asset_score(analysis: AssetAnalysisResult) -> tuple[float, dict[str, Any]]:
    """
    Calcule le score global (0 à 100) et la décomposition détaillée (score_breakdown).

    Base initiale : 50.0 points (neutre)

    Récompenses (jusqu'à +60 pts) :
    1. Sharpe Ratio 30d      : max +25 pts  (rendement ajusté de la volatilité globale)
    2. Sortino Ratio 30d     : max +15 pts  (rendement ajusté de la volatilité baissière)
    3. Momentum 30d          : max +10 pts  (dynamique de hausse récente)
    4. Liquidité / Volume    : max +10 pts  (capacité d'absorption sans slippage)

    Pénalités (jusqu'à -50 pts) :
    1. Maximum Drawdown      : max -25 pts  (perte historique maximale)
    2. Volatilité excessive  : max -15 pts  (volatilité annualisée > 60%)
    3. Qualité des données   : max -10 pts  (manque d'historique ou trous de données)
    4. Forte corrélation BTC : max -5 pts   (concentration de risque si corr > 0.85 et non-BTC)
    """
    # Actif inéligible (historique insuffisant) -> score 0.0
    if not analysis.is_eligible:
        breakdown = {
            "base_score": 0.0,
            "reward_sharpe": 0.0,
            "reward_sortino": 0.0,
            "reward_momentum": 0.0,
            "reward_volume": 0.0,
            "penalty_drawdown": 0.0,
            "penalty_volatility": 0.0,
            "penalty_data_quality": 0.0,
            "penalty_btc_correlation": 0.0,
            "total_rewards": 0.0,
            "total_penalties": 0.0,
            "final_score": 0.0,
            "score_confidence": analysis.score_confidence,
            "warning_message": analysis.warning_message,
            "eligibility": "excluded",
            "reason": analysis.exclusion_reason,
        }
        return 0.0, breakdown

    base_score = 50.0

    # ─── 1. Récompenses (+) ────────────────────────────────────

    # Sharpe : 1.0 Sharpe donne +10 pts, max 2.5 Sharpe donne +25 pts
    sharpe_val = analysis.sharpe_30d or 0.0
    reward_sharpe = round(clamp(sharpe_val * 10.0, 0.0, 25.0), 2)

    # Sortino : 1.0 Sortino donne +7.5 pts, max +15 pts
    sortino_val = analysis.sortino_30d or 0.0
    reward_sortino = round(clamp(sortino_val * 5.0, 0.0, 15.0), 2)

    # Momentum 30d : +20% sur 30d donne +10 pts
    ret_30 = analysis.return_30d or 0.0
    reward_momentum = round(clamp(ret_30 * 50.0, 0.0, 10.0), 2)

    # Volume : Log-scale basé sur le volume moyen (100k -> 0pt, 1M -> 5pt, 10M+ -> 10pt)
    vol = analysis.avg_volume_usdt or 0.0
    reward_volume = 0.0
    if vol >= 10_000_000:
        reward_volume = 10.0
    elif vol >= 1_000_000:
        reward_volume = 7.5
    elif vol >= 500_000:
        reward_volume = 5.0
    elif vol >= 100_000:
        reward_volume = 2.5

    total_rewards = round(reward_sharpe + reward_sortino + reward_momentum + reward_volume, 2)

    # ─── 2. Pénalités (-) ──────────────────────────────────────

    # Max Drawdown : -25 pts pour 50% de drawdown ou plus
    mdd = analysis.max_drawdown or 0.0
    penalty_drawdown = round(-1.0 * clamp(mdd * 50.0, 0.0, 25.0), 2)

    # Volatilité excessive : pénalise la volatilité annualisée au-delà de 60%
    vol_ann = analysis.volatility_30d or 0.0
    penalty_volatility = 0.0
    if vol_ann > 0.60:
        excess_vol = vol_ann - 0.60
        penalty_volatility = round(-1.0 * clamp(excess_vol * 20.0, 0.0, 15.0), 2)

    # Qualité des données : pénalise si qualité < 1.0
    qual = analysis.data_quality
    penalty_data_quality = round(-1.0 * clamp((1.0 - qual) * 15.0, 0.0, 10.0), 2)

    # Corrélation BTC : pénalise une corrélation excessive (> 0.85) sur les altcoins pour encourager la diversification
    is_btc = "BTC" in analysis.symbol.upper()
    penalty_btc_corr = 0.0
    if not is_btc and analysis.btc_correlation is not None and analysis.btc_correlation > 0.85:
        excess_corr = analysis.btc_correlation - 0.85
        penalty_btc_corr = round(-1.0 * clamp(excess_corr * 30.0, 0.0, 5.0), 2)

    total_penalties = round(
        penalty_drawdown + penalty_volatility + penalty_data_quality + penalty_btc_corr, 2
    )

    # ─── 3. Calcul du Score Final (0 à 100) ───────────────────

    raw_score = base_score + total_rewards + total_penalties
    final_score = round(clamp(raw_score, 0.0, 100.0), 2)

    breakdown = {
        "base_score": base_score,
        "reward_sharpe": reward_sharpe,
        "reward_sortino": reward_sortino,
        "reward_momentum": reward_momentum,
        "reward_volume": reward_volume,
        "penalty_drawdown": penalty_drawdown,
        "penalty_volatility": penalty_volatility,
        "penalty_data_quality": penalty_data_quality,
        "penalty_btc_correlation": penalty_btc_corr,
        "total_rewards": total_rewards,
        "total_penalties": total_penalties,
        "final_score": final_score,
        "score_confidence": analysis.score_confidence,
        "warning_message": analysis.warning_message,
        "eligibility": "eligible",
        "reason": None,
    }

    return final_score, breakdown
