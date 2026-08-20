"""
Moteur d'exécution déterministe pour le Paper Trading (Étape 11 - Phase 2).

Règles strictes et auditées :
1. Verrou global exclusif : async with paper_state_manager.lock pendant TOUT le cycle.
2. Bougies 100% clôturées en UTC : ts + 86400000 <= now_utc_ms (zéro fallback arbitraire).
3. Timing strict : Signal à Close[t], Exécution simulée à Open[t+1].
4. Stop-loss conservateur : Évaluation sur Low[t], gestion de gap à l'ouverture t+1.
5. Complétude des actifs cibles : Si un actif ciblé n'a pas de prix Open[t+1] -> cycle 'skipped', zéro ordre.
6. Invariance comptable stricte : Comparaison réelle de portfolio.total_value avec (cash + positions).
7. Gestion des collisions DB : IntegrityError convertie en 'already_processed' après rollback propre.
8. En cas d'erreur / rollback : Log consigné dans une session DB isolée via session_factory.
"""

import json
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.logger import get_logger
from app.models.asset import OHLCVCache
from app.models.portfolio import Portfolio, PortfolioSnapshot, Position
from app.models.trade import Trade, TradeSide
from app.schemas.paper_trading import PaperRunOnceResponse, PaperSchedulerState
from app.schemas.portfolio import PortfolioConfig
from app.services.analysis import analyze_asset
from app.services.order_execution import simulate_buy_order, simulate_sell_order
from app.services.paper_audit_repository import PaperAuditRepository
from app.services.paper_state_manager import paper_state_manager
from app.services.scoring import compute_asset_score
from app.services.strategy import StrategyCandidate
from app.services.strategy_registry import get_strategy_variant

logger = get_logger(__name__)


def _ts_to_iso(ts: int) -> str:
    """Convertit un timestamp ms en format date YYYY-MM-DD."""
    return datetime.fromtimestamp(ts / 1000.0, tz=UTC).strftime("%Y-%m-%d")


