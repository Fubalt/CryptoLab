"""
Implémentation de l'ExchangeAdapter pour Coinbase Advanced.

Utilise CCXT avec les endpoints publics uniquement.
- Aucune clé API requise.
- Aucun compte utilisateur connecté.
- Données en lecture seule.

Notes sur Coinbase Advanced + CCXT :
- Exchange ID CCXT : 'coinbaseadvanced'
- OHLCV disponible via l'endpoint public /api/v3/brokerage/market/candles
- Paires disponibles : principalement BTC, ETH + altcoins en USD
- Quote currency : USD principalement (pas USDT) sur Coinbase
- Limite de rate : 10 req/s sur les endpoints publics
"""

import asyncio
import time

import ccxt.async_support as ccxt

from app.core.exceptions import (
    ExchangeError,
    ExchangeRateLimitError,
    ExchangeUnavailableError,
    InsufficientDataError,
)
from app.core.logger import get_logger
from app.services.exchange.adapter import (
    ExchangeAdapter,
    MarketInfo,
    OHLCVRow,
    Ticker,
)

logger = get_logger(__name__)

# ─── Constantes ─────────────────────────────────────────────
# Délai minimal entre requêtes (ms) pour respecter le rate limit
REQUEST_DELAY_MS = 200
# Nombre de tentatives en cas d'erreur réseau
MAX_RETRIES = 3
# Délai initial de back-off (secondes)
BACKOFF_BASE = 1.0


