"""
Tests Unitaires & d'Intégration — Étape 11 : Phase 1 (Fondations sans exécution).

Vérifications :
1. Démarrage désactivé par défaut (état initial = STOPPED).
2. Machine à états et validation stricte des transitions (HTTP 409 sur transition interdite).
3. Arrêt d'urgence (Kill Switch) et blocage de toute action jusqu'au reset.
4. Confirmation explicite obligatoire sur POST /start et POST /run-once.
5. Immuabilité du journal d'audit (Append-only, zéro route PUT/DELETE).
6. Idempotence garantie par la contrainte unique SQL (portfolio_id, strategy_id, candle_timestamp, cycle_type).
7. Double session DB isolée pour la persistance des erreurs après rollback.
8. Invariance absolue du portefeuille et des trades (Zéro écriture sur portfolio en Phase 1).
"""

import uuid
from datetime import UTC, datetime

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.paper_execution_log import PaperExecutionLog
from app.models.portfolio import Portfolio, PortfolioSnapshot, Position
from app.models.trade import Trade
from app.schemas.paper_trading import PaperSchedulerState
from app.services.paper_audit_repository import PaperAuditRepository
from app.services.paper_state_manager import PaperRunnerStateManager, paper_state_manager


# 1. État initial STOPPED au démarrage
def test_paper_initial_state_is_stopped_on_startup():
    manager = PaperRunnerStateManager()
    assert manager.get_state() == PaperSchedulerState.STOPPED
    assert manager.is_abort_requested() is False
    status = manager.get_status()
    assert status.state == PaperSchedulerState.STOPPED
    assert status.is_emergency_stopped is False


# 2. Validation stricte des transitions de la machine à états
def test_paper_state_machine_allowed_and_forbidden_transitions():
    manager = PaperRunnerStateManager()
    assert manager.get_state() == PaperSchedulerState.STOPPED

    # Transition interdite : STOPPED -> RUNNING directement (doit passer par STARTING)
    with pytest.raises(Exception) as exc_info:
        manager.transition_to(PaperSchedulerState.RUNNING)
    assert exc_info.value.status_code == 409

    # Transition autorisée : STOPPED -> STARTING -> RUNNING
    manager.transition_to(PaperSchedulerState.STARTING)
    assert manager.get_state() == PaperSchedulerState.STARTING
    manager.transition_to(PaperSchedulerState.RUNNING)
    assert manager.get_state() == PaperSchedulerState.RUNNING

    # Transition autorisée : RUNNING -> STOPPING -> STOPPED
    manager.transition_to(PaperSchedulerState.STOPPING)
    assert manager.get_state() == PaperSchedulerState.STOPPING
    manager.transition_to(PaperSchedulerState.STOPPED)
    assert manager.get_state() == PaperSchedulerState.STOPPED


# 3. Arrêt d'urgence (Kill Switch) et blocage de toute action
def test_paper_emergency_stop_lifecycle_and_reset():
    manager = PaperRunnerStateManager()
    manager.transition_to(PaperSchedulerState.STARTING)
    manager.transition_to(PaperSchedulerState.RUNNING)

    # Déclenchement de l'arrêt d'urgence
    manager.trigger_emergency_stop()
    assert manager.get_state() == PaperSchedulerState.EMERGENCY_STOPPED
    assert manager.is_abort_requested() is True

    # Transition interdite tant qu'on est en emergency_stopped
    with pytest.raises(Exception) as exc_info:
        manager.transition_to(PaperSchedulerState.STARTING)
    assert exc_info.value.status_code == 409

    # Réinitialisation autorisée vers STOPPED
    manager.reset_from_emergency()
    assert manager.get_state() == PaperSchedulerState.STOPPED
    assert manager.is_abort_requested() is False


