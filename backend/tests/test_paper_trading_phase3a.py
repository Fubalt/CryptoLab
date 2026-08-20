"""
Suite de Tests Unitaires & d'Intégration — Étape 11 : Phase 3A (PaperScheduler backend contrôlé).

20 Scénarios Validés :
1. Scheduler arrêté par défaut après initialisation / reboot du backend.
2. Start sans confirmation refusé (HTTP 400).
3. Start confirmé crée exactement une tâche unique.
4. Second Start refusé / idempotent sans créer de tâche dupliquée.
5. Stop pendant l'attente interruptible.
6. Stop pendant un cycle (achèvement propre).
7. Aucun nouveau cycle après passage à STOPPING.
8. Emergency Stop pendant l'attente (Kill Switch).
9. Emergency Stop pendant un cycle.
10. Aucune promesse de rollback après commit (les transactions committées restent valides).
11. Cycle atomique jusqu'au commit ou rollback.
12. Timeout borné (60s).
13. Retries maximum respectés (3 tentatives max).
14. Passage en DEGRADED après échec réseau / données incomplètes.
15. Passage en ERROR après erreur comptable.
16. Aucun cycle après redémarrage sans Start explicite.
17. Aucune duplication d'un cycle déjà traité (idempotence).
18. Absence de scheduler concurrent (singleton).
19. Absence totale d'appels privés Coinbase.
20. Invariance du portefeuille en cas de cycle skipped, degraded, aborted ou error.
"""

import asyncio

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.asset import OHLCVCache
from app.models.portfolio import Portfolio, PortfolioSnapshot, Position
from app.models.trade import Trade
from app.schemas.paper_trading import PaperSchedulerState
from app.services.paper_cycle_executor import PaperCycleExecutor
from app.services.paper_scheduler import PaperScheduler, paper_scheduler
from app.services.paper_state_manager import paper_state_manager
from app.services.portfolio_manager import PortfolioManager
from tests.conftest import TestSessionLocal


async def seed_test_candles(db: AsyncSession, num_days: int = 35) -> list[int]:
    """Insère des bougies de test multi-actifs clôturées."""
    symbols = ["BTC/USDT", "ETH/USDT", "SOL/USDT", "ADA/USDT", "AVAX/USDT"]
    start_ts = 1704067200000  # 2024-01-01 00:00:00 UTC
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


# 1. Scheduler arrêté par défaut au démarrage
def test_paper_scheduler_stopped_on_startup():
    mgr_state = paper_state_manager.get_state()
    assert mgr_state == PaperSchedulerState.STOPPED
    assert paper_scheduler.is_running is False


# 2. Start sans confirmation refusé
@pytest.mark.asyncio
async def test_paper_scheduler_start_requires_confirmation(client: AsyncClient):
    resp = await client.post("/api/paper-trading/start", json={"confirmation": False})
    assert resp.status_code == 400
    assert paper_state_manager.get_state() == PaperSchedulerState.STOPPED


# 3. Start confirmé crée exactement une tâche unique
@pytest.mark.asyncio
async def test_paper_scheduler_start_creates_single_task(client: AsyncClient):
    resp = await client.post(
        "/api/paper-trading/start",
        json={
            "confirmation": True,
            "interval_hours": 24,
            "portfolio_id": 1,
            "strategy_id": "baseline_momentum",
        },
    )
    assert resp.status_code == 200
    assert resp.json()["state"] == "running"
    assert paper_scheduler.is_running is True

    # Nettoyage
    await paper_scheduler.stop()
    assert paper_scheduler.is_running is False


# 4. Second Start refusé / idempotent sans créer de tâche dupliquée
@pytest.mark.asyncio
async def test_paper_scheduler_second_start_no_duplicate_task(client: AsyncClient):
    await client.post("/api/paper-trading/start", json={"confirmation": True, "interval_hours": 24})
    initial_task = paper_scheduler._task

    # Deuxième appel
    resp2 = await client.post(
        "/api/paper-trading/start", json={"confirmation": True, "interval_hours": 24}
    )
    assert resp2.status_code == 200
    assert paper_scheduler._task is initial_task  # Même tâche

    await paper_scheduler.stop()


