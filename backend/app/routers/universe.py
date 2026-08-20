"""
Router : Univers de marchés (/api/universe).

Gère la consultation des marchés, le lancement/suivi des scans et la configuration.
"""

import asyncio

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.core.exceptions import TaskAlreadyRunningError, TaskNotFoundError
from app.core.task_manager import get_task_manager
from app.database import AsyncSessionLocal, get_db
from app.models.asset import Asset
from app.schemas.common import PaginatedResponse, TaskResponse
from app.schemas.universe import (
    MarketItem,
    UniverseConfigResponse,
    UniverseConfigUpdate,
    UniverseScanRequest,
)
from app.services.exchange.registry import get_adapter, list_supported_exchanges
from app.services.market_data import MarketDataService, execute_universe_scan

router = APIRouter()


# ─── 1. Liste des marchés de l'univers ─────────────────────────


@router.get(
    "/markets",
    response_model=PaginatedResponse[MarketItem],
    summary="Marchés de l'univers",
    description="Récupère la liste des marchés filtrés et synchronisés en base de données.",
)
async def list_markets(
    page: int = Query(default=1, ge=1, description="Numéro de page"),
    page_size: int = Query(default=20, ge=1, le=100, description="Taille de page"),
    search: str | None = Query(default=None, description="Filtrer par symbole ou devise de base"),
    is_active: bool | None = Query(default=None, description="Filtrer par statut actif"),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> PaginatedResponse[MarketItem]:
    # Vérifier si la table assets contient déjà des données, sinon synchroniser
    count_stmt = select(func.count(Asset.id)).where(Asset.exchange_id == settings.exchange_id)
    existing_count = (await db.execute(count_stmt)).scalar() or 0

    if existing_count == 0:
        # Premier chargement automatique
        service = MarketDataService()
        try:
            await service.get_and_sync_markets(
                db=db,
                quote_currency=settings.universe_quote_currency,
                max_assets=settings.universe_max_assets,
            )
        except Exception:
            # Ne pas bloquer si l'exchange est inaccessible, retourner liste vide
            pass

    # Requête avec filtres et pagination
    query = select(Asset).where(Asset.exchange_id == settings.exchange_id)
    if is_active is not None:
        query = query.where(Asset.is_active == is_active)
    if search:
        term = f"%{search.upper()}%"
        query = query.where((Asset.symbol.ilike(term)) | (Asset.base_currency.ilike(term)))

    # Total des éléments filtrés
    count_query = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_query)).scalar() or 0

    # Éléments paginés
    offset = (page - 1) * page_size
    paginated_query = (
        query.order_by(Asset.daily_volume_usdt.desc().nullslast(), Asset.id.asc())
        .offset(offset)
        .limit(page_size)
    )
    results = (await db.execute(paginated_query)).scalars().all()

    items = [MarketItem.model_validate(r) for r in results]
    return PaginatedResponse.from_list(items=items, total=total, page=page, page_size=page_size)


# ─── 2. Lancement d'un scan d'univers ─────────────────────────


@router.post(
    "/scan",
    response_model=TaskResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Lancer un scan de l'univers",
    description="Déclenche une tâche d'arrière-plan pour synchroniser les marchés et télécharger les OHLCV.",
)
async def start_universe_scan(
    request: UniverseScanRequest | None = None,
    settings: Settings = Depends(get_settings),
) -> TaskResponse:
    task_manager = get_task_manager()
    req = request or UniverseScanRequest()

    try:
        task = task_manager.create_task(name="universe_scan")
    except TaskAlreadyRunningError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )

    timeframe = req.timeframe or settings.analysis_timeframe
    max_assets = req.max_assets or settings.universe_max_assets

    # Lancement de la coroutine en tâche de fond
    asyncio.create_task(
        execute_universe_scan(
            task_id=task.id,
            db_session_factory=AsyncSessionLocal,
            max_assets=max_assets,
            timeframe=timeframe,
            force_refresh=req.force_refresh,
        )
    )

    return TaskResponse(
        task_id=task.id,
        name=task.name,
        status=task.status.value,
        progress=task.progress,
        message="Scan de l'univers initié.",
        created_at=task.created_at,
        started_at=task.started_at,
        completed_at=task.completed_at,
    )


