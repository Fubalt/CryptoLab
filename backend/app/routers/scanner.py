"""
Router : Scanner de marché & Scoring (/api/scanner).

Permet de consulter le classement explicable des cryptomonnaies selon leur rapport risque/rendement.
"""

import json

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.database import get_db
from app.models.asset import AssetMetrics, OHLCVCache
from app.schemas.common import PaginatedResponse
from app.schemas.scanner import (
    AssetMetricsResponse,
    OHLCVCandle,
    ScoreBreakdownResponse,
)
from app.services.scanner_service import ScannerService

router = APIRouter()


def _format_metrics_response(metric: AssetMetrics) -> AssetMetricsResponse:
    """Transforme un modèle ORM AssetMetrics en AssetMetricsResponse avec score_breakdown désérialisé."""
    breakdown = None
    if metric.score_breakdown:
        try:
            breakdown = json.loads(metric.score_breakdown)
        except Exception:
            breakdown = None

    return AssetMetricsResponse(
        symbol=metric.symbol,
        exchange_id=metric.exchange_id,
        computed_at=metric.computed_at,
        return_7d=metric.return_7d,
        return_30d=metric.return_30d,
        return_90d=metric.return_90d,
        return_180d=metric.return_180d,
        volatility_30d=metric.volatility_30d,
        max_drawdown=metric.max_drawdown,
        sharpe_30d=metric.sharpe_30d,
        sortino_30d=metric.sortino_30d,
        avg_volume_usdt=metric.avg_volume_usdt,
        volume_trend=metric.volume_trend,
        btc_correlation=metric.btc_correlation,
        slippage_est=metric.slippage_est,
        data_quality=metric.data_quality,
        data_completeness_pct=metric.data_completeness_pct,
        score=metric.score,
        score_confidence=metric.score_confidence or "low",
        warning_message=metric.warning_message,
        score_breakdown=breakdown,
        is_eligible=metric.is_eligible,
        exclusion_reason=metric.exclusion_reason,
    )


# ─── 1. Liste des actifs scorés ───────────────────────────────


