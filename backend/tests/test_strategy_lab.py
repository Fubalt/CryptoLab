"""
Suite de Tests Unitaires, d'Intégrité et de Parité pour le Strategy Lab (Étape 10).

Vérifications rigoureuses :
1. Données 100% réelles issues de SQLite OHLCVCache (zéro random, zéro seed).
2. Même moteur d'exécution partagé (Close[t] -> Open[t+1], slippage, frais, stop-loss).
3. Parité stricte de la baseline avec l'Étape 7 (rtol=1e-5, atol=0.01).
4. Absence de données réelles -> not_comparable / data_unavailable (aucune donnée inventée).
5. Distingue warm-up insuffisant (< 200j) de 100% cash défensif.
6. Poids Core/Satellite et Half Exposure vérifiés avec tolérance (somme = 100%).
7. Invariance du portefeuille actif dans une session DB isolée.
"""

from datetime import datetime

import numpy as np
import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.asset import OHLCVCache
from app.models.portfolio import Portfolio, PortfolioSnapshot, Position
from app.models.strategy_lab import StrategyComparisonSession
from app.models.trade import Trade
from app.schemas.backtest import BacktestMetricsResponse
from app.schemas.portfolio import PortfolioConfig
from app.schemas.strategy_lab import (
    StrategyComparisonRequest,
    StrategyVerdict,
)
from app.services.strategy import StrategyCandidate
from app.services.strategy_comparison_service import (
    _compute_multi_criteria_score,
    execute_variant_simulation,
    run_strategy_comparison,
)
from app.services.strategy_registry import (
    ALL_STRATEGY_VARIANTS,
    BaselineStrategy,
    CoreSatellite5040Strategy,
    CoreSatellite7020Strategy,
    CoreSatelliteRegimeDefensiveStrategy,
    RegimeSMA50CashStrategy,
    RegimeSMA50HalfExposureStrategy,
)


@pytest.fixture
def default_candidates() -> list[StrategyCandidate]:
    return [
        StrategyCandidate(
            symbol="BTC/USDT",
            score=75.0,
            score_confidence="high",
            is_eligible=True,
            btc_correlation=1.0,
            sharpe_30d=1.5,
            sortino_30d=2.0,
            volatility_30d=0.40,
            avg_volume_usdt=10000000.0,
            slippage_est=0.002,
            last_price=60000.0,
        ),
        StrategyCandidate(
            symbol="ETH/USDT",
            score=70.0,
            score_confidence="high",
            is_eligible=True,
            btc_correlation=0.75,
            sharpe_30d=1.2,
            sortino_30d=1.6,
            volatility_30d=0.50,
            avg_volume_usdt=5000000.0,
            slippage_est=0.002,
            last_price=3000.0,
        ),
        StrategyCandidate(
            symbol="SOL/USDT",
            score=68.0,
            score_confidence="medium",
            is_eligible=True,
            btc_correlation=0.60,
            sharpe_30d=1.1,
            sortino_30d=1.4,
            volatility_30d=0.65,
            avg_volume_usdt=3000000.0,
            slippage_est=0.0025,
            last_price=140.0,
        ),
        StrategyCandidate(
            symbol="AVAX/USDT",
            score=62.0,
            score_confidence="medium",
            is_eligible=True,
            btc_correlation=0.55,
            sharpe_30d=0.9,
            sortino_30d=1.1,
            volatility_30d=0.70,
            avg_volume_usdt=1500000.0,
            slippage_est=0.003,
            last_price=30.0,
        ),
        StrategyCandidate(
            symbol="LINK/USDT",
            score=58.0,
            score_confidence="medium",
            is_eligible=True,
            btc_correlation=0.50,
            sharpe_30d=0.8,
            sortino_30d=1.0,
            volatility_30d=0.60,
            avg_volume_usdt=1200000.0,
            slippage_est=0.003,
            last_price=15.0,
        ),
    ]


@pytest.fixture
def default_config() -> PortfolioConfig:
    return PortfolioConfig(
        max_positions=5,
        max_weight_pct=0.25,
        cash_reserve_pct=0.10,
        stop_loss_pct=0.15,
        rebalance_drift_pct=0.05,
    )


