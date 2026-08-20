"""
Tests unitaires pour le module de scoring (scoring.py).

Vérifie :
- Bornage strict entre 0.0 et 100.0
- Décomposition cohérente (score = base + récompenses + pénalités)
- Récompenses >= 0 et Pénalités <= 0
- Comportement des actifs inéligibles
- Déterminisme et absence d'aléatoire
"""

import pytest

from app.services.analysis import AssetAnalysisResult
from app.services.scoring import compute_asset_score


def _create_mock_analysis(
    is_eligible: bool = True,
    sharpe: float = 1.5,
    sortino: float = 2.0,
    ret_30d: float = 0.15,
    avg_vol: float = 2_000_000.0,
    mdd: float = 0.10,
    vol_30d: float = 0.50,
    data_qual: float = 1.0,
    btc_corr: float = 0.70,
    score_confidence: str = "medium",
    warning_message: str | None = None,
) -> AssetAnalysisResult:
    return AssetAnalysisResult(
        symbol="SOL/USDT",
        exchange_id="coinbase",
        return_7d=0.05,
        return_30d=ret_30d,
        return_90d=0.30,
        return_180d=0.60,
        volatility_30d=vol_30d,
        max_drawdown=mdd,
        sharpe_30d=sharpe,
        sortino_30d=sortino,
        avg_volume_usdt=avg_vol,
        volume_trend=0.10,
        slippage_est=0.0010,
        btc_correlation=btc_corr,
        data_quality=data_qual,
        data_completeness_pct=100.0,
        total_candles=30,
        score_confidence=score_confidence,
        warning_message=warning_message,
        is_eligible=is_eligible,
        exclusion_reason=None if is_eligible else "Historique insuffisant",
    )


def test_scoring_bounded_between_0_and_100():
    """Le score doit toujours être compris entre 0.0 et 100.0."""
    # Actif normal
    normal = _create_mock_analysis()
    score_normal, _ = compute_asset_score(normal)
    assert 0.0 <= score_normal <= 100.0

    # Actif exceptionnellement haussier
    bullish = _create_mock_analysis(sharpe=10.0, sortino=15.0, ret_30d=5.0, avg_vol=50_000_000.0)
    score_bullish, _ = compute_asset_score(bullish)
    assert score_bullish == 100.0

    # Actif catastrophique
    bearish = _create_mock_analysis(
        sharpe=-5.0, sortino=-5.0, ret_30d=-0.80, mdd=0.95, vol_30d=2.5, data_qual=0.1
    )
    score_bearish, _ = compute_asset_score(bearish)
    assert 0.0 <= score_bearish <= 100.0


def test_scoring_breakdown_coherence():
    """La somme base + rewards + penalties doit correspondre au score final (modulo clamp)."""
    analysis = _create_mock_analysis()
    score, breakdown = compute_asset_score(analysis)

    # Structure du breakdown
    assert "base_score" in breakdown
    assert "total_rewards" in breakdown
    assert "total_penalties" in breakdown
    assert "final_score" in breakdown
    assert "score_confidence" in breakdown
    assert breakdown["score_confidence"] == "medium"

    # Récompenses positives, Pénalités négatives ou nulles
    assert breakdown["total_rewards"] >= 0.0
    assert breakdown["total_penalties"] <= 0.0

    expected_raw = (
        breakdown["base_score"] + breakdown["total_rewards"] + breakdown["total_penalties"]
    )
    assert score == pytest.approx(max(0.0, min(100.0, expected_raw)), abs=0.05)


def test_scoring_ineligible_returns_zero():
    """Un actif inéligible doit avoir un score de 0.0 et le statut 'excluded'."""
    analysis = _create_mock_analysis(is_eligible=False, score_confidence="low")
    score, breakdown = compute_asset_score(analysis)

    assert score == 0.0
    assert breakdown["eligibility"] == "excluded"
    assert breakdown["reason"] == "Historique insuffisant"
    assert breakdown["score_confidence"] == "low"


def test_scoring_deterministic():
    """Deux appels successifs avec les mêmes données doivent produire le même score au centième près."""
    analysis = _create_mock_analysis()
    score_1, b1 = compute_asset_score(analysis)
    score_2, b2 = compute_asset_score(analysis)

    assert score_1 == score_2
    assert b1 == b2


def test_scoring_neutral_baseline_50():
    """Un actif sans surperformance ni pénalité doit obtenir exactement la note neutre de 50.0."""
    # Sharpe=0, Sortino=0, Return=0, Volatility normale <= 0.60, MaxDD=0, Qualité parfaite=1.0, Volume faible
    neutral_analysis = AssetAnalysisResult(
        symbol="NEUTRAL/USDT",
        exchange_id="coinbase",
        return_7d=0.0,
        return_30d=0.0,
        return_90d=0.0,
        return_180d=0.0,
        volatility_30d=0.40,  # <= 0.60 (aucune pénalité)
        max_drawdown=0.0,  # aucun drawdown (aucune pénalité)
        sharpe_30d=0.0,  # neutre (aucune récompense)
        sortino_30d=0.0,  # neutre (aucune récompense)
        avg_volume_usdt=50_000.0,  # < 100k (aucune récompense volume)
        volume_trend=0.0,
        slippage_est=0.0050,
        btc_correlation=0.50,  # <= 0.85 (aucune pénalité)
        data_quality=1.0,  # parfait (aucune pénalité)
        data_completeness_pct=100.0,
        total_candles=30,
        score_confidence="medium",
        warning_message=None,
        is_eligible=True,
        exclusion_reason=None,
    )
    score, breakdown = compute_asset_score(neutral_analysis)
    assert score == 50.0
    assert breakdown["base_score"] == 50.0
    assert breakdown["total_rewards"] == 0.0
    assert breakdown["total_penalties"] == 0.0
    assert breakdown["final_score"] == 50.0