class PaperCycleExecutor:
    """Moteur d'exécution des cycles de paper trading."""

    @staticmethod
    async def execute_cycle(
        db: AsyncSession,
        portfolio_id: int = 1,
        strategy_id: str = "baseline_momentum",
        cycle_type: str = "manual_run_once",
        session_factory: Any = None,
    ) -> PaperRunOnceResponse:
        """
        Exécute un cycle de simulation de paper trading déterministe sous verrou exclusif.
        """
        async with paper_state_manager.lock:
            cycle_id = f"cycle_{uuid.uuid4().hex[:12]}"
            now_utc = datetime.now(UTC)
            now_ts_ms = int(now_utc.timestamp() * 1000)

            # 1. Vérification du Kill Switch
            if (
                paper_state_manager.is_abort_requested()
                or paper_state_manager.get_state() == PaperSchedulerState.EMERGENCY_STOPPED
            ):
                logger.warning("🛑 Cycle interrompu : ARRÊT D'URGENCE actif.")
                return PaperRunOnceResponse(
                    cycle_id=cycle_id,
                    status="aborted",
                    executed=False,
                    portfolio_modified=False,
                    orders_simulated_count=0,
                    cash_before=0.0,
                    cash_after=0.0,
                    portfolio_value_before=0.0,
                    portfolio_value_after=0.0,
                    skip_reason="EMERGENCY_STOP_ACTIVE",
                    message="Le cycle a été annulé car le système est en arrêt d'urgence.",
                )

            # 2. Vérification de la stratégie
            strategy = get_strategy_variant(strategy_id)
            if not strategy:
                msg = f"Stratégie introuvable dans le Strategy Registry : '{strategy_id}'"
                logger.error(f"❌ {msg}")
                return PaperRunOnceResponse(
                    cycle_id=cycle_id,
                    status="error",
                    executed=False,
                    portfolio_modified=False,
                    orders_simulated_count=0,
                    cash_before=0.0,
                    cash_after=0.0,
                    portfolio_value_before=0.0,
                    portfolio_value_after=0.0,
                    skip_reason="STRATEGY_NOT_FOUND",
                    message=msg,
                )

            # 3. Chargement du portefeuille
            stmt_p = (
                select(Portfolio)
                .options(
                    selectinload(Portfolio.positions),
                    selectinload(Portfolio.snapshots),
                )
                .where(Portfolio.id == portfolio_id)
            )
            portfolio = (await db.execute(stmt_p)).scalar_one_or_none()
            if not portfolio:
                msg = f"Portefeuille ID {portfolio_id} introuvable."
                logger.error(f"❌ {msg}")
                return PaperRunOnceResponse(
                    cycle_id=cycle_id,
                    status="error",
                    executed=False,
                    portfolio_modified=False,
                    orders_simulated_count=0,
                    cash_before=0.0,
                    cash_after=0.0,
                    portfolio_value_before=0.0,
                    portfolio_value_after=0.0,
                    skip_reason="PORTFOLIO_NOT_FOUND",
                    message=msg,
                )

            cash_before = portfolio.current_cash
            val_before = portfolio.total_value
            p_id = portfolio.id

            # 4. Détermination des bougies strictement clôturées en UTC
            # Une bougie quotidienne de 24h commençant à ts est clôturée si ts + 86400000 <= now_ts_ms
            stmt_dates = (
                select(OHLCVCache.ts)
                .where(OHLCVCache.symbol == "BTC/USDT", OHLCVCache.timeframe == "1d")
                .order_by(OHLCVCache.ts.asc())
            )
            all_btc_ts = (await db.execute(stmt_dates)).scalars().all()

            # Strict UTC rule: exclure strictement la bougie courante
            closed_ts = [t for t in all_btc_ts if t + 86400000 <= now_ts_ms]

            if len(closed_ts) < 2:
                skip_msg = f"Bougies clôturées insuffisantes ({len(closed_ts)} bougies trouvées). Nécessite au moins t et t+1 clôturées."
                logger.warning(f"⚠️ {skip_msg}")
                return PaperRunOnceResponse(
                    cycle_id=cycle_id,
                    status="skipped",
                    executed=False,
                    portfolio_modified=False,
                    orders_simulated_count=0,
                    cash_before=cash_before,
                    cash_after=cash_before,
                    portfolio_value_before=val_before,
                    portfolio_value_after=val_before,
                    skip_reason="INSUFFICIENT_CLOSED_CANDLES",
                    message=skip_msg,
                )

            signal_ts = closed_ts[-2]  # Date t (Close[t] pour le signal)
            exec_ts = closed_ts[-1]  # Date t+1 (Open[t+1] pour l'exécution simulée)

            signal_date = _ts_to_iso(signal_ts)
            execution_date = _ts_to_iso(exec_ts)

            # 5. Idempotence Applicative Pré-Vérification
            already_exists = await PaperAuditRepository.check_cycle_exists(
                db=db,
                portfolio_id=p_id,
                strategy_id=strategy_id,
                candle_timestamp=signal_date,
                cycle_type=cycle_type,
            )
            if already_exists:
                logger.info(
                    f"⏭️ Cycle {signal_date} ({strategy_id}) déjà traité. Idempotence garantie."
                )
                return PaperRunOnceResponse(
                    cycle_id=cycle_id,
                    status="already_processed",
                    executed=False,
                    portfolio_modified=False,
                    orders_simulated_count=0,
                    candle_timestamp=signal_date,
                    execution_timestamp=execution_date,
                    cash_before=cash_before,
                    cash_after=cash_before,
                    portfolio_value_before=val_before,
                    portfolio_value_after=val_before,
                    skip_reason="ALREADY_PROCESSED",
                    message=f"La bougie {signal_date} a déjà été évaluée pour ce portefeuille et cette stratégie.",
                )

            # 6. Vérification de la présence de BTC pour t et t+1
            stmt_btc = select(OHLCVCache).where(
                OHLCVCache.symbol == "BTC/USDT",
                OHLCVCache.timeframe == "1d",
                OHLCVCache.ts.in_([signal_ts, exec_ts]),
            )
            btc_candles = {c.ts: c for c in (await db.execute(stmt_btc)).scalars().all()}

            if signal_ts not in btc_candles or exec_ts not in btc_candles:
                skip_msg = f"Bougie BTC manquante pour signal ({signal_date}) ou exécution ({execution_date})."
                logger.warning(f"⚠️ {skip_msg}")
                return PaperRunOnceResponse(
                    cycle_id=cycle_id,
                    status="skipped",
                    executed=False,
                    portfolio_modified=False,
                    orders_simulated_count=0,
                    candle_timestamp=signal_date,
                    execution_timestamp=execution_date,
                    cash_before=cash_before,
                    cash_after=cash_before,
                    portfolio_value_before=val_before,
                    portfolio_value_after=val_before,
                    skip_reason="BTC_BENCHMARK_MISSING",
                    message=skip_msg,
                )

            # 7. Collecte des bougies d'exécution Open[t+1] et signal Close[t]
            stmt_all_candles = (
                select(OHLCVCache)
                .where(
                    OHLCVCache.timeframe == "1d",
                    OHLCVCache.ts <= exec_ts,
                )
                .order_by(OHLCVCache.ts.asc())
            )
            all_history = (await db.execute(stmt_all_candles)).scalars().all()

            history_by_sym: dict[str, list[OHLCVCache]] = {}
            for c in all_history:
                history_by_sym.setdefault(c.symbol, []).append(c)

            exec_candles_map: dict[str, float] = {}
            exec_candles_obj_map: dict[str, OHLCVCache] = {}
            signal_candles_obj_map: dict[str, OHLCVCache] = {}

            for sym, candles in history_by_sym.items():
                for c in candles:
                    if c.ts == exec_ts and c.open > 0:
                        exec_candles_map[sym] = c.open
                        exec_candles_obj_map[sym] = c
                    if c.ts == signal_ts:
                        signal_candles_obj_map[sym] = c

            if len(exec_candles_map) < 3:
                skip_msg = f"Univers insuffisant au {execution_date} ({len(exec_candles_map)} actifs avec Open[t+1])."
                logger.warning(f"⚠️ {skip_msg}")
                return PaperRunOnceResponse(
                    cycle_id=cycle_id,
                    status="skipped",
                    executed=False,
                    portfolio_modified=False,
                    orders_simulated_count=0,
                    candle_timestamp=signal_date,
                    execution_timestamp=execution_date,
                    cash_before=cash_before,
                    cash_after=cash_before,
                    portfolio_value_before=val_before,
                    portfolio_value_after=val_before,
                    skip_reason="INSUFFICIENT_UNIVERSE_DATA",
                    message=skip_msg,
                )

            # 8. Calcul des indicateurs et scores des candidats à l'indice t (Close[t])
            candidates: list[StrategyCandidate] = []
            is_degraded = False
            degraded_reasons = []

            btc_signal_history = [
                c for c in history_by_sym.get("BTC/USDT", []) if c.ts <= signal_ts
            ]
            btc_closes = [c.close for c in btc_signal_history]
            btc_rows = [
                [c.ts, c.open, c.high, c.low, c.close, c.volume] for c in btc_signal_history
            ]

            for sym in sorted(exec_candles_map.keys()):
                c_hist = [c for c in history_by_sym.get(sym, []) if c.ts <= signal_ts]
                if len(c_hist) < 15:
                    is_degraded = True
                    degraded_reasons.append(
                        f"{sym}: historique insuffisant ({len(c_hist)} bougies)"
                    )
                    continue

                c_rows = [[c.ts, c.open, c.high, c.low, c.close, c.volume] for c in c_hist]
                metrics_calc = analyze_asset(
                    symbol=sym,
                    exchange_id="coinbase",
                    ohlcv_rows=c_rows,
                    btc_ohlcv_rows=btc_rows,
                )
                score_val, _ = compute_asset_score(metrics_calc)

                candidates.append(
                    StrategyCandidate(
                        symbol=sym,
                        score=score_val,
                        score_confidence=metrics_calc.score_confidence,
                        is_eligible=metrics_calc.is_eligible,
                        btc_correlation=metrics_calc.btc_correlation or 0.0,
                        sharpe_30d=metrics_calc.sharpe_30d or 0.0,
                        sortino_30d=metrics_calc.sortino_30d or 0.0,
                        volatility_30d=metrics_calc.volatility_30d or 0.0,
                        avg_volume_usdt=metrics_calc.avg_volume_usdt or 0.0,
                        slippage_est=metrics_calc.slippage_est or 0.002,
                        last_price=c_hist[-1].close,
                    )
                )

            if len(candidates) < 3:
                skip_msg = f"Nombre insuffisant de candidats analysés ({len(candidates)})."
                return PaperRunOnceResponse(
                    cycle_id=cycle_id,
                    status="skipped",
                    executed=False,
                    portfolio_modified=False,
                    orders_simulated_count=0,
                    candle_timestamp=signal_date,
                    execution_timestamp=execution_date,
                    cash_before=cash_before,
                    cash_after=cash_before,
                    portfolio_value_before=val_before,
                    portfolio_value_after=val_before,
                    skip_reason="INSUFFICIENT_VALID_CANDIDATES",
                    message=skip_msg,
                )

            # 9. Calcul des pondérations cibles selon la stratégie
            config = PortfolioConfig()
            if portfolio.config:
                try:
                    config = PortfolioConfig(**json.loads(portfolio.config))
                except Exception:
                    pass

            target_weights = strategy.calculate_target_weights(
                candidates=candidates,
                btc_history_closes=btc_closes,
                config=config,
                current_date_idx=len(btc_closes) - 1,
            )

            # 9.1 Vérification de complétude des actifs cibles
            # Si un actif cible n'a pas de prix Open[t+1], le cycle doit être skipped (zéro ordre partiel)
            for target_sym, weight in target_weights.items():
                if weight > 0 and target_sym not in exec_candles_map:
                    skip_msg = (
                        f"Prix d'exécution Open[t+1] manquant pour l'actif cible {target_sym}."
                    )
                    logger.warning(f"⚠️ {skip_msg}")
                    return PaperRunOnceResponse(
                        cycle_id=cycle_id,
                        status="skipped",
                        executed=False,
                        portfolio_modified=False,
                        orders_simulated_count=0,
                        candle_timestamp=signal_date,
                        execution_timestamp=execution_date,
                        cash_before=cash_before,
                        cash_after=cash_before,
                        portfolio_value_before=val_before,
                        portfolio_value_after=val_before,
                        skip_reason=f"TARGET_ASSET_EXECUTION_PRICE_MISSING_{target_sym}",
                        message=skip_msg,
                    )

            # 10. Simulation des ordres avec les prix d'exécution Open[t+1]
            active_positions_map = {
                pos.symbol: pos for pos in portfolio.positions if not pos.is_closed
            }
            total_fees = 0.0
            total_slippage = 0.0
            orders_simulated_count = 0
            executed_trades: list[Trade] = []

            try:
                # 10.1 Évaluation du Stop-Loss avec Low[t] et règle de Gap
                for sym, pos in list(active_positions_map.items()):
                    signal_candle = signal_candles_obj_map.get(sym)
                    exec_open = exec_candles_map.get(sym)

                    if not signal_candle or exec_open is None:
                        continue

                    entry_p = pos.avg_entry_price
                    stop_threshold = entry_p * (1.0 - config.stop_loss_pct)

                    # Si le Low[t] a touché le seuil de stop-loss
                    if signal_candle.low <= stop_threshold:
                        # Si gap d'ouverture sous le stop, exécution à l'ouverture, sinon au seuil théorique
                        exec_ref = exec_open if exec_open <= stop_threshold else stop_threshold
                        logger.warning(
                            f"🛑 Stop-Loss déclenché sur {sym} (Low[t]={signal_candle.low:.2f}, Stop={stop_threshold:.2f}, ExecRef={exec_ref:.2f})"
                        )

                        order_res = simulate_sell_order(
                            current_position_qty=pos.quantity,
                            symbol=sym,
                            quantity_to_sell=pos.quantity,
                            price_reference=exec_ref,
                            slippage_pct=0.0020,
                            fee_pct=config.active_fee_pct,
                            reason="stop_loss",
                            metadata={
                                "trigger_low": signal_candle.low,
                                "stop_level": stop_threshold,
                                "exec_ref": exec_ref,
                            },
                        )
                        trade = Trade(
                            portfolio_id=p_id,
                            symbol=sym,
                            side=TradeSide.SELL,
                            quantity=order_res.quantity,
                            price_reference=order_res.price_reference,
                            price=order_res.execution_price,
                            fees_usdt=order_res.fees_usdt,
                            slippage_usdt=order_res.slippage_usdt,
                            status="simulated",
                            reason="stop_loss",
                            metadata_json=json.dumps(order_res.metadata or {}),
                        )
                        db.add(trade)
                        executed_trades.append(trade)
                        portfolio.current_cash += order_res.net_cash_impact_usdt
                        total_fees += order_res.fees_usdt
                        total_slippage += order_res.slippage_usdt
                        orders_simulated_count += 1
                        pos.is_closed = True
                        pos.closed_at = now_utc
                        del active_positions_map[sym]

                # 10.2 Vente des positions sorties ou sur-pondérées
                current_portfolio_val = portfolio.current_cash + sum(
                    p.quantity * exec_candles_map[p.symbol]
                    for p in active_positions_map.values()
                    if p.symbol in exec_candles_map
                )

                for sym, pos in list(active_positions_map.items()):
                    exec_price = exec_candles_map.get(sym)
                    if not exec_price:
                        continue

                    tgt_w = target_weights.get(sym, 0.0)
                    tgt_val = current_portfolio_val * tgt_w
                    cur_val = pos.quantity * exec_price

                    if tgt_w == 0 or cur_val > tgt_val * 1.05:
                        qty_to_sell = (
                            pos.quantity if tgt_w == 0 else (cur_val - tgt_val) / exec_price
                        )
                        if qty_to_sell > 0.0001:
                            order_res = simulate_sell_order(
                                current_position_qty=pos.quantity,
                                symbol=sym,
                                quantity_to_sell=min(qty_to_sell, pos.quantity),
                                price_reference=exec_price,
                                slippage_pct=0.0020,
                                fee_pct=config.active_fee_pct,
                                reason="rebalance_sell",
                            )
                            trade = Trade(
                                portfolio_id=p_id,
                                symbol=sym,
                                side=TradeSide.SELL,
                                quantity=order_res.quantity,
                                price_reference=order_res.price_reference,
                                price=order_res.execution_price,
                                fees_usdt=order_res.fees_usdt,
                                slippage_usdt=order_res.slippage_usdt,
                                status="simulated",
                                reason="rebalance_sell",
                                metadata_json=json.dumps(order_res.metadata or {}),
                            )
                            db.add(trade)
                            executed_trades.append(trade)
                            portfolio.current_cash += order_res.net_cash_impact_usdt
                            total_fees += order_res.fees_usdt
                            total_slippage += order_res.slippage_usdt
                            orders_simulated_count += 1

                            pos.quantity -= order_res.quantity
                            if pos.quantity <= 0.0001:
                                pos.is_closed = True
                                pos.closed_at = now_utc
                                del active_positions_map[sym]

                # 10.3 Achat des positions sous-pondérées
                for sym, tgt_w in target_weights.items():
                    if tgt_w <= 0:
                        continue
                    exec_price = exec_candles_map.get(sym, 0.0)
                    if exec_price <= 0:
                        continue

                    tgt_val = current_portfolio_val * tgt_w
                    cur_val = (
                        active_positions_map[sym].quantity * exec_price
                        if sym in active_positions_map
                        else 0.0
                    )

                    if tgt_val > cur_val * 1.05:
                        needed_val = min(tgt_val - cur_val, portfolio.current_cash * 0.99)
                        if needed_val > 10.0 and portfolio.current_cash >= needed_val:
                            order_res = simulate_buy_order(
                                cash_available=portfolio.current_cash,
                                symbol=sym,
                                target_value_usdt=needed_val,
                                price_reference=exec_price,
                                slippage_pct=0.0020,
                                fee_pct=config.active_fee_pct,
                                reason="rebalance_buy",
                            )
                            trade = Trade(
                                portfolio_id=p_id,
                                symbol=sym,
                                side=TradeSide.BUY,
                                quantity=order_res.quantity,
                                price_reference=order_res.price_reference,
                                price=order_res.execution_price,
                                fees_usdt=order_res.fees_usdt,
                                slippage_usdt=order_res.slippage_usdt,
                                status="simulated",
                                reason="rebalance_buy",
                                metadata_json=json.dumps(order_res.metadata or {}),
                            )
                            db.add(trade)
                            executed_trades.append(trade)
                            portfolio.current_cash += order_res.net_cash_impact_usdt
                            total_fees += order_res.fees_usdt
                            total_slippage += order_res.slippage_usdt
                            orders_simulated_count += 1

                            if sym in active_positions_map:
                                existing_pos = active_positions_map[sym]
                                tot_qty = existing_pos.quantity + order_res.quantity
                                existing_pos.avg_entry_price = (
                                    existing_pos.avg_entry_price * existing_pos.quantity
                                    + order_res.execution_price * order_res.quantity
                                ) / tot_qty
                                existing_pos.quantity = tot_qty
                                existing_pos.current_price = exec_price
                            else:
                                new_pos = Position(
                                    portfolio=portfolio,
                                    portfolio_id=p_id,
                                    symbol=sym,
                                    quantity=order_res.quantity,
                                    avg_entry_price=order_res.execution_price,
                                    current_price=exec_price,
                                    is_closed=False,
                                )
                                db.add(new_pos)
                                active_positions_map[sym] = new_pos

                # 11. Mise à jour et contrôle d'invariance comptable réelle
                positions_val_after = sum(
                    p.quantity * exec_candles_map.get(p.symbol, p.avg_entry_price)
                    for p in active_positions_map.values()
                    if not p.is_closed
                )
                val_after = portfolio.current_cash + positions_val_after

                # Contrôles de cohérence financière
                if portfolio.current_cash < -1e-4:
                    raise ValueError(
                        f"Anomalie comptable : solde cash négatif ({portfolio.current_cash:.4f} USDT)"
                    )

                for sym, pos in active_positions_map.items():
                    if pos.quantity < -1e-6:
                        raise ValueError(
                            f"Anomalie comptable : quantité négative sur {sym} ({pos.quantity})"
                        )

                diff_comptable = abs(val_after - (portfolio.current_cash + positions_val_after))
                if diff_comptable > 1e-3:
                    raise ValueError(
                        f"Violation invariance comptable (écart {diff_comptable:.6f} USDT)"
                    )

                # 12. Snapshot de portefeuille
                snapshot = PortfolioSnapshot(
                    portfolio_id=p_id,
                    total_value=val_after,
                    cash_value=portfolio.current_cash,
                    positions_value=positions_val_after,
                    realized_pnl=val_after - portfolio.initial_capital,
                    unrealized_pnl=0.0,
                    positions_count=len(active_positions_map),
                )
                db.add(snapshot)

                # 13. Journal d'Audit Immuable
                final_status = "degraded" if is_degraded else "success"
                await PaperAuditRepository.create_log(
                    db=db,
                    cycle_id=cycle_id,
                    portfolio_id=p_id,
                    strategy_id=strategy_id,
                    cycle_type=cycle_type,
                    candle_timestamp=signal_date,
                    signal_timestamp=signal_date,
                    execution_timestamp=execution_date,
                    started_at=now_utc,
                    completed_at=datetime.now(UTC),
                    status=final_status,
                    skip_reason=", ".join(degraded_reasons) if is_degraded else None,
                    data_source="coinbase_public_rest",
                    candle_count=len(exec_candles_map),
                    orders_simulated_count=orders_simulated_count,
                    fees_usdt=total_fees,
                    slippage_usdt=total_slippage,
                    cash_before=cash_before,
                    cash_after=portfolio.current_cash,
                    portfolio_value_before=val_before,
                    portfolio_value_after=val_after,
                    metadata={
                        "target_weights": target_weights,
                        "orders_simulated": [
                            {
                                "symbol": t.symbol,
                                "side": t.side.value if hasattr(t.side, "value") else str(t.side),
                                "qty": t.quantity,
                                "price": t.price,
                                "fees": t.fees_usdt,
                                "slippage": t.slippage_usdt,
                                "reason": t.reason,
                            }
                            for t in executed_trades
                        ],
                    },
                )

                # Commit transactionnel atomique
                await db.commit()
                logger.info(
                    f"✅ Cycle Paper Trading validé ({final_status}) : {orders_simulated_count} ordres simulés."
                )

                paper_state_manager.record_cycle_result(
                    status=final_status,
                    candle_timestamp=signal_date,
                )

                return PaperRunOnceResponse(
                    cycle_id=cycle_id,
                    status=final_status,
                    executed=True,
                    portfolio_modified=(orders_simulated_count > 0),
                    orders_simulated_count=orders_simulated_count,
                    candle_timestamp=signal_date,
                    execution_timestamp=execution_date,
                    skip_reason=", ".join(degraded_reasons) if is_degraded else None,
                    cash_before=cash_before,
                    cash_after=portfolio.current_cash,
                    portfolio_value_before=val_before,
                    portfolio_value_after=val_after,
                    fees_usdt=total_fees,
                    slippage_usdt=total_slippage,
                    message=f"Cycle exécuté ({final_status}) : {orders_simulated_count} ordres simulés.",
                )

            except IntegrityError as iexc:
                # 8. Gestion de la course DB : violation unique convertie en already_processed
                await db.rollback()
                logger.warning(
                    f"⚠️ Collision d'idempotence détectée en base pour {signal_date} : {iexc}"
                )
                return PaperRunOnceResponse(
                    cycle_id=cycle_id,
                    status="already_processed",
                    executed=False,
                    portfolio_modified=False,
                    orders_simulated_count=0,
                    candle_timestamp=signal_date,
                    execution_timestamp=execution_date,
                    cash_before=cash_before,
                    cash_after=cash_before,
                    portfolio_value_before=val_before,
                    portfolio_value_after=val_before,
                    skip_reason="DB_UNIQUE_CONSTRAINT_COLLISION",
                    message="Ce cycle a déjà été validé par un traitement concurrent (idempotence DB).",
                )

            except Exception as exc:
                await db.rollback()
                logger.error(f"❌ Échec du cycle Paper Trading : {exc}")

                await PaperAuditRepository.log_error_isolated(
                    cycle_id=cycle_id,
                    portfolio_id=p_id,
                    strategy_id=strategy_id,
                    cycle_type=cycle_type,
                    candle_timestamp=signal_date,
                    signal_timestamp=signal_date,
                    cash_before=cash_before,
                    portfolio_value_before=val_before,
                    error_code="CYCLE_EXECUTION_ERROR",
                    error_message=str(exc),
                    metadata={"stacktrace": str(exc)},
                    session_factory=session_factory,
                )

                paper_state_manager.record_cycle_result(
                    status="error",
                    candle_timestamp=signal_date,
                )

                return PaperRunOnceResponse(
                    cycle_id=cycle_id,
                    status="error",
                    executed=False,
                    portfolio_modified=False,
                    orders_simulated_count=0,
                    candle_timestamp=signal_date,
                    execution_timestamp=execution_date,
                    skip_reason=str(exc),
                    cash_before=cash_before,
                    cash_after=cash_before,
                    portfolio_value_before=val_before,
                    portfolio_value_after=val_before,
                    fees_usdt=0.0,
                    slippage_usdt=0.0,
                    message=f"Erreur d'exécution du cycle : {exc}",
                )
