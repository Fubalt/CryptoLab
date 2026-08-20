"""
Routeur FastAPI pour le moteur de backtesting historique.

Endpoints :
- POST   /api/backtest/run             : Lancer une simulation historique (asynchrone)
- GET    /api/backtest/runs            : Lister les runs de backtest
- GET    /api/backtest/runs/{run_id}   : Obtenir le rapport détaillé d'un run
- GET    /api/backtest/runs/{run_id}/status : Consulter la progression et le statut
- POST   /api/backtest/runs/{run_id}/cancel : Annuler un run en cours
- DELETE /api/backtest/runs/{run_id}   : Supprimer un run et ses résultats
"""

import asyncio
import json
import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session_maker, get_db
from app.models.backtest import BacktestResult, BacktestRun, BacktestStatus
from app.schemas.backtest import (
    BacktestDailyEquityPoint,
    BacktestMetricsResponse,
    BacktestRequest,
    BacktestRunResponse,
    BacktestStatusResponse,
    BacktestTradeResponse,
    ExperimentalConclusion,
)
from app.schemas.portfolio import PortfolioConfig
from app.services.backtest_engine import BacktestEngine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/backtest", tags=["Backtesting"])

SURVIVORSHIP_WARNING = (
    "Attention : L'univers historique repose sur les actifs actuellement cotés sur Coinbase. "
    "Les actifs délistés dans le passé ne sont pas inclus dans cette simulation, "
    "ce qui induit un biais du survivant potentiel."
)


@router.post(
    "/run",
    response_model=BacktestStatusResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Lancer un run de backtest historique",
)
async def start_backtest_run(
    req: BacktestRequest,
    db: AsyncSession = Depends(get_db),
) -> BacktestStatusResponse:
    """
    Démarre une simulation historique pas-à-pas en tâche de fond.
    Rejette la demande avec HTTP 409 si un backtest est déjà en cours.
    """
    if BacktestEngine.is_running():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Une simulation de backtest est déjà en cours d'exécution. Veuillez attendre ou annuler le run actif.",
        )

    # Création de l'enregistrement en base
    run = BacktestRun(
        name=req.name,
        start_date=req.start_date,
        end_date=req.end_date,
        initial_capital=req.initial_capital,
        config_json=json.dumps(req.config.model_dump()),
        status=BacktestStatus.PENDING,
        progress_pct=0.0,
        universe_mode="survivor_only",
        survivorship_warning=SURVIVORSHIP_WARNING,
        train_split_pct=req.train_split_pct,
        val_split_pct=req.val_split_pct,
        test_split_pct=max(0.0, 1.0 - req.train_split_pct - req.val_split_pct),
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)

    # Lancement de la tâche d'arrière-plan
    asyncio.create_task(BacktestEngine.run_backtest_async(run.id, async_session_maker))

    return BacktestStatusResponse(
        run_id=run.id,
        name=run.name,
        status=run.status,
        progress_pct=run.progress_pct,
        current_simulated_date=run.current_simulated_date,
        universe_mode=run.universe_mode,
        survivorship_warning=run.survivorship_warning,
        started_at=run.started_at,
        completed_at=run.completed_at,
        error_message=run.error_message,
    )


@router.get(
    "/runs/{run_id}/status",
    response_model=BacktestStatusResponse,
    summary="Consulter le statut et la progression d'un run",
)
async def get_backtest_status(
    run_id: int,
    db: AsyncSession = Depends(get_db),
) -> BacktestStatusResponse:
    """Retourne l'état courant et la progression du run."""
    run = await db.get(BacktestRun, run_id)
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run de backtest #{run_id} introuvable.",
        )

    return BacktestStatusResponse(
        run_id=run.id,
        name=run.name,
        status=run.status,
        progress_pct=run.progress_pct,
        current_simulated_date=run.current_simulated_date,
        universe_mode=run.universe_mode,
        survivorship_warning=run.survivorship_warning,
        started_at=run.started_at,
        completed_at=run.completed_at,
        error_message=run.error_message,
    )


@router.post(
    "/runs/{run_id}/cancel",
    response_model=BacktestStatusResponse,
    summary="Annuler un run de backtest en cours",
)
async def cancel_backtest_run(
    run_id: int,
    db: AsyncSession = Depends(get_db),
) -> BacktestStatusResponse:
    """Annule proprement un run en cours d'exécution."""
    run = await db.get(BacktestRun, run_id)
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run de backtest #{run_id} introuvable.",
        )

    if run.status == BacktestStatus.RUNNING:
        BacktestEngine.cancel_run(run_id)
        run.status = BacktestStatus.CANCELLED
        run.error_message = "Simulation annulée par l'utilisateur."
        await db.commit()
        await db.refresh(run)

    return BacktestStatusResponse(
        run_id=run.id,
        name=run.name,
        status=run.status,
        progress_pct=run.progress_pct,
        current_simulated_date=run.current_simulated_date,
        universe_mode=run.universe_mode,
        survivorship_warning=run.survivorship_warning,
        started_at=run.started_at,
        completed_at=run.completed_at,
        error_message=run.error_message,
    )


@router.get(
    "/runs",
    response_model=list[BacktestStatusResponse],
    summary="Lister tous les runs de backtest",
)
async def list_backtest_runs(
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
) -> list[BacktestStatusResponse]:
    """Retourne l'historique des runs exécutés ou en cours."""
    stmt = select(BacktestRun).order_by(desc(BacktestRun.id)).limit(limit)
    runs = (await db.execute(stmt)).scalars().all()
    return [
        BacktestStatusResponse(
            run_id=r.id,
            name=r.name,
            status=r.status,
            progress_pct=r.progress_pct,
            current_simulated_date=r.current_simulated_date,
            universe_mode=r.universe_mode,
            survivorship_warning=r.survivorship_warning,
            started_at=r.started_at,
            completed_at=r.completed_at,
            error_message=r.error_message,
        )
        for r in runs
    ]


