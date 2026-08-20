"""
Router FastAPI pour les endpoints du portefeuille virtuel (/api/portfolio/*).

⚠️ Paper trading uniquement — argent fictif, aucun ordre réel.
"""

import json
import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.asset import AssetMetrics, OHLCVCache
from app.models.portfolio import Portfolio, PortfolioSnapshot
from app.models.trade import Trade
from app.schemas.common import PaginatedResponse
from app.schemas.portfolio import (
    PortfolioConfig,
    PortfolioResponse,
    PortfolioSnapshotResponse,
    PositionResponse,
    RebalanceResponse,
    ResetPortfolioRequest,
    TradeResponse,
    UpdatePortfolioConfigRequest,
)
from app.services.portfolio_manager import PortfolioManager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/portfolio", tags=["Portfolio"])


def _format_portfolio_response(portfolio: Portfolio) -> PortfolioResponse:
    """Formate l'entité Portfolio en schéma Pydantic PortfolioResponse."""
    config_dict = portfolio.get_config()
    config = PortfolioConfig(**config_dict) if config_dict else PortfolioConfig()

    active_positions = [
        PositionResponse(
            id=p.id,
            symbol=p.symbol,
            quantity=p.quantity,
            avg_entry_price=p.avg_entry_price,
            current_price=p.current_price,
            market_value=p.market_value,
            unrealized_pnl=p.unrealized_pnl,
            unrealized_pnl_pct=p.unrealized_pnl_pct,
            is_closed=p.is_closed,
            opened_at=p.opened_at,
            closed_at=p.closed_at,
        )
        for p in portfolio.positions
        if not p.is_closed
    ]

    return PortfolioResponse(
        id=portfolio.id,
        name=portfolio.name,
        initial_capital=portfolio.initial_capital,
        current_cash=portfolio.current_cash,
        positions_value=portfolio.positions_value,
        total_value=portfolio.total_value,
        total_pnl=portfolio.total_pnl,
        total_pnl_pct=portfolio.total_pnl_pct,
        is_active=portfolio.is_active,
        config=config,
        positions=active_positions,
        created_at=portfolio.created_at,
        updated_at=portfolio.updated_at,
    )


@router.get("", response_model=PortfolioResponse)
async def get_portfolio(db: AsyncSession = Depends(get_db)) -> PortfolioResponse:
    """
    Récupère l'état complet du portefeuille fictif (capital, cash, positions, P&L, configuration).
    """
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db)
    return _format_portfolio_response(portfolio)


@router.post("/reset", response_model=PortfolioResponse)
async def reset_portfolio(
    request: ResetPortfolioRequest = ResetPortfolioRequest(),
    db: AsyncSession = Depends(get_db),
) -> PortfolioResponse:
    """
    Réinitialise le portefeuille au capital initial fictif spécifié (défaut : 10 000 USDT).
    Toutes les positions existantes sont clôturées.
    """
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db)
    portfolio = await PortfolioManager.reset_portfolio(
        db, portfolio, initial_capital=request.initial_capital
    )
    return _format_portfolio_response(portfolio)


@router.put("/config", response_model=PortfolioResponse)
async def update_portfolio_config(
    request: UpdatePortfolioConfigRequest,
    db: AsyncSession = Depends(get_db),
) -> PortfolioResponse:
    """
    Met à jour les paramètres de gestion et de risque du portefeuille.
    """
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db)
    portfolio = await PortfolioManager.update_config(db, portfolio, request.config)
    return _format_portfolio_response(portfolio)


@router.get("/positions", response_model=list[PositionResponse])
async def list_positions(
    include_closed: bool = Query(default=False, description="Inclure les positions fermées"),
    db: AsyncSession = Depends(get_db),
) -> list[PositionResponse]:
    """
    Liste les positions du portefeuille fictif.
    """
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db)

    positions = portfolio.positions
    if not include_closed:
        positions = [p for p in positions if not p.is_closed]

    return [
        PositionResponse(
            id=p.id,
            symbol=p.symbol,
            quantity=p.quantity,
            avg_entry_price=p.avg_entry_price,
            current_price=p.current_price,
            market_value=p.market_value,
            unrealized_pnl=p.unrealized_pnl,
            unrealized_pnl_pct=p.unrealized_pnl_pct,
            is_closed=p.is_closed,
            opened_at=p.opened_at,
            closed_at=p.closed_at,
        )
        for p in positions
    ]


