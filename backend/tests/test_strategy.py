"""
Tests unitaires pour la stratégie quantitative de sélection (strategy.py).

Couverture :
- Filtrage éligibilité et confiance (exclusion de low confidence par défaut)
- Option configurable allow_low_confidence
- Filtre anti-corrélation par paires (rho >= 0.85)
- Respect du plafond de positions max_positions
- Traçabilité des décisions d'exclusion dans le journal
"""

from app.schemas.portfolio import PortfolioConfig
from app.services.strategy import (
    StrategyCandidate,
    select_portfolio_assets,
)


def test_strategy_excludes_ineligible_and_low_score():
    """Les actifs non éligibles ou avec un score < 60 doivent être exclus."""
    candidates = [
        StrategyCandidate(
            symbol="INELIGIBLE/USDT", score=85.0, score_confidence="high", is_eligible=False
        ),
        StrategyCandidate(
            symbol="LOWSCORE/USDT", score=45.0, score_confidence="high", is_eligible=True
        ),
        StrategyCandidate(
            symbol="GOOD/USDT", score=75.0, score_confidence="high", is_eligible=True
        ),
    ]
    config = PortfolioConfig(min_score=60.0)
    result = select_portfolio_assets(candidates, correlation_pairs={}, config=config)

    assert result.selected_symbols == ["GOOD/USDT"]
    assert len(result.decisions) == 3


def test_strategy_excludes_low_confidence_by_default():
    """Les actifs avec score_confidence='low' doivent être exclus par défaut."""
    candidates = [
        StrategyCandidate(symbol="BTC/USDT", score=90.0, score_confidence="low", is_eligible=True),
        StrategyCandidate(
            symbol="ETH/USDT", score=80.0, score_confidence="medium", is_eligible=True
        ),
    ]
    config = PortfolioConfig(allow_low_confidence=False)
    result = select_portfolio_assets(candidates, correlation_pairs={}, config=config)

    assert result.selected_symbols == ["ETH/USDT"]
    assert "BTC/USDT" not in result.selected_symbols


def test_strategy_allows_low_confidence_when_configured():
    """Si allow_low_confidence=True, l'actif low confidence avec le meilleur score doit être retenu."""
    candidates = [
        StrategyCandidate(symbol="BTC/USDT", score=90.0, score_confidence="low", is_eligible=True),
        StrategyCandidate(
            symbol="ETH/USDT", score=80.0, score_confidence="medium", is_eligible=True
        ),
    ]
    config = PortfolioConfig(allow_low_confidence=True)
    result = select_portfolio_assets(candidates, correlation_pairs={}, config=config)

    assert "BTC/USDT" in result.selected_symbols
    assert "ETH/USDT" in result.selected_symbols


def test_strategy_pairwise_anti_correlation():
    """
    Si deux actifs ont une corrélation >= 0.85, le meilleur score est conservé,
    l'autre est exclu pour éviter la redondance.
    """
    candidates = [
        StrategyCandidate(symbol="SOL/USDT", score=88.0, score_confidence="high", is_eligible=True),
        StrategyCandidate(
            symbol="AVAX/USDT", score=82.0, score_confidence="high", is_eligible=True
        ),
        StrategyCandidate(
            symbol="LINK/USDT", score=75.0, score_confidence="high", is_eligible=True
        ),
    ]
    # SOL et AVAX sont très corrélés (0.92)
    pairs = {
        ("SOL/USDT", "AVAX/USDT"): 0.92,
        ("SOL/USDT", "LINK/USDT"): 0.40,
        ("AVAX/USDT", "LINK/USDT"): 0.45,
    }
    config = PortfolioConfig(max_positions=3)
    result = select_portfolio_assets(candidates, correlation_pairs=pairs, config=config)

    # SOL (88.0) est conservé, AVAX (82.0) est écarté au profit de LINK (non corrélé)
    assert "SOL/USDT" in result.selected_symbols
    assert "AVAX/USDT" not in result.selected_symbols
    assert "LINK/USDT" in result.selected_symbols