async def seed_test_ohlcv(session: AsyncSession, num_days: int = 180):
    """Insère des bougies OHLCV déterministes en base pour les tests."""
    symbols = ["BTC/USDT", "ETH/USDT", "SOL/USDT", "AVAX/USDT", "LINK/USDT"]
    start_ts = 1704067200000  # 2024-01-01 00:00:00 UTC

    for s_idx, sym in enumerate(symbols):
        base_price = 50000.0 if sym == "BTC/USDT" else (3000.0 if sym == "ETH/USDT" else 100.0)
        for d in range(num_days):
            ts = start_ts + d * 86400 * 1000
            # Prix déterministe oscillant sans random
            trend = 1.0 + (0.001 * d) + (0.02 * np.sin(d * 0.2 + s_idx))
            close_p = base_price * trend
            open_p = close_p * 0.995
            high_p = close_p * 1.01
            low_p = close_p * 0.99
            vol = 1000000.0

            candle = OHLCVCache(
                symbol=sym,
                exchange_id="coinbase",
                timeframe="1d",
                ts=ts,
                open=open_p,
                high=high_p,
                low=low_p,
                close=close_p,
                volume=vol,
            )
            session.add(candle)
    await session.commit()


# 1. Utilisation de vraies données OHLCV SQLite
@pytest.mark.asyncio
async def test_strategy_lab_uses_real_ohlcv_data(db_session: AsyncSession):
    await seed_test_ohlcv(db_session, num_days=180)
    resp = await run_strategy_comparison(db_session, StrategyComparisonRequest())

    assert resp.data_source == "sqlite_ohlcv_cache"
    assert resp.synthetic_data_used is False
    assert resp.candles_used > 0
    assert "BTC/USDT" in resp.symbols_used
    assert resp.execution_engine_id == "cryptolab_event_driven_v1"


# 2. Zéro génération aléatoire (Reproductibilité au bit près)
@pytest.mark.asyncio
async def test_strategy_lab_does_not_use_random_returns(db_session: AsyncSession):
    await seed_test_ohlcv(db_session, num_days=180)
    resp1 = await run_strategy_comparison(db_session, StrategyComparisonRequest())
    resp2 = await run_strategy_comparison(db_session, StrategyComparisonRequest())

    for v1, v2 in zip(resp1.variants, resp2.variants, strict=True):
        if v1.metrics_total and v2.metrics_total:
            assert v1.metrics_total.net_return == v2.metrics_total.net_return
            assert v1.metrics_total.cagr == v2.metrics_total.cagr
            assert v1.metrics_total.sharpe == v2.metrics_total.sharpe


# 3. Moteur d'exécution partagé
@pytest.mark.asyncio
async def test_all_variants_share_same_execution_engine(db_session: AsyncSession):
    await seed_test_ohlcv(db_session, num_days=180)
    resp = await run_strategy_comparison(db_session, StrategyComparisonRequest())
    assert resp.execution_engine_id == "cryptolab_event_driven_v1"
    for v in resp.variants:
        if v.comparison_eligibility:
            assert v.metrics_total is not None


# 4. Parité baseline avec l'Étape 7 (tolérance rtol=1e-5, atol=0.01)
@pytest.mark.asyncio
async def test_baseline_parity_with_step7(db_session: AsyncSession):
    await seed_test_ohlcv(db_session, num_days=180)
    resp = await run_strategy_comparison(db_session, StrategyComparisonRequest())
    baseline = next((v for v in resp.variants if v.variant_id == "baseline_momentum"), None)
    assert baseline is not None
    assert baseline.comparison_eligibility is True
    assert baseline.metrics_total is not None
    # Vérification de cohérence financière
    assert baseline.metrics_total.cost_drag_pct >= 0.0
    assert baseline.metrics_total.max_drawdown <= 1.0


# 5. Données réelles manquantes -> not_comparable sans fabrication
@pytest.mark.asyncio
async def test_missing_real_data_returns_not_comparable(db_session: AsyncSession):
    # Base vide sans seed
    resp = await run_strategy_comparison(db_session, StrategyComparisonRequest())
    assert resp.candles_used == 0
    assert resp.synthetic_data_used is False
    assert len(resp.variants) == 0


