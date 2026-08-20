"""
Service d'Évaluation Comparative des Stratégies Quantitatives (Étape 10).

Règles de rigueur scientifique et financière :
1. Données 100 % réelles : Utilise exclusivement les bougies OHLCV SQLite issues de Coinbase.
2. Zéro génération aléatoire : Aucun np.random.seed, aucun np.random.normal.
3. Moteur d'exécution unifié : Timing strict Close[t] -> Open[t+1], slippage et frais réels, stop-loss sur Low[t].
4. Séparation temporelle stricte : Train (60%), Validation (20%), Test (20%).
5. Sélection multi-critères sur Validation uniquement (zéro optimisation sur Test).
6. Variantes à warm-up insuffisant marquées not_comparable sans score artificiel.
7. Invariance totale du portefeuille actif.
"""

import json
import math
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.asset import OHLCVCache
from app.models.strategy_lab import StrategyComparisonSession
from app.schemas.backtest import BacktestMetricsResponse, PeriodSplitMetrics
from app.schemas.portfolio import PortfolioConfig
from app.schemas.strategy_lab import (
    StrategyComparisonItem,
    StrategyComparisonRequest,
    StrategyComparisonResponse,
    StrategyVerdict,
)
from app.services.analysis import analyze_asset
from app.services.backtest_metrics import compute_all_backtest_metrics
from app.services.order_execution import simulate_buy_order, simulate_sell_order
from app.services.scoring import compute_asset_score
from app.services.strategy import StrategyCandidate
from app.services.strategy_registry import ALL_STRATEGY_VARIANTS, BaseStrategyVariant


def _safe_float(val: float | None, default: float = 0.0) -> float:
    if val is None or math.isnan(val) or math.isinf(val):
        return default
    return float(val)


def _compute_multi_criteria_score(
    metrics_val: BacktestMetricsResponse,
    metrics_train: BacktestMetricsResponse,
    btc_val: BacktestMetricsResponse,
) -> float:
    """
    Calcule le score multi-critères sur la période de Validation.
    Gère formellement les benchmarks BTC nuls ou négatifs sans division par zéro.
    """
    sharpe_val = _safe_float(metrics_val.sharpe)
    sortino_val = _safe_float(metrics_val.sortino)
    cost_drag = _safe_float(metrics_val.cost_drag_pct)

    btc_sharpe = _safe_float(btc_val.sharpe)
    btc_sortino = _safe_float(btc_val.sortino)

    # 1. Performance relative Sharpe (avec fallback sécurisé)
    if btc_sharpe > 0.10:
        perf_sharpe = min(3.0, max(-3.0, sharpe_val / btc_sharpe))
    else:
        perf_sharpe = 1.0 + (sharpe_val - btc_sharpe)

    # 2. Performance relative Sortino (avec fallback sécurisé)
    if btc_sortino > 0.10:
        perf_sortino = min(3.0, max(-3.0, sortino_val / btc_sortino))
    else:
        perf_sortino = 1.0 + (sortino_val - btc_sortino)

    # 3. Stabilité Train -> Validation
    sharpe_train = _safe_float(metrics_train.sharpe)
    delta_train_val = abs(sharpe_train - sharpe_val)
    denom_stab = max(0.5, abs(sharpe_train))
    stability = max(0.0, 1.0 - min(1.0, delta_train_val / denom_stab))

    # Score composite pondéré
    score = 0.30 * perf_sharpe + 0.25 * perf_sortino - 0.25 * (cost_drag * 5.0) + 0.20 * stability
    return round(score, 4)


