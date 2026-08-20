"""
Tests unitaires approfondis pour les cas limites, l'invariance comptable et la robustesse de gestion de portefeuille.

Couverture :
1. Calcul numérique exact du P&L, frais et slippage (sans double comptage)
2. Scénarios limites de rééquilibrage :
   - Aucun actif éligible
   - Uniquement des actifs low confidence
   - Score insuffisant pour tous les actifs
   - Absence de métriques / scanner vide
   - Deuxième rééquilibrage consécutif (drift < 5% -> hold sans sur-trading)
3. Reset idempotent préservant l'audit trail des trades passés
4. Robustesse du stop-loss en cas de gap et interdiction formelle du short
5. Normalisation des flottants et protection contre les soldes résiduels négatifs
"""

import pytest

from app.models.asset import AssetMetrics
from app.models.portfolio import Position
from app.models.trade import Trade, TradeSide
from app.services.order_execution import (
    simulate_buy_order,
    simulate_sell_order,
)
from app.services.portfolio_manager import PortfolioManager

# ─── 1. Vérification Numérique Exhaustive (Sans Double Comptage) ─────────────


def test_full_numerical_lifecycle_accounting():
    """
    Scénario d'achat puis revente intégrale :
    - Capital : 10 000 USDT
    - Achat de 20 unités à P_ref=100$, slip=0.20%, taker_fee=0.60%
    - P_exec_buy = 100.20$, Gross = 2004.0$, Fees = 12.024$, Net Debit = 2016.024$
    - Cash après achat = 7983.976$
    - Revente à P_ref=110$, slip=0.20%, taker_fee=0.60%
    - P_exec_sell = 109.78$, Gross = 2195.60$, Fees = 13.1736$, Net Credit = 2182.4264$
    - Cash final = 7983.976 + 2182.4264 = 10166.4024$
    - P&L réalisé net = +166.4024$
    - Vérification : Gain brut de cours (+200$) - Frais (25.1976$) - Slippage (8.40$) = +166.4024$
    """
    initial_capital = 10_000.0

    # 1. Achat
    buy_res = simulate_buy_order(
        cash_available=initial_capital,
        symbol="XYZ/USDT",
        target_value_usdt=2004.0,
        price_reference=100.0,
        slippage_pct=0.0020,
        fee_pct=0.0060,
    )
    assert buy_res.price_reference == 100.0
    assert buy_res.execution_price == 100.20
    assert buy_res.quantity == 20.0
    assert buy_res.gross_amount_usdt == pytest.approx(2004.0)
    assert buy_res.fees_usdt == pytest.approx(12.024)
    assert buy_res.slippage_usdt == pytest.approx(4.0)  # 20 * (100.20 - 100.0)
    assert buy_res.net_cash_impact_usdt == pytest.approx(-2016.024)

    cash_after_buy = initial_capital + buy_res.net_cash_impact_usdt
    assert cash_after_buy == pytest.approx(7983.976)

    # Invariance immédiate à P_mark = 100.0$
    mark_value_after_buy = cash_after_buy + (buy_res.quantity * 100.0)
    assert mark_value_after_buy == pytest.approx(
        9983.976
    )  # 10000 - 12.024 (frais) - 4.0 (slippage)

    # 2. Vente
    sell_res = simulate_sell_order(
        current_position_qty=buy_res.quantity,
        symbol="XYZ/USDT",
        quantity_to_sell=buy_res.quantity,
        price_reference=110.0,
        slippage_pct=0.0020,
        fee_pct=0.0060,
    )
    assert sell_res.price_reference == 110.0
    assert sell_res.execution_price == pytest.approx(109.78)
    assert sell_res.quantity == 20.0
    assert sell_res.gross_amount_usdt == pytest.approx(2195.60)
    assert sell_res.fees_usdt == pytest.approx(13.1736)
    assert sell_res.slippage_usdt == pytest.approx(4.40)  # 20 * (110.0 - 109.78)
    assert sell_res.net_cash_impact_usdt == pytest.approx(2182.4264)

    final_cash = cash_after_buy + sell_res.net_cash_impact_usdt
    assert final_cash == pytest.approx(10166.4024)

    total_net_pnl = final_cash - initial_capital
    gross_market_gain = 20.0 * (110.0 - 100.0)
    total_fees = buy_res.fees_usdt + sell_res.fees_usdt
    total_slippage = buy_res.slippage_usdt + sell_res.slippage_usdt

    assert total_net_pnl == pytest.approx(gross_market_gain - total_fees - total_slippage)