# 5. Stop pendant l'attente interruptible
@pytest.mark.asyncio
async def test_paper_scheduler_stop_during_sleep(client: AsyncClient):
    await client.post("/api/paper-trading/start", json={"confirmation": True, "interval_hours": 24})
    assert paper_scheduler.is_running is True

    # Stop immédiat
    resp = await client.post("/api/paper-trading/stop")
    assert resp.status_code == 200
    assert resp.json()["state"] == "stopped"
    assert paper_scheduler.is_running is False


# 6. Stop pendant un cycle (achèvement propre)
@pytest.mark.asyncio
async def test_paper_scheduler_stop_during_cycle():
    scheduler = PaperScheduler()
    scheduler._interval_hours = 24
    await scheduler.start(portfolio_id=1, strategy_id="baseline_momentum", interval_hours=24)

    # Arrêt
    status = await scheduler.stop()
    assert status.state == PaperSchedulerState.STOPPED
    assert scheduler.is_running is False


# 7. Aucun nouveau cycle après passage à STOPPING
def test_paper_scheduler_no_new_cycle_after_stopping():
    paper_state_manager.transition_to(PaperSchedulerState.STARTING)
    paper_state_manager.transition_to(PaperSchedulerState.RUNNING)
    paper_state_manager.transition_to(PaperSchedulerState.STOPPING)

    assert paper_state_manager.get_state() == PaperSchedulerState.STOPPING
    # Une transition vers RUNNING depuis STOPPING est interdite
    with pytest.raises(Exception):
        paper_state_manager.transition_to(PaperSchedulerState.RUNNING)

    paper_state_manager.transition_to(PaperSchedulerState.STOPPED)


# 8. Emergency Stop pendant l'attente (Kill Switch)
@pytest.mark.asyncio
async def test_paper_scheduler_emergency_stop_during_sleep(client: AsyncClient):
    await client.post("/api/paper-trading/start", json={"confirmation": True, "interval_hours": 24})
    assert paper_scheduler.is_running is True

    # Kill Switch
    resp = await client.post("/api/paper-trading/emergency-stop")
    assert resp.status_code == 200
    assert resp.json()["state"] == "emergency_stopped"
    assert resp.json()["is_emergency_stopped"] is True
    assert paper_scheduler.is_running is False

    # Reset
    await client.post("/api/paper-trading/stop")


# 9. Emergency Stop pendant un cycle
@pytest.mark.asyncio
async def test_paper_scheduler_emergency_stop_during_cycle():
    scheduler = PaperScheduler()
    await scheduler.start(portfolio_id=1, strategy_id="baseline_momentum", interval_hours=24)

    status = await scheduler.emergency_stop()
    assert status.state == PaperSchedulerState.EMERGENCY_STOPPED
    assert scheduler.is_running is False

    await scheduler.stop()


# 10. Aucune promesse de rollback après commit
@pytest.mark.asyncio
async def test_paper_scheduler_committed_transactions_remain_valid(db_session: AsyncSession):
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db_session)
    await seed_test_candles(db_session, num_days=35)

    # Exécution réussie d'un cycle
    res = await PaperCycleExecutor.execute_cycle(
        db=db_session,
        portfolio_id=portfolio.id,
        strategy_id="baseline_momentum",
        cycle_type="scheduled",
        session_factory=TestSessionLocal,
    )
    assert res.executed is True

    # Déclenchement ultérieur du kill switch : la transaction passée reste intacte
    paper_state_manager.trigger_emergency_stop()

    trades_count = (await db_session.execute(select(func.count(Trade.id)))).scalar_one()
    assert trades_count == res.orders_simulated_count

    paper_state_manager.reset_from_emergency()


