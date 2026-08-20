"""
Configuration Pytest pour CryptoLab.

Fixtures partagées entre tous les tests avec isolation complète par test.
"""

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database import Base, get_db
from main import app

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


@pytest_asyncio.fixture(autouse=True)
async def setup_test_db():
    """Crée et recrée les tables pour chaque test afin d'isoler les données."""
    from sqlalchemy import text

    import app.services.backtest_engine as be_mod
    from app.schemas.paper_trading import PaperSchedulerState
    from app.services.paper_scheduler import paper_scheduler
    from app.services.paper_state_manager import paper_state_manager

    be_mod._active_run_id = None
    be_mod._cancelled_runs.clear()
    await paper_scheduler.stop()
    paper_state_manager._state = PaperSchedulerState.STOPPED
    paper_state_manager._emergency_abort = False
    paper_state_manager._success_count = 0
    paper_state_manager._skipped_count = 0
    paper_state_manager._degraded_count = 0
    paper_state_manager._error_count = 0
    paper_state_manager._last_cycle_at_utc = None
    paper_state_manager._last_cycle_status = None
    paper_state_manager._last_candle_timestamp = None
    paper_state_manager._next_cycle_estimated_utc = None

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
        await conn.execute(
            text(
                "CREATE UNIQUE INDEX IF NOT EXISTS ix_asset_metrics_symbol_exchange "
                "ON asset_metrics (symbol, exchange_id);"
            )
        )
    yield
    be_mod._active_run_id = None
    be_mod._cancelled_runs.clear()
    await paper_scheduler.stop()
    paper_state_manager._state = PaperSchedulerState.STOPPED
    paper_state_manager._emergency_abort = False
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def db_session() -> AsyncSession:
    """Fournit une session de BDD isolée pour chaque test."""
    async with TestSessionLocal() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncClient:
    """Client HTTP de test avec override de la dépendance de BDD."""

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()