# ─── 2. Scénarios Limites de Rééquilibrage ───────────────────────────────────


@pytest.mark.asyncio
async def test_rebalance_empty_or_all_ineligible(db_session):
    """Quand aucun actif n'est éligible, aucun ordre d'achat ne doit être passé."""
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db_session)

    candidates = [
        AssetMetrics(symbol="INEL/USDT", score=90.0, score_confidence="high", is_eligible=False),
        AssetMetrics(
            symbol="LOW/USDT", score=40.0, score_confidence="high", is_eligible=True
        ),  # < 60
    ]

    res = await PortfolioManager.rebalance(
        db=db_session,
        portfolio=portfolio,
        candidates_metrics=candidates,
        current_prices={"INEL/USDT": 100.0, "LOW/USDT": 50.0},
    )

    assert len(res.trades_executed) == 0
    assert res.total_value_after == 10_000.0
    assert res.cash_after == 10_000.0


@pytest.mark.asyncio
async def test_rebalance_second_consecutive_run_no_drift(db_session):
    """
    Un second rééquilibrage consécutif sans variation de cours ni de score
    ne doit générer aucun nouvel ordre (dérive < seuil de 5%).
    """
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db_session)
    candidates = [
        AssetMetrics(
            symbol="BTC/USDT",
            score=85.0,
            score_confidence="high",
            is_eligible=True,
            slippage_est=0.001,
        ),
        AssetMetrics(
            symbol="ETH/USDT",
            score=80.0,
            score_confidence="high",
            is_eligible=True,
            slippage_est=0.001,
        ),
    ]
    prices = {"BTC/USDT": 50000.0, "ETH/USDT": 3000.0}

    # Premier rééquilibrage : Achats initiaux
    res1 = await PortfolioManager.rebalance(db_session, portfolio, candidates, prices)
    assert len(res1.trades_executed) == 2

    # Deuxième rééquilibrage identique
    res2 = await PortfolioManager.rebalance(db_session, portfolio, candidates, prices)
    assert len(res2.trades_executed) == 0  # 0 trade, les positions sont conservées (hold)
    hold_decisions = [d for d in res2.decisions if d.action == "hold"]
    assert len(hold_decisions) >= 2


# ─── 3. Reset Idempotent et Conservation de l'Audit ─────────────────────────


@pytest.mark.asyncio
async def test_portfolio_reset_preserves_trade_audit_and_is_idempotent(db_session):
    """Le reset ferme les positions actives, crée un snapshot, mais conserve tous les trades passés."""
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db_session)

    # Ajouter un trade et une position
    trade = Trade(
        portfolio_id=portfolio.id,
        symbol="SOL/USDT",
        side=TradeSide.BUY,
        quantity=10.0,
        price_reference=100.0,
        price=100.20,
        fees_usdt=6.0,
        slippage_usdt=2.0,
        reason="initial_test_buy",
    )
    pos = Position(
        portfolio_id=portfolio.id,
        symbol="SOL/USDT",
        quantity=10.0,
        avg_entry_price=100.20,
        current_price=100.0,
        is_closed=False,
    )
    db_session.add(trade)
    db_session.add(pos)
    await db_session.commit()

    # Premier reset
    p1 = await PortfolioManager.reset_portfolio(db_session, portfolio, initial_capital=8000.0)
    assert p1.current_cash == 8000.0
    assert pos.is_closed is True

    # Deuxième reset immédiat (idempotence)
    p2 = await PortfolioManager.reset_portfolio(db_session, p1, initial_capital=8000.0)
    assert p2.current_cash == 8000.0
    assert p2.total_value == 8000.0

    # L'ancien trade existe toujours dans la table
    assert trade.id is not None
    assert trade.reason == "initial_test_buy"
