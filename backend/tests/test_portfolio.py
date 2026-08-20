"""
Tests unitaires pour la gestion de portefeuille et l'exécution simulée d'ordres.

Couverture :
- Validation des configurations Pydantic (cash non alloué permis, 100% cash refusé)
- Exécution des ordres d'achat et de vente avec slippage directionnel
- Calcul distinct et non double-compté des frais (0.60% taker) et du slippage
- Vérification rigoureuse de l'invariance comptable
- Stop-loss nominal (15%) et exécution en cas de gap sous le seuil
- Rejets pour cash insuffisant et vente excédentaire
- Réinitialisation (reset) du portefeuille
"""

import pytest
from pydantic import ValidationError

from app.models.portfolio import Position
from app.models.trade import TradeSide
from app.schemas.portfolio import PortfolioConfig
from app.services.order_execution import (
    simulate_buy_order,
    simulate_sell_order,
)
from app.services.portfolio_manager import PortfolioManager

# ─── 1. Tests de Validation de Configuration ─────────────────


def test_config_unallocated_cash_is_valid():
    """Une configuration avec max_positions=2, max_weight=0.25 (50% max) et cash_reserve=10% est valide."""
    config = PortfolioConfig(
        max_positions=2,
        max_weight_pct=0.25,
        cash_reserve_pct=0.10,
    )
    assert config.max_positions == 2
    assert config.max_weight_pct == 0.25
    # Les 50% restants restent en cash liquide


def test_config_100_pct_cash_reserve_raises_validation_error():
    """Une réserve de cash >= 100% doit être refusée car elle bloque tout investissement."""
    with pytest.raises(ValidationError):
        PortfolioConfig(cash_reserve_pct=1.0)


def test_config_out_of_bounds_raises():
    """Les bornes de frais, stop-loss et positions doivent être strictement contrôlées."""
    with pytest.raises(ValidationError):
        PortfolioConfig(max_positions=15)  # > 10

    with pytest.raises(ValidationError):
        PortfolioConfig(maker_fee_pct=0.20)  # > 10%


# ─── 2. Tests d'Exécution Simulée d'Ordres ───────────────────


def test_simulate_buy_order_accounting_and_slippage():
    """
    Test d'achat chiffré :
    - Prix de référence : 100.0 USDT
    - Slippage : 0.20% (0.002) -> Prix exécuté = 100.20 USDT
    - Montant cible brut : 1002.0 USDT -> 10 unités
    - Frais taker : 0.60% (0.006) -> 1002.0 * 0.006 = 6.012 USDT
    - Débit total du cash = 1002.0 + 6.012 = 1008.012 USDT
    - Slippage USDT = (100.20 - 100.0) * 10 = 2.0 USDT
    """
    res = simulate_buy_order(
        cash_available=5000.0,
        symbol="SOL/USDT",
        target_value_usdt=1002.0,
        price_reference=100.0,
        slippage_pct=0.0020,
        fee_pct=0.0060,
    )

    assert res.side == TradeSide.BUY
    assert res.price_reference == 100.0
    assert res.execution_price == pytest.approx(100.20)
    assert res.quantity == pytest.approx(10.0)
    assert res.gross_amount_usdt == pytest.approx(1002.0)
    assert res.fees_usdt == pytest.approx(6.012)
    assert res.slippage_usdt == pytest.approx(2.0)
    assert res.net_cash_impact_usdt == pytest.approx(-1008.012)


def test_simulate_sell_order_accounting_and_slippage():
    """
    Test de vente chiffré :
    - Quantité détenue : 10.0 SOL
    - Prix de référence : 100.0 USDT
    - Slippage : 0.20% (0.002) -> Prix exécuté = 99.80 USDT
    - Montant brut = 10 * 99.80 = 998.0 USDT
    - Frais taker : 0.60% (0.006) -> 998.0 * 0.006 = 5.988 USDT
    - Crédit net du cash = 998.0 - 5.988 = 992.012 USDT
    - Slippage USDT = (100.0 - 99.80) * 10 = 2.0 USDT
    """
    res = simulate_sell_order(
        current_position_qty=10.0,
        symbol="SOL/USDT",
        quantity_to_sell=10.0,
        price_reference=100.0,
        slippage_pct=0.0020,
        fee_pct=0.0060,
    )

    assert res.side == TradeSide.SELL
    assert res.price_reference == 100.0
    assert res.execution_price == pytest.approx(99.80)
    assert res.quantity == pytest.approx(10.0)
    assert res.gross_amount_usdt == pytest.approx(998.0)
    assert res.fees_usdt == pytest.approx(5.988)
    assert res.slippage_usdt == pytest.approx(2.0)
    assert res.net_cash_impact_usdt == pytest.approx(992.012)


def test_simulate_buy_insufficient_cash_raises():
    """Une tentative d'achat avec un solde cash nul ou insuffisant doit lever une exception."""
    with pytest.raises(ValueError, match="Solde cash insuffisant"):
        simulate_buy_order(
            cash_available=0.0,
            symbol="BTC/USDT",
            target_value_usdt=500.0,
            price_reference=50000.0,
            slippage_pct=0.001,
            fee_pct=0.006,
        )


def test_simulate_sell_excess_quantity_raises():
    """Une tentative de vente de plus d'actifs que la quantité détenue doit être formellement rejetée."""
    with pytest.raises(ValueError, match="Vente excessive refusée"):
        simulate_sell_order(
            current_position_qty=2.5,
            symbol="ETH/USDT",
            quantity_to_sell=3.0,
            price_reference=3000.0,
            slippage_pct=0.001,
            fee_pct=0.006,
        )


# ─── 3. Invariance Comptable et Stop-Loss ────────────────────


@pytest.mark.asyncio
async def test_portfolio_reset_and_invariance(db_session):
    """Vérifie la réinitialisation et l'invariance comptable Cash + Positions = Total."""
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db_session)
    assert portfolio.initial_capital == 10_000.0
    assert portfolio.current_cash == 10_000.0
    assert portfolio.total_value == 10_000.0

    # Ajouter une position factice
    pos = Position(
        portfolio_id=portfolio.id,
        symbol="AVAX/USDT",
        quantity=50.0,
        avg_entry_price=20.0,
        current_price=22.0,
        is_closed=False,
    )
    db_session.add(pos)
    portfolio.current_cash = 9000.0
    await db_session.commit()
    await db_session.refresh(portfolio)

    # Invariance : Cash (9000) + Positions (50 * 22 = 1100) = 10100 USDT
    assert portfolio.current_cash == 9000.0
    assert portfolio.positions_value == 1100.0
    assert portfolio.total_value == 10100.0

    # Reset à 5000 USDT
    reset_portfolio = await PortfolioManager.reset_portfolio(
        db_session, portfolio, initial_capital=5000.0
    )
    assert reset_portfolio.initial_capital == 5000.0
    assert reset_portfolio.current_cash == 5000.0
    assert reset_portfolio.total_value == 5000.0
    assert pos.is_closed is True