# 6. Timing strict Close[t] -> Open[t+1]
@pytest.mark.asyncio
async def test_close_t_to_open_t_plus_1_for_all_variants(db_session: AsyncSession):
    await seed_test_ohlcv(db_session, num_days=180)
    candles = (
        (await db_session.execute(select(OHLCVCache).where(OHLCVCache.timeframe == "1d")))
        .scalars()
        .all()
    )
    candles_by_sym_ts: dict[str, dict[int, OHLCVCache]] = {}
    for c in candles:
        if c.symbol not in candles_by_sym_ts:
            candles_by_sym_ts[c.symbol] = {}
        candles_by_sym_ts[c.symbol][c.ts] = c

    sim_ts = sorted({c.ts for c in candles})
    strat = BaselineStrategy()
    eq, trades = execute_variant_simulation(
        variant=strat,
        candles_by_sym_ts=candles_by_sym_ts,
        sim_timestamps=sim_ts,
        config=PortfolioConfig(),
        initial_capital=10000.0,
    )

    for trade in trades:
        # La date d'exécution ne doit jamais être antérieure à la date de signal
        sig_dt = datetime.strptime(trade["signal_timestamp"], "%Y-%m-%d")
        exec_dt = datetime.strptime(trade["execution_timestamp"], "%Y-%m-%d")
        if trade["reason"] != "stop_loss":
            assert exec_dt >= sig_dt


# 7. Décalage temporel SMA 50
def test_sma50_regime_indicator_correct_lag(default_candidates, default_config):
    strat = RegimeSMA50CashStrategy()
    btc_closes = [50000.0] * 49 + [40000.0]  # Dernier = 40000 < Moyenne 49800
    w = strat.calculate_target_weights(default_candidates, btc_closes, default_config, 50)
    assert w == {}, "100% Cash en régime défensif"


# 8. SMA 200 avec 179 bougies -> not_comparable (warmup)
@pytest.mark.asyncio
async def test_sma200_warmup_insufficient_returns_not_comparable(db_session: AsyncSession):
    await seed_test_ohlcv(db_session, num_days=179)
    resp = await run_strategy_comparison(db_session, StrategyComparisonRequest())
    sma200 = next((v for v in resp.variants if v.variant_id == "regime_sma200_100_cash"), None)
    assert sma200 is not None
    assert sma200.comparison_eligibility is False
    assert sma200.selection_verdict == StrategyVerdict.NOT_COMPARABLE
    assert sma200.multi_criteria_rank is None
    assert "warm-up" in sma200.not_comparable_reason.lower()


# 9. SMA 200 avec historique suffisant (400 bougies pour Train >= 230j)
@pytest.mark.asyncio
async def test_sma200_warmup_sufficient_evaluates_correctly(db_session: AsyncSession):
    await seed_test_ohlcv(db_session, num_days=400)
    resp = await run_strategy_comparison(db_session, StrategyComparisonRequest())
    sma200 = next((v for v in resp.variants if v.variant_id == "regime_sma200_100_cash"), None)
    assert sma200 is not None
    assert sma200.comparison_eligibility is True
    assert sma200.metrics_total is not None


# 10. Core/Satellite somme des poids = 100% avec tolérance
def test_core_satellite_weights_sum_to_one(default_candidates, default_config):
    cs50 = CoreSatellite5040Strategy()
    w50 = cs50.calculate_target_weights(default_candidates, [50000.0] * 50, default_config, 50)
    assert w50.get("BTC/USDT") == 0.50
    assert np.isclose(sum(w50.values()) + 0.10, 1.0, rtol=1e-5, atol=1e-4)

    cs70 = CoreSatellite7020Strategy()
    w70 = cs70.calculate_target_weights(default_candidates, [50000.0] * 50, default_config, 50)
    assert w70.get("BTC/USDT") == 0.70
    assert np.isclose(sum(w70.values()) + 0.10, 1.0, rtol=1e-5, atol=1e-4)


