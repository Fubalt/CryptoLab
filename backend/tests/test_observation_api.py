"""
Tests d'intégration FastAPI pour les routes /api/observation (Étape 9).
"""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient


@pytest.fixture
def mock_market_adapter():
    mock = AsyncMock()
    mock.get_markets.return_value = [
        {"symbol": "BTC/USDT", "base": "BTC", "quote": "USDT"},
        {"symbol": "ETH/USDT", "base": "ETH", "quote": "USDT"},
    ]
    fake_candles = [
        [1700000000000 + i * 86400000, 100.0 + i, 105.0 + i, 95.0 + i, 102.0 + i, 1000.0]
        for i in range(50)
    ]
    mock.fetch_ohlcv.return_value = fake_candles
    return mock


@pytest.mark.asyncio
async def test_api_observation_status(client: AsyncClient):
    response = await client.get("/api/observation/status")
    assert response.status_code == 200
    data = response.json()
    assert data["mode"] == "OBSERVATION_PURE"
    assert "cooldown_seconds" in data
    assert "disclaimer" in data


@pytest.mark.asyncio
async def test_api_observation_refresh_and_get_data(client: AsyncClient, mock_market_adapter):
    from app.services.observation_service import observation_service

    observation_service._last_refresh_time = 0.0  # Reset cooldown

    with patch("app.services.observation_service.get_adapter", return_value=mock_market_adapter):
        # POST /refresh
        r_refresh = await client.post("/api/observation/refresh")
        assert r_refresh.status_code == 200
        data_ref = r_refresh.json()
        assert data_ref["status"] == "success"
        assert data_ref["no_execution"] is True

        # GET /signals
        r_sig = await client.get("/api/observation/signals")
        assert r_sig.status_code == 200
        signals = r_sig.json()
        assert isinstance(signals, list)
        assert len(signals) > 0
        assert signals[0]["score"] >= 0

        # GET /decisions
        r_dec = await client.get("/api/observation/decisions")
        assert r_dec.status_code == 200
        decisions = r_dec.json()
        assert isinstance(decisions, list)
        assert len(decisions) > 0
        assert decisions[0]["no_execution"] is True

        # GET /history
        r_hist = await client.get("/api/observation/history")
        assert r_hist.status_code == 200
        hist = r_hist.json()
        assert hist["total"] >= 1
        assert len(hist["snapshots"]) >= 1


@pytest.mark.asyncio
async def test_api_observation_cooldown_rejection(client: AsyncClient, mock_market_adapter):
    from app.services.observation_service import observation_service

    observation_service._last_refresh_time = 0.0

    with patch("app.services.observation_service.get_adapter", return_value=mock_market_adapter):
        r1 = await client.post("/api/observation/refresh")
        assert r1.status_code == 200

        # Deuxième appel immédiat -> 429
        r2 = await client.post("/api/observation/refresh")
        assert r2.status_code == 429
        err_data = r2.json()
        assert "retry_after_seconds" in err_data["detail"]
