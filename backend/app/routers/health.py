"""
Router : Health Check.

Vérifie que le backend, la base de données et la configuration sont opérationnels.
"""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.database import get_db
from app.schemas.common import HealthResponse

router = APIRouter()


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check",
    description="Vérifie l'état du backend, de la base de données et de la configuration.",
)
async def health_check(
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> HealthResponse:
    """
    Endpoint de health check.

    Retourne le statut du backend, l'exchange configuré et l'état de la BDD.
    """
    # Test rapide de la base de données
    try:
        await db.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception as e:
        db_status = f"error: {e}"

    return HealthResponse(
        status="ok",
        version="0.1.0",
        mode="PAPER_TRADING_ONLY",
        exchange_id=settings.exchange_id,
        database=db_status,
        timestamp=datetime.now(UTC),
    )
