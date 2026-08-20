"""
Tests unitaires pour le module d'analyse quantitative (analysis.py).

Teste toutes les métriques sur données synthétiques et cas limites :
- Rendements simples et journaliers
- Volatilité (normale et nulle)
- Sharpe et Sortino (avec et sans volatilité baissière, sans division par zéro)
- Max Drawdown
- Corrélation avec Bitcoin
- Score de qualité des données
- Historique insuffisant (< 7 jours)
"""

import numpy as np
import pytest

from app.services.analysis import (
    analyze_asset,
    calculate_btc_correlation,
    calculate_daily_returns,
    calculate_data_quality_score,
    calculate_max_drawdown,
    calculate_sharpe_ratio,
    calculate_simple_return,
    calculate_sortino_ratio,
    calculate_volatility,
)

# ─── 1. Tests des Rendements ───────────────────────────────────


def test_calculate_simple_return():
    """Doit calculer le rendement simple discret."""
    closes = [100.0, 105.0, 110.0, 120.0]
    # Période 3 : (120 - 100) / 100 = 0.20
    assert calculate_simple_return(closes, 3) == pytest.approx(0.20)
    # Période 1 : (120 - 110) / 110 = 0.090909
    assert calculate_simple_return(closes, 1) == pytest.approx(10.0 / 110.0)
    # Historique insuffisant
    assert calculate_simple_return(closes, 10) is None


def test_calculate_daily_returns():
    """Doit calculer les variations journalières."""
    closes = [100.0, 110.0, 99.0]
    returns = calculate_daily_returns(closes)
    assert len(returns) == 2
    assert returns[0] == pytest.approx(0.10)
    assert returns[1] == pytest.approx(-0.10)


# ─── 2. Tests de la Volatilité ─────────────────────────────────


def test_calculate_volatility_standard():
    """Doit calculer la volatilité annualisée."""
    # Série avec rendements constants de 1%
    returns = np.array([0.01, -0.01, 0.02, -0.02, 0.01])
    vol = calculate_volatility(returns, annualized=False)
    assert vol is not None and vol > 0
    vol_ann = calculate_volatility(returns, annualized=True)
    assert vol_ann == pytest.approx(vol * np.sqrt(365))


def test_calculate_volatility_zero():
    """Volatilité d'une série constante doit être nulle sans erreur."""
    returns = np.array([0.01, 0.01, 0.01, 0.01])
    vol = calculate_volatility(returns, annualized=True)
    assert vol == pytest.approx(0.0)


# ─── 3. Tests de Sharpe & Sortino (Protection ZeroDivision) ────


def test_calculate_sharpe_ratio_normal():
    """Doit calculer le ratio de Sharpe pour des rendements réguliers."""
    returns = np.array([0.02, 0.01, 0.03, 0.01, 0.02])
    sharpe = calculate_sharpe_ratio(returns, risk_free_rate_annual=0.0)
    assert sharpe is not None and sharpe > 0


def test_calculate_sharpe_ratio_zero_volatility():
    """Sharpe avec volatilité nulle doit retourner 0.0 sans crash."""
    returns = np.array([0.02, 0.02, 0.02])
    sharpe = calculate_sharpe_ratio(returns)
    assert sharpe == 0.0


def test_calculate_sortino_ratio_no_downside():
    """Sortino sans aucun rendement négatif doit retourner une valeur bornée sans division par zéro."""
    returns = np.array([0.02, 0.01, 0.03, 0.04])
    sortino = calculate_sortino_ratio(returns)
    assert sortino == 10.0


def test_calculate_sortino_ratio_with_downside():
    """Sortino avec rendements négatifs doit pénaliser la baisse."""
    returns = np.array([0.02, -0.01, 0.03, -0.02, 0.01])
    sortino = calculate_sortino_ratio(returns)
    assert sortino is not None


# ─── 4. Tests du Maximum Drawdown ──────────────────────────────


def test_calculate_max_drawdown():
    """Doit calculer le plus fort repli depuis un sommet."""
    # Peak = 100, Chute à 60 (DD = 40%), Rebond à 80
    closes = [50.0, 100.0, 80.0, 60.0, 70.0, 80.0]
    mdd = calculate_max_drawdown(closes)
    assert mdd == pytest.approx(0.40)


def test_calculate_max_drawdown_always_rising():
    """Une série strictement haussière a un drawdown de 0."""
    closes = [10.0, 20.0, 30.0, 40.0]
    assert calculate_max_drawdown(closes) == pytest.approx(0.0)


# ─── 5. Tests de Corrélation avec BTC ──────────────────────────


def test_calculate_btc_correlation_identical():
    """La corrélation de BTC avec lui-même doit être 1.0."""
    assert (
        calculate_btc_correlation(np.array([0.01, 0.02]), np.array([0.01, 0.02]), is_btc=True)
        == 1.0
    )


def test_calculate_btc_correlation_independent():
    """Corrélation de Pearson entre deux séries."""
    r_a = np.array([0.01, 0.02, -0.01, 0.03, -0.02, 0.01, 0.04])
    r_b = np.array([0.01, 0.02, -0.01, 0.03, -0.02, 0.01, 0.04])
    assert calculate_btc_correlation(r_a, r_b) == pytest.approx(1.0)

    # Série inversement corrélée
    r_inv = -r_a
    assert calculate_btc_correlation(r_a, r_inv) == pytest.approx(-1.0)


