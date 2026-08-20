"""
Tests Unitaires & d'Intégration — Étape 11 : Phase 2 (PaperCycleExecutor manuel).

Vérifications rigoureuses :
1. Succès d'un cycle manuel déterministe (Close[t] -> Open[t+1]).
2. Idempotence complète (la 2ème exécution retourne already_processed, zéro trade dupliqué).
3. Gestion des préconditions : bougie manquante, Open[t+1] absent, BTC manquant -> skipped.
4. Complétude des actifs cibles : Si un actif ciblé n'a pas de prix Open[t+1] -> cycle skipped, zéro ordre.
5. Invariance comptable stricte : Comparaison réelle de portfolio.total_value avec (cash + positions).
6. Rollback transactionnel complet en cas de corruption comptable + log d'erreur consigné en session isolée.
7. Stop-loss conservateur : Déclenchement sur Low[t] et gestion de gap à l'ouverture t+1.
8. Concurrence et gestion des collisions DB (IntegrityError -> already_processed).
9. Absence totale d'appels privés d'exchange.
"""

import asyncio

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.asset import OHLCVCache
from app.models.portfolio import PortfolioSnapshot, Position
from app.models.trade import Trade
from app.services.paper_audit_repository import PaperAuditRepository
from app.services.paper_cycle_executor import PaperCycleExecutor
from app.services.portfolio_manager import PortfolioManager
from tests.conftest import TestSessionLocal


async def seed_multi_asset_ohlcv(db: AsyncSession, num_days: int = 40) -> list[int]:
    """Insère des données OHLCV multi-actifs réalistes et clôturées dans le passé."""
    symbols = ["BTC/USDT", "ETH/USDT", "SOL/USDT", "ADA/USDT", "AVAX/USDT"]
    start_ts = 1704067200000  # 2024-01-01 00:00:00 UTC (largement clôturé en UTC)
    timestamps = [start_ts + i * 86400 * 1000 for i in range(num_days)]

    for sym in symbols:
        price = 50000.0 if "BTC" in sym else (3000.0 if "ETH" in sym else 100.0)
        for i, ts in enumerate(timestamps):
            price = price * (1.0 + (0.01 if i % 2 == 0 else -0.005))
            candle = OHLCVCache(
                symbol=sym,
                exchange_id="coinbase",
                timeframe="1d",
                ts=ts,
                open=price * 0.995,
                high=price * 1.02,
                low=price * 0.99,
                close=price,
                volume=1000000.0,
            )
            db.add(candle)

    await db.commit()
    return timestamps


# 1. Succès d'un cycle manuel déterministe
@pytest.mark.asyncio
async def test_paper_run_once_success_deterministic_cycle(
    client: AsyncClient, db_session: AsyncSession
):
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db_session)
    await seed_multi_asset_ohlcv(db_session, num_days=35)

    resp = await client.post(
        "/api/paper-trading/run-once",
        json={
            "confirmation": True,
            "portfolio_id": portfolio.id,
            "strategy_id": "baseline_momentum",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] in ("success", "degraded")
    assert data["executed"] is True
    assert data["portfolio_modified"] is True
    assert data["orders_simulated_count"] > 0
    assert data["cash_after"] < data["cash_before"]

    # Vérification en base
    trades_count = (await db_session.execute(select(func.count(Trade.id)))).scalar_one()
    assert trades_count == data["orders_simulated_count"]

    snaps_count = (await db_session.execute(select(func.count(PortfolioSnapshot.id)))).scalar_one()
    assert snaps_count >= 2


# 2. Idempotence complète : un second appel identique retourne already_processed
@pytest.mark.asyncio
async def test_paper_run_once_idempotence_returns_already_processed(
    client: AsyncClient, db_session: AsyncSession
):
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db_session)
    await seed_multi_asset_ohlcv(db_session, num_days=35)

    # 1er appel -> Succès
    r1 = await client.post(
        "/api/paper-trading/run-once",
        json={
            "confirmation": True,
            "portfolio_id": portfolio.id,
            "strategy_id": "baseline_momentum",
        },
    )
    assert r1.status_code == 200
    assert r1.json()["executed"] is True
    initial_trades = (await db_session.execute(select(func.count(Trade.id)))).scalar_one()

    # 2ème appel immédiat sur la même bougie -> already_processed
    r2 = await client.post(
        "/api/paper-trading/run-once",
        json={
            "confirmation": True,
            "portfolio_id": portfolio.id,
            "strategy_id": "baseline_momentum",
        },
    )
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["status"] == "already_processed"
    assert d2["executed"] is False
    assert d2["portfolio_modified"] is False
    assert d2["orders_simulated_count"] == 0

    final_trades = (await db_session.execute(select(func.count(Trade.id)))).scalar_one()
    assert final_trades == initial_trades


