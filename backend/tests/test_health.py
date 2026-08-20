"""
Tests du health check endpoint.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_check_returns_ok(client: AsyncClient):
    """Le health check doit retourner status=ok."""
    response = await client.get("/api/health")
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "ok"


@pytest.mark.asyncio
async def test_health_check_mode_is_paper_trading(client: AsyncClient):
    """Le health check doit confirmer le mode paper trading."""
    response = await client.get("/api/health")
    assert response.status_code == 200

    data = response.json()
    assert data["mode"] == "PAPER_TRADING_ONLY"


@pytest.mark.asyncio
async def test_health_check_exchange_id(client: AsyncClient):
    """Le health check doit retourner l'exchange configuré."""
    response = await client.get("/api/health")
    assert response.status_code == 200

    data = response.json()
    # L'ID CCXT réel de Coinbase Advanced est 'coinbase'
    assert data["exchange_id"] == "coinbase"


@pytest.mark.asyncio
async def test_health_check_database_ok(client: AsyncClient):
    """Le health check doit confirmer que la base de données est opérationnelle."""
    response = await client.get("/api/health")
    assert response.status_code == 200

    data = response.json()
    assert data["database"] == "ok"


@pytest.mark.asyncio
async def test_health_check_has_timestamp(client: AsyncClient):
    """Le health check doit inclure un timestamp ISO 8601."""
    response = await client.get("/api/health")
    assert response.status_code == 200

    data = response.json()
    assert "timestamp" in data
    assert len(data["timestamp"]) > 0


@pytest.mark.asyncio
async def test_root_endpoint(client: AsyncClient):
    """L'endpoint racine doit retourner les informations de l'API."""
    response = await client.get("/")
    assert response.status_code == 200

    data = response.json()
    assert data["name"] == "CryptoLab API"
    assert data["mode"] == "PAPER_TRADING_ONLY"
    assert "disclaimer" in data
