"""
Service du scanner de marché : orchestration des analyses, calcul des scores et persistance.
"""

import json
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.logger import get_logger
from app.models.asset import Asset, AssetMetrics
from app.services.analysis import analyze_asset
from app.services.market_data import MarketDataService
from app.services.scoring import compute_asset_score

logger = get_logger(__name__)


class ScannerService:
    """
    Service gérant le calcul des métriques quantitatives et la persistance des scores.
    """

    def __init__(self, market_data_service: MarketDataService | None = None) -> None:
        self._market_data = market_data_service or MarketDataService()

    async def get_or_calculate_all(
        self,
        db: AsyncSession,
        force_recalculate: bool = False,
    ) -> list[AssetMetrics]:
        """
        Récupère les métriques depuis la table `asset_metrics`.
        Si vide ou si force_recalculate=True, recalcule toutes les métriques à partir du cache OHLCV.
        """
        settings = get_settings()
        exchange_id = settings.exchange_id

        if not force_recalculate:
            stmt = (
                select(AssetMetrics)
                .where(AssetMetrics.exchange_id == exchange_id)
                .order_by(AssetMetrics.score.desc().nullslast())
            )
            existing = (await db.execute(stmt)).scalars().all()
            if existing:
                return list(existing)

        return await self.recalculate_universe_metrics(db=db)

    async def recalculate_universe_metrics(
        self,
        db: AsyncSession,
    ) -> list[AssetMetrics]:
        """
        Calcule les métriques quantitatives et le score pour l'ensemble des actifs de l'univers.
        """
        settings = get_settings()
        exchange_id = settings.exchange_id
        timeframe = settings.analysis_timeframe

        # 1. Récupérer les actifs actifs de l'univers
        asset_stmt = select(Asset).where(
            Asset.exchange_id == exchange_id,
            Asset.is_active,
        )
        assets = (await db.execute(asset_stmt)).scalars().all()

        if not assets:
            # Synchroniser les marchés si aucun actif n'est en base
            assets = await self._market_data.get_and_sync_markets(
                db=db,
                quote_currency=settings.universe_quote_currency,
                max_assets=settings.universe_max_assets,
            )

        # 2. Récupérer les bougies BTC pour le calcul de corrélation
        btc_symbol = f"BTC/{settings.universe_quote_currency}"
        btc_ohlcv = await self._get_cached_or_fetch_ohlcv(
            db=db, symbol=btc_symbol, timeframe=timeframe
        )

        now = datetime.now(UTC)

        try:
            # 3. Calculer les métriques et scores pour chaque actif
            for asset in assets:
                ohlcv = await self._get_cached_or_fetch_ohlcv(
                    db=db, symbol=asset.symbol, timeframe=timeframe
                )

                # Analyse quantitative
                analysis = analyze_asset(
                    symbol=asset.symbol,
                    exchange_id=exchange_id,
                    ohlcv_rows=ohlcv,
                    btc_ohlcv_rows=btc_ohlcv if asset.symbol != btc_symbol else None,
                    min_required_days=7,
                )

                # Calcul du score déterministe
                score, breakdown = compute_asset_score(analysis)
                breakdown_json = json.dumps(breakdown)

                # Upsert SQLite dans asset_metrics
                insert_stmt = (
                    sqlite_insert(AssetMetrics)
                    .values(
                        symbol=asset.symbol,
                        exchange_id=exchange_id,
                        computed_at=now,
                        return_7d=analysis.return_7d,
                        return_30d=analysis.return_30d,
                        return_90d=analysis.return_90d,
                        return_180d=analysis.return_180d,
                        volatility_30d=analysis.volatility_30d,
                        max_drawdown=analysis.max_drawdown,
                        sharpe_30d=analysis.sharpe_30d,
                        sortino_30d=analysis.sortino_30d,
                        avg_volume_usdt=analysis.avg_volume_usdt,
                        volume_trend=analysis.volume_trend,
                        btc_correlation=analysis.btc_correlation,
                        data_quality=analysis.data_quality,
                        data_completeness_pct=analysis.data_completeness_pct,
                        slippage_est=analysis.slippage_est,
                        score=score,
                        score_confidence=analysis.score_confidence,
                        warning_message=analysis.warning_message,
                        score_breakdown=breakdown_json,
                        is_eligible=analysis.is_eligible,
                        exclusion_reason=analysis.exclusion_reason,
                    )
                    .on_conflict_do_update(
                        index_elements=["symbol", "exchange_id"],
                        set_={
                            "computed_at": now,
                            "return_7d": analysis.return_7d,
                            "return_30d": analysis.return_30d,
                            "return_90d": analysis.return_90d,
                            "return_180d": analysis.return_180d,
                            "volatility_30d": analysis.volatility_30d,
                            "max_drawdown": analysis.max_drawdown,
                            "sharpe_30d": analysis.sharpe_30d,
                            "sortino_30d": analysis.sortino_30d,
                            "avg_volume_usdt": analysis.avg_volume_usdt,
                            "volume_trend": analysis.volume_trend,
                            "btc_correlation": analysis.btc_correlation,
                            "data_quality": analysis.data_quality,
                            "data_completeness_pct": analysis.data_completeness_pct,
                            "slippage_est": analysis.slippage_est,
                            "score": score,
                            "score_confidence": analysis.score_confidence,
                            "warning_message": analysis.warning_message,
                            "score_breakdown": breakdown_json,
                            "is_eligible": analysis.is_eligible,
                            "exclusion_reason": analysis.exclusion_reason,
                        },
                    )
                )
                await db.execute(insert_stmt)

        finally:
            await self._market_data.adapter.close()

        await db.commit()

        # 4. Retourner la liste ordonnée par score décroissant
        query = (
            select(AssetMetrics)
            .where(AssetMetrics.exchange_id == exchange_id)
            .order_by(AssetMetrics.score.desc().nullslast())
        )
        return list((await db.execute(query)).scalars().all())

    async def get_single_asset_metrics(
        self,
        db: AsyncSession,
        symbol: str,
    ) -> AssetMetrics | None:
        """Récupère les métriques pour un symbole spécifique."""
        settings = get_settings()
        clean_sym = symbol.replace("-", "/").upper()
        stmt = select(AssetMetrics).where(
            AssetMetrics.symbol == clean_sym,
            AssetMetrics.exchange_id == settings.exchange_id,
        )
        return (await db.execute(stmt)).scalar_one_or_none()

    async def _get_cached_or_fetch_ohlcv(
        self,
        db: AsyncSession,
        symbol: str,
        timeframe: str = "1d",
    ) -> list:
        """Récupère les bougies depuis le cache SQLite ou télécharge si absent."""
        try:
            return await self._market_data.get_ohlcv(
                db=db,
                symbol=symbol,
                timeframe=timeframe,
                limit=180,
                force_refresh=False,
            )
        except Exception as e:
            logger.warning(f"⚠️ Impossible de charger OHLCV pour {symbol}: {e}")
            return []
