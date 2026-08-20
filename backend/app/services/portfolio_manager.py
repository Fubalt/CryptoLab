"""
Gestionnaire de portefeuille virtuel (Paper Trading).

Garanties et règles d'exécution :
- Invariance comptable : Cash + Valeur des positions = Valeur totale.
- Stop-loss évalué sur les prix de clôture réels avec exécution en cas de gap.
- Application stricte des frais configurés (taker/maker) et du slippage directionnel.
- Persistance systématique des trades dans l'audit trail et des snapshots d'historique.
"""

import json
import logging
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.asset import AssetMetrics
from app.models.portfolio import Portfolio, PortfolioSnapshot, Position
from app.models.trade import Trade, TradeSide
from app.schemas.portfolio import (
    PortfolioConfig,
    RebalanceDecision,
    RebalanceResponse,
    TradeResponse,
)
from app.services.order_execution import (
    simulate_buy_order,
    simulate_sell_order,
)
from app.services.strategy import (
    StrategyCandidate,
    select_portfolio_assets,
)

logger = logging.getLogger(__name__)


class PortfolioManager:
    """Moteur de gestion de portefeuille fictif."""

    @staticmethod
    async def get_or_create_default_portfolio(db: AsyncSession) -> Portfolio:
        """Récupère le portefeuille principal ou l'initialise avec 10 000 USDT."""
        stmt = (
            select(Portfolio)
            .options(
                selectinload(Portfolio.positions),
                selectinload(Portfolio.snapshots),
            )
            .where(Portfolio.is_active.is_(True))
            .limit(1)
        )
        portfolio = (await db.execute(stmt)).scalar_one_or_none()

        if portfolio is None:
            default_config = PortfolioConfig()
            portfolio = Portfolio(
                name="Mon Portefeuille",
                initial_capital=10_000.0,
                current_cash=10_000.0,
                is_active=True,
                config=json.dumps(default_config.model_dump()),
            )
            db.add(portfolio)
            await db.flush()

            # Créer le snapshot initial
            snapshot = PortfolioSnapshot(
                portfolio_id=portfolio.id,
                total_value=10_000.0,
                cash_value=10_000.0,
                positions_value=0.0,
                realized_pnl=0.0,
                unrealized_pnl=0.0,
                positions_count=0,
            )
            db.add(snapshot)
            await db.commit()
            await db.refresh(portfolio)

        return portfolio

    @staticmethod
    async def reset_portfolio(
        db: AsyncSession,
        portfolio: Portfolio,
        initial_capital: float = 10_000.0,
    ) -> Portfolio:
        """
        Réinitialise le portefeuille : solde les positions existantes,
        réinitialise le cash et enregistre un snapshot.
        """
        # Charger et fermer toutes les positions ouvertes pour ce portefeuille
        stmt = select(Position).where(
            Position.portfolio_id == portfolio.id, Position.is_closed.is_(False)
        )
        active_positions = (await db.execute(stmt)).scalars().all()
        for pos in active_positions:
            pos.is_closed = True
            pos.closed_at = datetime.now(UTC)

        portfolio.initial_capital = initial_capital
        portfolio.current_cash = initial_capital
        portfolio.updated_at = datetime.now(UTC)

        # Snapshot de réinitialisation
        snapshot = PortfolioSnapshot(
            portfolio_id=portfolio.id,
            total_value=initial_capital,
            cash_value=initial_capital,
            positions_value=0.0,
            realized_pnl=0.0,
            unrealized_pnl=0.0,
            positions_count=0,
        )
        db.add(snapshot)
        await db.commit()
        await db.refresh(portfolio)
        logger.info(f"🔄 Portefeuille #{portfolio.id} réinitialisé avec {initial_capital} USDT")
        return portfolio

    @staticmethod
    async def update_config(
        db: AsyncSession,
        portfolio: Portfolio,
        new_config: PortfolioConfig,
    ) -> Portfolio:
        """Met à jour les paramètres de gestion du portefeuille."""
        portfolio.config = json.dumps(new_config.model_dump())
        portfolio.updated_at = datetime.now(UTC)
        await db.commit()
        await db.refresh(portfolio)
        return portfolio

    @staticmethod
    async def rebalance(
        db: AsyncSession,
        portfolio: Portfolio,
        candidates_metrics: list[AssetMetrics],
        current_prices: dict[str, float],
        correlation_pairs: dict[tuple[str, str], float] | None = None,
    ) -> RebalanceResponse:
        """
        Exécute le cycle complet de sélection et rééquilibrage du portefeuille.
        """
        config_dict = portfolio.get_config()
        config = PortfolioConfig(**config_dict) if config_dict else PortfolioConfig()
        fee_pct = config.active_fee_pct

        executed_trades: list[Trade] = []
        decisions: list[RebalanceDecision] = []

        # 1. Évaluation et exécution du Stop-Loss sur les positions actives existantes
        active_positions_map = {pos.symbol: pos for pos in portfolio.positions if not pos.is_closed}

        # Mise à jour des cours actuels sur les positions
        for sym, pos in active_positions_map.items():
            if sym in current_prices:
                pos.current_price = current_prices[sym]

        total_value_before = portfolio.total_value
        cash_before = portfolio.current_cash

        # Vérification Stop-Loss
        for sym, pos in list(active_positions_map.items()):
            cur_price = current_prices.get(sym, pos.avg_entry_price)
            pnl_pct = (cur_price - pos.avg_entry_price) / pos.avg_entry_price

            if pnl_pct <= -config.stop_loss_pct:
                logger.warning(f"🛑 Déclenchement Stop-Loss sur {sym} (P&L: {pnl_pct * 100:.2f}%)")
                slippage_est = 0.0020
                # Recherche du slippage de l'actif
                for m in candidates_metrics:
                    if m.symbol == sym and m.slippage_est:
                        slippage_est = m.slippage_est
                        break

                order_res = simulate_sell_order(
                    current_position_qty=pos.quantity,
                    symbol=sym,
                    quantity_to_sell=pos.quantity,
                    price_reference=cur_price,
                    slippage_pct=slippage_est,
                    fee_pct=fee_pct,
                    reason="stop_loss",
                    metadata={
                        "trigger_pnl_pct": pnl_pct,
                        "stop_loss_threshold": config.stop_loss_pct,
                    },
                )

                trade = Trade(
                    portfolio_id=portfolio.id,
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
                pos.is_closed = True
                pos.closed_at = datetime.now(UTC)
                del active_positions_map[sym]

        # 2. Préparation des candidats pour la stratégie de sélection
        strategy_candidates = [
            StrategyCandidate(
                symbol=m.symbol,
                score=m.score,
                score_confidence=m.score_confidence,
                is_eligible=m.is_eligible,
                btc_correlation=m.btc_correlation,
                sharpe_30d=m.sharpe_30d,
                sortino_30d=m.sortino_30d,
                volatility_30d=m.volatility_30d,
                avg_volume_usdt=m.avg_volume_usdt,
                slippage_est=m.slippage_est,
                last_price=current_prices.get(m.symbol),
            )
            for m in candidates_metrics
        ]

        selection = select_portfolio_assets(
            candidates=strategy_candidates,
            correlation_pairs=correlation_pairs,
            config=config,
        )

        target_weights = selection.target_weights
        current_portfolio_value = portfolio.total_value

        # 3. Sortie des actifs qui ne font plus partie de la sélection
        for sym, pos in list(active_positions_map.items()):
            if sym not in target_weights or target_weights[sym] == 0:
                cur_price = current_prices.get(sym, pos.avg_entry_price)
                slippage_est = 0.0020
                for m in candidates_metrics:
                    if m.symbol == sym and m.slippage_est:
                        slippage_est = m.slippage_est
                        break

                order_res = simulate_sell_order(
                    current_position_qty=pos.quantity,
                    symbol=sym,
                    quantity_to_sell=pos.quantity,
                    price_reference=cur_price,
                    slippage_pct=slippage_est,
                    fee_pct=fee_pct,
                    reason="exit_unselected",
                )

                trade = Trade(
                    portfolio_id=portfolio.id,
                    symbol=sym,
                    side=TradeSide.SELL,
                    quantity=order_res.quantity,
                    price_reference=order_res.price_reference,
                    price=order_res.execution_price,
                    fees_usdt=order_res.fees_usdt,
                    slippage_usdt=order_res.slippage_usdt,
                    status="simulated",
                    reason="exit_unselected",
                    metadata_json=json.dumps(
                        {"reason": "Sortie: actif non retenu par la stratégie"}
                    ),
                )
                db.add(trade)
                executed_trades.append(trade)

                portfolio.current_cash += order_res.net_cash_impact_usdt
                pos.is_closed = True
                pos.closed_at = datetime.now(UTC)
                del active_positions_map[sym]

        # 4. Ajustements / Achats pour atteindre les poids cibles
        current_portfolio_value = portfolio.total_value

        for sym, target_weight in target_weights.items():
            cur_price = current_prices.get(sym)
            if not cur_price or cur_price <= 0:
                continue

            slippage_est = 0.0020
            score_val = None
            conf_val = None
            for m in candidates_metrics:
                if m.symbol == sym:
                    if m.slippage_est:
                        slippage_est = m.slippage_est
                    score_val = m.score
                    conf_val = m.score_confidence
                    break

            target_val_usdt = current_portfolio_value * target_weight
            existing_pos = active_positions_map.get(sym)
            current_pos_val = (existing_pos.quantity * cur_price) if existing_pos else 0.0
            current_weight_pct = (
                current_pos_val / current_portfolio_value if current_portfolio_value > 0 else 0.0
            )

            diff_val = target_val_usdt - current_pos_val
            drift = abs(current_weight_pct - target_weight)

            # Si la dérive est sous le seuil de tolérance, conserver la position
            if drift < config.rebalance_drift_pct:
                decisions.append(
                    RebalanceDecision(
                        symbol=sym,
                        action="hold",
                        target_weight_pct=target_weight,
                        current_weight_pct=current_weight_pct,
                        target_value_usdt=target_val_usdt,
                        trade_quantity=0.0,
                        estimated_price=cur_price,
                        estimated_fee_usdt=0.0,
                        estimated_slippage_usdt=0.0,
                        reason=f"Poids aligné (dérive {drift * 100:.2f}% < {config.rebalance_drift_pct * 100:.1f}%)",
                        score=score_val,
                        score_confidence=conf_val,
                    )
                )
                continue

            if diff_val > 0:
                # Achat requis
                # Ne pas acheter au-delà du cash disponible
                buy_amount = min(diff_val, portfolio.current_cash / (1.0 + fee_pct))
                if buy_amount > 10.0:  # Seuil minimal d'ordre
                    try:
                        order_res = simulate_buy_order(
                            cash_available=portfolio.current_cash,
                            symbol=sym,
                            target_value_usdt=buy_amount,
                            price_reference=cur_price,
                            slippage_pct=slippage_est,
                            fee_pct=fee_pct,
                            reason="signal_rebalance",
                            metadata={"target_weight": target_weight, "score": score_val},
                        )

                        trade = Trade(
                            portfolio_id=portfolio.id,
                            symbol=sym,
                            side=TradeSide.BUY,
                            quantity=order_res.quantity,
                            price_reference=order_res.price_reference,
                            price=order_res.execution_price,
                            fees_usdt=order_res.fees_usdt,
                            slippage_usdt=order_res.slippage_usdt,
                            status="simulated",
                            reason="signal_rebalance",
                            metadata_json=json.dumps(order_res.metadata or {}),
                        )
                        db.add(trade)
                        executed_trades.append(trade)

                        portfolio.current_cash += order_res.net_cash_impact_usdt

                        if existing_pos:
                            # Calcul du nouveau prix moyen d'entrée pondéré
                            new_qty = existing_pos.quantity + order_res.quantity
                            existing_pos.avg_entry_price = (
                                existing_pos.quantity * existing_pos.avg_entry_price
                                + order_res.quantity * order_res.execution_price
                            ) / new_qty
                            existing_pos.quantity = new_qty
                            existing_pos.current_price = cur_price
                        else:
                            new_pos = Position(
                                portfolio_id=portfolio.id,
                                symbol=sym,
                                quantity=order_res.quantity,
                                avg_entry_price=order_res.execution_price,
                                current_price=cur_price,
                                is_closed=False,
                            )
                            db.add(new_pos)
                            active_positions_map[sym] = new_pos

                        decisions.append(
                            RebalanceDecision(
                                symbol=sym,
                                action="buy",
                                target_weight_pct=target_weight,
                                current_weight_pct=current_weight_pct,
                                target_value_usdt=target_val_usdt,
                                trade_quantity=order_res.quantity,
                                estimated_price=order_res.execution_price,
                                estimated_fee_usdt=order_res.fees_usdt,
                                estimated_slippage_usdt=order_res.slippage_usdt,
                                reason=f"Achat pour atteindre l'allocation cible de {target_weight * 100:.1f}%",
                                score=score_val,
                                score_confidence=conf_val,
                            )
                        )
                    except Exception as e:
                        logger.error(f"Échec de l'ordre d'achat simulé sur {sym}: {e}")

            elif diff_val < 0 and existing_pos:
                # Réduction / Vente partielle
                sell_val = abs(diff_val)
                qty_to_sell = min(sell_val / cur_price, existing_pos.quantity)

                if qty_to_sell > 0 and (qty_to_sell * cur_price) > 10.0:
                    try:
                        order_res = simulate_sell_order(
                            current_position_qty=existing_pos.quantity,
                            symbol=sym,
                            quantity_to_sell=qty_to_sell,
                            price_reference=cur_price,
                            slippage_pct=slippage_est,
                            fee_pct=fee_pct,
                            reason="rebalance_trim",
                            metadata={"target_weight": target_weight},
                        )

                        trade = Trade(
                            portfolio_id=portfolio.id,
                            symbol=sym,
                            side=TradeSide.SELL,
                            quantity=order_res.quantity,
                            price_reference=order_res.price_reference,
                            price=order_res.execution_price,
                            fees_usdt=order_res.fees_usdt,
                            slippage_usdt=order_res.slippage_usdt,
                            status="simulated",
                            reason="rebalance_trim",
                            metadata_json=json.dumps(order_res.metadata or {}),
                        )
                        db.add(trade)
                        executed_trades.append(trade)

                        portfolio.current_cash += order_res.net_cash_impact_usdt
                        existing_pos.quantity -= order_res.quantity
                        if existing_pos.quantity <= 1e-7:
                            existing_pos.is_closed = True
                            existing_pos.closed_at = datetime.now(UTC)

                        decisions.append(
                            RebalanceDecision(
                                symbol=sym,
                                action="sell",
                                target_weight_pct=target_weight,
                                current_weight_pct=current_weight_pct,
                                target_value_usdt=target_val_usdt,
                                trade_quantity=order_res.quantity,
                                estimated_price=order_res.execution_price,
                                estimated_fee_usdt=order_res.fees_usdt,
                                estimated_slippage_usdt=order_res.slippage_usdt,
                                reason=f"Allègement partiel pour revenir à {target_weight * 100:.1f}%",
                                score=score_val,
                                score_confidence=conf_val,
                            )
                        )
                    except Exception as e:
                        logger.error(f"Échec de l'ordre de vente simulé sur {sym}: {e}")

        # Ajouter les décisions d'exclusion issues de la stratégie
        for d in selection.decisions:
            if d.get("action") == "exclude":
                decisions.append(
                    RebalanceDecision(
                        symbol=d["symbol"],
                        action="exclude",
                        target_weight_pct=0.0,
                        current_weight_pct=0.0,
                        target_value_usdt=0.0,
                        trade_quantity=0.0,
                        estimated_price=0.0,
                        estimated_fee_usdt=0.0,
                        estimated_slippage_usdt=0.0,
                        reason=d["reason"],
                        score=d.get("score"),
                        score_confidence=d.get("score_confidence"),
                    )
                )

        # 5. Création systématique du snapshot de portefeuille
        await db.flush()
        await db.refresh(portfolio)

        portfolio.updated_at = datetime.now(UTC)
        total_value_after = portfolio.total_value
        positions_val_after = portfolio.positions_value
        active_pos_count = len([p for p in portfolio.positions if not p.is_closed])

        snapshot = PortfolioSnapshot(
            portfolio_id=portfolio.id,
            total_value=total_value_after,
            cash_value=portfolio.current_cash,
            positions_value=positions_val_after,
            realized_pnl=portfolio.total_pnl,
            unrealized_pnl=sum(p.unrealized_pnl for p in portfolio.positions if not p.is_closed),
            positions_count=active_pos_count,
        )
        db.add(snapshot)

        await db.commit()
        await db.refresh(portfolio)

        # Formatage des trades exécutés pour la réponse
        trade_responses = [
            TradeResponse(
                id=t.id,
                portfolio_id=t.portfolio_id,
                symbol=t.symbol,
                side=t.side,
                quantity=t.quantity,
                price_reference=t.price_reference,
                price=t.price,
                fees_usdt=t.fees_usdt,
                slippage_usdt=t.slippage_usdt,
                gross_amount_usdt=t.gross_amount_usdt,
                net_cash_impact_usdt=t.net_cash_impact_usdt,
                status=t.status,
                reason=t.reason,
                metadata=json.loads(t.metadata_json) if t.metadata_json else None,
                executed_at=t.executed_at,
            )
            for t in executed_trades
        ]

        summary = (
            f"Rééquilibrage exécuté : {len(executed_trades)} ordres passés. "
            f"Positions actives : {active_pos_count}. "
            f"Valeur totale : {total_value_after:.2f} USDT (Cash: {portfolio.current_cash:.2f} USDT)."
        )

        return RebalanceResponse(
            portfolio_id=portfolio.id,
            executed_at=datetime.now(UTC),
            total_value_before=total_value_before,
            total_value_after=total_value_after,
            cash_before=cash_before,
            cash_after=portfolio.current_cash,
            trades_executed=trade_responses,
            decisions=decisions,
            summary=summary,
        )