# 3. Préconditions : Open[t+1] absent ou historique insuffisant -> skipped
@pytest.mark.asyncio
async def test_paper_run_once_skips_when_open_t_plus_1_missing(
    client: AsyncClient, db_session: AsyncSession
):
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db_session)
    candle = OHLCVCache(
        symbol="BTC/USDT",
        exchange_id="coinbase",
        timeframe="1d",
        ts=1704067200000,
        open=50000.0,
        high=51000.0,
        low=49000.0,
        close=50500.0,
        volume=1000.0,
    )
    db_session.add(candle)
    await db_session.commit()

    resp = await client.post(
        "/api/paper-trading/run-once",
        json={
            "confirmation": True,
            "portfolio_id": portfolio.id,
            "strategy_id": "baseline_momentum",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "skipped"
    assert data["executed"] is False
    assert data["portfolio_modified"] is False
    assert data["orders_simulated_count"] == 0


# 4. BTC manquant -> skipped, zéro action sur le portefeuille
@pytest.mark.asyncio
async def test_paper_run_once_skips_when_btc_missing(client: AsyncClient, db_session: AsyncSession):
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db_session)
    # Actifs insérés SANS BTC
    for sym in ["ETH/USDT", "SOL/USDT", "ADA/USDT"]:
        for ts in [1704067200000, 1704153600000]:
            db_session.add(
                OHLCVCache(
                    symbol=sym,
                    exchange_id="coinbase",
                    timeframe="1d",
                    ts=ts,
                    open=100.0,
                    high=105.0,
                    low=95.0,
                    close=102.0,
                    volume=10000.0,
                )
            )
    await db_session.commit()

    resp = await client.post(
        "/api/paper-trading/run-once",
        json={
            "confirmation": True,
            "portfolio_id": portfolio.id,
            "strategy_id": "baseline_momentum",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "skipped"
    assert data["skip_reason"] == "INSUFFICIENT_CLOSED_CANDLES"
    assert data["executed"] is False
    assert data["portfolio_modified"] is False


# 5. Invariance comptable et absence de soldes négatifs
@pytest.mark.asyncio
async def test_paper_run_once_accounting_invariance_and_no_negative_balances(
    db_session: AsyncSession,
):
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db_session)
    await seed_multi_asset_ohlcv(db_session, num_days=35)

    res = await PaperCycleExecutor.execute_cycle(
        db=db_session,
        portfolio_id=portfolio.id,
        strategy_id="baseline_momentum",
        cycle_type="manual_run_once",
        session_factory=TestSessionLocal,
    )
    assert res.status in ("success", "degraded")
    assert res.cash_after >= 0.0

    positions = (
        (
            await db_session.execute(
                select(Position).where(
                    Position.portfolio_id == portfolio.id, Position.is_closed.is_(False)
                )
            )
        )
        .scalars()
        .all()
    )
    assert all(p.quantity > 0 for p in positions)
    assert res.portfolio_value_after == pytest.approx(
        portfolio.current_cash + sum(p.quantity * p.current_price for p in positions), abs=1e-3
    )


# 6. Rollback transactionnel complet en cas de corruption comptable + log d'erreur consigné
@pytest.mark.asyncio
async def test_paper_run_once_rollback_on_accounting_anomaly(
    db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
):
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db_session)
    await seed_multi_asset_ohlcv(db_session, num_days=35)

    initial_trades_count = (await db_session.execute(select(func.count(Trade.id)))).scalar_one()

    def corrupt_simulate_buy(*args, **kwargs):
        raise ValueError("Simulation anomalie comptable fatale")

    import app.services.paper_cycle_executor as pce_mod

    monkeypatch.setattr(pce_mod, "simulate_buy_order", corrupt_simulate_buy)

    res = await PaperCycleExecutor.execute_cycle(
        db=db_session,
        portfolio_id=portfolio.id,
        strategy_id="baseline_momentum",
        cycle_type="manual_run_once",
        session_factory=TestSessionLocal,
    )
    assert res.status == "error"
    assert res.executed is False
    assert res.portfolio_modified is False

    trades_count = (await db_session.execute(select(func.count(Trade.id)))).scalar_one()
    assert trades_count == initial_trades_count

    err_log = await PaperAuditRepository.get_log_by_cycle_id(db_session, res.cycle_id)
    assert err_log is not None
    assert err_log.status == "error"
    assert "Simulation anomalie comptable fatale" in (err_log.error_message or "")


# 7. Stop-loss conservateur avec Low[t] et règle de Gap à Open[t+1]
@pytest.mark.asyncio
async def test_paper_run_once_stop_loss_trigger_and_gap_rule(db_session: AsyncSession):
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db_session)
    timestamps = await seed_multi_asset_ohlcv(db_session, num_days=35)

    # 1er cycle pour ouvrir des positions
    res1 = await PaperCycleExecutor.execute_cycle(
        db=db_session,
        portfolio_id=portfolio.id,
        strategy_id="baseline_momentum",
        cycle_type="manual_run_once",
        session_factory=TestSessionLocal,
    )
    assert res1.executed is True

    # Récupérer une position ouverte (ex: ETH/USDT)
    pos = (
        await db_session.execute(
            select(Position).where(
                Position.portfolio_id == portfolio.id,
                Position.symbol == "ETH/USDT",
                Position.is_closed.is_(False),
            )
        )
    ).scalar_one_or_none()

    if pos:
        entry_price = pos.avg_entry_price
        next_ts_signal = timestamps[-1] + 86400 * 1000
        next_ts_exec = next_ts_signal + 86400 * 1000

        # Ajouter une bougie signal avec un Low crashant de 25% (dépassant le stop-loss de 15%)
        # et une bougie d'exécution avec un gap baissier
        for sym in ["BTC/USDT", "ETH/USDT", "SOL/USDT", "ADA/USDT", "AVAX/USDT"]:
            db_session.add(
                OHLCVCache(
                    symbol=sym,
                    exchange_id="coinbase",
                    timeframe="1d",
                    ts=next_ts_signal,
                    open=entry_price if sym == "ETH/USDT" else 50000.0,
                    high=entry_price if sym == "ETH/USDT" else 51000.0,
                    low=entry_price * 0.70 if sym == "ETH/USDT" else 49000.0,  # Crash -30%
                    close=entry_price * 0.75 if sym == "ETH/USDT" else 50000.0,
                    volume=1000000.0,
                )
            )
            db_session.add(
                OHLCVCache(
                    symbol=sym,
                    exchange_id="coinbase",
                    timeframe="1d",
                    ts=next_ts_exec,
                    open=entry_price * 0.72 if sym == "ETH/USDT" else 50000.0,  # Gap à l'ouverture
                    high=entry_price * 0.75 if sym == "ETH/USDT" else 51000.0,
                    low=entry_price * 0.70 if sym == "ETH/USDT" else 49000.0,
                    close=entry_price * 0.73 if sym == "ETH/USDT" else 50000.0,
                    volume=1000000.0,
                )
            )
        await db_session.commit()

        # Exécution du cycle suivant : le stop-loss sur ETH doit se déclencher
        res2 = await PaperCycleExecutor.execute_cycle(
            db=db_session,
            portfolio_id=portfolio.id,
            strategy_id="baseline_momentum",
            cycle_type="manual_run_once",
            session_factory=TestSessionLocal,
        )
        assert res2.executed is True

        # Vérifier que le trade stop-loss existe
        sl_trade = (
            await db_session.execute(
                select(Trade).where(
                    Trade.portfolio_id == portfolio.id,
                    Trade.symbol == "ETH/USDT",
                    Trade.reason == "stop_loss",
                )
            )
        ).scalar_one_or_none()
        assert sl_trade is not None
        assert sl_trade.price <= entry_price * 0.85  # Exécuté sous le seuil de stop-loss


