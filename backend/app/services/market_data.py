"""
Service de données de marché pour CryptoLab.

Gère la récupération, le filtrage de l'univers, la validation et le cache SQLite des OHLCV.
⚠️ Données publiques uniquement — aucun ordre réel, aucune clé API requise.
"""

import re
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.exceptions import (
    ExchangeError,
    InsufficientDataError,
    InvalidOHLCVError,
)
from app.core.logger import get_logger
from app.core.task_manager import get_task_manager
from app.models.asset import Asset, OHLCVCache
from app.services.exchange.adapter import ExchangeAdapter, MarketInfo, OHLCVRow
from app.services.exchange.registry import get_adapter

logger = get_logger(__name__)

# ─── Constantes de filtrage ───────────────────────────────────

# Liste exhaustive des stablecoins et actifs peggés à exclure
EXCLUDED_STABLECOINS = {
    "USDT",
    "USDC",
    "DAI",
    "BUSD",
    "FDUSD",
    "TUSD",
    "USDD",
    "PYUSD",
    "EURC",
    "EUR",
    "GBP",
    "CAD",
    "USD",
    "GUSD",
    "FRAX",
    "LUSD",
    "UST",
    "USTC",
    "CUSD",
    "USDP",
    "USDJ",
    "WBTC",
    "TBTC",
    "CBETH",
    "RETH",
    "STETH",
    "WETH",
    "MSOL",
    "STSOL",
}

# Regex pour détecter les tokens à effet de levier (ex: BTC3L, ETHDOWN, BTCBULL, etc.)
LEVERAGED_TOKEN_PATTERN = re.compile(
    r"(?:UP|DOWN|BULL|BEAR|HALF|HEDGE|[235]L|[235]S|[235]X)$",
    re.IGNORECASE,
)


# ─── Fonctions de validation & filtrage ─────────────────────────


def is_stablecoin(base_currency: str) -> bool:
    """Vérifie si la crypto de base est un stablecoin ou un token indexé."""
    return base_currency.upper() in EXCLUDED_STABLECOINS


def is_leveraged_token(symbol: str, base_currency: str) -> bool:
    """Vérifie si le symbole correspond à un token à effet de levier."""
    clean_base = base_currency.upper()
    clean_symbol = symbol.replace("/", "").upper()
    return bool(
        LEVERAGED_TOKEN_PATTERN.search(clean_base) or LEVERAGED_TOKEN_PATTERN.search(clean_symbol)
    )


def filter_markets(
    markets: list[MarketInfo],
    quote_currency: str = "USDT",
    max_assets: int = 20,
    min_volume_usdt: float = 0.0,
) -> list[MarketInfo]:
    """
    Filtre les marchés selon les règles strictes du MVP :
    - Marché spot uniquement
    - Paires contre la devise de cotation choisie (ex: USDT)
    - Marchés actifs uniquement
    - Exclusion des stablecoins
    - Exclusion des tokens à effet de levier
    - Filtrage par volume quotidien minimal si configuré
    - Tri par volume décroissant pour retenir les plus liquides
    - Limite configurable à max_assets (défaut : 20)
    """
    candidates: list[MarketInfo] = []
    target_quote = quote_currency.upper()

    for m in markets:
        # 1. Marché spot actif uniquement
        if not m.is_spot or not m.is_active:
            continue

        # 2. Devise de cotation correspondante
        if m.quote.upper() != target_quote:
            continue

        # 3. Exclusion des stablecoins
        if is_stablecoin(m.base):
            continue

        # 4. Exclusion des tokens à levier
        if is_leveraged_token(m.symbol, m.base):
            continue

        # 5. Volume minimal (si le volume est connu)
        if (
            min_volume_usdt > 0
            and m.daily_volume_usdt is not None
            and m.daily_volume_usdt < min_volume_usdt
        ):
            continue

        candidates.append(m)

    # 6. Tri par volume décroissant (les marchés avec volume connu en premier)
    candidates.sort(
        key=lambda x: (x.daily_volume_usdt is not None, x.daily_volume_usdt or 0.0),
        reverse=True,
    )

    return candidates[:max_assets]


def validate_ohlcv_row(row: list[float]) -> bool:
    """
    Valide la cohérence d'un chandelier OHLCV.
    - Timestamp > 0
    - Prix d'ouverture, plus haut, plus bas, clôture > 0
    - Volume >= 0
    - High >= max(Open, Close)
    - Low <= min(Open, Close)
    """
    if len(row) < 6:
        return False
    ts, o, h, low, c, v = row[:6]
    if ts <= 0 or o <= 0 or h <= 0 or low <= 0 or c <= 0 or v < 0:
        return False
    if h < max(o, c) or low > min(o, c):
        return False
    return True