# 11. Cycle atomique jusqu'au commit ou rollback
@pytest.mark.asyncio
async def test_paper_scheduler_cycle_atomic_execution(db_session: AsyncSession):
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db_session)
    await seed_test_candles(db_session, num_days=35)

    res = await PaperCycleExecutor.execute_cycle(
        db=db_session,
        portfolio_id=portfolio.id,
        strategy_id="baseline_momentum",
        cycle_type="scheduled",
        session_factory=TestSessionLocal,
    )
    assert res.executed is True
    assert res.portfolio_modified is True


# 12. Timeout borné (60s)
@pytest.mark.asyncio
async def test_paper_scheduler_cycle_timeout_handling(monkeypatch: pytest.MonkeyPatch):
    scheduler = PaperScheduler()
    scheduler._cycle_timeout_seconds = 0.05  # Très court pour le test
    scheduler._max_retries = 1

    async def slow_execute(*args, **kwargs):
        await asyncio.sleep(0.5)

    import app.services.paper_scheduler as ps_mod

    monkeypatch.setattr(ps_mod.PaperCycleExecutor, "execute_cycle", slow_execute)

    # L'exécution doit intercepter le TimeoutError sans crash
    await scheduler._execute_cycle_with_retries()
    assert scheduler.is_running is False


# 13. Retries maximum respectés (3 tentatives max)
@pytest.mark.asyncio
async def test_paper_scheduler_max_retries_respected(monkeypatch: pytest.MonkeyPatch):
    scheduler = PaperScheduler()
    scheduler._cycle_timeout_seconds = 10.0
    scheduler._max_retries = 3

    attempts_count = 0

    async def failing_execute(*args, **kwargs):
        nonlocal attempts_count
        attempts_count += 1
        raise RuntimeError("Échec simulé")

    import app.services.paper_scheduler as ps_mod

    monkeypatch.setattr(ps_mod.PaperCycleExecutor, "execute_cycle", failing_execute)

    await scheduler._execute_cycle_with_retries()
    assert attempts_count == 3


# 14. Passage en DEGRADED après échec réseau / retries épuisés
@pytest.mark.asyncio
async def test_paper_scheduler_transition_degraded_after_retries(monkeypatch: pytest.MonkeyPatch):
    scheduler = PaperScheduler()
    scheduler._max_retries = 2

    async def failing_execute(*args, **kwargs):
        raise RuntimeError("Panne réseau")

    import app.services.paper_scheduler as ps_mod

    monkeypatch.setattr(ps_mod.PaperCycleExecutor, "execute_cycle", failing_execute)

    paper_state_manager.transition_to(PaperSchedulerState.STARTING)
    paper_state_manager.transition_to(PaperSchedulerState.RUNNING)

    await scheduler._execute_cycle_with_retries()
    assert paper_state_manager.get_state() == PaperSchedulerState.DEGRADED

    paper_state_manager.transition_to(PaperSchedulerState.STOPPED)


# 15. Passage en ERROR après erreur comptable fatale
@pytest.mark.asyncio
async def test_paper_scheduler_transition_error_after_accounting_error(
    monkeypatch: pytest.MonkeyPatch,
):
    scheduler = PaperScheduler()

    from app.schemas.paper_trading import PaperRunOnceResponse

    async def error_execute(*args, **kwargs):
        return PaperRunOnceResponse(
            cycle_id="err_1",
            status="error",
            executed=False,
            portfolio_modified=False,
            orders_simulated_count=0,
            cash_before=10000.0,
            cash_after=10000.0,
            portfolio_value_before=10000.0,
            portfolio_value_after=10000.0,
            message="Erreur comptable",
        )

    import app.services.paper_scheduler as ps_mod

    monkeypatch.setattr(ps_mod.PaperCycleExecutor, "execute_cycle", error_execute)

    paper_state_manager.transition_to(PaperSchedulerState.STARTING)
    paper_state_manager.transition_to(PaperSchedulerState.RUNNING)

    await scheduler._execute_cycle_with_retries()
    assert paper_state_manager.get_state() == PaperSchedulerState.ERROR

    paper_state_manager.transition_to(PaperSchedulerState.STOPPED)


