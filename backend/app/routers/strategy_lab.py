"""
Routeur FastAPI pour le Strategy Lab (Étape 10).
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.strategy_lab import StrategyComparisonSession
from app.schemas.strategy_lab import (
    StrategyComparisonRequest,
    StrategyComparisonResponse,
    StrategyVariantInfo,
)
from app.services.strategy_comparison_service import run_strategy_comparison
from app.services.strategy_registry import list_strategy_variants

router = APIRouter(prefix="/api/strategies", tags=["Strategy Lab"])


@router.get("/variants", response_model=list[StrategyVariantInfo])
async def get_all_strategy_variants() -> list[StrategyVariantInfo]:
    """Retourne la liste des 9 variantes déterministes enregistrées avec leurs métadonnées."""
    return list_strategy_variants()


@router.post("/compare", response_model=StrategyComparisonResponse)
async def compare_strategies(
    request: StrategyComparisonRequest | None = None,
    session: AsyncSession = Depends(get_db),
) -> StrategyComparisonResponse:
    """
    Lance l'évaluation comparative multi-critères des variantes de stratégies.
    - Évaluation déterministe Train / Validation / Test
    - Warm-up obligatoire et exclusion sans biais des variantes non comparables
    - Aucun ordre réel
    """
    req = request or StrategyComparisonRequest()
    return await run_strategy_comparison(session, req)


@router.get("/sessions/{session_id}")
async def get_comparison_session(
    session_id: int,
    session: AsyncSession = Depends(get_db),
):
    """Consulte une session d'évaluation comparative passée."""
    stmt = select(StrategyComparisonSession).where(StrategyComparisonSession.id == session_id)
    res = await session.execute(stmt)
    rec = res.scalar_one_or_none()
    if not rec:
        raise HTTPException(status_code=404, detail="Session d'évaluation non trouvée.")
    import json

    return {
        "id": rec.id,
        "created_at": rec.created_at.isoformat(),
        "start_date": rec.start_date,
        "end_date": rec.end_date,
        "universe_mode": rec.universe_mode,
        "results": json.loads(rec.results_json),
        "benchmark_btc": json.loads(rec.benchmark_btc_json) if rec.benchmark_btc_json else None,
    }