# ─── Service MarketDataService ────────────────────────────────


class MarketDataService:
    """
    Service centralisant l'accès aux données de marché avec cache SQLite.
    """

    def __init__(self, adapter: ExchangeAdapter | None = None) -> None:
        self._adapter = adapter or get_adapter()

    @property
    def adapter(self) -> ExchangeAdapter:
        return self._adapter

    async def get_and_sync_markets(
        self,
        db: AsyncSession,
        quote_currency: str | None = None,
        max_assets: int | None = None,
        min_volume_usdt: float | None = None,
    ) -> list[Asset]:
        """
        Récupère les marchés publics, applique les filtres, met à jour la table SQLite 'assets'
        et retourne la liste des actifs éligibles.
        """
        settings = get_settings()
        quote = quote_currency or settings.universe_quote_currency
        limit = max_assets or settings.universe_max_assets
        min_vol = (
            min_volume_usdt if min_volume_usdt is not None else settings.universe_min_volume_usdt
        )

        try:
            # Récupération publique via l'adaptateur
            raw_markets = await self._adapter.fetch_markets(quote_currency=quote)
        finally:
            await self._adapter.close()

        eligible_markets = filter_markets(
            raw_markets,
            quote_currency=quote,
            max_assets=limit,
            min_volume_usdt=min_vol,
        )

        assets: list[Asset] = []
        now = datetime.now(UTC)

        for m in eligible_markets:
            # Upsert SQLite pour chaque actif
            stmt = select(Asset).where(
                Asset.symbol == m.symbol,
                Asset.exchange_id == self._adapter.exchange_id,
            )
            result = await db.execute(stmt)
            asset = result.scalar_one_or_none()

            if asset is None:
                asset = Asset(
                    symbol=m.symbol,
                    exchange_id=self._adapter.exchange_id,
                    base_currency=m.base,
                    quote_currency=m.quote,
                    is_active=m.is_active,
                    daily_volume_usdt=m.daily_volume_usdt,
                    updated_at=now,
                )
                db.add(asset)
            else:
                asset.base_currency = m.base
                asset.quote_currency = m.quote
                asset.is_active = m.is_active
                if m.daily_volume_usdt is not None:
                    asset.daily_volume_usdt = m.daily_volume_usdt
                asset.updated_at = now

            assets.append(asset)

        await db.commit()
        logger.info(
            f"✅ {len(assets)} actifs synchronisés en base de données pour {self._adapter.exchange_id}"
        )
        return assets

    async def get_ohlcv(
        self,
        db: AsyncSession,
        symbol: str,
        timeframe: str = "1d",
        since: int | None = None,
        limit: int | None = 100,
        force_refresh: bool = False,
    ) -> list[OHLCVRow]:
        """
        Récupère les bougies OHLCV depuis le cache SQLite si disponibles,
        sinon télécharge depuis l'exchange public, valide et met en cache.
        """
        # Vérification du timeframe supporté (1d principal, 6h secondaire)
        if timeframe not in self._adapter.supported_timeframes:
            raise ExchangeError(
                f"Timeframe '{timeframe}' non supporté par l'exchange {self._adapter.exchange_id}. "
                f"Timeframes acceptés : {self._adapter.supported_timeframes}"
            )

        # 1. Vérification du cache local SQLite
        if not force_refresh:
            stmt = (
                select(OHLCVCache)
                .where(
                    OHLCVCache.symbol == symbol,
                    OHLCVCache.exchange_id == self._adapter.exchange_id,
                    OHLCVCache.timeframe == timeframe,
                )
                .order_by(OHLCVCache.ts.asc())
            )
            if since is not None:
                stmt = stmt.where(OHLCVCache.ts >= since)
            if limit is not None:
                stmt = stmt.limit(limit)

            cached_rows = (await db.execute(stmt)).scalars().all()
            if cached_rows:
                # Vérifier si les bougies en cache sont récentes (la plus récente date d'hier ou d'aujourd'hui)
                latest_ts = cached_rows[-1].ts
                now_day_ms = int(datetime.now(UTC).timestamp() // 86400 * 86400 * 1000)
                is_fresh = (now_day_ms - latest_ts) <= 86400 * 1000 * 2  # Moins de 2 jours
                has_enough = limit is not None and len(cached_rows) >= limit

                if is_fresh or has_enough:
                    logger.debug(
                        f"⚡ {len(cached_rows)} bougies récupérées depuis le cache pour {symbol}"
                    )
                    return [[c.ts, c.open, c.high, c.low, c.close, c.volume] for c in cached_rows]

        # 2. Téléchargement depuis l'exchange public
        logger.info(
            f"📥 Téléchargement OHLCV {symbol} ({timeframe}) depuis {self._adapter.exchange_id}"
        )
        raw_ohlcv = await self._adapter.fetch_ohlcv(
            symbol=symbol,
            timeframe=timeframe,
            since=since,
            limit=limit,
        )

        if not raw_ohlcv:
            raise InsufficientDataError(f"Aucun historique disponible pour {symbol}")

        # 3. Validation des chandeliers
        validated_ohlcv: list[OHLCVRow] = []
        for row in raw_ohlcv:
            if validate_ohlcv_row(row):
                validated_ohlcv.append(row[:6])
            else:
                logger.warning(f"⚠️ Chandelier invalide ignoré pour {symbol}: {row}")

        if not validated_ohlcv:
            raise InvalidOHLCVError(f"Toutes les bougies OHLCV pour {symbol} sont invalides")

        # 4. Enregistrement dans le cache SQLite (upsert)
        for row in validated_ohlcv:
            ts, o, h, low, c, v = row
            insert_stmt = (
                sqlite_insert(OHLCVCache)
                .values(
                    symbol=symbol,
                    exchange_id=self._adapter.exchange_id,
                    timeframe=timeframe,
                    ts=int(ts),
                    open=float(o),
                    high=float(h),
                    low=float(low),
                    close=float(c),
                    volume=float(v),
                )
                .on_conflict_do_update(
                    index_elements=["symbol", "exchange_id", "timeframe", "ts"],
                    set_={
                        "open": float(o),
                        "high": float(h),
                        "low": float(low),
                        "close": float(c),
                        "volume": float(v),
                    },
                )
            )
            await db.execute(insert_stmt)

        # 5. Mise à jour du dernier prix sur l'actif
        last_row = validated_ohlcv[-1]
        asset_stmt = select(Asset).where(
            Asset.symbol == symbol,
            Asset.exchange_id == self._adapter.exchange_id,
        )
        asset = (await db.execute(asset_stmt)).scalar_one_or_none()
        if asset:
            asset.last_price = last_row[4]  # close price
            asset.daily_volume_usdt = last_row[4] * last_row[5]  # approx volume en quote
            asset.updated_at = datetime.now(UTC)

        await db.commit()
        return validated_ohlcv


# ─── Exécution de la tâche de scan d'univers ──────────────────


async def execute_universe_scan(
    task_id: str,
    db_session_factory,
    max_assets: int | None = None,
    timeframe: str = "1d",
    force_refresh: bool = False,
) -> None:
    """
    Tâche d'arrière-plan exécutant le scan complet de l'univers :
    - Récupère et filtre les marchés
    - Télécharge et met en cache les OHLCV pour chaque actif
    - Met à jour la progression
    - Permet l'annulation propre à tout moment
    """
    task_manager = get_task_manager()
    task = task_manager.get_task(task_id)
    task_manager.mark_running(task)

    service = MarketDataService()
    settings = get_settings()
    limit = max_assets or settings.universe_max_assets

    try:
        task_manager.update_progress(task, 0.05, "Récupération et filtrage des marchés publics...")

        async with db_session_factory() as db:
            # 1. Synchronisation des marchés
            assets = await service.get_and_sync_markets(
                db=db,
                quote_currency=settings.universe_quote_currency,
                max_assets=limit,
            )

            total_assets = len(assets)
            if total_assets == 0:
                task_manager.mark_completed(task, "Aucun marché spot éligible trouvé.")
                return

            task_manager.update_progress(
                task, 0.15, f"{total_assets} marchés éligibles trouvés. Téléchargement OHLCV..."
            )

            # 2. Téléchargement et mise en cache des OHLCV pour chaque actif
            for idx, asset in enumerate(assets, start=1):
                # Vérifier si une annulation a été demandée
                if task.cancel_event.is_set():
                    task_manager.cancel_task(task_id)
                    logger.info(
                        f"🛑 Scan de l'univers annulé pendant le traitement de {asset.symbol}"
                    )
                    return

                try:
                    await service.get_ohlcv(
                        db=db,
                        symbol=asset.symbol,
                        timeframe=timeframe,
                        force_refresh=force_refresh,
                    )
                except Exception as e:
                    logger.warning(f"⚠️ Erreur lors du téléchargement de {asset.symbol}: {e}")

                # Mise à jour de la progression
                progress = 0.15 + (idx / total_assets) * 0.80
                task_manager.update_progress(
                    task,
                    progress,
                    f"Analyse de {asset.symbol} ({idx}/{total_assets})...",
                )

            await db.commit()

        task_manager.mark_completed(
            task, f"Scan terminé avec succès pour {total_assets} actifs en {timeframe}."
        )

    except Exception as e:
        logger.error(f"❌ Erreur critique pendant le scan de l'univers : {e}")
        task_manager.mark_failed(task, str(e))
    finally:
        await service.adapter.close()
