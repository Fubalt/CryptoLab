"""
Calculateur déterministe de métriques de performance et de risque pour le backtesting.

Formules :
- CAGR = (1 + TotalReturn)^(365 / days) - 1
- Volatilité annualisée = std(daily_returns) * sqrt(365)
- Sharpe = CAGR / Volatilité annualisée (Rf = 0.0)
- Sortino = CAGR / (Downside Deviation * sqrt(365))
- Calmar = CAGR / MaxDrawdown
- Win Rate = Trades Gagnants / Total Trades Clôturés
- Profit Factor = Gains Bruts / |Pertes Brutes|
- Alpha et Beta vs Benchmark BTC
"""

import math
from typing import Any


def calculate_daily_returns(equity_series: list[float]) -> list[float]:
    """Calcule la série des rendements journaliers à partir des valeurs quotidiennes."""
    returns: list[float] = []
    for i in range(1, len(equity_series)):
        prev = equity_series[i - 1]
        cur = equity_series[i]
        if prev > 0:
            returns.append((cur - prev) / prev)
        else:
            returns.append(0.0)
    return returns


def calculate_cagr(total_return: float, days: int) -> float:
    """Calcule le taux de croissance annuel composé (CAGR)."""
    if days <= 0 or total_return <= -1.0:
        return -1.0
    # (1 + R)^(365 / days) - 1
    try:
        base = 1.0 + total_return
        if base <= 0:
            return -1.0
        return math.pow(base, 365.0 / days) - 1.0
    except (ValueError, OverflowError):
        return 0.0


def calculate_annualized_volatility(daily_returns: list[float]) -> float:
    """Calcule la volatilité annualisée avec le facteur racine de 365."""
    if len(daily_returns) < 2:
        return 0.0
    mean_ret = sum(daily_returns) / len(daily_returns)
    variance = sum((r - mean_ret) ** 2 for r in daily_returns) / (len(daily_returns) - 1)
    daily_std = math.sqrt(variance)
    return daily_std * math.sqrt(365.0)


def calculate_downside_deviation(daily_returns: list[float], target_return: float = 0.0) -> float:
    """Calcule l'écart-type des rendements négatifs (Downside Deviation)."""
    downside_diffs = [min(0.0, r - target_return) ** 2 for r in daily_returns]
    if not downside_diffs:
        return 0.0
    downside_variance = sum(downside_diffs) / len(downside_diffs)
    return math.sqrt(downside_variance) * math.sqrt(365.0)


def calculate_max_drawdown_and_duration(equity_series: list[float]) -> tuple[float, int]:
    """Calcule le Maximum Drawdown (en valeur positive relative) et sa durée maximale en jours."""
    if not equity_series:
        return 0.0, 0

    peak = equity_series[0]
    max_dd = 0.0
    max_duration = 0
    current_duration = 0

    for val in equity_series:
        if val >= peak:
            peak = val
            current_duration = 0
        else:
            if peak > 0:
                dd = (peak - val) / peak
                if dd > max_dd:
                    max_dd = dd
            current_duration += 1
            if current_duration > max_duration:
                max_duration = current_duration

    return max_dd, max_duration


def calculate_sharpe_ratio(cagr: float, vol_ann: float, rf: float = 0.0) -> float:
    """Ratio de Sharpe annualisé (Rf = 0.0 par défaut)."""
    if vol_ann <= 1e-8:
        return 0.0
    return (cagr - rf) / vol_ann


def calculate_sortino_ratio(cagr: float, downside_dev: float, rf: float = 0.0) -> float:
    """Ratio de Sortino annualisé (pénalise uniquement la volatilité baissière)."""
    if downside_dev <= 1e-8:
        return 0.0
    return (cagr - rf) / downside_dev


def calculate_calmar_ratio(cagr: float, max_drawdown: float) -> float:
    """Ratio de Calmar (CAGR / Max Drawdown)."""
    if max_drawdown <= 1e-8:
        return 0.0
    return cagr / max_drawdown


def calculate_beta_and_alpha(
    portfolio_returns: list[float],
    benchmark_returns: list[float],
    cagr_port: float,
    cagr_bench: float,
    rf: float = 0.0,
) -> tuple[float, float]:
    """Calcule le Bêta et l'Alpha de Jensen par régression linéaire sur les rendements journaliers."""
    n = min(len(portfolio_returns), len(benchmark_returns))
    if n < 5:
        return 1.0, 0.0

    p_rets = portfolio_returns[:n]
    b_rets = benchmark_returns[:n]

    mean_p = sum(p_rets) / n
    mean_b = sum(b_rets) / n

    cov = sum((p_rets[i] - mean_p) * (b_rets[i] - mean_b) for i in range(n)) / (n - 1)
    var_b = sum((b_rets[i] - mean_b) ** 2 for i in range(n)) / (n - 1)

    if var_b <= 1e-8:
        return 1.0, 0.0

    beta = cov / var_b
    alpha = (cagr_port - rf) - beta * (cagr_bench - rf)
    return beta, alpha


