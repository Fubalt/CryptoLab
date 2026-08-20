"""
Tests unitaires pour le moteur d'allocation déterministe (allocation.py).

Couverture :
- Plafond de 25% par actif
- Réserve minimale de cash de 10%
- Redistribution itérative pour 2, 3 et 5 actifs
- Préservation du capital non alloué sous forme de cash liquide
"""

import pytest

from app.schemas.portfolio import PortfolioConfig
from app.services.allocation import compute_portfolio_weights


def test_allocation_single_asset_capped_at_25_pct():
    """Un actif seul ne doit jamais recevoir plus que max_weight_pct (25%), laissant 75% de cash."""
    config = PortfolioConfig(max_positions=5, cash_reserve_pct=0.10, max_weight_pct=0.25)
    candidates = {"BTC/USDT": 90.0}

    weights = compute_portfolio_weights(candidates, config)
    assert len(weights) == 1
    assert weights["BTC/USDT"] == 0.25
    # La somme des poids (25%) laisse 75% en cash
    assert sum(weights.values()) == 0.25


def test_allocation_two_assets_both_capped_at_25_pct():
    """2 actifs très performants doivent être plafonnés à 25% chacun, total 50%, laissant 50% de cash."""
    config = PortfolioConfig(max_positions=5, cash_reserve_pct=0.10, max_weight_pct=0.25)
    candidates = {"BTC/USDT": 95.0, "ETH/USDT": 90.0}

    weights = compute_portfolio_weights(candidates, config)
    assert weights["BTC/USDT"] == 0.25
    assert weights["ETH/USDT"] == 0.25
    assert sum(weights.values()) == 0.50


def test_allocation_three_assets_redistribution():
    """
    3 actifs avec scores contrastés.
    Le budget investissable est de 90%.
    Les actifs dépassant 25% sont plafonnés, le reste est redistribué sans dépasser 25%.
    """
    config = PortfolioConfig(max_positions=5, cash_reserve_pct=0.10, max_weight_pct=0.25)
    candidates = {"BTC/USDT": 95.0, "ETH/USDT": 90.0, "SOL/USDT": 60.0}

    weights = compute_portfolio_weights(candidates, config)
    assert len(weights) == 3

    # Aucun actif ne doit dépasser 25%
    for sym, w in weights.items():
        assert w <= 0.25

    # La somme doit être <= 90%
    total_w = sum(weights.values())
    assert total_w <= 0.90
    assert total_w > 0.50  # SOL reçoit une part


def test_allocation_five_assets_full_investment():
    """
    5 actifs de scores homogènes.
    4 actifs à 25% utiliseraient 100%, mais le budget total est de 90%.
    La somme totale des allocations ne doit jamais excéder 90% (laissant >= 10% de cash).
    """
    config = PortfolioConfig(max_positions=5, cash_reserve_pct=0.10, max_weight_pct=0.25)
    candidates = {
        "BTC/USDT": 85.0,
        "ETH/USDT": 80.0,
        "SOL/USDT": 75.0,
        "AVAX/USDT": 70.0,
        "LINK/USDT": 65.0,
    }

    weights = compute_portfolio_weights(candidates, config)
    assert len(weights) == 5

    for sym, w in weights.items():
        assert w <= 0.25

    total_w = sum(weights.values())
    assert total_w <= 0.90001
    assert total_w == pytest.approx(0.90, abs=1e-3)
    # Vérification que le meilleur actif a plus de poids que le moins bon
    assert weights["BTC/USDT"] >= weights["LINK/USDT"]


def test_allocation_empty_or_zero_excess():
    """Aucun candidat ou score neutre -> aucun poids alloué."""
    config = PortfolioConfig()
    assert compute_portfolio_weights({}, config) == {}
