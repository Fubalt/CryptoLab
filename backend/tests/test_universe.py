"""
Tests complets pour le module Univers de marchés et MarketDataService.

Tous les tests utilisent des mocks et la base de données de test en mémoire.
Aucune requête réseau externe n'est effectuée.
"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.core.task_manager import TaskStatus, get_task_manager
from app.models.asset import Asset
from app.services.exchange.adapter import MarketInfo
from app.services.market_data import (
    MarketDataService,
    filter_markets,
    is_leveraged_token,
    is_stablecoin,
    validate_ohlcv_row,
)

# ─── 1. Tests unitaires des fonctions de filtrage ─────────────


def test_is_stablecoin_detection():
    """Doit identifier correctement les stablecoins majeurs."""
    for s in ["USDT", "USDC", "DAI", "BUSD", "FDUSD", "TUSD", "PYUSD", "EURC"]:
        assert is_stablecoin(s) is True
        assert is_stablecoin(s.lower()) is True

    for crypto in ["BTC", "ETH", "SOL", "AVAX", "LINK", "ADA", "DOT"]:
        assert is_stablecoin(crypto) is False


def test_is_leveraged_token_detection():
    """Doit identifier les tokens à effet de levier."""
    leveraged_symbols = [
        ("BTC3L/USDT", "BTC3L"),
        ("ETH3S/USDT", "ETH3S"),
        ("BTCUP/USDT", "BTCUP"),
        ("ETHDOWN/USDT", "ETHDOWN"),
        ("SOLBULL/USDT", "SOLBULL"),
        ("DOGEBEAR/USDT", "DOGEBEAR"),
        ("XRP5L/USDT", "XRP5L"),
        ("BNBHALF/USDT", "BNBHALF"),
    ]
    for sym, base in leveraged_symbols:
        assert is_leveraged_token(sym, base) is True

    standard_symbols = [
        ("BTC/USDT", "BTC"),
        ("ETH/USDT", "ETH"),
        ("SOL/USDT", "SOL"),
        ("LINK/USDT", "LINK"),
        ("AVAX/USDT", "AVAX"),
    ]
    for sym, base in standard_symbols:
        assert is_leveraged_token(sym, base) is False


def test_filter_markets_comprehensive():
    """Doit filtrer selon toutes les règles : spot, quote, stablecoin, levier, limite."""
    raw_markets = [
        # Valides
        MarketInfo(
            symbol="BTC/USDT",
            base="BTC",
            quote="USDT",
            is_active=True,
            is_spot=True,
            min_amount=0.001,
            min_cost=1.0,
            amount_precision=6,
            price_precision=2,
        ),
        MarketInfo(
            symbol="ETH/USDT",
            base="ETH",
            quote="USDT",
            is_active=True,
            is_spot=True,
            min_amount=0.01,
            min_cost=1.0,
            amount_precision=5,
            price_precision=2,
        ),
        MarketInfo(
            symbol="SOL/USDT",
            base="SOL",
            quote="USDT",
            is_active=True,
            is_spot=True,
            min_amount=0.1,
            min_cost=1.0,
            amount_precision=3,
            price_precision=2,
        ),
        # Non spot
        MarketInfo(
            symbol="BTC/USDT:USDT",
            base="BTC",
            quote="USDT",
            is_active=True,
            is_spot=False,
            min_amount=0.001,
            min_cost=1.0,
            amount_precision=6,
            price_precision=2,
        ),
        # Inactif
        MarketInfo(
            symbol="LTC/USDT",
            base="LTC",
            quote="USDT",
            is_active=False,
            is_spot=True,
            min_amount=0.1,
            min_cost=1.0,
            amount_precision=3,
            price_precision=2,
        ),
        # Mauvaise quote (EUR)
        MarketInfo(
            symbol="BTC/EUR",
            base="BTC",
            quote="EUR",
            is_active=True,
            is_spot=True,
            min_amount=0.001,
            min_cost=1.0,
            amount_precision=6,
            price_precision=2,
        ),
        # Stablecoin en base
        MarketInfo(
            symbol="USDC/USDT",
            base="USDC",
            quote="USDT",
            is_active=True,
            is_spot=True,
            min_amount=1.0,
            min_cost=1.0,
            amount_precision=2,
            price_precision=4,
        ),
        MarketInfo(
            symbol="DAI/USDT",
            base="DAI",
            quote="USDT",
            is_active=True,
            is_spot=True,
            min_amount=1.0,
            min_cost=1.0,
            amount_precision=2,
            price_precision=4,
        ),
        # Token à levier
        MarketInfo(
            symbol="BTC3L/USDT",
            base="BTC3L",
            quote="USDT",
            is_active=True,
            is_spot=True,
            min_amount=1.0,
            min_cost=1.0,
            amount_precision=2,
            price_precision=4,
        ),
        MarketInfo(
            symbol="ETHDOWN/USDT",
            base="ETHDOWN",
            quote="USDT",
            is_active=True,
            is_spot=True,
            min_amount=1.0,
            min_cost=1.0,
            amount_precision=2,
            price_precision=4,
        ),
    ]

    filtered = filter_markets(raw_markets, quote_currency="USDT", max_assets=20)
    symbols = [m.symbol for m in filtered]

    assert len(filtered) == 3
    assert symbols == ["BTC/USDT", "ETH/USDT", "SOL/USDT"]


def test_filter_markets_max_limit():
    """Doit respecter la limite configurable max_assets."""
    raw_markets = [
        MarketInfo(
            symbol=f"TOKEN{i}/USDT",
            base=f"TOKEN{i}",
            quote="USDT",
            is_active=True,
            is_spot=True,
            min_amount=1.0,
            min_cost=1.0,
            amount_precision=2,
            price_precision=2,
        )
        for i in range(50)
    ]

    filtered_5 = filter_markets(raw_markets, quote_currency="USDT", max_assets=5)
    assert len(filtered_5) == 5

    filtered_20 = filter_markets(raw_markets, quote_currency="USDT", max_assets=20)
    assert len(filtered_20) == 20


# ─── 2. Tests de validation des chandeliers OHLCV ──────────────


def test_validate_ohlcv_row_valid():
    """Un chandelier cohérent doit être valide."""
    # [ts, open, high, low, close, volume]
    valid_candle = [1700000000000, 100.0, 105.0, 98.0, 102.0, 500.0]
    assert validate_ohlcv_row(valid_candle) is True


def test_validate_ohlcv_row_invalid_cases():
    """Doit rejeter les chandeliers incohérents ou corrompus."""
    # Prix négatif ou nul
    assert validate_ohlcv_row([1700000000000, -100.0, 105.0, 98.0, 102.0, 500.0]) is False
    assert validate_ohlcv_row([1700000000000, 100.0, 105.0, 0.0, 102.0, 500.0]) is False
    # Volume négatif
    assert validate_ohlcv_row([1700000000000, 100.0, 105.0, 98.0, 102.0, -10.0]) is False
    # High inférieur à Open ou Close
    assert validate_ohlcv_row([1700000000000, 100.0, 95.0, 90.0, 92.0, 500.0]) is False
    # Low supérieur à Open ou Close
    assert validate_ohlcv_row([1700000000000, 100.0, 110.0, 105.0, 108.0, 500.0]) is False
    # Moins de 6 éléments
    assert validate_ohlcv_row([1700000000000, 100.0, 105.0]) is False


# ─── 3. Tests MarketDataService avec Mock & Cache SQLite ───────


@pytest.mark.asyncio
async def test_market_data_service_get_and_sync_markets(db_session):
    """Doit synchroniser les marchés éligibles dans la base SQLite."""
    mock_adapter = MagicMock()
    mock_adapter.exchange_id = "coinbase"
    mock_adapter.close = AsyncMock()
    mock_adapter.fetch_markets = AsyncMock(
        return_value=[
            MarketInfo(
                symbol="BTC/USDT",
                base="BTC",
                quote="USDT",
                is_active=True,
                is_spot=True,
                min_amount=0.001,
                min_cost=1.0,
                amount_precision=6,
                price_precision=2,
            ),
            MarketInfo(
                symbol="ETH/USDT",
                base="ETH",
                quote="USDT",
                is_active=True,
                is_spot=True,
                min_amount=0.01,
                min_cost=1.0,
                amount_precision=5,
                price_precision=2,
            ),
            MarketInfo(
                symbol="USDC/USDT",
                base="USDC",
                quote="USDT",
                is_active=True,
                is_spot=True,
                min_amount=1.0,
                min_cost=1.0,
                amount_precision=2,
                price_precision=4,
            ),
        ]
    )

    service = MarketDataService(adapter=mock_adapter)
    assets = await service.get_and_sync_markets(db=db_session, quote_currency="USDT", max_assets=20)

    assert len(assets) == 2
    symbols = [a.symbol for a in assets]
    assert "BTC/USDT" in symbols
    assert "ETH/USDT" in symbols
    assert "USDC/USDT" not in symbols

    # Vérification en base SQLite
    stmt = select(Asset).where(Asset.exchange_id == "coinbase")
    db_assets = (await db_session.execute(stmt)).scalars().all()
    assert len(db_assets) == 2


@pytest.mark.asyncio
async def test_market_data_service_ohlcv_caching(db_session):
    """Doit sauvegarder en cache et ne pas re-télécharger si disponible."""
    mock_adapter = MagicMock()
    mock_adapter.exchange_id = "coinbase"
    mock_adapter.supported_timeframes = ["1d", "6h"]

    # 35 bougies pour dépasser le seuil minimum de cache (limit=30)
    fake_candles = [
        [1700000000000 + i * 86400000, 50000.0 + i, 52000.0 + i, 49000.0 + i, 51000.0 + i, 100.0]
        for i in range(35)
    ]
    mock_adapter.fetch_ohlcv = AsyncMock(return_value=fake_candles)

    service = MarketDataService(adapter=mock_adapter)

    # 1er appel : télécharge depuis le mock adapter
    candles = await service.get_ohlcv(
        db=db_session,
        symbol="BTC/USDT",
        timeframe="1d",
        limit=30,
        force_refresh=False,
    )
    assert len(candles) == 35
    assert mock_adapter.fetch_ohlcv.call_count == 1

    # 2ème appel : doit provenir du cache SQLite
    candles_cached = await service.get_ohlcv(
        db=db_session,
        symbol="BTC/USDT",
        timeframe="1d",
        limit=30,
        force_refresh=False,
    )
    assert len(candles_cached) >= 30
    # Le mock adapter ne doit PAS avoir été appelé une seconde fois
    assert mock_adapter.fetch_ohlcv.call_count == 1

    # 3ème appel avec force_refresh=True : doit re-télécharger
    await service.get_ohlcv(
        db=db_session,
        symbol="BTC/USDT",
        timeframe="1d",
        limit=30,
        force_refresh=True,
    )
    assert mock_adapter.fetch_ohlcv.call_count == 2


@pytest.mark.asyncio
async def test_market_data_service_unsupported_timeframe_raises(db_session):
    """Doit rejeter un timeframe non supporté (ex: 4h sur Coinbase)."""
    mock_adapter = MagicMock()
    mock_adapter.exchange_id = "coinbase"
    mock_adapter.supported_timeframes = ["1d", "6h"]

    service = MarketDataService(adapter=mock_adapter)
    with pytest.raises(Exception, match="non supporté"):
        await service.get_ohlcv(db=db_session, symbol="BTC/USDT", timeframe="4h")


# ─── 4. Tests des endpoints API /api/universe ─────────────────


@pytest.mark.asyncio
async def test_api_get_universe_config(client: AsyncClient):
    """GET /api/universe/config doit retourner la configuration actuelle."""
    response = await client.get("/api/universe/config")
    assert response.status_code == 200

    data = response.json()
    assert data["exchange_id"] == "coinbase"
    assert data["max_assets"] == 20
    assert data["timeframe"] == "1d"
    assert "1d" in data["supported_timeframes"]
    assert "coinbase" in data["supported_exchanges"]


@pytest.mark.asyncio
async def test_api_update_universe_config(client: AsyncClient):
    """PUT /api/universe/config doit mettre à jour les paramètres."""
    update_payload = {
        "max_assets": 35,
        "timeframe": "6h",
        "min_volume_usdt": 500000.0,
    }
    response = await client.put("/api/universe/config", json=update_payload)
    assert response.status_code == 200

    data = response.json()
    assert data["max_assets"] == 35
    assert data["timeframe"] == "6h"
    assert data["min_volume_usdt"] == 500000.0

    # Rétablir les valeurs par défaut
    await client.put(
        "/api/universe/config",
        json={"max_assets": 20, "timeframe": "1d", "min_volume_usdt": 1000000.0},
    )


@pytest.mark.asyncio
async def test_api_list_markets(client: AsyncClient, db_session):
    """GET /api/universe/markets doit retourner une liste paginée."""
    # Nettoyer et insérer des actifs de test
    await db_session.execute(select(Asset))
    response = await client.get("/api/universe/markets?page=1&page_size=10")
    assert response.status_code == 200

    data = response.json()
    assert "items" in data
    assert "total" in data
    assert "page" in data
    assert "page_size" in data


@pytest.mark.asyncio
async def test_api_start_and_get_scan(client: AsyncClient):
    """POST /api/universe/scan doit démarrer une tâche et retourner son statut."""
    task_manager = get_task_manager()
    # Nettoyer les tâches précédentes
    for t in list(task_manager._tasks.values()):
        if t.status in (TaskStatus.PENDING, TaskStatus.RUNNING):
            task_manager.mark_completed(t)

    with patch("app.routers.universe.execute_universe_scan", new_callable=AsyncMock):
        response = await client.post(
            "/api/universe/scan", json={"max_assets": 10, "timeframe": "1d"}
        )
        assert response.status_code == 202

        data = response.json()
        assert "task_id" in data
        assert data["name"] == "universe_scan"
        task_id = data["task_id"]

        # Suivi du statut
        status_res = await client.get(f"/api/universe/scan/{task_id}")
        assert status_res.status_code == 200
        assert status_res.json()["task_id"] == task_id


@pytest.mark.asyncio
async def test_api_duplicate_scan_rejected_with_409(client: AsyncClient):
    """Lancer un scan alors qu'un autre est actif doit retourner HTTP 409 Conflict."""
    task_manager = get_task_manager()
    # Nettoyer les tâches précédentes
    for t in list(task_manager._tasks.values()):
        if t.status in (TaskStatus.PENDING, TaskStatus.RUNNING):
            task_manager.mark_completed(t)

    # Créer une tâche active
    running_task = task_manager.create_task(name="universe_scan")
    task_manager.mark_running(running_task)

    response = await client.post("/api/universe/scan", json={"max_assets": 10})
    assert response.status_code == 409
    assert "déjà en cours" in response.json()["detail"]

    # Nettoyage
    task_manager.mark_completed(running_task)


@pytest.mark.asyncio
async def test_api_cancel_scan(client: AsyncClient):
    """DELETE /api/universe/scan/{task_id} doit annuler la tâche."""
    task_manager = get_task_manager()
    task = task_manager.create_task(name="cancelable_scan")
    task_manager.mark_running(task)

    response = await client.delete(f"/api/universe/scan/{task.id}")
    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