# ─── 3. Suivi d'un scan ───────────────────────────────────────


@router.get(
    "/scan/{task_id}",
    response_model=TaskResponse,
    summary="Statut d'un scan",
    description="Récupère la progression et l'état d'avancement d'un scan.",
)
async def get_scan_status(task_id: str) -> TaskResponse:
    task_manager = get_task_manager()
    try:
        task = task_manager.get_task(task_id)
    except TaskNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tâche introuvable : {task_id}",
        )

    return TaskResponse(
        task_id=task.id,
        name=task.name,
        status=task.status.value,
        progress=task.progress,
        message=task.message,
        error=task.error,
        created_at=task.created_at,
        started_at=task.started_at,
        completed_at=task.completed_at,
    )


# ─── 4. Annulation d'un scan ──────────────────────────────────


@router.delete(
    "/scan/{task_id}",
    response_model=TaskResponse,
    summary="Annuler un scan",
    description="Interrompt une tâche de scan en cours d'exécution.",
)
async def cancel_scan(task_id: str) -> TaskResponse:
    task_manager = get_task_manager()
    try:
        task = task_manager.cancel_task(task_id)
    except TaskNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tâche introuvable : {task_id}",
        )

    return TaskResponse(
        task_id=task.id,
        name=task.name,
        status=task.status.value,
        progress=task.progress,
        message="Scan annulé par l'utilisateur.",
        error=task.error,
        created_at=task.created_at,
        started_at=task.started_at,
        completed_at=task.completed_at,
    )


# ─── 5. Consultation de la configuration ──────────────────────


@router.get(
    "/config",
    response_model=UniverseConfigResponse,
    summary="Configuration de l'univers",
    description="Retourne les paramètres actuels de l'univers et de l'exchange.",
)
async def get_universe_config(
    settings: Settings = Depends(get_settings),
) -> UniverseConfigResponse:
    adapter = get_adapter()
    return UniverseConfigResponse(
        exchange_id=settings.exchange_id,
        quote_currency=settings.universe_quote_currency,
        max_assets=settings.universe_max_assets,
        min_volume_usdt=settings.universe_min_volume_usdt,
        min_history_days=settings.universe_min_history_days,
        timeframe=settings.analysis_timeframe,
        supported_timeframes=adapter.supported_timeframes,
        supported_exchanges=list_supported_exchanges(),
    )


# ─── 6. Mise à jour de la configuration ───────────────────────


@router.put(
    "/config",
    response_model=UniverseConfigResponse,
    summary="Mettre à jour la configuration",
    description="Modifie les paramètres de l'univers pour les prochains scans.",
)
async def update_universe_config(
    update: UniverseConfigUpdate,
    settings: Settings = Depends(get_settings),
) -> UniverseConfigResponse:
    if update.quote_currency is not None:
        settings.universe_quote_currency = update.quote_currency.upper()
    if update.max_assets is not None:
        settings.universe_max_assets = update.max_assets
    if update.min_volume_usdt is not None:
        settings.universe_min_volume_usdt = update.min_volume_usdt
    if update.min_history_days is not None:
        settings.universe_min_history_days = update.min_history_days
    if update.timeframe is not None:
        settings.analysis_timeframe = update.timeframe
    if update.exchange_id is not None:
        settings.exchange_id = update.exchange_id

    adapter = get_adapter(settings.exchange_id)
    return UniverseConfigResponse(
        exchange_id=settings.exchange_id,
        quote_currency=settings.universe_quote_currency,
        max_assets=settings.universe_max_assets,
        min_volume_usdt=settings.universe_min_volume_usdt,
        min_history_days=settings.universe_min_history_days,
        timeframe=settings.analysis_timeframe,
        supported_timeframes=adapter.supported_timeframes,
        supported_exchanges=list_supported_exchanges(),
    )
