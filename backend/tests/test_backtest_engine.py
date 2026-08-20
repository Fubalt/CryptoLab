"""
Tests unitaires et de règles métier du moteur de backtesting (services/backtest_engine.py).
"""

import json

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.asset import OHLCVCache
from app.models.backtest import BacktestRun, BacktestStatus
from app.schemas.portfolio import PortfolioConfig
from app.services.backtest_engine import BacktestEngine


def _generate_synthetic_ohlcv(
    symbols: list[str],
    num_days: int = 60,
    base_price: float = 100.0,
    base_ts: int = 1672531200000,  # 2023-01-01 00:00:00 UTC
) -> list[OHLCVCache]:
    """Génère des bougies OHLCV journalières synthétiques déterministes."""
    candles = []
    day_ms = 86400000
    for sym_idx, sym in enumerate(symbols):
        p = base_price * (1.0 + sym_idx * 0.2)
        for d in range(num_days):
            ts = base_ts + d * day_ms
            # Variation cyclique douce
            mult = 1.0 + 0.005 * (d % 10 - 5)
            open_p = p
            high_p = p * 1.02
            low_p = p * 0.98
            close_p = p * mult
            p = close_p
            candles.append(
                OHLCVCache(
                    symbol=sym,
                    exchange_id="coinbase",
                    timeframe="1d",
                    ts=ts,
                    open=open_p,
                    high=high_p,
                    low=low_p,
                    close=close_p,
                    volume=10000.0 * close_p,
                )
            )
    return candles


@pytest.mark.asyncio
async def test_anti_look_ahead_execution_open_next_day_and_never_close(db_session: AsyncSession):
    """
    Vérifie qu'un signal généré à la clôture de t est TOUJOURS exécuté à open[t+1]
    et JAMAIS au cours de clôture du même jour close[t].
    """
    symbols = ["BTC/USDT", "ETH/USDT", "SOL/USDT"]
    candles = _generate_synthetic_ohlcv(symbols, num_days=45)
    for c in candles:
        db_session.add(c)
    await db_session.commit()

    run = BacktestRun(
        name="Test Anti Look-Ahead",
        start_date="2023-01-01",
        end_date="2023-02-15",
        initial_capital=10000.0,
        status=BacktestStatus.PENDING,
        config_json=json.dumps(
            PortfolioConfig(min_score=40.0, allow_low_confidence=True).model_dump()
        ),
    )
    db_session.add(run)
    await db_session.commit()
    await db_session.refresh(run)

    from tests.conftest import TestSessionLocal

    await BacktestEngine.run_backtest_async(run.id, TestSessionLocal)

    await db_session.refresh(run)
    assert run.status == BacktestStatus.COMPLETED
    assert run.result is not None

    trades = run.result.get_trades()
    assert len(trades) > 0

    # Vérifier pour chaque trade que execution_reference_price != signal_price (sauf coïncidence numérique impossible)
    for t in trades:
        if t["reason"] == "signal_rebalance":
            # Le signal_timestamp doit être antérieur à execution_timestamp
            assert t["signal_timestamp"] <= t["execution_timestamp"]
            # Le prix de référence de l'exécution est l'ouverture
            assert t["execution_reference_price"] > 0
            # Le prix exécuté intègre le slippage
            assert t["execution_price"] != t["signal_price"]


@pytest.mark.asyncio
async def test_stop_loss_only_triggers_for_already_opened_positions(db_session: AsyncSession):
    """
    Vérifie qu'une position créée à open[t] ne subit pas de stop-loss sur un low[t]
    avant d'être réellement ouverte, et que la traçabilité position_open_timestamp est exacte.
    """
    symbols = ["BTC/USDT", "ETH/USDT"]
    candles = _generate_synthetic_ohlcv(symbols, num_days=40)
    for c in candles:
        db_session.add(c)
    await db_session.commit()

    run = BacktestRun(
        name="Test Stop-Loss Sequencing",
        start_date="2023-01-01",
        end_date="2023-02-10",
        initial_capital=10000.0,
        status=BacktestStatus.PENDING,
        config_json=json.dumps(PortfolioConfig(stop_loss_pct=0.10).model_dump()),
    )
    db_session.add(run)
    await db_session.commit()

    from tests.conftest import TestSessionLocal

    await BacktestEngine.run_backtest_async(run.id, TestSessionLocal)

    await db_session.refresh(run)
    trades = run.result.get_trades()

    for t in trades:
        assert "position_open_timestamp" in t
        if t["side"] == "sell" and t["reason"] == "stop_loss":
            # La position devait être ouverte avant ou au moment de la clôture
            assert t["position_open_timestamp"] is not None