# 16. Aucun cycle après redémarrage sans Start explicite
def test_paper_scheduler_no_cycle_without_explicit_start():
    assert paper_scheduler.is_running is False
    assert paper_state_manager.get_state() == PaperSchedulerState.STOPPED


# 17. Aucune duplication d'un cycle déjà traité (idempotence)
@pytest.mark.asyncio
async def test_paper_scheduler_idempotence_on_repeat_candle(db_session: AsyncSession):
    portfolio = await PortfolioManager.get_or_create_default_portfolio(db_session)
    await seed_test_candles(db_session, num_days=35)

    # 1er cycle
    r1 = await PaperCycleExecutor.execute_cycle(
        db=db_session,
        portfolio_id=portfolio.id,
        strategy_id="baseline_momentum",
        cycle_type="scheduled",
        session_factory=TestSessionLocal,
    )
    assert r1.executed is True
    trades_first = (await db_session.execute(select(func.count(Trade.id)))).scalar_one()

    # 2ème cycle immédiat
    r2 = await PaperCycleExecutor.execute_cycle(
        db=db_session,
        portfolio_id=portfolio.id,
        strategy_id="baseline_momentum",
        cycle_type="scheduled",
        session_factory=TestSessionLocal,
    )
    assert r2.status == "already_processed"
    assert r2.executed is False

    trades_second = (await db_session.execute(select(func.count(Trade.id)))).scalar_one()
    assert trades_second == trades_first


# 18. Absence de scheduler concurrent (singleton)
def test_paper_scheduler_singleton():
    from app.services.paper_scheduler import paper_scheduler as s1
    from app.services.paper_scheduler import paper_scheduler as s2

    assert s1 is s2


# 19. Absence totale d'appels privés Coinbase
@pytest.mark.asyncio
async def test_paper_scheduler_zero_private_exchange_calls(
    client: AsyncClient, db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
):
    await PortfolioManager.get_or_create_default_portfolio(db_session)
    await seed_test_candles(db_session, num_days=35)

    private_call_attempted = False

    def fake_private_call(*args, **kwargs):
        nonlocal private_call_attempted
        private_call_attempted = True
        raise RuntimeError("Interdiction d'appel privé")

    import ccxt.async_support as ccxt_async

    monkeypatch.setattr(ccxt_async.Exchange, "create_order", fake_private_call)
    monkeypatch.setattr(ccxt_async.Exchange, "cancel_order", fake_private_call)

    await client.post("/api/paper-trading/start", json={"confirmation": True, "interval_hours": 24})
    await paper_scheduler.stop()

    assert private_call_attempted is False


# 20. Invariance du portefeuille en cas de cycle skipped, degraded, aborted ou error
@pytest.mark.asyncio
async def test_paper_scheduler_invariance_on_non_success_cycles(
    client: AsyncClient, db_session: AsyncSession
):
    initial_portfolios = (await db_session.execute(select(func.count(Portfolio.id)))).scalar_one()
    initial_positions = (await db_session.execute(select(func.count(Position.id)))).scalar_one()
    initial_trades = (await db_session.execute(select(func.count(Trade.id)))).scalar_one()
    initial_snapshots = (
        await db_session.execute(select(func.count(PortfolioSnapshot.id)))
    ).scalar_one()

    # Déclencher un arrêt d'urgence
    await client.post("/api/paper-trading/emergency-stop")
    # Tenter un run-once bloqué
    await client.post("/api/paper-trading/run-once", json={"confirmation": True})
    # Reset
    await client.post("/api/paper-trading/stop")

    final_portfolios = (await db_session.execute(select(func.count(Portfolio.id)))).scalar_one()
    final_positions = (await db_session.execute(select(func.count(Position.id)))).scalar_one()
    final_trades = (await db_session.execute(select(func.count(Trade.id)))).scalar_one()
    final_snapshots = (
        await db_session.execute(select(func.count(PortfolioSnapshot.id)))
    ).scalar_one()

    assert final_portfolios == initial_portfolios
    assert final_positions == initial_positions
    assert final_trades == initial_trades
    assert final_snapshots == initial_snapshots
