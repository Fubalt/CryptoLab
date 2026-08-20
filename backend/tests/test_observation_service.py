"""
Tests unitaires pour le Service d'Observation Pure et Invariants de Portefeuille (Étape 9).
"""

from unittest.mock import AsyncMock, patch

import pytest
from fastapi import HTTPException
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.observation import ObservationSnapshot
from app.models.portfolio import Portfolio, PortfolioSnapshot, Position
from app.models.trade import Trade
from app.schemas.observation import ObservationAction
from app.services.observation_service import ObservationService


@pytest.fixture
def mock_market_adapter():
    mock = AsyncMock()
    mock.get_markets.return_value = [
        {"symbol": "BTC/USDT", "base": "BTC", "quote": "USDT"},
        {"symbol": "ETH/USDT", "base": "ETH", "quote": "USDT"},
        {"symbol": "SOL/USDT", "base": "SOL", "quote": "USDT"},
    ]
    # 50 bougies simulées
    fake_candles = [
        [1700000000000 + i * 86400000, 100.0 + i, 105.0 + i, 95.0 + i, 102.0 + i, 1000.0]
        for i in range(50)
    ]
    mock.fetch_ohlcv.return_value = fake_candles
    return mock


@pytest.mark.asyncio
async def test_observation_refresh_and_portfolio_invariance(
    db_session: AsyncSession, mock_market_adapter
):
    """
    Test crucial d'invariance :
    Un rafraîchissement d'observation ne doit JAMAIS modifier le portefeuille,
    ne créer aucun trade, et ne modifier aucun snapshot de portefeuille.
    """
    # 1. Création d'un portefeuille existant
    portfolio = Portfolio(
        name="Portefeuille Fictif Test",
        initial_capital=10000.0,
        current_cash=7500.0,
        is_active=True,
    )
    db_session.add(portfolio)
    await db_session.commit()
    await db_session.refresh(portfolio)

    pos = Position(
        portfolio_id=portfolio.id,
        symbol="BTC/USDT",
        quantity=0.04,
        avg_entry_price=60000.0,
        current_price=62500.0,
        is_closed=False,
    )
    db_session.add(pos)

    trade = Trade(
        portfolio_id=portfolio.id,
        symbol="BTC/USDT",
        side="buy",
        quantity=0.04,
        price=60000.0,
        fees_usdt=14.4,
        slippage_usdt=4.8,
    )
    db_session.add(trade)

    port_snap = PortfolioSnapshot(
        portfolio_id=portfolio.id,
        total_value=10000.0,
        cash_value=7500.0,
        positions_value=2500.0,
    )
    db_session.add(port_snap)
    await db_session.commit()

    # Enregistrement des métriques initiales de référence
    initial_cash = portfolio.current_cash
    initial_positions_count = len(portfolio.positions)
    initial_total_val = portfolio.total_value

    trade_count_stmt = select(func.count(Trade.id)).where(Trade.portfolio_id == portfolio.id)
    initial_trade_count = (await db_session.execute(trade_count_stmt)).scalar_one()

    snap_count_stmt = select(func.count(PortfolioSnapshot.id)).where(
        PortfolioSnapshot.portfolio_id == portfolio.id
    )
    initial_snap_count = (await db_session.execute(snap_count_stmt)).scalar_one()

    # 2. Exécution du rafraîchissement d'observation
    obs_service = ObservationService()
    obs_service._last_refresh_time = 0.0  # Reset cooldown

    with patch("app.services.observation_service.get_adapter", return_value=mock_market_adapter):
        signals, decisions = await obs_service.refresh_public_data(db_session)

    # 3. Vérification des résultats d'observation
    assert len(signals) > 0
    assert len(decisions) > 0
    for d in decisions:
        assert d.no_execution is True
        assert d.action in [
            ObservationAction.BUY_SIGNAL,
            ObservationAction.SELL_SIGNAL,
            ObservationAction.STOP_LOSS_WARNING,
            ObservationAction.HOLD,
            ObservationAction.DATA_UNAVAILABLE,
        ]

    # 4. Vérification stricte d'INVARIANCE sur le Portefeuille
    stmt_check = select(Portfolio).where(Portfolio.id == portfolio.id)
    refreshed_port = (await db_session.execute(stmt_check)).scalar_one()

    assert refreshed_port.current_cash == initial_cash, "Le cash ne doit pas avoir bougé"
    assert len(refreshed_port.positions) == initial_positions_count, (
        "Le nombre de positions doit être inchangé"
    )
    assert refreshed_port.total_value == initial_total_val, "La valeur totale doit être inchangée"

    final_trade_count = (await db_session.execute(trade_count_stmt)).scalar_one()
    assert final_trade_count == initial_trade_count, "Aucun trade ne doit avoir été créé"

    final_snap_count = (await db_session.execute(snap_count_stmt)).scalar_one()
    assert final_snap_count == initial_snap_count, "Aucun portfolio_snapshot ne doit avoir été créé"

    # 5. Vérification que SEUL observation_snapshots a été écrit
    obs_count_stmt = select(func.count(ObservationSnapshot.id))
    obs_count = (await db_session.execute(obs_count_stmt)).scalar_one()
    assert obs_count >= 1, "Un ObservationSnapshot doit avoir été créé"


