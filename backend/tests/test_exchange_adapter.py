"""
Tests de l'interface ExchangeAdapter et de l'implémentation Coinbase Advanced.

Ces tests utilisent des mocks pour ne pas faire de requêtes réseau réelles.
"""

import pytest

from app.core.exceptions import ExchangeError
from app.services.exchange.adapter import ExchangeAdapter, MarketInfo, OHLCVRow, Ticker
from app.services.exchange.registry import get_adapter, list_supported_exchanges

# ─── Tests de l'interface abstraite ─────────────────────────


class ConcreteAdapter(ExchangeAdapter):
    """Implémentation minimale pour tester l'interface abstraite."""

    @property
    def exchange_id(self) -> str:
        return "test_exchange"

    @property
    def name(self) -> str:
        return "Test Exchange"

    @property
    def supported_timeframes(self) -> list[str]:
        return ["1d", "4h"]

    async def fetch_markets(self, quote_currency: str = "USDT") -> list[MarketInfo]:
        return []

    async def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str = "1d",
        since=None,
        limit=None,
    ) -> list[OHLCVRow]:
        return []

    async def fetch_ticker(self, symbol: str) -> Ticker:
        return Ticker(
            symbol=symbol,
            last=100.0,
            bid=99.9,
            ask=100.1,
            high_24h=105.0,
            low_24h=95.0,
            volume_24h=1000.0,
            quote_volume_24h=100000.0,
            change_24h_pct=2.5,
        )

    async def close(self) -> None:
        pass


def test_adapter_interface_can_be_implemented():
    """Une implémentation concrète de l'interface doit fonctionner."""
    adapter = ConcreteAdapter()
    assert adapter.exchange_id == "test_exchange"
    assert adapter.name == "Test Exchange"
    assert "1d" in adapter.supported_timeframes


def test_adapter_create_order_raises():
    """L'interface doit interdire la création d'ordres réels."""
    adapter = ConcreteAdapter()
    with pytest.raises(NotImplementedError, match="JAMAIS"):
        adapter.create_order()


def test_adapter_withdraw_raises():
    """L'interface doit interdire les retraits."""
    adapter = ConcreteAdapter()
    with pytest.raises(NotImplementedError, match="interdit"):
        adapter.withdraw()


# ─── Tests du registry ──────────────────────────────────────


def test_list_supported_exchanges():
    """Le registry doit lister les exchanges supportés."""
    exchanges = list_supported_exchanges()
    # L'ID CCXT réel de Coinbase Advanced est 'coinbase'
    assert "coinbase" in exchanges


def test_get_adapter_coinbaseadvanced():
    """Le registry doit retourner un adaptateur Coinbase Advanced."""
    # L'ID CCXT réel est 'coinbase' (même si le service s'appelle Coinbase Advanced)
    adapter = get_adapter("coinbase")
    assert adapter.exchange_id == "coinbase"
    assert adapter.name == "Coinbase Advanced"


def test_get_adapter_unknown_raises():
    """Le registry doit lever une exception pour un exchange inconnu."""
    with pytest.raises(ExchangeError, match="non support"):
        get_adapter("unknown_exchange")


def test_get_adapter_default_uses_config():
    """Sans argument, le registry doit utiliser l'exchange de la config."""
    adapter = get_adapter()
    # La config par défaut utilise coinbase (Coinbase Advanced)
    assert adapter.exchange_id == "coinbase"


# ─── Tests de l'adaptateur Coinbase ─────────────────────────


def test_coinbase_adapter_timeframes():
    """Coinbase Advanced doit supporter les timeframes attendus."""
    adapter = get_adapter("coinbase")
    assert "1d" in adapter.supported_timeframes
    assert "4h" not in adapter.supported_timeframes  # 4h n'est pas disponible sur Coinbase
    assert "6h" in adapter.supported_timeframes  # 6h est le plus proche


def test_coinbase_adapter_no_real_orders():
    """L'adaptateur Coinbase ne doit jamais permettre de passer des ordres."""
    adapter = get_adapter("coinbase")
    with pytest.raises(NotImplementedError):
        adapter.create_order("BTC/USD", "limit", "buy", 0.001, 50000)
    with pytest.raises(NotImplementedError):
        adapter.withdraw("BTC", 0.1, "some_address")


# ─── Tests de validation OHLCV (sans réseau) ────────────────


@pytest.mark.asyncio
async def test_concrete_adapter_fetch_ohlcv_returns_list():
    """fetch_ohlcv doit retourner une liste."""
    adapter = ConcreteAdapter()
    result = await adapter.fetch_ohlcv("BTC/USDT", "1d")
    assert isinstance(result, list)


@pytest.mark.asyncio
async def test_concrete_adapter_fetch_ticker():
    """fetch_ticker doit retourner un Ticker avec les bons champs."""
    adapter = ConcreteAdapter()
    ticker = await adapter.fetch_ticker("BTC/USDT")
    assert ticker.symbol == "BTC/USDT"
    assert ticker.last == 100.0
    assert ticker.bid < ticker.ask


# ─── Tests des retries et gestion des erreurs ────────────────


@pytest.mark.asyncio
async def test_coinbase_adapter_retry_on_network_error():
    """L'adaptateur doit retenter en cas d'erreur réseau transitoire."""
    from unittest.mock import AsyncMock, patch

    import ccxt.async_support as ccxt

    from app.services.exchange.coinbase_adapter import CoinbaseAdvancedAdapter

    adapter = CoinbaseAdvancedAdapter()
    mock_coro = AsyncMock(
        side_effect=[
            ccxt.NetworkError("Timeout transitoire"),
            [{"symbol": "BTC/USDT", "base": "BTC", "quote": "USDT", "spot": True, "active": True}],
        ]
    )

    with patch("asyncio.sleep", new_callable=AsyncMock):
        result = await adapter._request_with_retry(mock_coro, "test_retry")
        assert len(result) == 1
        assert mock_coro.call_count == 2


@pytest.mark.asyncio
async def test_coinbase_adapter_rate_limit_exceeded_raises():
    """L'adaptateur doit lever ExchangeRateLimitError après dépassement des retries."""
    from unittest.mock import AsyncMock, patch

    import ccxt.async_support as ccxt

    from app.core.exceptions import ExchangeRateLimitError
    from app.services.exchange.coinbase_adapter import CoinbaseAdvancedAdapter

    adapter = CoinbaseAdvancedAdapter()
    mock_coro = AsyncMock(side_effect=ccxt.RateLimitExceeded("Too many requests"))

    with patch("asyncio.sleep", new_callable=AsyncMock):
        with pytest.raises(ExchangeRateLimitError):
            await adapter._request_with_retry(mock_coro, "test_rate_limit")
        assert mock_coro.call_count == 3