# 4. Confirmation obligatoire sur l'API POST /start
@pytest.mark.asyncio
async def test_paper_api_start_requires_confirmation(client: AsyncClient):
    paper_state_manager.transition_to(
        PaperSchedulerState.STOPPED
    ) if paper_state_manager.get_state() != PaperSchedulerState.STOPPED else None

    # Sans confirmation -> 400
    r_no_conf = await client.post("/api/paper-trading/start", json={"confirmation": False})
    assert r_no_conf.status_code == 400

    # Avec confirmation -> 200 et état RUNNING
    r_conf = await client.post(
        "/api/paper-trading/start", json={"confirmation": True, "interval_hours": 24}
    )
    assert r_conf.status_code == 200
    data = r_conf.json()
    assert data["state"] == "running"

    # Stop pour nettoyer
    r_stop = await client.post("/api/paper-trading/stop")
    assert r_stop.status_code == 200
    assert r_stop.json()["state"] == "stopped"


# 5. Arrêt d'urgence via API et blocage de run-once
@pytest.mark.asyncio
async def test_paper_api_emergency_stop_blocks_run_once(client: AsyncClient):
    # Déclenchement arrêt d'urgence
    r_em = await client.post("/api/paper-trading/emergency-stop")
    assert r_em.status_code == 200
    assert r_em.json()["state"] == "emergency_stopped"
    assert r_em.json()["is_emergency_stopped"] is True

    # run-once rejeté avec 409
    r_run = await client.post("/api/paper-trading/run-once", json={"confirmation": True})
    assert r_run.status_code == 409

    # start rejeté avec 409
    r_start = await client.post("/api/paper-trading/start", json={"confirmation": True})
    assert r_start.status_code == 409

    # Reset via stop
    r_stop = await client.post("/api/paper-trading/stop")
    assert r_stop.status_code == 200
    assert r_stop.json()["state"] == "stopped"


# 6. Dépôt d'audit immuable et requêtes paginées
@pytest.mark.asyncio
async def test_paper_audit_repository_crud_and_query(db_session: AsyncSession):
    cycle_id = f"cycle_{uuid.uuid4().hex[:12]}"
    now = datetime.now(UTC)

    # 1. Enregistrement d'un log
    log = await PaperAuditRepository.create_log(
        db=db_session,
        cycle_id=cycle_id,
        portfolio_id=1,
        strategy_id="baseline_momentum",
        cycle_type="scheduled",
        candle_timestamp="2026-08-19T23:59:59Z",
        signal_timestamp="2026-08-20T00:00:05Z",
        execution_timestamp="2026-08-20T00:00:10Z",
        started_at=now,
        completed_at=now,
        status="success",
        skip_reason=None,
        data_source="coinbase_public_rest",
        candle_count=20,
        orders_simulated_count=2,
        fees_usdt=1.50,
        slippage_usdt=0.75,
        cash_before=10000.0,
        cash_after=9500.0,
        portfolio_value_before=10000.0,
        portfolio_value_after=10050.0,
        metadata={"target_weights": {"BTC/USDT": 0.5, "ETH/USDT": 0.5}},
    )
    await db_session.commit()
    assert log.id is not None

    # 2. Vérification par cycle_id
    retrieved = await PaperAuditRepository.get_log_by_cycle_id(db_session, cycle_id)
    assert retrieved is not None
    assert retrieved.cycle_id == cycle_id
    assert retrieved.status == "success"
    assert retrieved.orders_simulated_count == 2
    assert retrieved.fees_usdt == 1.50

    # 3. Vérification de la liste paginée
    total, items = await PaperAuditRepository.get_logs(db_session, limit=10, offset=0)
    assert total >= 1
    assert any(i.cycle_id == cycle_id for i in items)