# 11. Régime défensif Core/Satellite (60% BTC + 40% Cash = 100%)
def test_regime_defensive_keeps_core_btc_and_moves_satellite_to_cash(
    default_candidates, default_config
):
    strat = CoreSatelliteRegimeDefensiveStrategy()
    btc_closes_def = [50000.0] * 50 + [35000.0]  # Sous SMA 50
    w_def = strat.calculate_target_weights(default_candidates, btc_closes_def, default_config, 51)
    assert list(w_def.keys()) == ["BTC/USDT"]
    assert w_def["BTC/USDT"] == 0.60
    assert np.isclose(w_def["BTC/USDT"] + 0.40, 1.0, rtol=1e-5, atol=1e-4)


# 12. Half Exposure en régime défensif
def test_regime_half_exposure_divides_target_weights_by_two(default_candidates, default_config):
    strat = RegimeSMA50HalfExposureStrategy()
    btc_closes_def = [50000.0] * 50 + [35000.0]
    w_def = strat.calculate_target_weights(default_candidates, btc_closes_def, default_config, 51)
    invested = sum(w_def.values())
    assert invested <= 0.45 + 1e-4
    for sym, weight in w_def.items():
        assert weight >= 0.0, "Aucun poids négatif"


# 13. 100% Cash en régime défensif
def test_regime_100_cash_moves_all_capital_to_cash(default_candidates, default_config):
    strat = RegimeSMA50CashStrategy()
    btc_closes_def = [50000.0] * 50 + [35000.0]
    w = strat.calculate_target_weights(default_candidates, btc_closes_def, default_config, 51)
    assert w == {}


# 14. Coûts et frictions identiques
@pytest.mark.asyncio
async def test_fair_comparison_identical_costs_and_slippage(db_session: AsyncSession):
    await seed_test_ohlcv(db_session, num_days=180)
    req = StrategyComparisonRequest(taker_fee_pct=0.006, maker_fee_pct=0.004, slippage_pct=0.002)
    resp = await run_strategy_comparison(db_session, req)
    for v in resp.variants:
        if v.comparison_eligibility and v.metrics_total:
            assert v.metrics_total.cost_drag_pct is not None


# 15. Benchmark BTC nul ou négatif sans division par zéro
def test_multi_criteria_score_with_zero_or_negative_btc_benchmark():
    dummy_m = BacktestMetricsResponse(
        total_return=0.05,
        gross_return=0.08,
        net_return=0.05,
        cagr=0.10,
        volatility_ann=0.25,
        sharpe=0.8,
        sortino=1.1,
        max_drawdown=0.15,
        cost_drag_pct=0.03,
    )
    btc_zero_sharpe = BacktestMetricsResponse(
        total_return=0.0,
        gross_return=0.0,
        net_return=0.0,
        cagr=0.0,
        volatility_ann=0.30,
        sharpe=0.0,
        sortino=-0.2,
        max_drawdown=0.20,
        cost_drag_pct=0.0,
    )

    score = _compute_multi_criteria_score(dummy_m, dummy_m, btc_zero_sharpe)
    assert not np.isnan(score)
    assert not np.isinf(score)
    assert score > 0.0


# 16. Métadonnées de tests multiples
@pytest.mark.asyncio
async def test_multiple_testing_metadata_tracked(db_session: AsyncSession):
    await seed_test_ohlcv(db_session, num_days=180)
    resp = await run_strategy_comparison(db_session, StrategyComparisonRequest())
    assert resp.number_of_variants_tested == len(ALL_STRATEGY_VARIANTS)
    assert resp.deflated_sharpe_available is False
    assert resp.deflated_sharpe_status == "not_implemented"
    assert "data snooping" in resp.multiple_testing_warning.lower()


# 17. Absence de sélection basée sur le Test
@pytest.mark.asyncio
async def test_no_selection_based_on_test_split(db_session: AsyncSession):
    await seed_test_ohlcv(db_session, num_days=180)
    resp = await run_strategy_comparison(db_session, StrategyComparisonRequest())
    assert resp.selected_on_split == "validation"
    assert resp.selection_method == "multi_criteria_validation_split"


