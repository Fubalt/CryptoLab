"""
Tests unitaires des calculs de métriques de backtesting (services/backtest_metrics.py).
"""

import pytest

from app.services.backtest_metrics import (
    calculate_annualized_volatility,
    calculate_beta_and_alpha,
    calculate_cagr,
    calculate_calmar_ratio,
    calculate_daily_returns,
    calculate_max_drawdown_and_duration,
    calculate_sharpe_ratio,
    calculate_sortino_ratio,
    compute_all_backtest_metrics,
)


def test_calculate_daily_returns():
    series = [100.0, 110.0, 99.0, 99.0]
    rets = calculate_daily_returns(series)
    assert len(rets) == 3
    assert pytest.approx(rets[0], abs=1e-4) == 0.10
    assert pytest.approx(rets[1], abs=1e-4) == -0.10
    assert pytest.approx(rets[2], abs=1e-4) == 0.0


def test_calculate_cagr():
    # 100% en 365 jours -> CAGR 100%
    assert pytest.approx(calculate_cagr(1.0, 365), abs=1e-4) == 1.0
    # 0% en 365 jours -> CAGR 0%
    assert pytest.approx(calculate_cagr(0.0, 365), abs=1e-4) == 0.0
    # Perte totale (-100%) -> CAGR -100%
    assert calculate_cagr(-1.0, 365) == -1.0
    # Jours invalides
    assert calculate_cagr(0.5, 0) == -1.0


def test_calculate_annualized_volatility():
    # Rendements constants -> vol = 0
    assert calculate_annualized_volatility([0.01, 0.01, 0.01]) == 0.0
    # Données insuffisantes
    assert calculate_annualized_volatility([0.01]) == 0.0
    # Volatilité positive
    vol = calculate_annualized_volatility([0.02, -0.01, 0.03, -0.02])
    assert vol > 0.0


def test_calculate_max_drawdown_and_duration():
    # Série : 100 -> 120 -> 90 -> 110 -> 130
    # Pic = 120, Creux = 90 -> DD = (120 - 90)/120 = 30/120 = 25%
    series = [100.0, 120.0, 90.0, 110.0, 130.0]
    dd, duration = calculate_max_drawdown_and_duration(series)
    assert pytest.approx(dd, abs=1e-4) == 0.25
    assert duration >= 1

    # Série toujours croissante
    dd_up, dur_up = calculate_max_drawdown_and_duration([100.0, 110.0, 120.0])
    assert dd_up == 0.0
    assert dur_up == 0


def test_ratios_with_zero_volatility_or_drawdown():
    # Volatilité nulle -> Sharpe = 0.0, Sortino = 0.0
    assert calculate_sharpe_ratio(0.15, 0.0) == 0.0
    assert calculate_sortino_ratio(0.15, 0.0) == 0.0
    # Drawdown nul -> Calmar = 0.0
    assert calculate_calmar_ratio(0.15, 0.0) == 0.0


def test_calculate_beta_and_alpha():
    port_rets = [0.01, 0.02, -0.01, 0.03, -0.02, 0.01]
    bench_rets = [0.01, 0.02, -0.01, 0.03, -0.02, 0.01]
    beta, alpha = calculate_beta_and_alpha(port_rets, bench_rets, 0.20, 0.20)
    assert pytest.approx(beta, abs=1e-3) == 1.0
    assert pytest.approx(alpha, abs=1e-3) == 0.0


def test_compute_all_backtest_metrics_comprehensive():
    daily_equity = [
        {
            "date": "2023-01-01",
            "total_value": 10000.0,
            "cash_value": 5000.0,
            "positions_value": 5000.0,
            "daily_return": 0.0,
            "drawdown_pct": 0.0,
            "benchmark_btc_value": 10000.0,
            "benchmark_equal_weight_value": 10000.0,
        },
        {
            "date": "2023-01-02",
            "total_value": 10500.0,
            "cash_value": 5000.0,
            "positions_value": 5500.0,
            "daily_return": 0.05,
            "drawdown_pct": 0.0,
            "benchmark_btc_value": 10200.0,
            "benchmark_equal_weight_value": 10100.0,
        },
        {
            "date": "2023-01-03",
            "total_value": 10200.0,
            "cash_value": 5000.0,
            "positions_value": 5200.0,
            "daily_return": -0.0285,
            "drawdown_pct": 0.0285,
            "benchmark_btc_value": 10100.0,
            "benchmark_equal_weight_value": 10050.0,
        },
    ]
    trades = [
        {
            "symbol": "ETH/USDT",
            "side": "buy",
            "quantity": 2.0,
            "fees_usdt": 6.0,
            "slippage_usdt": 2.0,
            "gross_amount_usdt": 1000.0,
            "net_cash_impact_usdt": -1006.0,
        },
        {
            "symbol": "ETH/USDT",
            "side": "sell",
            "quantity": 2.0,
            "fees_usdt": 6.5,
            "slippage_usdt": 2.2,
            "gross_amount_usdt": 1100.0,
            "net_cash_impact_usdt": 1093.5,
            "metadata": {"realized_pnl": 87.5},
        },
    ]

    metrics = compute_all_backtest_metrics(daily_equity, trades, initial_capital=10000.0)
    assert metrics["total_return"] == pytest.approx(0.02, abs=1e-4)
    assert metrics["trade_count"] == 2
    assert metrics["total_fees_usdt"] == pytest.approx(12.5, abs=1e-4)
    assert metrics["total_slippage_usdt"] == pytest.approx(4.2, abs=1e-4)
    assert metrics["win_rate"] == 1.0
    assert metrics["profit_factor"] == 99.9
    assert metrics["max_drawdown"] > 0.0