# 7. Contrainte unique d'idempotence au niveau SQL
@pytest.mark.asyncio
async def test_paper_audit_unique_constraint_idempotence(db_session: AsyncSession):
    candle_ts = "2026-08-19T23:59:59Z"
    now = datetime.now(UTC)

    # 1. Premier log
    await PaperAuditRepository.create_log(
        db=db_session,
        cycle_id=f"c1_{uuid.uuid4().hex[:8]}",
        portfolio_id=1,
        strategy_id="baseline_momentum",
        cycle_type="scheduled",
        candle_timestamp=candle_ts,
        signal_timestamp=now.isoformat(),
        execution_timestamp=now.isoformat(),
        started_at=now,
        completed_at=now,
        status="success",
        skip_reason=None,
        data_source="coinbase_public_rest",
        candle_count=10,
        orders_simulated_count=1,
        fees_usdt=1.0,
        slippage_usdt=0.5,
        cash_before=10000.0,
        cash_after=9000.0,
        portfolio_value_before=10000.0,
        portfolio_value_after=10020.0,
    )
    await db_session.commit()

    # 2. Vérification par check_cycle_exists
    exists = await PaperAuditRepository.check_cycle_exists(
        db_session,
        portfolio_id=1,
        strategy_id="baseline_momentum",
        candle_timestamp=candle_ts,
        cycle_type="scheduled",
    )
    assert exists is True

    # 3. Tentative de second insert avec le même quadruplet -> IntegrityError
    duplicate_log = PaperExecutionLog(
        cycle_id=f"c2_{uuid.uuid4().hex[:8]}",
        portfolio_id=1,
        strategy_id="baseline_momentum",
        cycle_type="scheduled",
        candle_timestamp=candle_ts,  # Même candle_timestamp
        signal_timestamp=now.isoformat(),
        started_at=now,
        status="success",
        data_source="coinbase_public_rest",
        cash_before=10000.0,
        cash_after=10000.0,
        portfolio_value_before=10000.0,
        portfolio_value_after=10000.0,
    )
    db_session.add(duplicate_log)
    with pytest.raises(IntegrityError):
        await db_session.commit()

    await db_session.rollback()


# 8. Double session DB isolée pour la persistance des erreurs après rollback
@pytest.mark.asyncio
async def test_paper_isolated_db_session_persists_error_log(db_session: AsyncSession):
    from tests.conftest import TestSessionLocal

    err_cycle_id = f"err_{uuid.uuid4().hex[:10]}"

    # Simule une session principale en échec avec rollback
    await db_session.rollback()

    # Consignation de l'erreur dans la session isolée
    await PaperAuditRepository.log_error_isolated(
        cycle_id=err_cycle_id,
        portfolio_id=1,
        strategy_id="baseline_momentum",
        cycle_type="scheduled",
        candle_timestamp="2026-08-19T23:59:59Z",
        signal_timestamp=datetime.now(UTC).isoformat(),
        cash_before=10000.0,
        portfolio_value_before=10000.0,
        error_code="ACCOUNTING_INVARIANCE_VIOLATION",
        error_message="Échec comptable simulé pour test de rollback",
        metadata={"cause": "unit_test"},
        session_factory=TestSessionLocal,
    )

    # Vérification que le log d'erreur a bien été écrit
    retrieved = await PaperAuditRepository.get_log_by_cycle_id(db_session, err_cycle_id)
    assert retrieved is not None
    assert retrieved.cycle_id == err_cycle_id
    assert retrieved.status == "error"
    assert retrieved.error_code == "ACCOUNTING_INVARIANCE_VIOLATION"


# 9. Immuabilité des logs : aucune route PUT ou DELETE n'existe
@pytest.mark.asyncio
async def test_paper_audit_logs_are_immutable_no_update_delete(client: AsyncClient):
    r_put = await client.put("/api/paper-trading/logs", json={"test": "update"})
    assert r_put.status_code in (404, 405)

    r_delete = await client.delete("/api/paper-trading/logs/1")
    assert r_delete.status_code in (404, 405)


