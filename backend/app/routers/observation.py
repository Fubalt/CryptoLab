"""
Routeur FastAPI pour le Mode Observation Pure (Étape 9).

Endpoints :
- GET  /api/observation/status
- GET  /api/observation/signals
- GET  /api/observation/decisions
- POST /api/observation/refresh
- GET  /api/observation/history
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.observation import (
    ObservationDecision,
    ObservationHistoryResponse,
    ObservationSignal,
    ObservationStatusResponse,
)
from app.services.observation_service import observation_service

router = APIRouter(prefix="/api/observation", tags=["Observation"])


@router.get(
    "/status",
    response_model=ObservationStatusResponse,
    summary="Statut du mode observation et cooldown",
)
async def get_observation_status() -> ObservationStatusResponse:
    """Retourne le statut courant, le cooldown et la fraîcheur des données."""
    return observation_service.get_status()


@router.get(
    "/signals",
    response_model=list[ObservationSignal],
    summary="Derniers signaux théoriques calculés",
)
async def get_observation_signals(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> list[ObservationSignal]:
    """Retourne les signaux théoriques récents pour l'univers actif."""
    return await observation_service.get_latest_signals(session)


@router.get(
    "/decisions",
    response_model=list[ObservationDecision],
    summary="Dernières décisions simulées non exécutées",
)
async def get_observation_decisions(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> list[ObservationDecision]:
    """Retourne les décisions théoriques simulées (dérives, signaux d'achat/vente/stop)."""
    return await observation_service.get_latest_decisions(session)


@router.post(
    "/refresh",
    response_model=dict,
    summary="Rafraîchissement ponctuel des données publiques de marché",
)
async def refresh_observation_data(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> dict:
    """
    Déclenche une actualisation des données publiques de marché.

    Sécurités :
    - Cooldown 15s (HTTP 429)
    - Verrou de concurrence (HTTP 409)
    - Mode lecture seule sur le portefeuille (aucune exécution, aucun ordre)
    """
    signals, decisions = await observation_service.refresh_public_data(session)
    return {
        "status": "success",
        "message": "Données d'observation actualisées avec succès.",
        "signals_count": len(signals),
        "decisions_count": len(decisions),
        "no_execution": True,
    }


@router.get(
    "/history",
    response_model=ObservationHistoryResponse,
    summary="Historique paginé des snapshots d'observation",
)
async def get_observation_history(
    session: Annotated[AsyncSession, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=100, description="Nombre de snapshots par page")] = 20,
    offset: Annotated[int, Query(ge=0, description="Décalage pour pagination")] = 0,
) -> ObservationHistoryResponse:
    """Retourne l'historique paginé des snapshots d'observation."""
    return await observation_service.get_history(session, limit=limit, offset=offset)