@router.post("/rebalance", response_model=RebalanceResponse)
async def trigger_rebalance(
    db: AsyncSession = Depends(get_db),
) -> RebalanceResponse:
    """
    Déclenche une sélection et un rééquilibrage automatique du portefeuille
    sur la base des scores du scanner de marché.
    """
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db)

    # Récupérer les dernières métriques calculées
    stmt = select(AssetMetrics).where(AssetMetrics.score.isnot(None))
    candidate_metrics = (await db.execute(stmt)).scalars().all()

    if not candidate_metrics:
        raise HTTPException(
            status_code=400,
            detail="Aucune métrique de marché disponible. Veuillez d'abord exécuter un scan.",
        )

    # Récupérer les derniers prix de clôture depuis ohlcv_cache
    current_prices: dict[str, float] = {}
    for m in candidate_metrics:
        # Trouver la dernière bougie clôturée
        c_stmt = (
            select(OHLCVCache.close)
            .where(OHLCVCache.symbol == m.symbol)
            .order_by(desc(OHLCVCache.ts))
            .limit(1)
        )
        latest_close = (await db.execute(c_stmt)).scalar_one_or_none()
        if latest_close is not None:
            current_prices[m.symbol] = latest_close

    # Exécuter le rééquilibrage
    return await PortfolioManager.rebalance(
        db=db,
        portfolio=portfolio,
        candidates_metrics=list(candidate_metrics),
        current_prices=current_prices,
    )


@router.get("/trades", response_model=PaginatedResponse[TradeResponse])
async def list_trades(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    symbol: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> PaginatedResponse[TradeResponse]:
    """
    Journal d'audit paginé de tous les ordres simulés du portefeuille.
    """
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db)

    stmt = select(Trade).where(Trade.portfolio_id == portfolio.id)
    if symbol:
        stmt = stmt.where(Trade.symbol == symbol.upper().replace("-", "/"))

    # Tri par date décroissante
    stmt = stmt.order_by(desc(Trade.executed_at))

    all_trades = (await db.execute(stmt)).scalars().all()
    total = len(all_trades)
    offset = (page - 1) * page_size
    items = all_trades[offset : offset + page_size]

    trade_responses = [
        TradeResponse(
            id=t.id,
            portfolio_id=t.portfolio_id,
            symbol=t.symbol,
            side=t.side,
            quantity=t.quantity,
            price_reference=t.price_reference,
            price=t.price,
            fees_usdt=t.fees_usdt,
            slippage_usdt=t.slippage_usdt,
            gross_amount_usdt=t.gross_amount_usdt,
            net_cash_impact_usdt=t.net_cash_impact_usdt,
            status=t.status,
            reason=t.reason,
            metadata=json.loads(t.metadata_json) if t.metadata_json else None,
            executed_at=t.executed_at,
        )
        for t in items
    ]

    total_pages = max(1, (total + page_size - 1) // page_size)

    return PaginatedResponse[TradeResponse](
        items=trade_responses,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/history", response_model=list[PortfolioSnapshotResponse])
async def get_portfolio_history(
    limit: int = Query(default=90, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
) -> list[PortfolioSnapshotResponse]:
    """
    Historique de valorisation et P&L du portefeuille (snapshots).
    """
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db)

    stmt = (
        select(PortfolioSnapshot)
        .where(PortfolioSnapshot.portfolio_id == portfolio.id)
        .order_by(desc(PortfolioSnapshot.snapshot_at))
        .limit(limit)
    )
    snapshots = (await db.execute(stmt)).scalars().all()

    return [
        PortfolioSnapshotResponse(
            id=s.id,
            snapshot_at=s.snapshot_at,
            total_value=s.total_value,
            cash_value=s.cash_value,
            positions_value=s.positions_value,
            realized_pnl=s.realized_pnl,
            unrealized_pnl=s.unrealized_pnl,
            positions_count=s.positions_count,
        )
        for s in reversed(snapshots)
    ]