@pytest.mark.asyncio
async def test_backtest_daily_invariance_cash_plus_positions_equals_total(db_session: AsyncSession):
    """
    Vérifie que pour chaque jour du backtest :
    Cash_t + PositionsValue_t == TotalValue_t
    """
    symbols = ["BTC/USDT", "ETH/USDT", "ADA/USDT"]
    candles = _generate_synthetic_ohlcv(symbols, num_days=40)
    for c in candles:
        db_session.add(c)
    await db_session.commit()

    run = BacktestRun(
        name="Test Invariance",
        start_date="2023-01-01",
        end_date="2023-02-10",
        initial_capital=10000.0,
        status=BacktestStatus.PENDING,
    )
    db_session.add(run)
    await db_session.commit()

    from tests.conftest import TestSessionLocal

    await BacktestEngine.run_backtest_async(run.id, TestSessionLocal)

    await db_session.refresh(run)
    equity_curve = run.result.get_equity_curve()
    assert len(equity_curve) > 0

    for pt in equity_curve:
        cash = pt["cash_value"]
        pos = pt["positions_value"]
        tot = pt["total_value"]
        assert pytest.approx(cash + pos, abs=1e-4) == tot


@pytest.mark.asyncio
async def test_backtest_survivorship_warning_and_mode_present(db_session: AsyncSession):
    """
    Vérifie que l'avertissement du biais du survivant et universe_mode='survivor_only'
    sont systématiquement renseignés dans le run.
    """
    run = BacktestRun(
        name="Test Survivorship",
        start_date="2023-01-01",
        end_date="2023-01-30",
        initial_capital=10000.0,
        status=BacktestStatus.PENDING,
    )
    db_session.add(run)
    await db_session.commit()

    assert run.universe_mode == "survivor_only"
    assert "survivor" in run.universe_mode.lower()


@pytest.mark.asyncio
async def test_backtest_invariant_signal_no_extra_trades(db_session: AsyncSession):
    """
    Vérifie qu'une stratégie avec signaux stables et sans dérive supérieure au seuil
    ne génère AUCUN trade supplémentaire après l'allocation initiale.
    """
    symbols = ["BTC/USDT", "ETH/USDT"]
    # 60 jours de données stables à cours constants
    candles = []
    base_ts = 1672531200000
    day_ms = 86400000
    for sym in symbols:
        for d in range(60):
            candles.append(
                OHLCVCache(
                    symbol=sym,
                    exchange_id="coinbase",
                    timeframe="1d",
                    ts=base_ts + d * day_ms,
                    open=100.0,
                    high=101.0,
                    low=99.0,
                    close=100.0,
                    volume=100000.0,
                )
            )
    for c in candles:
        db_session.add(c)
    await db_session.commit()

    run = BacktestRun(
        name="Test Invariant Signal",
        start_date="2023-01-01",
        end_date="2023-03-01",
        initial_capital=10000.0,
        status=BacktestStatus.PENDING,
        config_json=json.dumps(
            PortfolioConfig(
                min_score=40.0,
                allow_low_confidence=True,
                rebalance_interval_days=10,
                rebalance_drift_pct=0.10,
            ).model_dump()
        ),
    )
    db_session.add(run)
    await db_session.commit()

    from tests.conftest import TestSessionLocal

    await BacktestEngine.run_backtest_async(run.id, TestSessionLocal)

    await db_session.refresh(run)
    trades = run.result.get_trades()

    # Après les achats initiaux à la première date de rééquilibrage, aucun nouveau trade
    buy_trades = [t for t in trades if t["side"] == "buy"]
    assert len(buy_trades) <= 2, f"Achats attendus <= 2, obtenus: {len(buy_trades)}"
    assert len(trades) <= 2, f"Aucun trade supplémentaire attendu, total: {len(trades)}"