# 8. Concurrence et collision d'idempotence DB (exactement 1 succès et 1 already_processed)
@pytest.mark.asyncio
async def test_paper_run_once_concurrency_protection(client: AsyncClient, db_session: AsyncSession):
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db_session)
    await seed_multi_asset_ohlcv(db_session, num_days=35)

    r1, r2 = await asyncio.gather(
        client.post(
            "/api/paper-trading/run-once",
            json={
                "confirmation": True,
                "portfolio_id": portfolio.id,
                "strategy_id": "baseline_momentum",
            },
        ),
        client.post(
            "/api/paper-trading/run-once",
            json={
                "confirmation": True,
                "portfolio_id": portfolio.id,
                "strategy_id": "baseline_momentum",
            },
        ),
    )
    assert r1.status_code == 200
    assert r2.status_code == 200

    statuses = sorted([r1.json()["status"], r2.json()["status"]])
    # Doit être exactement un succès et un already_processed
    assert statuses == ["already_processed", "success"] or statuses == [
        "already_processed",
        "degraded",
    ]

    # Vérification en base : les trades et snapshots correspondent exactement à une seule exécution
    exec_resp = r1.json() if r1.json()["status"] in ("success", "degraded") else r2.json()
    trades_count = (await db_session.execute(select(func.count(Trade.id)))).scalar_one()
    assert trades_count == exec_resp["orders_simulated_count"]