# 10. Invariance absolue du portefeuille en Phase 1
@pytest.mark.asyncio
async def test_paper_phase1_leaves_portfolio_strictly_invariant(
    client: AsyncClient, db_session: AsyncSession
):
    # Snapshot de l'état initial des tables portfolio et trades
    initial_portfolios = (await db_session.execute(select(func.count(Portfolio.id)))).scalar_one()
    initial_positions = (await db_session.execute(select(func.count(Position.id)))).scalar_one()
    initial_trades = (await db_session.execute(select(func.count(Trade.id)))).scalar_one()
    initial_snapshots = (
        await db_session.execute(select(func.count(PortfolioSnapshot.id)))
    ).scalar_one()

    # Appels des endpoints Phase 1
    await client.get("/api/paper-trading/status")
    await client.get("/api/paper-trading/logs")
    await client.post("/api/paper-trading/run-once", json={"confirmation": True})

    # Vérification d'invariance totale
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


# 11. Vérification des propriétés de sécurité de POST /run-once sur base sans données
@pytest.mark.asyncio
async def test_paper_run_once_phase1_stub_properties(client: AsyncClient):
    resp = await client.post(
        "/api/paper-trading/run-once",
        json={"confirmation": True, "portfolio_id": 1, "strategy_id": "baseline_momentum"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["executed"] is False
    assert data["portfolio_modified"] is False
    assert data["orders_simulated_count"] == 0
    assert data["status"] in ("skipped", "error", "ready_for_phase2")


# 12. Absence absolue d'appels réseau ou CCXT en Phase 1
@pytest.mark.asyncio
async def test_paper_phase1_zero_network_calls(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
):
    network_called = False

    def fake_network_call(*args, **kwargs):
        nonlocal network_called
        network_called = True
        raise RuntimeError("Interdiction d'appel réseau en Phase 1")

    # Interception de toute méthode réseau potentielle
    import ccxt.async_support as ccxt_async

    monkeypatch.setattr(ccxt_async.Exchange, "fetch_ohlcv", fake_network_call)
    monkeypatch.setattr(ccxt_async.Exchange, "fetch_ticker", fake_network_call)

    # Exécution de tous les endpoints Phase 1
    await client.get("/api/paper-trading/status")
    await client.get("/api/paper-trading/logs")
    await client.post("/api/paper-trading/run-once", json={"confirmation": True})
    await client.post("/api/paper-trading/start", json={"confirmation": True})
    await client.post("/api/paper-trading/stop")
    await client.post("/api/paper-trading/emergency-stop")
    await client.post("/api/paper-trading/stop")

    assert network_called is False


# 13. Sécurité du Kill Switch depuis tous les états (STOPPED, STARTING, RUNNING, DEGRADED, ERROR)
def test_paper_kill_switch_safe_from_all_states():
    test_states = [
        PaperSchedulerState.STOPPED,
        PaperSchedulerState.STARTING,
        PaperSchedulerState.RUNNING,
        PaperSchedulerState.DEGRADED,
        PaperSchedulerState.ERROR,
    ]
    for st in test_states:
        mgr = PaperRunnerStateManager()
        mgr._state = st
        mgr.trigger_emergency_stop()
        assert mgr.get_state() == PaperSchedulerState.EMERGENCY_STOPPED
        assert mgr.is_abort_requested() is True

        # Reset vers STOPPED
        mgr.reset_from_emergency()
        assert mgr.get_state() == PaperSchedulerState.STOPPED
        assert mgr.is_abort_requested() is False


# 14. Idempotence de la création de table et découverte SQLite
@pytest.mark.asyncio
async def test_paper_migration_and_table_creation_idempotence():
    from app.database import init_db

    # Premier appel
    await init_db()
    # Deuxième appel immédiat (idempotence)
    await init_db()


# 15. Verrou de concurrence asyncio.Lock partagé
@pytest.mark.asyncio
async def test_paper_concurrency_lock_protection():
    manager = PaperRunnerStateManager()
    assert manager.lock.locked() is False

    async with manager.lock:
        assert manager.lock.locked() is True
        status = manager.get_status()
        assert status.lock_active is True

    assert manager.lock.locked() is False