@router.get(
    "/runs/{run_id}",
    response_model=BacktestRunResponse,
    summary="Obtenir le rapport complet d'un backtest",
)
async def get_backtest_report(
    run_id: int,
    db: AsyncSession = Depends(get_db),
) -> BacktestRunResponse:
    """Retourne le rapport complet incluant KPIs, courbe d'equity, trades et splits."""
    run = await db.get(BacktestRun, run_id)
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run de backtest #{run_id} introuvable.",
        )

    config_dict = run.get_config()
    portfolio_cfg = PortfolioConfig(**config_dict) if config_dict else PortfolioConfig()

    metrics_resp: BacktestMetricsResponse | None = None
    conclusion_resp: ExperimentalConclusion | None = None
    limitations_list: list[str] = []
    equity_points: list[BacktestDailyEquityPoint] = []
    trades_resp: list[BacktestTradeResponse] = []
    split_metrics: dict = {}

    if run.result:
        res: BacktestResult = run.result
        metrics_resp = BacktestMetricsResponse(
            total_return=res.total_return,
            cagr=res.cagr,
            volatility_ann=res.volatility_ann,
            sharpe=res.sharpe,
            sortino=res.sortino,
            calmar=res.calmar,
            max_drawdown=res.max_drawdown,
            max_drawdown_duration_days=res.max_drawdown_duration_days,
            win_rate=res.win_rate,
            profit_factor=res.profit_factor,
            trade_count=res.trade_count,
            total_fees_usdt=res.total_fees_usdt,
            total_slippage_usdt=res.total_slippage_usdt,
            turnover_annual=res.turnover_annual,
            benchmark_btc_return=res.benchmark_btc_return,
            benchmark_btc_cagr=res.benchmark_btc_cagr,
            benchmark_btc_sharpe=res.benchmark_btc_sharpe,
            benchmark_btc_max_drawdown=res.benchmark_btc_max_drawdown,
            benchmark_equal_weight_return=res.benchmark_equal_weight_return,
            benchmark_equal_weight_cagr=res.benchmark_equal_weight_cagr,
            benchmark_equal_weight_sharpe=res.benchmark_equal_weight_sharpe,
            benchmark_equal_weight_max_drawdown=res.benchmark_equal_weight_max_drawdown,
            alpha_btc=res.alpha_btc,
            beta_btc=res.beta_btc,
        )

        for pt in res.get_equity_curve():
            equity_points.append(
                BacktestDailyEquityPoint(
                    date=pt.get("date", ""),
                    total_value=pt.get("total_value", 0.0),
                    cash_value=pt.get("cash_value", 0.0),
                    positions_value=pt.get("positions_value", 0.0),
                    daily_return=pt.get("daily_return", 0.0),
                    drawdown_pct=pt.get("drawdown_pct", 0.0),
                    benchmark_btc_value=pt.get("benchmark_btc_value", 0.0),
                    benchmark_equal_weight_value=pt.get("benchmark_equal_weight_value", 0.0),
                )
            )

        for t in res.get_trades():
            trades_resp.append(
                BacktestTradeResponse(
                    symbol=t.get("symbol", ""),
                    side=t.get("side", "buy"),
                    quantity=t.get("quantity", 0.0),
                    signal_timestamp=t.get("signal_timestamp", ""),
                    signal_price=t.get("signal_price", 0.0),
                    execution_timestamp=t.get("execution_timestamp", ""),
                    execution_reference_price=t.get("execution_reference_price", 0.0),
                    execution_price=t.get("execution_price", 0.0),
                    fees_usdt=t.get("fees_usdt", 0.0),
                    slippage_usdt=t.get("slippage_usdt", 0.0),
                    gross_amount_usdt=t.get("gross_amount_usdt", 0.0),
                    net_cash_impact_usdt=t.get("net_cash_impact_usdt", 0.0),
                    reason=t.get("reason", ""),
                    position_open_timestamp=t.get("position_open_timestamp"),
                    metadata=t.get("metadata"),
                )
            )

        split_metrics = res.get_split_metrics()
        conclusion_data = res.get_conclusion()
        if conclusion_data:
            conclusion_resp = ExperimentalConclusion(**conclusion_data)
        limitations_list = res.get_limitations()

    return BacktestRunResponse(
        id=run.id,
        name=run.name,
        start_date=run.start_date,
        end_date=run.end_date,
        initial_capital=run.initial_capital,
        status=run.status,
        progress_pct=run.progress_pct,
        universe_mode=run.universe_mode,
        survivorship_warning=run.survivorship_warning,
        config=portfolio_cfg,
        train_split_pct=run.train_split_pct,
        val_split_pct=run.val_split_pct,
        test_split_pct=run.test_split_pct,
        started_at=run.started_at,
        completed_at=run.completed_at,
        error_message=run.error_message,
        metrics=metrics_resp,
        experimental_conclusion=conclusion_resp,
        limitations=limitations_list,
        equity_curve=equity_points,
        trades=trades_resp,
        split_metrics=split_metrics,
    )


@router.delete(
    "/runs/{run_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Supprimer un run de backtest",
)
async def delete_backtest_run(
    run_id: int,
    db: AsyncSession = Depends(get_db),
) -> None:
    """Supprime un run et ses résultats associés."""
    run = await db.get(BacktestRun, run_id)
    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Run de backtest #{run_id} introuvable.",
        )

    if run.status == BacktestStatus.RUNNING:
        BacktestEngine.cancel_run(run_id)

    await db.delete(run)
    await db.commit()
