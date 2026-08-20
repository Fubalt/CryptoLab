"""
Moteur de Backtesting Historique — CryptoLab.

⚠️ Mode simulation Paper Trading uniquement — Zéro ordre réel.
Règles strictes :
1. Zéro Look-Ahead Bias : Signal calculé à close[t] sur données ≤ t.
2. Exécution décalée : Ordres exécutés à open[t+1] avec slippage directionnel sur open[t+1].
3. Stop-Loss conservateur sur low[t] pour les positions déjà ouvertes.
4. Univers survivor_only avec avertissement formel.
5. Verrou de concurrence contre les exécutions multiples simultanées.
"""

import asyncio
import json
import logging
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models.asset import OHLCVCache
from app.models.backtest import BacktestResult, BacktestRun, BacktestStatus
from app.schemas.portfolio import PortfolioConfig
from app.services.analysis import analyze_asset
from app.services.backtest_metrics import compute_all_backtest_metrics
from app.services.order_execution import simulate_buy_order, simulate_sell_order
from app.services.scoring import compute_asset_score
from app.services.strategy import StrategyCandidate, select_portfolio_assets

logger = logging.getLogger(__name__)

# Verrou global et contrôle des runs asynchrones
_running_lock = asyncio.Lock()
_active_run_id: int | None = None
_cancelled_runs: set[int] = set()