def test_calculate_data_quality_perfect():
    """30 bougies cohérentes et sans gaps doivent donner un score de qualité élevé."""
    # [ts, o, h, l, c, v]
    base_ts = 1700000000000
    rows = [[base_ts + i * 86400000, 100.0, 105.0, 95.0, 102.0, 1000.0] for i in range(30)]
    quality, comp = calculate_data_quality_score(rows, target_days=30)
    assert quality >= 0.95
    assert comp == pytest.approx(100.0)


def test_calculate_data_quality_with_single_and_multiple_gaps():
    """Doit pénaliser la présence d'un ou plusieurs trous dans les timestamps journaliers."""
    base_ts = 1700000000000
    # Série avec 1 gap de 3 jours au milieu
    rows_1_gap = [
        [base_ts + (i if i < 15 else i + 3) * 86400000, 100.0, 105.0, 95.0, 102.0, 1000.0]
        for i in range(30)
    ]
    q_1_gap, _ = calculate_data_quality_score(rows_1_gap, target_days=30)

    # Série avec de multiples gaps
    rows_multi_gaps = [
        [base_ts + i * 86400000 * 2, 100.0, 105.0, 95.0, 102.0, 1000.0] for i in range(30)
    ]
    q_multi, _ = calculate_data_quality_score(rows_multi_gaps, target_days=30)

    # Un historique parfait > 1 gap > multiples gaps
    assert q_1_gap < 1.0
    assert q_multi < q_1_gap


def test_calculate_data_quality_with_invalid_candles():
    """Doit pénaliser les bougies incohérentes (ex: high < open, prix négatifs)."""
    base_ts = 1700000000000
    rows = [[base_ts + i * 86400000, 100.0, 105.0, 95.0, 102.0, 1000.0] for i in range(15)]
    # Ajouter 15 bougies corrompues (high < open)
    for i in range(15):
        rows.append([base_ts + (15 + i) * 86400000, 100.0, 80.0, 95.0, 102.0, 1000.0])

    quality, _ = calculate_data_quality_score(rows, target_days=30)
    # 50% de bougies invalides => score de cohérence = 0.5 => composite = 0.4*1.0 + 0.3*0.5 + 0.3*1.0 = 0.85
    assert quality <= 0.85


def test_calculate_sharpe_and_sortino_only_negative_returns():
    """Quand tous les rendements sont négatifs, Sharpe et Sortino doivent être négatifs sans crash."""
    returns = np.array([-0.01, -0.02, -0.015, -0.03, -0.025])
    sharpe = calculate_sharpe_ratio(returns)
    sortino = calculate_sortino_ratio(returns)
    assert sharpe is not None and sharpe < 0.0
    assert sortino is not None and sortino < 0.0


def test_calculate_btc_correlation_insufficient_data():
    """Corrélation avec moins de 5 points de données doit retourner None."""
    r_a = np.array([0.01, 0.02, -0.01])
    r_b = np.array([0.01, 0.02, -0.01])
    assert calculate_btc_correlation(r_a, r_b, is_btc=False) is None


# ─── 7. Tests d'Éligibilité et Cas Insuffisant ─────────────────


def test_analyze_asset_insufficient_history():
    """Un actif avec moins de 7 bougies doit être déclaré non-éligible."""
    rows = [[1700000000000 + i * 86400000, 100.0, 105.0, 95.0, 102.0, 1000.0] for i in range(4)]
    res = analyze_asset("NEW/USDT", "coinbase", rows, min_required_days=7)
    assert res.is_eligible is False
    assert res.exclusion_reason is not None
    assert "Historique insuffisant" in res.exclusion_reason
    assert res.return_7d is None


def test_analyze_asset_complete():
    """Un actif avec 35 bougies complètes doit produire toutes les métriques."""
    rows = [
        [1700000000000 + i * 86400000, 100.0 + i, 105.0 + i, 95.0 + i, 102.0 + i, 5000.0]
        for i in range(35)
    ]
    res = analyze_asset("ETH/USDT", "coinbase", rows)
    assert res.is_eligible is True
    assert res.return_7d is not None
    assert res.return_30d is not None
    assert res.volatility_30d is not None
    assert res.max_drawdown is not None
    assert res.sharpe_30d is not None
    assert res.sortino_30d is not None
    assert res.avg_volume_usdt is not None
    assert res.score_confidence == "medium"  # 35j >= 30j mais < 180j


# ─── 8. Tests de Confiance du Score (score_confidence) ──────────


def test_score_confidence_low_on_short_history():
    """Historique < 30 jours donne une confiance 'low'."""
    from app.services.analysis import compute_score_confidence

    conf, warn = compute_score_confidence(total_candles=20, data_quality=1.0)
    assert conf == "low"
    assert warn is not None
    assert "Historique court" in warn


def test_score_confidence_low_on_degraded_quality():
    """Qualité des données < 0.80 donne une confiance 'low' même avec 100 jours."""
    from app.services.analysis import compute_score_confidence

    conf, warn = compute_score_confidence(total_candles=100, data_quality=0.75)
    assert conf == "low"
    assert warn is not None
    assert "Qualité des données dégradée" in warn


def test_score_confidence_medium():
    """Historique entre 30 et 180 jours avec bonne qualité donne une confiance 'medium'."""
    from app.services.analysis import compute_score_confidence

    conf, warn = compute_score_confidence(total_candles=90, data_quality=0.90)
    assert conf == "medium"


def test_score_confidence_high():
    """Historique >= 180 jours et qualité >= 0.95 donne une confiance 'high'."""
    from app.services.analysis import compute_score_confidence

    conf, warn = compute_score_confidence(total_candles=185, data_quality=0.98)
    assert conf == "high"
    assert warn is None