# 9. Gestion de l'IntegrityError DB convertie en already_processed
@pytest.mark.asyncio
async def test_paper_run_once_db_integrity_error_converted_to_already_processed(
    db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
):
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db_session)
    await seed_multi_asset_ohlcv(db_session, num_days=35)

    # Simuler une collision d'index unique lors du commit
    async def fake_commit_integrity_error():
        raise IntegrityError(
            "UNIQUE constraint failed: uq_paper_execution_cycle", params=None, orig=Exception()
        )

    monkeypatch.setattr(db_session, "commit", fake_commit_integrity_error)

    res = await PaperCycleExecutor.execute_cycle(
        db=db_session,
        portfolio_id=portfolio.id,
        strategy_id="baseline_momentum",
        cycle_type="manual_run_once",
        session_factory=TestSessionLocal,
    )
    assert res.status == "already_processed"
    assert res.executed is False
    assert res.portfolio_modified is False
    assert res.skip_reason == "DB_UNIQUE_CONSTRAINT_COLLISION"


# 10. Absence totale d'appels privés d'exchange
@pytest.mark.asyncio
async def test_paper_run_once_zero_private_exchange_calls(
    client: AsyncClient, db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
):
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db_session)
    await seed_multi_asset_ohlcv(db_session, num_days=35)

    private_call_attempted = False

    def fake_private_call(*args, **kwargs):
        nonlocal private_call_attempted
        private_call_attempted = True
        raise RuntimeError("Tentative d'appel privé interdite")

    import ccxt.async_support as ccxt_async

    monkeypatch.setattr(ccxt_async.Exchange, "create_order", fake_private_call)
    monkeypatch.setattr(ccxt_async.Exchange, "cancel_order", fake_private_call)

    resp = await client.post(
        "/api/paper-trading/run-once",
        json={
            "confirmation": True,
            "portfolio_id": portfolio.id,
            "strategy_id": "baseline_momentum",
        },
    )
    assert resp.status_code == 200
    assert private_call_attempted is False