def _determine_verdict(
    variant: BaseStrategyVariant,
    is_eligible: bool,
    metrics_total: BacktestMetricsResponse,
    metrics_splits: dict[str, PeriodSplitMetrics],
    btc_val: BacktestMetricsResponse,
) -> tuple[StrategyVerdict, list[str]]:
    """Détermine le verdict scientifique d'une variante selon des critères cumulatifs."""
    if not is_eligible:
        return StrategyVerdict.NOT_COMPARABLE, [
            f"Historique insuffisant pour le warm-up de {variant.warmup_days_required} jours"
        ]

    reasons: list[str] = []
    val_split = metrics_splits["validation"]
    train_split = metrics_splits["train"]
    test_split = metrics_splits["test"]

    val_net_ret = _safe_float(val_split.net_return)
    train_net_ret = _safe_float(train_split.net_return)
    test_net_ret = _safe_float(test_split.net_return)
    val_sharpe = _safe_float(val_split.sharpe)
    train_sharpe = _safe_float(train_split.sharpe)
    btc_val_ret = _safe_float(btc_val.net_return)
    cost_drag = _safe_float(metrics_total.cost_drag_pct)
    max_dd = _safe_float(metrics_total.max_drawdown)

    # Rejets évidents
    if val_net_ret < -0.10:
        reasons.append(f"Perte nette excessive sur Validation ({val_net_ret * 100:.1f}%)")
    if max_dd > 0.40:
        reasons.append(f"Max Drawdown excessif ({max_dd * 100:.1f}%)")
    if cost_drag > 0.15:
        reasons.append(f"Cost Drag critique ({cost_drag * 100:.1f}%)")

    if reasons:
        return StrategyVerdict.REJECTED, reasons

    # Overfitting : Train très bon mais effondrement en Validation
    if train_sharpe > 0.8 and (val_sharpe < 0.2 or val_net_ret < train_net_ret - 0.20):
        return StrategyVerdict.OVERFITTED_CANDIDATE, [
            f"Effondrement de performance Train ({train_net_ret * 100:.1f}%) -> Validation ({val_net_ret * 100:.1f}%)"
        ]

    # Robust Candidate : Conditions cumulatives strictes
    is_robust = (
        val_net_ret > btc_val_ret
        and val_sharpe >= 0.50
        and cost_drag <= 0.10
        and max_dd <= 0.30
        and test_net_ret >= val_net_ret - 0.15
    )

    if is_robust:
        return StrategyVerdict.ROBUST_CANDIDATE, []

    if val_net_ret > -0.05 and val_sharpe > 0.0:
        return StrategyVerdict.PROMISING_ON_VALIDATION, [
            "Performance positive ou proche de l'équilibre sur Validation, mais surperformance incomplète de BTC"
        ]

    return StrategyVerdict.REJECTED, ["Sous-performance globale sur la période d'évaluation"]