def compute_all_backtest_metrics(
    daily_equity: list[dict[str, Any]],
    trades: list[dict[str, Any]],
    initial_capital: float,
) -> dict[str, Any]:
    """
    Calcule l'ensemble des métriques de performance, de risque, d'exécution et de benchmark.
    """
    if not daily_equity:
        return {}

    days_count = len(daily_equity)
    port_values = [pt["total_value"] for pt in daily_equity]
    btc_values = [pt["benchmark_btc_value"] for pt in daily_equity]
    ew_values = [pt["benchmark_equal_weight_value"] for pt in daily_equity]

    final_val = port_values[-1]
    total_return = (final_val - initial_capital) / initial_capital if initial_capital > 0 else 0.0
    cagr = calculate_cagr(total_return, days_count)

    port_daily_rets = calculate_daily_returns(port_values)
    btc_daily_rets = calculate_daily_returns(btc_values)
    ew_daily_rets = calculate_daily_returns(ew_values)

    vol_ann = calculate_annualized_volatility(port_daily_rets)
    downside_dev = calculate_downside_deviation(port_daily_rets)
    max_dd, max_dd_days = calculate_max_drawdown_and_duration(port_values)

    sharpe = calculate_sharpe_ratio(cagr, vol_ann)
    sortino = calculate_sortino_ratio(cagr, downside_dev)
    calmar = calculate_calmar_ratio(cagr, max_dd)

    # Benchmark BTC
    btc_final = btc_values[-1] if btc_values else initial_capital
    btc_ret = (btc_final - initial_capital) / initial_capital if initial_capital > 0 else 0.0
    btc_cagr = calculate_cagr(btc_ret, days_count)
    btc_vol = calculate_annualized_volatility(btc_daily_rets)
    btc_mdd, _ = calculate_max_drawdown_and_duration(btc_values)
    btc_sharpe = calculate_sharpe_ratio(btc_cagr, btc_vol)

    # Benchmark Equal-Weight
    ew_final = ew_values[-1] if ew_values else initial_capital
    ew_ret = (ew_final - initial_capital) / initial_capital if initial_capital > 0 else 0.0
    ew_cagr = calculate_cagr(ew_ret, days_count)
    ew_vol = calculate_annualized_volatility(ew_daily_rets)
    ew_mdd, _ = calculate_max_drawdown_and_duration(ew_values)
    ew_sharpe = calculate_sharpe_ratio(ew_cagr, ew_vol)

    # Alpha / Beta vs BTC
    beta_btc, alpha_btc = calculate_beta_and_alpha(port_daily_rets, btc_daily_rets, cagr, btc_cagr)

    # Statistiques des Trades
    total_fees = sum(t.get("fees_usdt", 0.0) for t in trades)
    total_slippage = sum(t.get("slippage_usdt", 0.0) for t in trades)

    # Calcul Win Rate & Profit Factor sur les ventes / positions clôturées
    sell_trades = [t for t in trades if t.get("side") == "sell"]
    gains: list[float] = []
    losses: list[float] = []

    for st in sell_trades:
        # Estimation du PnL net de la position dans les metadata
        meta = st.get("metadata") or {}
        pos_pnl = meta.get("realized_pnl")
        if pos_pnl is not None:
            if pos_pnl > 0:
                gains.append(pos_pnl)
            else:
                losses.append(abs(pos_pnl))

    win_rate = (len(gains) / len(sell_trades)) if sell_trades else 0.0
    tot_gains = sum(gains)
    tot_losses = sum(losses)
    profit_factor = (tot_gains / tot_losses) if tot_losses > 0 else (99.9 if tot_gains > 0 else 1.0)

    total_traded_volume = sum(t.get("gross_amount_usdt", 0.0) for t in trades)
    avg_portfolio_val = sum(port_values) / len(port_values) if port_values else initial_capital
    annual_turnover = (
        (total_traded_volume / avg_portfolio_val) * (365.0 / max(1, days_count))
        if avg_portfolio_val > 0
        else 0.0
    )

    # Coûts et décomposition Brut vs Net
    total_costs_usdt = total_fees + total_slippage
    cost_drag_pct = total_costs_usdt / initial_capital if initial_capital > 0 else 0.0
    total_fees_pct = total_fees / initial_capital if initial_capital > 0 else 0.0
    total_slippage_pct = total_slippage / initial_capital if initial_capital > 0 else 0.0
    gross_return = total_return + cost_drag_pct
    gross_cagr = calculate_cagr(gross_return, days_count)

    return {
        "total_return": total_return,
        "net_return": total_return,
        "gross_return": gross_return,
        "cagr": cagr,
        "gross_cagr": gross_cagr,
        "cost_drag_usdt": total_costs_usdt,
        "cost_drag_pct": cost_drag_pct,
        "total_fees_pct": total_fees_pct,
        "total_slippage_pct": total_slippage_pct,
        "volatility_ann": vol_ann,
        "sharpe": sharpe,
        "sortino": sortino,
        "calmar": calmar,
        "max_drawdown": max_dd,
        "max_drawdown_duration_days": max_dd_days,
        "win_rate": win_rate,
        "profit_factor": profit_factor,
        "trade_count": len(trades),
        "total_fees_usdt": total_fees,
        "total_slippage_usdt": total_slippage,
        "turnover_annual": annual_turnover,
        "benchmark_btc_return": btc_ret,
        "benchmark_btc_cagr": btc_cagr,
        "benchmark_btc_sharpe": btc_sharpe,
        "benchmark_btc_max_drawdown": btc_mdd,
        "benchmark_equal_weight_return": ew_ret,
        "benchmark_equal_weight_cagr": ew_cagr,
        "benchmark_equal_weight_sharpe": ew_sharpe,
        "benchmark_equal_weight_max_drawdown": ew_mdd,
        "alpha_btc": alpha_btc,
        "beta_btc": beta_btc,
    }