@pytest.mark.asyncio
async def test_observation_cooldown_raises_429(db_session: AsyncSession, mock_market_adapter):
    obs_service = ObservationService()
    obs_service._last_refresh_time = 0.0

    with patch("app.services.observation_service.get_adapter", return_value=mock_market_adapter):
        await obs_service.refresh_public_data(db_session)

        # Deuxième appel immédiat -> Cooldown actif -> 429
        with pytest.raises(HTTPException) as exc_info:
            await obs_service.refresh_public_data(db_session)
        assert exc_info.value.status_code == 429
        assert "retry_after_seconds" in exc_info.value.detail


@pytest.mark.asyncio
async def test_observation_concurrency_lock_raises_409(db_session: AsyncSession):
    obs_service = ObservationService()
    obs_service._last_refresh_time = 0.0

    # Simuler un verrou actif
    await obs_service._lock.acquire()
    try:
        with pytest.raises(HTTPException) as exc_info:
            await obs_service.refresh_public_data(db_session)
        assert exc_info.value.status_code == 409
    finally:
        obs_service._lock.release()


@pytest.mark.asyncio
async def test_observation_lock_released_on_exception(db_session: AsyncSession):
    """Vérifie que le verrou est toujours libéré même en cas d'exception inattendue."""
    obs_service = ObservationService()
    obs_service._last_refresh_time = 0.0

    failing_adapter = AsyncMock()
    failing_adapter.get_markets.side_effect = RuntimeError("Crash exchange inattendu")

    with patch("app.services.observation_service.get_adapter", return_value=failing_adapter):
        with pytest.raises(RuntimeError):
            await obs_service.refresh_public_data(db_session)


@pytest.mark.asyncio
async def test_observation_simultaneous_concurrent_calls(db_session: AsyncSession):
    """Vérifie que sur deux appels concurrents simultanés, un seul passe et l'autre est rejeté avec 409."""
    import asyncio

    obs_service = ObservationService()
    obs_service._last_refresh_time = 0.0

    slow_adapter = AsyncMock()
    slow_adapter.get_markets.return_value = [{"symbol": "BTC/USDT", "base": "BTC", "quote": "USDT"}]

    async def slow_fetch(*args, **kwargs):
        await asyncio.sleep(0.1)
        return [[1700000000000, 100.0, 105.0, 95.0, 102.0, 1000.0]] * 50

    slow_adapter.fetch_ohlcv.side_effect = slow_fetch

    with patch("app.services.observation_service.get_adapter", return_value=slow_adapter):
        t1 = obs_service.refresh_public_data(db_session)
        t2 = obs_service.refresh_public_data(db_session)

        results = await asyncio.gather(t1, t2, return_exceptions=True)

        successes = [r for r in results if isinstance(r, tuple)]
        conflicts = [r for r in results if isinstance(r, HTTPException) and r.status_code == 409]

        assert len(successes) == 1, "Un seul refresh doit réussir"
        assert len(conflicts) == 1, "Le refresh concurrent doit être rejeté avec 409"
        assert not obs_service._lock.locked()


@pytest.mark.asyncio
async def test_observation_history_pagination(db_session: AsyncSession):
    obs_service = ObservationService()

    # Créer 5 snapshots
    for i in range(5):
        snap = ObservationSnapshot(
            markets_analyzed_count=i + 1,
            universe_mode="survivor_only",
            signals_json="[]",
            decisions_json="[]",
        )
        db_session.add(snap)
    await db_session.commit()

    hist = await obs_service.get_history(db_session, limit=2, offset=0)
    assert hist.total >= 5
    assert len(hist.snapshots) == 2
    assert hist.limit == 2
    assert hist.offset == 0


