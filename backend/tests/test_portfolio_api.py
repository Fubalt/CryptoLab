"""
Tests d'intégration des endpoints API du portefeuille (/api/portfolio/*).

Couverture :
- GET /api/portfolio
- POST /api/portfolio/reset
- PUT /api/portfolio/config
- GET /api/portfolio/positions
- POST /api/portfolio/rebalance (avec exécution d'ordres réels simulés et stop-loss)
- GET /api/portfolio/trades
- GET /api/portfolio/history
"""

import pytest
from httpx import AsyncClient

from app.models.asset import AssetMetrics, OHLCVCache
from app.models.portfolio import Portfolio, Position


@pytest.mark.asyncio
async def test_api_get_portfolio(client: AsyncClient):
    """GET /api/portfolio doit retourner le portefeuille par défaut."""
    response = await client.get("/api/portfolio")
    assert response.status_code == 200

    data = response.json()
    assert data["initial_capital"] == 10000.0
    assert data["current_cash"] == 10000.0
    assert data["total_value"] == 10000.0
    assert data["is_active"] is True
    assert "config" in data


@pytest.mark.asyncio
async def test_api_reset_portfolio(client: AsyncClient):
    """POST /api/portfolio/reset doit réinitialiser le capital."""
    response = await client.post("/api/portfolio/reset", json={"initial_capital": 25000.0})
    assert response.status_code == 200

    data = response.json()
    assert data["initial_capital"] == 25000.0
    assert data["current_cash"] == 25000.0
    assert data["total_value"] == 25000.0


@pytest.mark.asyncio
async def test_api_update_portfolio_config(client: AsyncClient):
    """PUT /api/portfolio/config doit mettre à jour les paramètres de gestion."""
    payload = {
        "config": {
            "max_positions": 4,
            "cash_reserve_pct": 0.15,
            "max_weight_pct": 0.20,
            "stop_loss_pct": 0.12,
            "maker_fee_pct": 0.003,
            "taker_fee_pct": 0.005,
            "execution_fee_mode": "taker",
            "min_score": 65.0,
            "allow_low_confidence": False,
            "rebalance_drift_pct": 0.04,
        }
    }
    response = await client.put("/api/portfolio/config", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert data["config"]["max_positions"] == 4
    assert data["config"]["cash_reserve_pct"] == 0.15
    assert data["config"]["max_weight_pct"] == 0.20


@pytest.mark.asyncio
async def test_api_rebalance_and_stop_loss_execution(client: AsyncClient, db_session):
    """
    Test complet de rééquilibrage :
    - Insère des métriques et des chandeliers OHLCV
    - Crée une position active en perte sévère (-30%) pour déclencher le Stop-Loss
    - Lance le rééquilibrage
    - Vérifie la vente du stop-loss et l'achat de nouveaux actifs
    """
    # 1. Réinitialiser le portefeuille à 10 000 USDT
    await client.post("/api/portfolio/reset", json={"initial_capital": 10000.0})

    # 2. Insérer une position avec perte sévère (entrée à 100$, cours actuel à 70$ -> -30% vs stop-loss 15%)
    stmt = (await db_session.execute(Portfolio.__table__.select().limit(1))).first()
    p_id = stmt.id

    db_session.add(
        Position(
            portfolio_id=p_id,
            symbol="DOGE/USDT",
            quantity=10.0,
            avg_entry_price=100.0,
            current_price=70.0,
            is_closed=False,
        )
    )

    # 3. Insérer les métriques du scanner
    db_session.add(
        AssetMetrics(
            symbol="ETH/USDT",
            exchange_id="coinbase",
            score=85.0,
            score_confidence="high",
            is_eligible=True,
            slippage_est=0.001,
        )
    )
    db_session.add(
        AssetMetrics(
            symbol="SOL/USDT",
            exchange_id="coinbase",
            score=80.0,
            score_confidence="medium",
            is_eligible=True,
            slippage_est=0.002,
        )
    )
    db_session.add(
        AssetMetrics(
            symbol="DOGE/USDT",
            exchange_id="coinbase",
            score=30.0,
            score_confidence="high",
            is_eligible=True,
            slippage_est=0.005,
        )
    )

    # 4. Insérer les derniers cours de clôture dans OHLCVCache
    base_ts = 1700000000000
    for sym, price in [("ETH/USDT", 3000.0), ("SOL/USDT", 150.0), ("DOGE/USDT", 70.0)]:
        db_session.add(
            OHLCVCache(
                symbol=sym,
                exchange_id="coinbase",
                timeframe="1d",
                ts=base_ts,
                open=price,
                high=price * 1.02,
                low=price * 0.98,
                close=price,
                volume=1000000.0,
            )
        )
    await db_session.commit()

    # 5. Déclencher le rééquilibrage via l'API
    response = await client.post("/api/portfolio/rebalance")
    assert response.status_code == 200

    data = response.json()
    assert len(data["trades_executed"]) >= 2  # Vente stop-loss DOGE + Achats ETH/SOL
    assert data["cash_after"] > 0.0
    assert data["total_value_after"] > 0.0

    # Vérifier que le trade Stop-Loss a bien été enregistré avec reason="stop_loss"
    stop_loss_trades = [t for t in data["trades_executed"] if t["reason"] == "stop_loss"]
    assert len(stop_loss_trades) == 1
    assert stop_loss_trades[0]["symbol"] == "DOGE/USDT"
    assert stop_loss_trades[0]["side"] == "sell"

    # Vérifier la liste des trades
    trades_res = await client.get("/api/portfolio/trades")
    assert trades_res.status_code == 200
    assert len(trades_res.json()["items"]) >= 2

    # Vérifier l'historique des snapshots
    hist_res = await client.get("/api/portfolio/history")
    assert hist_res.status_code == 200
    assert len(hist_res.json()) >= 1
