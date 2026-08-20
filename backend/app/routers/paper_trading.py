"""
Routeur FastAPI pour le Paper Trading Automatisé en Direct (Étape 11).

Garanties :
- Endpoints de statut, de contrôle d'état et de consultation des logs d'audit.
- Aucun ordre réel, aucune clé privée, aucune modification d'exchange.
- Validation stricte des confirmations obligatoires.
- Immuabilité des logs d'audit (aucun endpoint PUT/PATCH/DELETE).
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.paper_trading import (
    PaperLogItem,
    PaperLogsResponse,
    PaperRunOnceRequest,
    PaperRunOnceResponse,
    PaperSchedulerState,
    PaperStartRequest,
    PaperStatusResponse,
)
from app.services.paper_audit_repository import PaperAuditRepository
from app.services.paper_cycle_executor import PaperCycleExecutor
from app.services.paper_scheduler import paper_scheduler
from app.services.paper_state_manager import paper_state_manager

router = APIRouter(prefix="/api/paper-trading", tags=["Paper Trading Automatisé"])


@router.get("/status", response_model=PaperStatusResponse)
async def get_paper_trading_status() -> PaperStatusResponse:
    """Retourne le statut actuel de la machine à états et les compteurs d'audit."""
    return paper_state_manager.get_status()


@router.post("/start", response_model=PaperStatusResponse)
async def start_paper_trading(
    payload: PaperStartRequest,
) -> PaperStatusResponse:
    """
    Démarre la boucle de simulation automatisée de paper trading.
    Requiert une confirmation explicite de l'utilisateur.
    """
    if not payload.confirmation:
        raise HTTPException(
            status_code=400,
            detail="La confirmation explicite est obligatoire pour démarrer la simulation.",
        )

    return await paper_scheduler.start(
        portfolio_id=payload.portfolio_id,
        strategy_id=payload.strategy_id,
        interval_hours=payload.interval_hours,
    )


@router.post("/stop", response_model=PaperStatusResponse)
async def stop_paper_trading() -> PaperStatusResponse:
    """
    Arrête la boucle de simulation automatisée et réinitialise l'état vers STOPPED.
    """
    return await paper_scheduler.stop()


@router.post("/emergency-stop", response_model=PaperStatusResponse)
async def trigger_emergency_stop() -> PaperStatusResponse:
    """
    Déclenche l'Arrêt d'Urgence immédiat (Kill Switch).
    Bloque toute nouvelle exécution et passe l'état en EMERGENCY_STOPPED.
    """
    return await paper_scheduler.emergency_stop()


@router.post("/run-once", response_model=PaperRunOnceResponse)
async def run_once_paper_trading(
    payload: PaperRunOnceRequest,
    db: AsyncSession = Depends(get_db),
) -> PaperRunOnceResponse:
    """
    Exécute immédiatement un cycle unique de simulation.
    Requiert confirmation explicite.
    """
    if not payload.confirmation:
        raise HTTPException(
            status_code=400,
            detail="La confirmation explicite est obligatoire pour exécuter un cycle.",
        )

    if paper_state_manager.get_state() == PaperSchedulerState.EMERGENCY_STOPPED:
        raise HTTPException(
            status_code=409,
            detail="Action impossible : le système est en ARRÊT D'URGENCE.",
        )

    return await PaperCycleExecutor.execute_cycle(
        db=db,
        portfolio_id=payload.portfolio_id,
        strategy_id=payload.strategy_id,
        cycle_type="manual_run_once",
    )


@router.get("/logs", response_model=PaperLogsResponse)
async def get_paper_trading_logs(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    status: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> PaperLogsResponse:
    """Consulte la liste paginée et immuable des journaux d'audit de paper trading."""
    total, items = await PaperAuditRepository.get_logs(
        db=db, limit=limit, offset=offset, status=status
    )
    return PaperLogsResponse(total=total, limit=limit, offset=offset, items=items)


@router.get("/logs/{cycle_id}", response_model=PaperLogItem)
async def get_paper_trading_log_detail(
    cycle_id: str,
    db: AsyncSession = Depends(get_db),
) -> PaperLogItem:
    """Consulte le détail complet d'un journal d'audit par son cycle_id."""
    log_item = await PaperAuditRepository.get_log_by_cycle_id(db=db, cycle_id=cycle_id)
    if not log_item:
        raise HTTPException(status_code=404, detail="Journal de cycle introuvable.")
    return log_item