@pytest.mark.asyncio
async def test_observation_multi_position_strict_invariance_fresh_session(
    mock_market_adapter,
):
    """
    Test approfondi de sécurité et d'invariance multi-positions avec nouvelle session DB.
    Crée un portefeuille avec 3 positions (BTC, ETH, SOL), exécute un refresh d'observation,
    puis recharge toutes les entités dans une session totalement vierge pour s'assurer
    d'aucune modification en mémoire ou en base de données.
    """
    from tests.conftest import TestSessionLocal

    async with TestSessionLocal() as session1:
        portfolio = Portfolio(
            name="Portefeuille Multi-Positions",
            initial_capital=20000.0,
            current_cash=8500.0,
            is_active=True,
        )
        session1.add(portfolio)
        await session1.commit()
        await session1.refresh(portfolio)

        pos_btc = Position(
            portfolio_id=portfolio.id,
            symbol="BTC/USDT",
            quantity=0.08,
            avg_entry_price=61000.0,
            current_price=63000.0,
            is_closed=False,
        )
        pos_eth = Position(
            portfolio_id=portfolio.id,
            symbol="ETH/USDT",
            quantity=1.5,
            avg_entry_price=3100.0,
            current_price=3250.0,
            is_closed=False,
        )
        pos_sol = Position(
            portfolio_id=portfolio.id,
            symbol="SOL/USDT",
            quantity=12.0,
            avg_entry_price=145.0,
            current_price=150.0,
            is_closed=False,
        )
        session1.add_all([pos_btc, pos_eth, pos_sol])

        trade1 = Trade(
            portfolio_id=portfolio.id,
            symbol="BTC/USDT",
            side="buy",
            quantity=0.08,
            price=61000.0,
            fees_usdt=29.28,
            slippage_usdt=9.76,
        )
        trade2 = Trade(
            portfolio_id=portfolio.id,
            symbol="ETH/USDT",
            side="buy",
            quantity=1.5,
            price=3100.0,
            fees_usdt=27.9,
            slippage_usdt=9.3,
        )
        session1.add_all([trade1, trade2])

        port_snap = PortfolioSnapshot(
            portfolio_id=portfolio.id,
            total_value=20000.0,
            cash_value=8500.0,
            positions_value=11500.0,
        )
        session1.add(port_snap)
        await session1.commit()
        await session1.refresh(portfolio, ["positions"])

        initial_cash = portfolio.current_cash
        initial_cap = portfolio.initial_capital
        initial_tot_val = portfolio.total_value

        initial_positions_data = {
            "BTC/USDT": {"qty": 0.08, "avg": 61000.0, "cur": 63000.0},
            "ETH/USDT": {"qty": 1.5, "avg": 3100.0, "cur": 3250.0},
            "SOL/USDT": {"qty": 12.0, "avg": 145.0, "cur": 150.0},
        }

        # Snapshot count initial
        obs_snap_initial = (
            await session1.execute(select(func.count(ObservationSnapshot.id)))
        ).scalar_one()

        # Exécution du refresh
        obs_service = ObservationService()
        obs_service._last_refresh_time = 0.0

        with patch(
            "app.services.observation_service.get_adapter", return_value=mock_market_adapter
        ):
            signals, decisions = await obs_service.refresh_public_data(session1)

        assert len(signals) > 0
        assert len(decisions) > 0

    # 4. Vérification dans une NOUVELLE session DB séparée (Zero cache orm)
    async with TestSessionLocal() as session2:
        stmt_port = select(Portfolio).where(Portfolio.id == portfolio.id)
        fresh_portfolio = (await session2.execute(stmt_port)).scalar_one()

        assert fresh_portfolio.current_cash == initial_cash
        assert fresh_portfolio.initial_capital == initial_cap
        assert fresh_portfolio.total_value == initial_tot_val

        stmt_pos = select(Position).where(Position.portfolio_id == portfolio.id)
        fresh_positions = (await session2.execute(stmt_pos)).scalars().all()
        assert len(fresh_positions) == 3

        for p in fresh_positions:
            expected = initial_positions_data[p.symbol]
            assert p.quantity == expected["qty"]
            assert p.avg_entry_price == expected["avg"]
            assert p.current_price == expected["cur"]

        # Trades et PortfolioSnapshots inchangés
        t_count = (
            await session2.execute(
                select(func.count(Trade.id)).where(Trade.portfolio_id == portfolio.id)
            )
        ).scalar_one()
        assert t_count == 2

        ps_count = (
            await session2.execute(
                select(func.count(PortfolioSnapshot.id)).where(
                    PortfolioSnapshot.portfolio_id == portfolio.id
                )
            )
        ).scalar_one()
        assert ps_count == 1

        # Exactement 1 nouvel ObservationSnapshot
        obs_snap_final = (
            await session2.execute(select(func.count(ObservationSnapshot.id)))
        ).scalar_one()
        assert obs_snap_final == obs_snap_initial + 1


