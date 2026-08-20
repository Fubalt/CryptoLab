"""
Tests d'intégration des endpoints du scanner de marché (/api/scanner/*).
"""

import json

import pytest
from httpx import AsyncClient

from app.models.asset import AssetMetrics, OHLCVCache


@pytest.mark.asyncio
async def test_api_list_scanned_assets(client: AsyncClient, db_session):
    """GET /api/scanner/assets doit retourner la liste triée par score."""
    breakdown_btc = json.dumps(
        {"base_score": 50.0, "total_rewards": 20.0, "total_penalties": -5.0, "final_score": 65.0}
    )
    breakdown_eth = json.dumps(
        {"base_score": 50.0, "total_rewards": 25.0, "total_penalties": -3.0, "final_score": 72.0}
    )

    db_session.add(
        AssetMetrics(
            symbol="BTC/USDT",
            exchange_id="coinbase",
            score=65.0,
            is_eligible=True,
            score_breakdown=breakdown_btc,
        )
    )
    db_session.add(
        AssetMetrics(
            symbol="ETH/USDT",
            exchange_id="coinbase",
            score=72.0,
            is_eligible=True,
            score_breakdown=breakdown_eth,
        )
    )
    await db_session.commit()

    response = await client.get("/api/scanner/assets?page=1&page_size=10")
    assert response.status_code == 200

    data = response.json()
    assert "items" in data
    assert len(data["items"]) >= 2
    # Le premier doit être ETH avec 72.0 points (tri décroissant)
    assert data["items"][0]["symbol"] == "ETH/USDT"
    assert data["items"][0]["score"] == 72.0
    assert data["items"][0]["score_breakdown"] is not None


@pytest.mark.asyncio
async def test_api_get_single_asset_metrics(client: AsyncClient, db_session):
    """GET /api/scanner/assets/{symbol} doit retourner les métriques pour un actif."""
    breakdown = json.dumps(
        {"base_score": 50.0, "total_rewards": 15.0, "total_penalties": -2.0, "final_score": 63.0}
    )
    db_session.add(
        AssetMetrics(
            symbol="SOL/USDT",
            exchange_id="coinbase",
            score=63.0,
            is_eligible=True,
            sharpe_30d=1.8,
            max_drawdown=0.12,
            score_breakdown=breakdown,
        )
    )
    await db_session.commit()

    response = await client.get("/api/scanner/assets/SOL-USDT")
    assert response.status_code == 200

    data = response.json()
    assert data["symbol"] == "SOL/USDT"
    assert data["score"] == 63.0
    assert data["sharpe_30d"] == pytest.approx(1.8)


@pytest.mark.asyncio
async def test_api_get_asset_ohlcv(client: AsyncClient, db_session):
    """GET /api/scanner/assets/{symbol}/ohlcv doit retourner les bougies clôturées."""
    base_ts = 1700000000000
    for i in range(5):
        db_session.add(
            OHLCVCache(
                symbol="AVAX/USDT",
                exchange_id="coinbase",
                timeframe="1d",
                ts=base_ts + i * 86400000,
                open=30.0 + i,
                high=32.0 + i,
                low=29.0 + i,
                close=31.0 + i,
                volume=1000.0,
            )
        )
    await db_session.commit()

    response = await client.get("/api/scanner/assets/AVAX-USDT/ohlcv?timeframe=1d&limit=10")
    assert response.status_code == 200

    data = response.json()
    assert len(data) == 5
    assert data[0]["open"] == 30.0
    assert data[0]["close"] == 31.0


@pytest.mark.asyncio
async def test_api_get_score_breakdown(client: AsyncClient, db_session):
    """GET /api/scanner/assets/{symbol}/score-breakdown doit retourner le détail du score."""
    breakdown = json.dumps(
        {
            "base_score": 50.0,
            "reward_sharpe": 15.0,
            "reward_sortino": 8.0,
            "reward_momentum": 5.0,
            "reward_volume": 7.5,
            "penalty_drawdown": -5.0,
            "penalty_volatility": -2.0,
            "penalty_data_quality": 0.0,
            "penalty_btc_correlation": 0.0,
            "total_rewards": 35.5,
            "total_penalties": -7.0,
            "final_score": 78.5,
            "eligibility": "eligible",
            "reason": None,
        }
    )
    db_session.add(
        AssetMetrics(
            symbol="LINK/USDT",
            exchange_id="coinbase",
            score=78.5,
            is_eligible=True,
            score_breakdown=breakdown,
        )
    )
    await db_session.commit()

    response = await client.get("/api/scanner/assets/LINK-USDT/score-breakdown")
    assert response.status_code == 200

    data = response.json()
    assert data["final_score"] == 78.5
    assert data["reward_sharpe"] == 15.0
    assert data["penalty_drawdown"] == -5.0
    assert data["eligibility"] == "eligible"