@router.get(
    "/assets",
    response_model=PaginatedResponse[AssetMetricsResponse],
    summary="Classement du scanner",
    description="Retourne la liste des actifs scorés et classés selon leur rapport risque/rendement.",
)
async def list_scanned_assets(
    page: int = Query(default=1, ge=1, description="Numéro de page"),
    page_size: int = Query(default=20, ge=1, le=100, description="Nombre d'éléments par page"),
    min_score: float | None = Query(default=None, ge=0.0, le=100.0, description="Score minimum"),
    is_eligible: bool | None = Query(
        default=None, description="Filtrer uniquement les actifs éligibles"
    ),
    search: str | None = Query(default=None, description="Recherche par symbole"),
    recalculate: bool = Query(default=False, description="Forcer le recalcul des métriques"),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> PaginatedResponse[AssetMetricsResponse]:
    scanner_service = ScannerService()

    # Si recalcul demandé ou si la table est vide, lancer le calcul
    if recalculate:
        await scanner_service.recalculate_universe_metrics(db=db)
    else:
        # Vérifier si des métriques existent déjà
        count_stmt = select(func.count(AssetMetrics.id)).where(
            AssetMetrics.exchange_id == settings.exchange_id
        )
        count = (await db.execute(count_stmt)).scalar() or 0
        if count == 0:
            await scanner_service.recalculate_universe_metrics(db=db)

    # Requête de sélection avec filtres
    query = select(AssetMetrics).where(AssetMetrics.exchange_id == settings.exchange_id)

    if is_eligible is not None:
        query = query.where(AssetMetrics.is_eligible == is_eligible)
    if min_score is not None:
        query = query.where(AssetMetrics.score >= min_score)
    if search:
        query = query.where(AssetMetrics.symbol.ilike(f"%{search.upper()}%"))

    # Compte total
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    # Tri par score décroissant et pagination
    offset = (page - 1) * page_size
    paginated_query = (
        query.order_by(AssetMetrics.score.desc().nullslast(), AssetMetrics.id.asc())
        .offset(offset)
        .limit(page_size)
    )
    results = (await db.execute(paginated_query)).scalars().all()

    items = [_format_metrics_response(m) for m in results]
    return PaginatedResponse.from_list(items=items, total=total, page=page, page_size=page_size)


# ─── 2. Détail d'un actif ─────────────────────────────────────


@router.get(
    "/assets/{symbol}",
    response_model=AssetMetricsResponse,
    summary="Métriques d'un actif",
    description="Retourne les métriques détaillées et le score d'un actif donné (ex: BTC-USDT ou BTC/USDT).",
)
async def get_asset_metrics(
    symbol: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AssetMetricsResponse:
    clean_sym = symbol.replace("-", "/").upper()
    stmt = select(AssetMetrics).where(
        AssetMetrics.symbol == clean_sym,
        AssetMetrics.exchange_id == settings.exchange_id,
    )
    metric = (await db.execute(stmt)).scalar_one_or_none()

    if metric is None:
        # Essayer de recalculer
        scanner_service = ScannerService()
        await scanner_service.recalculate_universe_metrics(db=db)
        metric = (await db.execute(stmt)).scalar_one_or_none()

    if metric is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Aucune métrique trouvée pour l'actif {clean_sym}",
        )

    return _format_metrics_response(metric)


# ─── 3. Chandeliers OHLCV d'un actif ──────────────────────────


@router.get(
    "/assets/{symbol}/ohlcv",
    response_model=list[OHLCVCandle],
    summary="Historique OHLCV",
    description="Retourne les chandeliers OHLCV clôturés en cache pour l'actif demandé.",
)
async def get_asset_ohlcv(
    symbol: str,
    timeframe: str = Query(default="1d", description="Timeframe (ex: 1d, 6h)"),
    limit: int = Query(default=100, ge=1, le=365, description="Nombre de bougies"),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> list[OHLCVCandle]:
    clean_sym = symbol.replace("-", "/").upper()
    stmt = (
        select(OHLCVCache)
        .where(
            OHLCVCache.symbol == clean_sym,
            OHLCVCache.exchange_id == settings.exchange_id,
            OHLCVCache.timeframe == timeframe,
        )
        .order_by(OHLCVCache.ts.asc())
        .limit(limit)
    )
    rows = (await db.execute(stmt)).scalars().all()

    if not rows:
        # Tenter un chargement via market data
        scanner_service = ScannerService()
        await scanner_service._get_cached_or_fetch_ohlcv(
            db=db, symbol=clean_sym, timeframe=timeframe
        )
        rows = (await db.execute(stmt)).scalars().all()

    return [
        OHLCVCandle(
            timestamp=r.ts,
            open=r.open,
            high=r.high,
            low=r.low,
            close=r.close,
            volume=r.volume,
        )
        for r in rows
    ]


# ─── 4. Décomposition du score ────────────────────────────────


@router.get(
    "/assets/{symbol}/score-breakdown",
    response_model=ScoreBreakdownResponse,
    summary="Détail du score explicable",
    description="Retourne la décomposition complète en récompenses et pénalités pour un actif.",
)
async def get_asset_score_breakdown(
    symbol: str,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> ScoreBreakdownResponse:
    clean_sym = symbol.replace("-", "/").upper()
    stmt = select(AssetMetrics).where(
        AssetMetrics.symbol == clean_sym,
        AssetMetrics.exchange_id == settings.exchange_id,
    )
    metric = (await db.execute(stmt)).scalar_one_or_none()

    if metric is None or not metric.score_breakdown:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Aucune décomposition de score disponible pour {clean_sym}",
        )

    try:
        data = json.loads(metric.score_breakdown)
        return ScoreBreakdownResponse(
            base_score=data.get("base_score", 50.0),
            reward_sharpe=data.get("reward_sharpe", 0.0),
            reward_sortino=data.get("reward_sortino", 0.0),
            reward_momentum=data.get("reward_momentum", 0.0),
            reward_volume=data.get("reward_volume", 0.0),
            penalty_drawdown=data.get("penalty_drawdown", 0.0),
            penalty_volatility=data.get("penalty_volatility", 0.0),
            penalty_data_quality=data.get("penalty_data_quality", 0.0),
            penalty_btc_correlation=data.get("penalty_btc_correlation", 0.0),
            total_rewards=data.get("total_rewards", 0.0),
            total_penalties=data.get("total_penalties", 0.0),
            final_score=data.get("final_score", metric.score or 0.0),
            score_confidence=data.get("score_confidence", metric.score_confidence or "low"),
            warning_message=data.get("warning_message", metric.warning_message),
            eligibility=data.get("eligibility", "eligible" if metric.is_eligible else "excluded"),
            reason=data.get("reason", metric.exclusion_reason),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur lors de la lecture du breakdown: {e}",
        )