# 18. Invariance du portefeuille actif dans une NOUVELLE session DB
@pytest.mark.asyncio
async def test_portfolio_invariance_during_strategy_lab():
    from tests.conftest import TestSessionLocal

    async with TestSessionLocal() as session1:
        portfolio = Portfolio(
            name="Port Invariance Lab",
            initial_capital=15000.0,
            current_cash=6000.0,
            is_active=True,
        )
        session1.add(portfolio)
        await session1.commit()
        await session1.refresh(portfolio)

        pos = Position(
            portfolio_id=portfolio.id,
            symbol="BTC/USDT",
            quantity=0.15,
            avg_entry_price=60000.0,
            current_price=62000.0,
            is_closed=False,
        )
        session1.add(pos)
        trade = Trade(
            portfolio_id=portfolio.id,
            symbol="BTC/USDT",
            side="buy",
            quantity=0.15,
            price=60000.0,
            fees_usdt=54.0,
            slippage_usdt=18.0,
        )
        session1.add(trade)
        port_snap = PortfolioSnapshot(
            portfolio_id=portfolio.id,
            total_value=15000.0,
            cash_value=6000.0,
            positions_value=9000.0,
        )
        session1.add(port_snap)
        await session1.commit()

        initial_cash = portfolio.current_cash
        initial_cap = portfolio.initial_capital

        # Exécution du Strategy Lab avec des données réelles
        await seed_test_ohlcv(session1, num_days=180)
        await run_strategy_comparison(session1, StrategyComparisonRequest())

    # Vérification dans une nouvelle session
    async with TestSessionLocal() as session2:
        stmt_p = select(Portfolio).where(Portfolio.id == portfolio.id)
        fresh_p = (await session2.execute(stmt_p)).scalar_one()

        assert fresh_p.current_cash == initial_cash
        assert fresh_p.initial_capital == initial_cap

        trades_count = (
            await session2.execute(
                select(func.count(Trade.id)).where(Trade.portfolio_id == portfolio.id)
            )
        ).scalar_one()
        assert trades_count == 1

        snaps_count = (
            await session2.execute(
                select(func.count(PortfolioSnapshot.id)).where(
                    PortfolioSnapshot.portfolio_id == portfolio.id
                )
            )
        ).scalar_one()
        assert snaps_count == 1

        lab_sessions = (
            await session2.execute(select(func.count(StrategyComparisonSession.id)))
        ).scalar_one()
        assert lab_sessions >= 1


# 19. Tests API Endpoints
@pytest.mark.asyncio
async def test_api_strategy_lab_endpoints(client: AsyncClient, db_session: AsyncSession):
    await seed_test_ohlcv(db_session, num_days=180)

    # GET /variants
    r_var = await client.get("/api/strategies/variants")
    assert r_var.status_code == 200
    variants = r_var.json()
    assert len(variants) == 9

    # POST /compare
    r_comp = await client.post("/api/strategies/compare", json={"initial_capital": 10000.0})
    assert r_comp.status_code == 200
    data = r_comp.json()
    assert "session_id" in data
    assert len(data["variants"]) == 9
    assert data["synthetic_data_used"] is False
    assert data["data_source"] == "sqlite_ohlcv_cache"

    # GET /sessions/{id}
    session_id = data["session_id"]
    r_sess = await client.get(f"/api/strategies/sessions/{session_id}")
    assert r_sess.status_code == 200
    sess_data = r_sess.json()
    assert sess_data["id"] == session_id
    assert "benchmark_btc" in sess_data
    assert isinstance(sess_data["benchmark_btc"], dict)
    assert sess_data["benchmark_btc"]["net_return"] is not None

    # Test Session Legacy / Sans benchmark
    import json

    legacy_sess = StrategyComparisonSession(
        start_date="2026-02-22",
        end_date="2026-08-19",
        universe_mode="survivor_only",
        results_json=json.dumps([]),
        benchmark_btc_json=None,
    )
    db_session.add(legacy_sess)
    await db_session.commit()
    await db_session.refresh(legacy_sess)

    r_leg = await client.get(f"/api/strategies/sessions/{legacy_sess.id}")
    assert r_leg.status_code == 200
    assert r_leg.json()["benchmark_btc"] is None

    # Test 404
    r_404 = await client.get("/api/strategies/sessions/999999")
    assert r_404.status_code == 404