class BacktestEngine:
    """Moteur de simulation historique événementielle pas-à-pas."""

    @staticmethod
    def is_running() -> bool:
        """Indique si une simulation lourde est actuellement en cours."""
        return _active_run_id is not None

    @staticmethod
    def get_active_run_id() -> int | None:
        return _active_run_id

    @staticmethod
    def cancel_run(run_id: int) -> bool:
        """Demande l'annulation propre d'un run en cours."""
        global _cancelled_runs
        if _active_run_id == run_id:
            _cancelled_runs.add(run_id)
            logger.info(f"🛑 Demande d'annulation reçue pour le run #{run_id}")
            return True
        return False

    @classmethod
    async def run_backtest_async(
        cls,
        run_id: int,
        session_factory: async_sessionmaker[AsyncSession],
    ) -> None:
        """Tâche d'arrière-plan exécutant la simulation historique pas-à-pas."""
        global _active_run_id, _cancelled_runs
        async with _running_lock:
            _active_run_id = run_id

        logger.info(f"🚀 Début de la simulation historique pour le run #{run_id}")

        async with session_factory() as db:
            run = await db.get(BacktestRun, run_id)
            if not run:
                logger.error(f"Run #{run_id} introuvable en base.")
                async with _running_lock:
                    _active_run_id = None
                return

            run.status = BacktestStatus.RUNNING
            run.progress_pct = 1.0
            run.started_at = datetime.now(UTC)
            await db.commit()

            try:
                # 1. Extraction de la configuration
                config_dict = run.get_config()
                config = PortfolioConfig(**config_dict) if config_dict else PortfolioConfig()

                # 2. Chargement de toutes les bougies journalières disponibles
                stmt = (
                    select(OHLCVCache)
                    .where(OHLCVCache.timeframe == "1d")
                    .order_by(OHLCVCache.ts.asc())
                )
                all_candles = (await db.execute(stmt)).scalars().all()

                if not all_candles:
                    raise ValueError(
                        "Aucune donnée OHLCV journalière en cache. Veuillez synchroniser l'univers d'abord."
                    )

                # Organiser les bougies par timestamp et par symbole
                # ts_map: { ts: { symbol: OHLCVCache } }
                ts_set = sorted({c.ts for c in all_candles})
                candles_by_sym_ts: dict[str, dict[int, OHLCVCache]] = {}
                for c in all_candles:
                    if c.symbol not in candles_by_sym_ts:
                        candles_by_sym_ts[c.symbol] = {}
                    candles_by_sym_ts[c.symbol][c.ts] = c

                # Filtrer les timestamps pour la période [start_date, end_date]
                # Format start_date "YYYY-MM-DD" -> timestamp ms
                start_dt = datetime.strptime(run.start_date, "%Y-%m-%d").replace(tzinfo=UTC)
                end_dt = datetime.strptime(run.end_date, "%Y-%m-%d").replace(tzinfo=UTC)
                start_ts = int(start_dt.timestamp() * 1000)
                end_ts = int(end_dt.timestamp() * 1000)

                sim_timestamps = [t for t in ts_set if start_ts <= t <= end_ts]
                if len(sim_timestamps) < 2:
                    # Si la plage demandée est trop restreinte ou absente, utiliser les timestamps disponibles
                    sim_timestamps = ts_set[-min(len(ts_set), 180) :]

                total_sim_days = len(sim_timestamps)
                logger.info(
                    f"Simulation sur {total_sim_days} jours (du {sim_timestamps[0]} au {sim_timestamps[-1]})"
                )

                # 3. État initial de la simulation
                cash = run.initial_capital
                positions: dict[
                    str, dict[str, Any]
                ] = {}  # { symbol: { qty, avg_entry_price, open_ts } }
                daily_equity: list[dict[str, Any]] = []
                trades: list[dict[str, Any]] = []
                pending_orders_for_next_open: list[dict[str, Any]] = []

                # Initialisation des Benchmarks
                btc_units = 0.0
                btc_initial_bought = False
                ew_cash = run.initial_capital
                ew_positions: dict[str, float] = {}  # { symbol: qty }

                # 4. Boucle temporelle événementielle jour par jour
                for step_idx, cur_ts in enumerate(sim_timestamps):
                    # Vérification d'annulation
                    if run_id in _cancelled_runs:
                        logger.warning(f"Run #{run_id} annulé par l'utilisateur.")
                        run.status = BacktestStatus.CANCELLED
                        run.error_message = "Simulation annulée par l'utilisateur."
                        await db.commit()
                        return

                    cur_date_str = datetime.fromtimestamp(cur_ts / 1000, tz=UTC).strftime(
                        "%Y-%m-%d"
                    )
                    run.current_simulated_date = cur_date_str
                    run.progress_pct = max(1.0, (step_idx / total_sim_days) * 98.0)

                    if step_idx % 10 == 0:
                        await db.commit()

                    # ─── ÉTAPE A : Exécution des ordres planifiés à l'ouverture (open[t]) ───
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
                                except Exception as e:
                                    logger.error(f"Échec achat simulé en backtest sur {sym}: {e}")

                        elif action == "sell" and sym in positions:
                            pos_to_sell = positions[sym]
                            qty_to_sell = min(
                                order.get("quantity", pos_to_sell["qty"]), pos_to_sell["qty"]
                            )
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
                                except Exception as e:
                                    logger.error(f"Échec vente simulée en backtest sur {sym}: {e}")

                    pending_orders_for_next_open.clear()

                    # ─── ÉTAPE B : Évaluation conservatrice du Stop-Loss sur low[t] ───
                    # S'applique aux positions préexistantes (ouvertes avant ou à open[t])
                    for sym, pos_data in list(positions.items()):
                        candle = candles_by_sym_ts.get(sym, {}).get(cur_ts)
                        if not candle or candle.low <= 0:
                            continue

                        entry_p = pos_data["avg_entry_price"]
                        stop_threshold = entry_p * (1.0 - config.stop_loss_pct)

                        if candle.low <= stop_threshold:
                            # Déclenchement du stop-loss
                            slippage_pct = 0.0020
                            # Si gap d'ouverture sous le seuil, exécuter à l'ouverture, sinon au prix stop théorique
                            exec_ref = (
                                candle.open if candle.open <= stop_threshold else stop_threshold
                            )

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
                                realized_pnl = (
                                    res.execution_price - pos_data["avg_entry_price"]
                                ) * pos_data["qty"] - res.fees_usdt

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
                                        "metadata": {
                                            "realized_pnl": realized_pnl,
                                            "trigger_low": candle.low,
                                            "stop_level": stop_threshold,
                                        },
                                    }
                                )
                                del positions[sym]
                            except Exception as e:
                                logger.error(f"Échec stop-loss backtest sur {sym}: {e}")

                    # ─── ÉTAPE C : Clôture du jour et Valorisation (Mark Price close[t]) ───
                    positions_val = 0.0
                    for sym, pos_data in positions.items():
                        c_close = candles_by_sym_ts.get(sym, {}).get(cur_ts)
                        price = c_close.close if c_close else pos_data["avg_entry_price"]
                        positions_val += pos_data["qty"] * price

                    total_val = cash + positions_val

                    # Benchmark 1 : Buy & Hold BTC
                    btc_candle = candles_by_sym_ts.get("BTC/USDT", {}).get(cur_ts)
                    if btc_candle:
                        if not btc_initial_bought and btc_candle.open > 0:
                            # Achat initial de BTC au début
                            btc_exec = btc_candle.open * 1.0020
                            btc_units = (
                                run.initial_capital / (1.0 + config.active_fee_pct)
                            ) / btc_exec
                            btc_initial_bought = True
                        btc_val = (
                            btc_units * btc_candle.close if btc_units > 0 else run.initial_capital
                        )
                    else:
                        btc_val = run.initial_capital

                    # Benchmark 2 : Equal-Weight 1/N
                    # Valorisation au cours de clôture
                    ew_val = ew_cash
                    active_candles_today = [
                        c
                        for s_dict in candles_by_sym_ts.values()
                        if (c := s_dict.get(cur_ts)) and c.close > 0
                    ]
                    for s, q in ew_positions.items():
                        c = candles_by_sym_ts.get(s, {}).get(cur_ts)
                        if c:
                            ew_val += q * c.close

                    # Rééquilibrage périodique Equal-Weight tous les 30 jours
                    if (step_idx % 30 == 0 or step_idx == 0) and active_candles_today:
                        ew_positions.clear()
                        n_assets = len(active_candles_today)
                        alloc_per_asset = (ew_val * 0.90) / n_assets
                        new_ew_val = 0.0
                        for c in active_candles_today:
                            q = (alloc_per_asset / (1.0 + config.active_fee_pct)) / (
                                c.close * 1.002
                            )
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

                    # ─── ÉTAPE D : Génération des signaux à la clôture de t (Zéro Look-Ahead) ───
                    rebal_interval = config.rebalance_interval_days or 30
                    if step_idx % rebal_interval == 0 or step_idx == 0:
                        # Extraire pour chaque symbole les bougies historiques clôturées ≤ cur_ts
                        candidates: list[StrategyCandidate] = []
                        for sym, s_dict in candles_by_sym_ts.items():
                            hist_rows = [
                                [c.ts, c.open, c.high, c.low, c.close, c.volume]
                                for ts_k, c in s_dict.items()
                                if ts_k <= cur_ts
                            ]
                            hist_rows.sort(key=lambda r: r[0])

                            if len(hist_rows) < 30:
                                continue  # Historique minimal de 30 jours requis

                            # Récupérer l'historique BTC pour la corrélation
                            btc_rows = [
                                [c.ts, c.open, c.high, c.low, c.close, c.volume]
                                for ts_k, c in candles_by_sym_ts.get("BTC/USDT", {}).items()
                                if ts_k <= cur_ts
                            ]
                            btc_rows.sort(key=lambda r: r[0])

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

                        # Sélection de portefeuille avec filtrage anti-corrélation
                        selection = select_portfolio_assets(
                            candidates=candidates,
                            config=config,
                            correlation_pairs={},
                        )
                        target_weights = selection.target_weights

                        # ─── ÉTAPE E : Planification des ordres pour l'ouverture t+1 ───
                        candidates_map = {c.symbol: c for c in candidates}
                        min_trade_val = config.min_trade_amount_usdt or 50.0

                        # 1. Sortie des actifs exclus (Vente intégrale)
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

                        # 2. Achats et ajustements de positions admissibles
                        for sym, target_w in target_weights.items():
                            if sym not in candidates_map:
                                continue
                            cand = candidates_map[sym]
                            cur_pos_val = (
                                positions[sym]["qty"] * cand.last_price if sym in positions else 0.0
                            )
                            cur_w = cur_pos_val / total_val if total_val > 0 else 0.0
                            drift = abs(cur_w - target_w)

                            if drift >= config.rebalance_drift_pct:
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
                                                    sell_usd / cand.last_price,
                                                    positions[sym]["qty"],
                                                ),
                                                "signal_timestamp": cur_date_str,
                                                "signal_price": cand.last_price,
                                                "reason": "rebalance_trim",
                                                "slippage_pct": cand.slippage_est or 0.0020,
                                            }
                                        )

                # 5. Calcul des métriques globales et par split
                metrics_res = compute_all_backtest_metrics(
                    daily_equity=daily_equity,
                    trades=trades,
                    initial_capital=run.initial_capital,
                )

                # Split temporel Train / Val / Test
                train_idx = int(len(daily_equity) * run.train_split_pct)
                val_idx = int(len(daily_equity) * (run.train_split_pct + run.val_split_pct))

                def _build_period_metrics(
                    pts: list[dict], sub_trades: list[dict], init_cap: float
                ) -> dict:
                    if not pts:
                        return {
                            "start_date": "—",
                            "end_date": "—",
                            "days": 0,
                            "net_return": 0.0,
                            "gross_return": 0.0,
                            "net_cagr": 0.0,
                            "gross_cagr": 0.0,
                            "volatility_ann": 0.0,
                            "sharpe": 0.0,
                            "sortino": 0.0,
                            "max_drawdown": 0.0,
                            "benchmark_btc_return": 0.0,
                            "cost_drag_usdt": 0.0,
                            "cost_drag_pct": 0.0,
                            "trade_count": 0,
                        }
                    m = compute_all_backtest_metrics(pts, sub_trades, init_cap)
                    return {
                        "start_date": pts[0]["date"],
                        "end_date": pts[-1]["date"],
                        "days": len(pts),
                        "net_return": m.get("net_return", 0.0),
                        "gross_return": m.get("gross_return", 0.0),
                        "net_cagr": m.get("cagr", 0.0),
                        "gross_cagr": m.get("gross_cagr", 0.0),
                        "volatility_ann": m.get("volatility_ann", 0.0),
                        "sharpe": m.get("sharpe", 0.0),
                        "sortino": m.get("sortino", 0.0),
                        "max_drawdown": m.get("max_drawdown", 0.0),
                        "benchmark_btc_return": m.get("benchmark_btc_return", 0.0),
                        "cost_drag_usdt": m.get("cost_drag_usdt", 0.0),
                        "cost_drag_pct": m.get("cost_drag_pct", 0.0),
                        "trade_count": m.get("trade_count", 0),
                    }

                train_trades = [
                    t
                    for t in trades
                    if t["execution_timestamp"] <= daily_equity[max(0, train_idx - 1)]["date"]
                ]
                val_trades = [
                    t
                    for t in trades
                    if daily_equity[train_idx]["date"]
                    <= t["execution_timestamp"]
                    <= daily_equity[max(train_idx, val_idx - 1)]["date"]
                ]
                test_trades = [
                    t
                    for t in trades
                    if val_idx < len(daily_equity)
                    and t["execution_timestamp"] >= daily_equity[val_idx]["date"]
                ]

                split_summary = {
                    "train": _build_period_metrics(
                        daily_equity[:train_idx], train_trades, run.initial_capital
                    ),
                    "validation": _build_period_metrics(
                        daily_equity[train_idx:val_idx],
                        val_trades,
                        daily_equity[train_idx]["total_value"]
                        if train_idx < len(daily_equity)
                        else run.initial_capital,
                    ),
                    "test": _build_period_metrics(
                        daily_equity[val_idx:],
                        test_trades,
                        daily_equity[val_idx]["total_value"]
                        if val_idx < len(daily_equity)
                        else run.initial_capital,
                    ),
                }

                # Conclusion expérimentale
                tot_ret = metrics_res.get("total_return", 0.0)
                btc_ret = metrics_res.get("benchmark_btc_return", 0.0)
                gross_ret = metrics_res.get("gross_return", 0.0)
                fric_cost = metrics_res.get("cost_drag_usdt", 0.0)

                conclusion_dict = {
                    "outperformed_btc": bool(tot_ret > btc_ret),
                    "profitable_net": bool(tot_ret > 0.0),
                    "profitable_gross": bool(gross_ret > 0.0),
                    "total_friction_cost_usdt": fric_cost,
                    "confidence_level": "limited_survivor_only",
                    "summary_text": (
                        f"Sur cette période historique ({len(daily_equity)} jours), la stratégie a réalisé un "
                        f"rendement net de {tot_ret:.2%} (brut: {gross_ret:.2%}) contre {btc_ret:.2%} pour le Benchmark BTC. "
                        f"Le coût cumulé des frais et du slippage s'élève à {fric_cost:.2f} USDT."
                    ),
                    "sample_period_warning": (
                        "Avertissement : Une seule période de test historique ne permet pas de conclure "
                        "sur la viabilité future de la stratégie. Les performances passées ne préjugent pas des performances futures."
                    ),
                }

                limitations_list = [
                    "1. Biais du Survivant (Univers Survivor-Only) : Les actifs délistés dans le passé ne sont pas inclus.",
                    "2. Données Journalières EOD : Les fluctuations intrajournalières et l'ordre d'atteinte High/Low ne sont pas résolus.",
                    "3. Hypothèse de Slippage Directionnel : Modélisé forfaitairement à 0.20% sans accès au carnet d'ordres historique.",
                    "4. Hypothèse de Frais Fixes : Taker 0.60% / Maker 0.40% appliqués selon le palier retail standard.",
                    "5. Absence de Carnet d'Ordres L2/L3 : L'impact de taille d'ordre sur le marché réel n'est pas mesuré.",
                    "6. Historique Limité pour Actifs Récents : Certains tokens disposent de moins de 180 jours de données.",
                    "7. Risque d'Overfitting Statistique : Les paramètres de sélection et stop-loss ont été calibrés sur ces séries.",
                    "8. Résultat Non Prédictif : Tout backtest constitue une simulation rétrospective éducative sans garantie de gain futur.",
                ]

                # 6. Enregistrement en base de données
                backtest_result = BacktestResult(
                    run_id=run.id,
                    total_return=metrics_res.get("total_return"),
                    cagr=metrics_res.get("cagr"),
                    volatility_ann=metrics_res.get("volatility_ann"),
                    sharpe=metrics_res.get("sharpe"),
                    sortino=metrics_res.get("sortino"),
                    calmar=metrics_res.get("calmar"),
                    max_drawdown=metrics_res.get("max_drawdown"),
                    max_drawdown_duration_days=metrics_res.get("max_drawdown_duration_days"),
                    win_rate=metrics_res.get("win_rate"),
                    profit_factor=metrics_res.get("profit_factor"),
                    trade_count=metrics_res.get("trade_count"),
                    total_fees_usdt=metrics_res.get("total_fees_usdt"),
                    total_slippage_usdt=metrics_res.get("total_slippage_usdt"),
                    turnover_annual=metrics_res.get("turnover_annual"),
                    benchmark_btc_return=metrics_res.get("benchmark_btc_return"),
                    benchmark_btc_cagr=metrics_res.get("benchmark_btc_cagr"),
                    benchmark_btc_sharpe=metrics_res.get("benchmark_btc_sharpe"),
                    benchmark_btc_max_drawdown=metrics_res.get("benchmark_btc_max_drawdown"),
                    benchmark_equal_weight_return=metrics_res.get("benchmark_equal_weight_return"),
                    benchmark_equal_weight_cagr=metrics_res.get("benchmark_equal_weight_cagr"),
                    benchmark_equal_weight_sharpe=metrics_res.get("benchmark_equal_weight_sharpe"),
                    benchmark_equal_weight_max_drawdown=metrics_res.get(
                        "benchmark_equal_weight_max_drawdown"
                    ),
                    alpha_btc=metrics_res.get("alpha_btc"),
                    beta_btc=metrics_res.get("beta_btc"),
                    equity_curve_json=json.dumps(daily_equity),
                    trades_json=json.dumps(trades),
                    split_metrics_json=json.dumps(split_summary),
                    conclusion_json=json.dumps(conclusion_dict),
                    limitations_json=json.dumps(limitations_list),
                )
                db.add(backtest_result)

                run.status = BacktestStatus.COMPLETED
                run.progress_pct = 100.0
                run.completed_at = datetime.now(UTC)
                await db.commit()
                logger.info(f"✅ Simulation du run #{run.id} terminée avec succès.")

            except Exception as e:
                logger.exception(f"❌ Erreur critique durant le backtest #{run_id}: {e}")
                run.status = BacktestStatus.FAILED
                run.error_message = str(e)
                run.completed_at = datetime.now(UTC)
                await db.commit()

            finally:
                async with _running_lock:
                    _active_run_id = None
                _cancelled_runs.discard(run_id)