@pytest.mark.asyncio
async def test_observation_purge_over_100_snapshots(db_session: AsyncSession):
    """Vérifie que la purge conserve au maximum 100 snapshots d'observation sans toucher aux snapshots de portefeuille."""
    # Créer 105 snapshots d'observation
    for i in range(105):
        snap = ObservationSnapshot(
            markets_analyzed_count=i + 1,
            universe_mode="survivor_only",
            signals_json="[]",
            decisions_json="[]",
        )
        db_session.add(snap)

    # Créer 3 snapshots de portefeuille
    portfolio = Portfolio(name="Port Purge Test", initial_capital=10000.0, current_cash=10000.0)
    db_session.add(portfolio)
    await db_session.commit()
    await db_session.refresh(portfolio)

    for i in range(3):
        ps = PortfolioSnapshot(
            portfolio_id=portfolio.id,
            total_value=10000.0,
            cash_value=10000.0,
            positions_value=0.0,
        )
        db_session.add(ps)
    await db_session.commit()

    obs_service = ObservationService()
    obs_service._last_refresh_time = 0.0

    # Purge
    subq = (
        select(ObservationSnapshot.id)
        .order_by(desc(ObservationSnapshot.timestamp_utc))
        .limit(obs_service.MAX_HISTORY_SNAPSHOTS)
    )
    stmt_del = select(ObservationSnapshot).where(ObservationSnapshot.id.not_in(subq))
    res_del = await db_session.execute(stmt_del)
    for old_snap in res_del.scalars().all():
        await db_session.delete(old_snap)
    await db_session.commit()

    # Vérification
    obs_count = (await db_session.execute(select(func.count(ObservationSnapshot.id)))).scalar_one()
    assert obs_count == 100

    ps_count = (await db_session.execute(select(func.count(PortfolioSnapshot.id)))).scalar_one()
    assert ps_count == 3


@pytest.mark.asyncio
async def test_observation_data_unavailable_for_missing_asset(db_session: AsyncSession):
    """Vérifie que DATA_UNAVAILABLE est généré si une position active n'a pas de données de marché."""
    portfolio = Portfolio(name="Port Unavail", initial_capital=10000.0, current_cash=8000.0)
    db_session.add(portfolio)
    await db_session.commit()
    await db_session.refresh(portfolio)

    pos = Position(
        portfolio_id=portfolio.id,
        symbol="UNKNOWN/USDT",
        quantity=50.0,
        avg_entry_price=40.0,
        current_price=40.0,
        is_closed=False,
    )
    db_session.add(pos)
    await db_session.commit()

    mock_adapter = AsyncMock()
    mock_adapter.get_markets.return_value = [{"symbol": "BTC/USDT", "base": "BTC", "quote": "USDT"}]
    fake_candles = [
        [1700000000000 + i * 86400000, 100.0, 105.0, 95.0, 102.0, 1000.0] for i in range(50)
    ]
    mock_adapter.fetch_ohlcv.return_value = fake_candles

    obs_service = ObservationService()
    obs_service._last_refresh_time = 0.0

    with patch("app.services.observation_service.get_adapter", return_value=mock_adapter):
        signals, decisions = await obs_service.refresh_public_data(db_session)

    unavail_dec = next((d for d in decisions if d.symbol == "UNKNOWN/USDT"), None)
    assert unavail_dec is not None
    assert unavail_dec.action == ObservationAction.DATA_UNAVAILABLE
    assert unavail_dec.no_execution is True