class CoinbaseAdvancedAdapter(ExchangeAdapter):
    """
    Adaptateur Coinbase Advanced Trade pour CryptoLab.

    Utilise uniquement les endpoints publics de CCXT.
    Implémente le rate limiting, les retries et le back-off exponentiel.
    """

    def __init__(self) -> None:
        self._exchange = ccxt.coinbase(
            {
                # Pas de clé API — endpoints publics uniquement
                "enableRateLimit": True,
                "rateLimit": REQUEST_DELAY_MS,
                "options": {
                    "defaultType": "spot",
                    "fetchOHLCV": "candles",
                },
            }
        )
        self._last_request_time: float = 0.0
        logger.info(f"✅ Adaptateur {self.name} initialisé (mode public uniquement)")

    @property
    def exchange_id(self) -> str:
        # ID CCXT réel : 'coinbase' (le nom affiché est "Coinbase Advanced")
        return "coinbase"

    @property
    def name(self) -> str:
        return "Coinbase Advanced"

    @property
    def supported_timeframes(self) -> list[str]:
        # Timeframes confirmés sur Coinbase Advanced via CCXT 4.5
        return ["1m", "5m", "15m", "30m", "1h", "2h", "6h", "1d"]

    async def _request_with_retry(self, coro_factory, description: str):
        """
        Exécute une coroutine avec retries et back-off exponentiel.

        Args:
            coro_factory: Callable sans argument retournant une coroutine.
            description: Description pour les logs.
        """
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                # Rate limiting manuel (en plus du rate limit CCXT)
                elapsed = time.monotonic() - self._last_request_time
                wait_s = max(0.0, REQUEST_DELAY_MS / 1000.0 - elapsed)
                if wait_s > 0:
                    await asyncio.sleep(wait_s)

                result = await coro_factory()
                self._last_request_time = time.monotonic()
                return result

            except ccxt.RateLimitExceeded as e:
                logger.warning(
                    f"⚠️  Rate limit Coinbase ({description}) — tentative {attempt}/{MAX_RETRIES}"
                )
                if attempt == MAX_RETRIES:
                    raise ExchangeRateLimitError(str(e)) from e
                await asyncio.sleep(BACKOFF_BASE * (2**attempt))

            except (ccxt.NetworkError, ccxt.RequestTimeout) as e:
                logger.warning(
                    f"⚠️  Erreur réseau Coinbase ({description}) — "
                    f"tentative {attempt}/{MAX_RETRIES}: {e}"
                )
                if attempt == MAX_RETRIES:
                    raise ExchangeUnavailableError(str(e)) from e
                await asyncio.sleep(BACKOFF_BASE * attempt)

            except ccxt.ExchangeError as e:
                raise ExchangeError(f"Coinbase Advanced: {e}") from e

    async def fetch_markets(
        self,
        quote_currency: str = "USDT",
    ) -> list[MarketInfo]:
        """
        Récupère les marchés spot actifs sur Coinbase Advanced.
        """
        logger.info(f"📡 Récupération des marchés Coinbase (quote={quote_currency})...")

        raw_markets = await self._request_with_retry(
            lambda: self._exchange.fetch_markets(),
            description="fetch_markets",
        )

        markets: list[MarketInfo] = []
        for m in raw_markets:
            # Filtrer : spot uniquement, quote currency correspondante, actif
            if not m.get("spot", False):
                continue
            if m.get("quote", "") != quote_currency:
                continue
            if not m.get("active", False):
                continue

            info = m.get("info", {})
            vol_str = info.get("approximate_quote_24h_volume") or info.get("volume_24h")
            daily_vol: float | None = None
            if vol_str is not None:
                try:
                    daily_vol = float(vol_str)
                except (ValueError, TypeError):
                    daily_vol = None

            markets.append(
                MarketInfo(
                    symbol=m["symbol"],
                    base=m["base"],
                    quote=m["quote"],
                    is_active=m.get("active", False),
                    is_spot=m.get("spot", False),
                    min_amount=m.get("limits", {}).get("amount", {}).get("min"),
                    min_cost=m.get("limits", {}).get("cost", {}).get("min"),
                    amount_precision=m.get("precision", {}).get("amount"),
                    price_precision=m.get("precision", {}).get("price"),
                    daily_volume_usdt=daily_vol,
                )
            )

        logger.info(f"✅ {len(markets)} marchés spot {quote_currency} trouvés sur Coinbase")
        return markets

    async def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str = "1d",
        since: int | None = None,
        limit: int | None = None,
    ) -> list[OHLCVRow]:
        """
        Récupère les données OHLCV pour un symbole sur Coinbase Advanced.

        Exclut automatiquement la bougie en cours (incomplète) pour éviter
        le look-ahead bias dans les signaux de trading.
        """
        if timeframe not in self.supported_timeframes:
            raise ExchangeError(
                f"Timeframe '{timeframe}' non supporté par Coinbase Advanced. "
                f"Valeurs acceptées : {self.supported_timeframes}"
            )

        kwargs: dict = {}
        if since is not None:
            kwargs["since"] = since
        if limit is not None:
            kwargs["limit"] = limit

        logger.debug(f"📡 OHLCV {symbol} {timeframe} (depuis={since}, limit={limit})")

        raw = await self._request_with_retry(
            lambda: self._exchange.fetch_ohlcv(symbol, timeframe, **kwargs),
            description=f"fetch_ohlcv({symbol},{timeframe})",
        )

        if not raw:
            raise InsufficientDataError(
                f"Aucune donnée OHLCV disponible pour {symbol} en {timeframe}"
            )

        # ⚠️  ANTI-LOOK-AHEAD BIAS : exclure la bougie la plus récente si incomplète
        # On identifie une bougie incomplète si son timestamp + durée du timeframe
        # est dans le futur. Par prudence on retire toujours la dernière bougie.
        ohlcv = raw[:-1] if len(raw) > 1 else raw

        # Validation de base : prix positifs, OHLCV cohérent
        validated: list[OHLCVRow] = []
        for row in ohlcv:
            ts, o, h, low, c, v = row
            if o <= 0 or h <= 0 or low <= 0 or c <= 0 or v < 0:
                continue  # Ignorer les lignes invalides
            if h < max(o, c) or low > min(o, c):
                continue  # Ignorer les OHLCV incohérents
            validated.append(row)

        logger.debug(f"✅ {len(validated)} bougies OHLCV validées pour {symbol}")
        return validated

    async def fetch_ticker(self, symbol: str) -> Ticker:
        """Récupère le ticker en temps réel pour un symbole."""
        raw = await self._request_with_retry(
            lambda: self._exchange.fetch_ticker(symbol),
            description=f"fetch_ticker({symbol})",
        )

        return Ticker(
            symbol=raw["symbol"],
            last=raw.get("last"),
            bid=raw.get("bid"),
            ask=raw.get("ask"),
            high_24h=raw.get("high"),
            low_24h=raw.get("low"),
            volume_24h=raw.get("baseVolume"),
            quote_volume_24h=raw.get("quoteVolume"),
            change_24h_pct=raw.get("percentage"),
        )

    async def close(self) -> None:
        """Ferme la session HTTP de CCXT."""
        await self._exchange.close()
        logger.info("🔌 Connexion Coinbase Advanced fermée")