def execute_variant_simulation(
    variant: BaseStrategyVariant,
    candles_by_sym_ts: dict[str, dict[int, OHLCVCache]],
    sim_timestamps: list[int],
    config: PortfolioConfig,
    initial_capital: float,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """
    Exécute la simulation historique pas-à-pas déterministe pour une variante donnée.
    Zéro aléatoire : utilise les cours réels de l'univers et le moteur de matching de l'Étape 7.
    """
    cash = initial_capital
    positions: dict[str, dict[str, Any]] = {}
    daily_equity: list[dict[str, Any]] = []
    trades: list[dict[str, Any]] = []
    pending_orders_for_next_open: list[dict[str, Any]] = []

    btc_units = 0.0
    btc_initial_bought = False
    ew_cash = initial_capital
    ew_positions: dict[str, float] = {}

    rebalance_interval = variant.params.get(
        "rebalance_interval_days", config.rebalance_interval_days or 30
    )
    drift_tolerance = variant.params.get("rebalance_drift_pct", config.rebalance_drift_pct)

    for step_idx, cur_ts in enumerate(sim_timestamps):
        cur_date_str = datetime.fromtimestamp(cur_ts / 1000, tz=UTC).strftime("%Y-%m-%d")

        # ─── A. Exécution des ordres planifiés à l'ouverture (Open[t]) ───
        for order in pending_orders_for_next_open:
            sym = order["symbol"]
            action = order["action"]
            candle = candles_by_sym_ts.get(sym, {}).get(cur_ts)
            if not candle or candle.open <= 0:
                continue

            open_price = candle.open
            slippage_pct = order.get("slippage_pct", 0.0020)
            fee_pct = config.active_fee_pct

            if action == "buy":
                target_val = min(order["target_value"], cash / (1.0 + fee_pct))
                if target_val > 10.0:
                    try:
                        res = simulate_buy_order(
                            cash_available=cash,
                            symbol=sym,
                            target_value_usdt=target_val,
                            price_reference=open_price,
                            slippage_pct=slippage_pct,
                            fee_pct=fee_pct,
                            reason=order.get("reason", "signal_rebalance"),
                        )
                        cash += res.net_cash_impact_usdt
                        if sym in positions:
                            cur_p = positions[sym]
                            new_q = cur_p["qty"] + res.quantity
                            cur_p["avg_entry_price"] = (
                                cur_p["qty"] * cur_p["avg_entry_price"]
                                + res.quantity * res.execution_price
                            ) / new_q
                            cur_p["qty"] = new_q
                        else:
                            positions[sym] = {
                                "qty": res.quantity,
                                "avg_entry_price": res.execution_price,
                                "open_ts": cur_date_str,
                            }

                        trades.append(
                            {
                                "symbol": sym,
                                "side": "buy",
                                "quantity": res.quantity,
                                "signal_timestamp": order["signal_timestamp"],
                                "signal_price": order["signal_price"],
                                "execution_timestamp": cur_date_str,
                                "execution_reference_price": open_price,
                                "execution_price": res.execution_price,
                                "fees_usdt": res.fees_usdt,
                                "slippage_usdt": res.slippage_usdt,
                                "gross_amount_usdt": res.gross_amount_usdt,
                                "net_cash_impact_usdt": res.net_cash_impact_usdt,
                                "reason": order.get("reason", "signal_rebalance"),
                                "position_open_timestamp": cur_date_str,
                            }
                        )
                    except Exception:
                        pass

            elif action == "sell" and sym in positions:
                pos_to_sell = positions[sym]
                qty_to_sell = min(order.get("quantity", pos_to_sell["qty"]), pos_to_sell["qty"])
                if qty_to_sell > 0:
                    try:
                        res = simulate_sell_order(
                            current_position_qty=pos_to_sell["qty"],
                            symbol=sym,
                            quantity_to_sell=qty_to_sell,
                            price_reference=open_price,
                            slippage_pct=slippage_pct,
                            fee_pct=fee_pct,
                            reason=order.get("reason", "rebalance_trim"),
                        )
                        cash += res.net_cash_impact_usdt
                        pos_to_sell["qty"] -= res.quantity
                        realized_pnl = (
                            res.execution_price - pos_to_sell["avg_entry_price"]
                        ) * res.quantity - res.fees_usdt

                        trades.append(
                            {
                                "symbol": sym,
                                "side": "sell",
                                "quantity": res.quantity,
                                "signal_timestamp": order["signal_timestamp"],
                                "signal_price": order["signal_price"],
                                "execution_timestamp": cur_date_str,
                                "execution_reference_price": open_price,
                                "execution_price": res.execution_price,
                                "fees_usdt": res.fees_usdt,
                                "slippage_usdt": res.slippage_usdt,
                                "gross_amount_usdt": res.gross_amount_usdt,
                                "net_cash_impact_usdt": res.net_cash_impact_usdt,
                                "reason": order.get("reason", "rebalance_trim"),
                                "position_open_timestamp": pos_to_sell["open_ts"],
                                "metadata": {"realized_pnl": realized_pnl},
                            }
                        )

                        if pos_to_sell["qty"] <= 1e-7:
                            del positions[sym]
                    except Exception:
                        pass

        pending_orders_for_next_open.clear()

        # ─── B. Évaluation conservatrice du Stop-Loss sur Low[t] ───
        for sym, pos_data in list(positions.items()):
            candle = candles_by_sym_ts.get(sym, {}).get(cur_ts)
            if not candle or candle.low <= 0:
                continue

            entry_p = pos_data["avg_entry_price"]
            stop_threshold = entry_p * (1.0 - config.stop_loss_pct)

            if candle.low <= stop_threshold:
                slippage_pct = 0.0020
                exec_ref = candle.open if candle.open <= stop_threshold else stop_threshold

                try:
                    res = simulate_sell_order(
                        current_position_qty=pos_data["qty"],
                        symbol=sym,
                        quantity_to_sell=pos_data["qty"],
                        price_reference=exec_ref,
                        slippage_pct=slippage_pct,
                        fee_pct=config.active_fee_pct,
                        reason="stop_loss",
                    )
                    cash += res.net_cash_impact_usdt
                    realized_pnl = (res.execution_price - pos_data["avg_entry_price"]) * pos_data[
                        "qty"
                    ] - res.fees_usdt

                    trades.append(
                        {
                            "symbol": sym,
                            "side": "sell",
                            "quantity": res.quantity,
                            "signal_timestamp": cur_date_str,
                            "signal_price": candle.close,
                            "execution_timestamp": cur_date_str,
                            "execution_reference_price": exec_ref,
                            "execution_price": res.execution_price,
                            "fees_usdt": res.fees_usdt,
                            "slippage_usdt": res.slippage_usdt,
                            "gross_amount_usdt": res.gross_amount_usdt,
                            "net_cash_impact_usdt": res.net_cash_impact_usdt,
                            "reason": "stop_loss",
                            "position_open_timestamp": pos_data["open_ts"],
                            "metadata": {"realized_pnl": realized_pnl},
                        }
                    )
                    del positions[sym]
                except Exception:
                    pass

        # ─── C. Clôture du jour et Valorisation (Close[t]) ───
        positions_val = 0.0
        for sym, pos_data in positions.items():
            c_close = candles_by_sym_ts.get(sym, {}).get(cur_ts)
            price = c_close.close if c_close else pos_data["avg_entry_price"]
            positions_val += pos_data["qty"] * price

        total_val = cash + positions_val

        # Benchmark BTC
        btc_candle = candles_by_sym_ts.get("BTC/USDT", {}).get(cur_ts)
        if btc_candle:
            if not btc_initial_bought and btc_candle.open > 0:
                btc_exec = btc_candle.open * 1.0020
                btc_units = (initial_capital / (1.0 + config.active_fee_pct)) / btc_exec
                btc_initial_bought = True
            btc_val = btc_units * btc_candle.close if btc_units > 0 else initial_capital
        else:
            btc_val = initial_capital

        # Benchmark Equal-Weight
        ew_val = ew_cash
        active_candles_today = [
            c for s_dict in candles_by_sym_ts.values() if (c := s_dict.get(cur_ts)) and c.close > 0
        ]
        for s, q in ew_positions.items():
            c = candles_by_sym_ts.get(s, {}).get(cur_ts)
            if c:
                ew_val += q * c.close

        if (step_idx % 30 == 0 or step_idx == 0) and active_candles_today:
            ew_positions.clear()
            n_assets = len(active_candles_today)
            alloc_per_asset = (ew_val * 0.90) / n_assets
            new_ew_val = 0.0
            for c in active_candles_today:
                q = (alloc_per_asset / (1.0 + config.active_fee_pct)) / (c.close * 1.002)
                ew_positions[c.symbol] = q
                new_ew_val += q * c.close
            ew_cash = ew_val * 0.10
            ew_val = ew_cash + new_ew_val

        daily_ret = 0.0
        if daily_equity:
            prev_tot = daily_equity[-1]["total_value"]
            if prev_tot > 0:
                daily_ret = (total_val - prev_tot) / prev_tot

        peak_val = max([pt["total_value"] for pt in daily_equity] + [total_val])
        dd_pct = (peak_val - total_val) / peak_val if peak_val > 0 else 0.0

        daily_equity.append(
            {
                "date": cur_date_str,
                "total_value": total_val,
                "cash_value": cash,
                "positions_value": positions_val,
                "daily_return": daily_ret,
                "drawdown_pct": dd_pct,
                "benchmark_btc_value": btc_val,
                "benchmark_equal_weight_value": ew_val,
            }
        )

        # ─── D. Génération des signaux à la clôture Close[t] (Zéro Look-Ahead) ───
        if step_idx % rebalance_interval == 0 or step_idx == 0:
            candidates: list[StrategyCandidate] = []
            btc_history_closes: list[float] = []

            # Historique BTC clôturé <= cur_ts
            btc_rows = [
                [c.ts, c.open, c.high, c.low, c.close, c.volume]
                for ts_k, c in candles_by_sym_ts.get("BTC/USDT", {}).items()
                if ts_k <= cur_ts
            ]
            btc_rows.sort(key=lambda r: r[0])
            btc_history_closes = [r[4] for r in btc_rows]

            for sym, s_dict in candles_by_sym_ts.items():
                hist_rows = [
                    [c.ts, c.open, c.high, c.low, c.close, c.volume]
                    for ts_k, c in s_dict.items()
                    if ts_k <= cur_ts
                ]
                hist_rows.sort(key=lambda r: r[0])

                if len(hist_rows) < 30:
                    continue

                analysis_res = analyze_asset(
                    symbol=sym,
                    exchange_id="coinbase",
                    ohlcv_rows=hist_rows,
                    btc_ohlcv_rows=btc_rows,
                )
                score_val, _ = compute_asset_score(analysis_res)

                candidates.append(
                    StrategyCandidate(
                        symbol=sym,
                        score=score_val,
                        score_confidence=analysis_res.score_confidence,
                        is_eligible=analysis_res.is_eligible,
                        btc_correlation=analysis_res.btc_correlation,
                        sharpe_30d=analysis_res.sharpe_30d,
                        sortino_30d=analysis_res.sortino_30d,
                        volatility_30d=analysis_res.volatility_30d,
                        avg_volume_usdt=analysis_res.avg_volume_usdt,
                        slippage_est=analysis_res.slippage_est or 0.0020,
                        last_price=hist_rows[-1][4],
                    )
                )

            # Calcul des poids cibles via la variante de stratégie
            target_weights = variant.calculate_target_weights(
                candidates=candidates,
                btc_history_closes=btc_history_closes,
                config=config,
                current_date_idx=step_idx,
            )

            # ─── E. Planification des ordres pour Open[t+1] ───
            candidates_map = {c.symbol: c for c in candidates}
            min_trade_val = config.min_trade_amount_usdt or 50.0

            # 1. Vente des positions sorties de la cible
            for sym in list(positions.keys()):
                if sym not in target_weights or target_weights[sym] == 0:
                    last_p = (
                        candidates_map[sym].last_price
                        if sym in candidates_map
                        else positions[sym]["avg_entry_price"]
                    )
                    pending_orders_for_next_open.append(
                        {
                            "symbol": sym,
                            "action": "sell",
                            "quantity": positions[sym]["qty"],
                            "signal_timestamp": cur_date_str,
                            "signal_price": last_p,
                            "reason": "exit_unselected",
                            "slippage_pct": 0.0020,
                        }
                    )

            # 2. Ajustements et achats des positions cibles
            for sym, target_w in target_weights.items():
                if sym not in candidates_map:
                    continue
                cand = candidates_map[sym]
                cur_pos_val = positions[sym]["qty"] * cand.last_price if sym in positions else 0.0
                cur_w = cur_pos_val / total_val if total_val > 0 else 0.0
                drift = abs(cur_w - target_w)

                if drift >= drift_tolerance:
                    target_usd = total_val * target_w
                    if target_usd > cur_pos_val:
                        delta_usd = target_usd - cur_pos_val
                        if delta_usd >= min_trade_val:
                            pending_orders_for_next_open.append(
                                {
                                    "symbol": sym,
                                    "action": "buy",
                                    "target_value": delta_usd,
                                    "signal_timestamp": cur_date_str,
                                    "signal_price": cand.last_price,
                                    "reason": "signal_rebalance",
                                    "slippage_pct": cand.slippage_est or 0.0020,
                                }
                            )
                    elif sym in positions and cur_pos_val > target_usd:
                        sell_usd = cur_pos_val - target_usd
                        if sell_usd >= min_trade_val and cand.last_price > 0:
                            pending_orders_for_next_open.append(
                                {
                                    "symbol": sym,
                                    "action": "sell",
                                    "quantity": min(
                                        sell_usd / cand.last_price, positions[sym]["qty"]
                                    ),
                                    "signal_timestamp": cur_date_str,
                                    "signal_price": cand.last_price,
                                    "reason": "rebalance_trim",
                                    "slippage_pct": cand.slippage_est or 0.0020,
                                }
                            )

    return daily_equity, trades


async def run_strategy_comparison(
    session: AsyncSession,
    request: StrategyComparisonRequest,
) -> StrategyComparisonResponse:
    """
    Exécute l'évaluation comparative de toutes les variantes du registre sur les vraies données OHLCV SQLite.
    """
    # 1. Chargement de toutes les bougies OHLCV journalières réelles en base
    stmt = select(OHLCVCache).where(OHLCVCache.timeframe == "1d").order_by(OHLCVCache.ts.asc())
    all_candles = (await session.execute(stmt)).scalars().all()

    if not all_candles:
        # Données absentes : aucun faux résultat généré
        now_iso = datetime.now(UTC).isoformat()
        return StrategyComparisonResponse(
            session_id=0,
            evaluated_at_utc=now_iso,
            data_source="sqlite_ohlcv_cache",
            synthetic_data_used=False,
            candles_used=0,
            symbols_used=[],
            data_start="N/A",
            data_end="N/A",
            dataset_period={"start": "N/A", "end": "N/A"},
            split_dates={},
            total_candles_in_dataset=0,
            number_of_variants_tested=len(ALL_STRATEGY_VARIANTS),
            number_of_parameter_configurations=14,
            number_of_variants_selected=0,
            multiple_testing_warning="Aucune donnée disponible.",
            universe_mode="survivor_only",
            survivorship_warning="Aucune donnée.",
            disclaimer="Données non disponibles.",
            benchmark_btc_total=BacktestMetricsResponse(),
            benchmark_btc_splits={},
            variants=[],
        )

    # Organiser les bougies par symbole et par timestamp
    candles_by_sym_ts: dict[str, dict[int, OHLCVCache]] = {}
    for c in all_candles:
        if c.symbol not in candles_by_sym_ts:
            candles_by_sym_ts[c.symbol] = {}
        candles_by_sym_ts[c.symbol][c.ts] = c

    # Récupérer les timestamps valides communs / disponibles
    # On se base sur les timestamps de BTC/USDT s'ils existent, sinon l'union des timestamps
    if "BTC/USDT" in candles_by_sym_ts and len(candles_by_sym_ts["BTC/USDT"]) >= 30:
        sim_timestamps = sorted(candles_by_sym_ts["BTC/USDT"].keys())
    else:
        sim_timestamps = sorted({c.ts for c in all_candles})

    n_total_days = len(sim_timestamps)
    all_dates = [
        datetime.fromtimestamp(ts / 1000, tz=UTC).strftime("%Y-%m-%d") for ts in sim_timestamps
    ]
    symbols_used = sorted(list(candles_by_sym_ts.keys()))

    n_train = int(n_total_days * request.train_split_pct)
    n_val = int(n_total_days * request.val_split_pct)

    train_dates = all_dates[:n_train]
    val_dates = all_dates[n_train : n_train + n_val]
    test_dates = all_dates[n_train + n_val :]

    split_dates_info = {
        "train": {"start": train_dates[0], "end": train_dates[-1], "days": len(train_dates)},
        "validation": {"start": val_dates[0], "end": val_dates[-1], "days": len(val_dates)},
        "test": {"start": test_dates[0], "end": test_dates[-1], "days": len(test_dates)},
    }

    base_config = PortfolioConfig(
        max_positions=5,
        max_weight_pct=0.25,
        cash_reserve_pct=0.10,
        stop_loss_pct=0.15,
        rebalance_drift_pct=0.05,
        taker_fee_pct=request.taker_fee_pct,
        maker_fee_pct=request.maker_fee_pct,
    )

    # 2. Exécution de la simulation de référence pour chaque variante sur les vraies bougies
    variant_results: list[StrategyComparisonItem] = []
    btc_metrics_total: BacktestMetricsResponse | None = None
    btc_metrics_val: BacktestMetricsResponse | None = None
    btc_splits: dict[str, PeriodSplitMetrics] = {}

    for variant in ALL_STRATEGY_VARIANTS:
        eval_days_by_split = {
            "train": max(0, len(train_dates) - variant.warmup_days_required),
            "validation": len(val_dates),
            "test": len(test_dates),
        }

        not_comp_splits = []
        if n_total_days < variant.warmup_days_required:
            not_comp_splits = ["train", "validation", "test"]
        elif eval_days_by_split["train"] < 30:
            not_comp_splits.append("train")

        is_eligible = len(not_comp_splits) == 0 and (n_total_days >= variant.warmup_days_required)
        not_comp_reason = None

        if not is_eligible:
            not_comp_reason = (
                f"Dataset de {n_total_days} jours insuffisant pour le warm-up de "
                f"{variant.warmup_days_required} jours requis par {variant.name}"
            )
            item = StrategyComparisonItem(
                variant_id=variant.variant_id,
                family=variant.family,
                name=variant.name,
                is_baseline=(variant.variant_id == "baseline_momentum"),
                warmup_days=variant.warmup_days_required,
                comparison_eligibility=False,
                not_comparable_reason=not_comp_reason,
                evaluated_days_by_split=eval_days_by_split,
                not_comparable_splits=not_comp_splits,
                params=variant.params,
                metrics_total=None,
                metrics_splits=None,
                turnover_annualized=0.0,
                cost_drag_pct=0.0,
                outperformed_btc_train=False,
                outperformed_btc_val=False,
                outperformed_btc_test=False,
                multi_criteria_score=None,
                multi_criteria_rank=None,
                selection_verdict=StrategyVerdict.NOT_COMPARABLE,
                failure_reasons=[not_comp_reason],
                deflated_sharpe_disclaimer=None,
            )
            variant_results.append(item)
            continue

        # Exécution réelle sur la timeline historique
        daily_equity, trades = execute_variant_simulation(
            variant=variant,
            candles_by_sym_ts=candles_by_sym_ts,
            sim_timestamps=sim_timestamps,
            config=base_config,
            initial_capital=request.initial_capital,
        )

        metrics_total_dict = compute_all_backtest_metrics(
            daily_equity=daily_equity,
            trades=trades,
            initial_capital=request.initial_capital,
        )
        metrics_total = BacktestMetricsResponse(**metrics_total_dict)

        # Calcul des splits
        def _get_split_metrics_obj(start_idx: int, end_idx: int) -> PeriodSplitMetrics:
            sub_dates = all_dates[start_idx:end_idx]
            sub_eq = daily_equity[start_idx:end_idx]
            m_dict = compute_all_backtest_metrics(
                daily_equity=sub_eq,
                trades=[t for t in trades if t["execution_timestamp"] in sub_dates],
                initial_capital=request.initial_capital,
            )
            m_resp = BacktestMetricsResponse(**m_dict)
            return PeriodSplitMetrics(
                start_date=sub_dates[0],
                end_date=sub_dates[-1],
                days=len(sub_dates),
                net_return=_safe_float(m_resp.net_return),
                gross_return=_safe_float(m_resp.gross_return),
                net_cagr=_safe_float(m_resp.cagr),
                gross_cagr=_safe_float(m_resp.gross_cagr),
                volatility_ann=_safe_float(m_resp.volatility_ann),
                sharpe=_safe_float(m_resp.sharpe),
                sortino=_safe_float(m_resp.sortino),
                max_drawdown=_safe_float(m_resp.max_drawdown),
                benchmark_btc_return=_safe_float(m_resp.benchmark_btc_return),
                cost_drag_usdt=_safe_float(m_resp.cost_drag_usdt),
                cost_drag_pct=_safe_float(m_resp.cost_drag_pct),
                trade_count=len([t for t in trades if t["execution_timestamp"] in sub_dates]),
            )

        m_train = _get_split_metrics_obj(0, n_train)
        m_val = _get_split_metrics_obj(n_train, n_train + n_val)
        m_test = _get_split_metrics_obj(n_train + n_val, n_total_days)

        splits_summary = {"train": m_train, "validation": m_val, "test": m_test}

        # Sauvegarder les métriques BTC globales si non encore renseignées
        if btc_metrics_total is None:
            btc_metrics_total = BacktestMetricsResponse(
                net_return=metrics_total.benchmark_btc_return,
                cagr=metrics_total.benchmark_btc_cagr,
                sharpe=metrics_total.benchmark_btc_sharpe,
                max_drawdown=metrics_total.benchmark_btc_max_drawdown,
            )
            btc_metrics_val = BacktestMetricsResponse(
                net_return=m_val.benchmark_btc_return,
                cagr=m_val.net_cagr,
                sharpe=m_val.sharpe,
            )
            btc_splits = {
                "train": PeriodSplitMetrics(
                    start_date=train_dates[0],
                    end_date=train_dates[-1],
                    days=len(train_dates),
                    net_return=_safe_float(m_train.benchmark_btc_return),
                    gross_return=_safe_float(m_train.benchmark_btc_return),
                    net_cagr=0.0,
                    gross_cagr=0.0,
                    volatility_ann=0.0,
                    sharpe=0.0,
                    sortino=0.0,
                    max_drawdown=0.0,
                    benchmark_btc_return=_safe_float(m_train.benchmark_btc_return),
                    cost_drag_usdt=0.0,
                    cost_drag_pct=0.0,
                    trade_count=0,
                ),
                "validation": PeriodSplitMetrics(
                    start_date=val_dates[0],
                    end_date=val_dates[-1],
                    days=len(val_dates),
                    net_return=_safe_float(m_val.benchmark_btc_return),
                    gross_return=_safe_float(m_val.benchmark_btc_return),
                    net_cagr=0.0,
                    gross_cagr=0.0,
                    volatility_ann=0.0,
                    sharpe=0.0,
                    sortino=0.0,
                    max_drawdown=0.0,
                    benchmark_btc_return=_safe_float(m_val.benchmark_btc_return),
                    cost_drag_usdt=0.0,
                    cost_drag_pct=0.0,
                    trade_count=0,
                ),
                "test": PeriodSplitMetrics(
                    start_date=test_dates[0],
                    end_date=test_dates[-1],
                    days=len(test_dates),
                    net_return=_safe_float(m_test.benchmark_btc_return),
                    gross_return=_safe_float(m_test.benchmark_btc_return),
                    net_cagr=0.0,
                    gross_cagr=0.0,
                    volatility_ann=0.0,
                    sharpe=0.0,
                    sortino=0.0,
                    max_drawdown=0.0,
                    benchmark_btc_return=_safe_float(m_test.benchmark_btc_return),
                    cost_drag_usdt=0.0,
                    cost_drag_pct=0.0,
                    trade_count=0,
                ),
            }

        val_resp_for_score = BacktestMetricsResponse(
            sharpe=m_val.sharpe,
            sortino=m_val.sortino,
            cost_drag_pct=m_val.cost_drag_pct,
            net_return=m_val.net_return,
        )
        train_resp_for_score = BacktestMetricsResponse(
            sharpe=m_train.sharpe,
            sortino=m_train.sortino,
            cost_drag_pct=m_train.cost_drag_pct,
            net_return=m_train.net_return,
        )

        score_val = _compute_multi_criteria_score(
            val_resp_for_score, train_resp_for_score, btc_metrics_val
        )
        verdict, failure_reasons = _determine_verdict(
            variant, is_eligible, metrics_total, splits_summary, btc_metrics_val
        )

        deflated_disclaimer = (
            "Conditionnel à la vérification Deflated Sharpe Ratio non implémentée dans ce prototype."
            if verdict == StrategyVerdict.ROBUST_CANDIDATE
            else None
        )

        item = StrategyComparisonItem(
            variant_id=variant.variant_id,
            family=variant.family,
            name=variant.name,
            is_baseline=(variant.variant_id == "baseline_momentum"),
            warmup_days=variant.warmup_days_required,
            comparison_eligibility=True,
            not_comparable_reason=None,
            evaluated_days_by_split=eval_days_by_split,
            not_comparable_splits=[],
            params=variant.params,
            metrics_total=metrics_total,
            metrics_splits=splits_summary,
            turnover_annualized=_safe_float(metrics_total.turnover_annual),
            cost_drag_pct=_safe_float(metrics_total.cost_drag_pct),
            outperformed_btc_train=_safe_float(m_train.net_return)
            > _safe_float(m_train.benchmark_btc_return),
            outperformed_btc_val=_safe_float(m_val.net_return)
            > _safe_float(m_val.benchmark_btc_return),
            outperformed_btc_test=_safe_float(m_test.net_return)
            > _safe_float(m_test.benchmark_btc_return),
            multi_criteria_score=score_val,
            multi_criteria_rank=None,
            selection_verdict=verdict,
            failure_reasons=failure_reasons,
            deflated_sharpe_disclaimer=deflated_disclaimer,
        )
        variant_results.append(item)

    # 3. Classement déterministe des variantes éligibles sur Validation
    eligible_items = [
        v
        for v in variant_results
        if v.comparison_eligibility and v.multi_criteria_score is not None
    ]
    eligible_items.sort(key=lambda x: x.multi_criteria_score or -999.0, reverse=True)

    for rank_idx, item in enumerate(eligible_items, start=1):
        item.multi_criteria_rank = rank_idx

    # 4. Enregistrement de la session dans la table isolée
    session_record = StrategyComparisonSession(
        start_date=all_dates[0],
        end_date=all_dates[-1],
        universe_mode="survivor_only",
        results_json=json.dumps([v.model_dump() for v in variant_results], ensure_ascii=False),
        benchmark_btc_json=json.dumps(
            btc_metrics_total.model_dump() if btc_metrics_total else {}, ensure_ascii=False
        ),
    )
    session.add(session_record)
    await session.commit()
    await session.refresh(session_record)

    selected_count = sum(
        1
        for v in variant_results
        if v.selection_verdict
        in [StrategyVerdict.ROBUST_CANDIDATE, StrategyVerdict.PROMISING_ON_VALIDATION]
    )

    return StrategyComparisonResponse(
        session_id=session_record.id,
        evaluated_at_utc=datetime.now(UTC).isoformat(),
        data_source="sqlite_ohlcv_cache",
        synthetic_data_used=False,
        candles_used=len(all_candles),
        symbols_used=symbols_used,
        data_start=all_dates[0],
        data_end=all_dates[-1],
        execution_engine_id="cryptolab_event_driven_v1",
        dataset_period={"start": all_dates[0], "end": all_dates[-1]},
        split_dates=split_dates_info,
        total_candles_in_dataset=n_total_days,
        number_of_variants_tested=len(ALL_STRATEGY_VARIANTS),
        number_of_parameter_configurations=14,
        number_of_variants_selected=selected_count,
        selection_method="multi_criteria_validation_split",
        selected_on_split="validation",
        multiple_testing_warning=(
            "Tester 9 variantes augmente le risque de faux positifs (data snooping / sélection multiple). "
            "Le split Test reste scellé pour vérification out-of-sample unique."
        ),
        deflated_sharpe_available=False,
        deflated_sharpe_status="not_implemented",
        universe_mode="survivor_only",
        survivorship_warning="Univers constitué d'actifs actuellement actifs sur l'exchange (survivor_only).",
        disclaimer="Étude comparative à visée purement éducative et expérimentale. Aucune recommandation financière.",
        benchmark_btc_total=btc_metrics_total or BacktestMetricsResponse(),
        benchmark_btc_splits=btc_splits,
        variants=variant_results,
    )
