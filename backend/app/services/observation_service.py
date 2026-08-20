"""
Service d'Observation Pure en Direct (Étape 9).

⚠️ Mode Observation Pure :
- Interroge les flux de données publiques de l'exchange via CCXT (données de marché publiques).
- Calcule les signaux théoriques et les décisions simulées.
- Accès au portefeuille fictif STRICTEMENT en lecture seule (mesure des dérives d'allocation).
- Aucun appel à create_order(), withdraw(), ni aucun moteur d'exécution.
- Aucune écriture dans les tables portfolios, positions, trades ou portfolio_snapshots.
- Enregistrement isolé dans observation_snapshots avec purge bornée à 100 entrées.
- Cooldown serveur (15s) et verrou de concurrence HTTP 409.
"""

import asyncio
import json
import time
from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException
from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.logger import get_logger
from app.models.observation import ObservationSnapshot
from app.models.portfolio import Portfolio, Position
from app.schemas.observation import (
    ObservationAction,
    ObservationDecision,
    ObservationHistoryResponse,
    ObservationSignal,
    ObservationSnapshotItem,
    ObservationStatusResponse,
)
from app.schemas.portfolio import PortfolioConfig
from app.services.analysis import analyze_asset
from app.services.exchange.registry import get_adapter
from app.services.scoring import compute_asset_score
from app.services.strategy import StrategyCandidate, select_portfolio_assets

logger = get_logger(__name__)
settings = get_settings()


class ObservationService:
    """
    Gestionnaire du mode observation en direct sans exécution.
    """

    COOLDOWN_SECONDS: int = 15
    MAX_HISTORY_SNAPSHOTS: int = 100
    REFRESH_TIMEOUT_SECONDS: float = 30.0

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._last_refresh_time: float = 0.0
        self._last_refresh_at_utc: str | None = None
        self._cached_signals: list[ObservationSignal] = []
        self._cached_decisions: list[ObservationDecision] = []
        self._markets_analyzed_count: int = 0

    def get_status(self) -> ObservationStatusResponse:
        """Retourne le statut actuel, l'état du verrou et le cooldown restant."""
        now = time.time()
        elapsed = now - self._last_refresh_time
        retry_after = (
            max(0, int(self.COOLDOWN_SECONDS - elapsed)) if self._last_refresh_time > 0 else 0
        )

        return ObservationStatusResponse(
            mode="OBSERVATION_PURE",
            is_refreshing=self._lock.locked(),
            cooldown_seconds=self.COOLDOWN_SECONDS,
            retry_after_seconds=retry_after,
            last_refresh_at_utc=self._last_refresh_at_utc,
            markets_analyzed_count=self._markets_analyzed_count,
            universe_mode="survivor_only",
            survivorship_warning=(
                "Univers constitué d'actifs actuellement actifs sur l'exchange (survivor_only)."
            ),
            disclaimer=(
                "Ces signaux ne constituent ni un conseil financier ni une recommandation d’achat ou de vente."
            ),
        )

    async def get_latest_signals(self, session: AsyncSession) -> list[ObservationSignal]:
        """Retourne les derniers signaux théoriques (mémoire ou dernier snapshot)."""
        if self._cached_signals:
            return self._cached_signals

        # Repli sur le dernier snapshot en base
        stmt = (
            select(ObservationSnapshot).order_by(desc(ObservationSnapshot.timestamp_utc)).limit(1)
        )
        res = await session.execute(stmt)
        latest = res.scalar_one_or_none()
        if latest:
            signals_data = latest.get_signals()
            self._cached_signals = [ObservationSignal.model_validate(s) for s in signals_data]
            return self._cached_signals
        return []

    async def get_latest_decisions(self, session: AsyncSession) -> list[ObservationDecision]:
        """Retourne les dernières décisions théoriques (mémoire ou dernier snapshot)."""
        if self._cached_decisions:
            return self._cached_decisions

        # Repli sur le dernier snapshot en base
        stmt = (
            select(ObservationSnapshot).order_by(desc(ObservationSnapshot.timestamp_utc)).limit(1)
        )
        res = await session.execute(stmt)
        latest = res.scalar_one_or_none()
        if latest:
            decisions_data = latest.get_decisions()
            self._cached_decisions = [ObservationDecision.model_validate(d) for d in decisions_data]
            return self._cached_decisions
        return []

    async def get_history(
        self, session: AsyncSession, limit: int = 20, offset: int = 0
    ) -> ObservationHistoryResponse:
        """Retourne l'historique paginé des snapshots d'observation."""
        total_stmt = select(func.count(ObservationSnapshot.id))
        total_res = await session.execute(total_stmt)
        total = total_res.scalar_one() or 0

        stmt = (
            select(ObservationSnapshot)
            .order_by(desc(ObservationSnapshot.timestamp_utc))
            .limit(limit)
            .offset(offset)
        )
        res = await session.execute(stmt)
        rows = res.scalars().all()

        items = []
        for r in rows:
            items.append(
                ObservationSnapshotItem(
                    id=r.id,
                    timestamp_utc=r.timestamp_utc.isoformat(),
                    markets_analyzed_count=r.markets_analyzed_count,
                    universe_mode=r.universe_mode,
                    signals=[ObservationSignal.model_validate(s) for s in r.get_signals()],
                    decisions=[ObservationDecision.model_validate(d) for d in r.get_decisions()],
                    created_at=r.created_at.isoformat(),
                )
            )

        return ObservationHistoryResponse(
            total=total,
            limit=limit,
            offset=offset,
            snapshots=items,
        )

    async def refresh_public_data(
        self, session: AsyncSession
    ) -> tuple[list[ObservationSignal], list[ObservationDecision]]:
        """
        Interroge les flux publics, calcule les signaux et génère les décisions simulées.

        Sécurité et invariants :
        - Cooldown 15s -> HTTP 429
        - Verrou concurrence -> HTTP 409
        - Portefeuille lu en lecture seule absolue (zéro modification)
        - Écriture exclusive dans observation_snapshots
        """
        # 1. Vérification du verrou de concurrence
        if self._lock.locked():
            logger.warning("Tentative de rafraîchissement d'observation concurrente rejetée (409)")
            raise HTTPException(
                status_code=409,
                detail="Un rafraîchissement des données d'observation est déjà en cours.",
            )

        # 2. Vérification du cooldown serveur
        now = time.time()
        elapsed = now - self._last_refresh_time
        if self._last_refresh_time > 0 and elapsed < self.COOLDOWN_SECONDS:
            retry_after = int(self.COOLDOWN_SECONDS - elapsed) + 1
            logger.warning(
                "Cooldown d'observation actif (%ds restantes) -> 429",
                retry_after,
            )
            raise HTTPException(
                status_code=429,
                detail={
                    "message": f"Veuillez patienter {retry_after} secondes avant le prochain rafraîchissement.",
                    "retry_after_seconds": retry_after,
                    "last_refresh_at": self._last_refresh_at_utc,
                },
            )

        async with self._lock:
            logger.info("📡 Début du rafraîchissement public en mode observation...")
            adapter = get_adapter(settings.exchange_id)

            # A. Récupération des marchés éligibles publics
            markets = await adapter.get_markets(max_markets=settings.universe_max_assets)
            if not markets:
                logger.warning("Aucun marché éligible retourné par l'adaptateur public")
                return [], []

            now_utc = datetime.now(UTC).isoformat()
            scored_assets: list[dict[str, Any]] = []
            signals_list: list[ObservationSignal] = []

            # Récupération de BTC/USDT pour la corrélation
            btc_ohlcv = await adapter.fetch_ohlcv("BTC/USDT", timeframe="1d", limit=181)
            # Exclusion de la bougie en cours (dernière bougie non clôturée)
            btc_closed = btc_ohlcv[:-1] if len(btc_ohlcv) > 1 else btc_ohlcv

            for m in markets:
                symbol = m["symbol"]
                try:
                    ohlcv = await adapter.fetch_ohlcv(symbol, timeframe="1d", limit=181)
                    if not ohlcv or len(ohlcv) < 15:
                        # Données insuffisantes
                        continue

                    # Exclusion de la bougie quotidienne en cours
                    closed_ohlcv = ohlcv[:-1] if len(ohlcv) > 1 else ohlcv
                    last_price = float(closed_ohlcv[-1][4])  # close de la dernière bougie clôturée

                    analysis = analyze_asset(
                        symbol,
                        settings.exchange_id,
                        closed_ohlcv,
                        btc_ohlcv_rows=btc_closed,
                    )
                    score, score_data = compute_asset_score(analysis)

                    scored_assets.append(
                        StrategyCandidate(
                            symbol=symbol,
                            score=score,
                            score_confidence=score_data.get("score_confidence", "low"),
                            is_eligible=analysis.is_eligible,
                            btc_correlation=analysis.btc_correlation,
                            sharpe_30d=analysis.sharpe_30d,
                            sortino_30d=analysis.sortino_30d,
                            volatility_30d=analysis.volatility_30d,
                            avg_volume_usdt=analysis.avg_volume_usdt,
                            slippage_est=analysis.slippage_est,
                            last_price=last_price,
                        )
                    )

                    confidence = score_data.get("score_confidence", "low")
                    if confidence not in ["low", "medium", "high"]:
                        confidence = "low"

                    signals_list.append(
                        ObservationSignal(
                            symbol=symbol,
                            last_price=last_price,
                            timestamp_utc=now_utc,
                            score=score,
                            score_confidence=confidence,
                            warning_message=score_data.get("warning_message"),
                            return_7d=analysis.return_7d,
                            return_30d=analysis.return_30d,
                            volatility=analysis.volatility_30d,
                            max_drawdown=analysis.max_drawdown,
                            sharpe=analysis.sharpe_30d,
                            sortino=analysis.sortino_30d,
                            btc_correlation=analysis.btc_correlation,
                            data_quality=analysis.data_quality,
                            candles_used=len(closed_ohlcv),
                        )
                    )
                except Exception as e:
                    logger.warning("Erreur d'analyse d'observation pour %s : %s", symbol, e)
                    continue

            # Tri des signaux par score décroissant
            signals_list.sort(key=lambda s: s.score, reverse=True)

            # B. Lecture du portefeuille virtuel en LECTURE SEULE STRICTE
            # Aucune écriture, aucun commit sur Portfolio
            stmt_port = select(Portfolio).where(Portfolio.is_active.is_(True)).limit(1)
            res_port = await session.execute(stmt_port)
            portfolio = res_port.scalar_one_or_none()

            active_positions: list[Position] = []
            total_portfolio_val = 10000.0
            raw_cfg = {
                "max_positions": 5,
                "max_weight_pct": 0.25,
                "cash_reserve_pct": 0.10,
                "stop_loss_pct": 0.15,
                "min_score": 40.0,
                "allow_low_confidence": True,
                "rebalance_drift_pct": 0.05,
                "taker_fee_pct": 0.006,
                "maker_fee_pct": 0.004,
                "execution_fee_mode": "taker",
            }

            if portfolio:
                total_portfolio_val = max(100.0, portfolio.total_value)
                stmt_pos = select(Position).where(
                    Position.portfolio_id == portfolio.id,
                    Position.is_closed.is_(False),
                )
                res_pos = await session.execute(stmt_pos)
                active_positions = list(res_pos.scalars().all())
                cfg = portfolio.get_config()
                if cfg:
                    raw_cfg.update(cfg)

            port_config = PortfolioConfig.model_validate(raw_cfg)

            # C. Sélection des actifs cibles théoriques
            selection_res = select_portfolio_assets(
                candidates=scored_assets,
                correlation_pairs=None,
                config=port_config,
            )

            target_weights = selection_res.target_weights
            active_symbols = {p.symbol: p for p in active_positions}

            decisions_list: list[ObservationDecision] = []
            all_symbols_to_evaluate = set(target_weights.keys()) | set(active_symbols.keys())

            for sym in all_symbols_to_evaluate:
                pos = active_symbols.get(sym)
                target_w_decimal = target_weights.get(sym, 0.0)
                target_w = target_w_decimal * 100.0

                # Poids actuel
                curr_val = (
                    (pos.quantity * (pos.current_price or pos.avg_entry_price)) if pos else 0.0
                )
                curr_w = min(100.0, max(0.0, (curr_val / total_portfolio_val) * 100.0))
                drift_pct = target_w - curr_w
                slippage_rate = 0.002

                # 0. Données de marché indisponibles pour une position active
                cand = next((c for c in scored_assets if c.symbol == sym), None)
                if pos and not cand:
                    decisions_list.append(
                        ObservationDecision(
                            symbol=sym,
                            action=ObservationAction.DATA_UNAVAILABLE,
                            current_weight_pct=curr_w,
                            target_weight_pct=target_w,
                            drift_pct=drift_pct,
                            estimated_trade_amount_usdt=0.0,
                            estimated_fees_usdt=0.0,
                            estimated_slippage_usdt=0.0,
                            reason="Données de marché publiques insuffisantes ou indisponibles",
                            confidence="low",
                            generated_at_utc=now_utc,
                            no_execution=True,
                        )
                    )
                    continue

                # 1. Vérification Stop-Loss théorique sur position active
                if pos and pos.current_price:
                    stop_threshold = pos.avg_entry_price * (1.0 - port_config.stop_loss_pct)
                    if pos.current_price <= stop_threshold:
                        decisions_list.append(
                            ObservationDecision(
                                symbol=sym,
                                action=ObservationAction.STOP_LOSS_WARNING,
                                current_weight_pct=curr_w,
                                target_weight_pct=0.0,
                                drift_pct=-curr_w,
                                estimated_trade_amount_usdt=curr_val,
                                estimated_fees_usdt=curr_val * port_config.taker_fee_pct,
                                estimated_slippage_usdt=curr_val * slippage_rate,
                                reason=(
                                    f"Prix ({pos.current_price:.2f} USDT) sous le seuil stop "
                                    f"({stop_threshold:.2f} USDT, -{port_config.stop_loss_pct * 100:.1f}%)"
                                ),
                                confidence="high",
                                generated_at_utc=now_utc,
                                no_execution=True,
                            )
                        )
                        continue

                # 2. Position active non conservée dans la cible (Vente théorique)
                if pos and target_w <= 0.0:
                    decisions_list.append(
                        ObservationDecision(
                            symbol=sym,
                            action=ObservationAction.SELL_SIGNAL,
                            current_weight_pct=curr_w,
                            target_weight_pct=0.0,
                            drift_pct=-curr_w,
                            estimated_trade_amount_usdt=curr_val,
                            estimated_fees_usdt=curr_val * port_config.taker_fee_pct,
                            estimated_slippage_usdt=curr_val * slippage_rate,
                            reason="Actif sorti du Top scoring théorique ou exclu par anti-corrélation",
                            confidence="medium",
                            generated_at_utc=now_utc,
                            no_execution=True,
                        )
                    )
                    continue

                # 3. Actif cible à acheter ou sur/sous-pondéré
                drift_threshold = port_config.rebalance_drift_pct * 100.0
                target_amount = (target_w / 100.0) * total_portfolio_val
                trade_amt = abs(target_amount - curr_val)

                if drift_pct > drift_threshold:
                    # Sous-pondéré -> Signal d'achat théorique
                    cand_score = cand.score if cand and cand.score else 50.0
                    decisions_list.append(
                        ObservationDecision(
                            symbol=sym,
                            action=ObservationAction.BUY_SIGNAL,
                            current_weight_pct=curr_w,
                            target_weight_pct=target_w,
                            drift_pct=drift_pct,
                            estimated_trade_amount_usdt=trade_amt,
                            estimated_fees_usdt=trade_amt * port_config.taker_fee_pct,
                            estimated_slippage_usdt=trade_amt * slippage_rate,
                            reason=(
                                f"Score théorique élevé ({cand_score:.1f}) et sous-pondéré "
                                f"(Dérive +{drift_pct:.1f}%)"
                            ),
                            confidence="high" if cand_score >= 60 else "medium",
                            generated_at_utc=now_utc,
                            no_execution=True,
                        )
                    )
                elif drift_pct < -drift_threshold:
                    # Sur-pondéré -> Signal d'allègement théorique
                    decisions_list.append(
                        ObservationDecision(
                            symbol=sym,
                            action=ObservationAction.SELL_SIGNAL,
                            current_weight_pct=curr_w,
                            target_weight_pct=target_w,
                            drift_pct=drift_pct,
                            estimated_trade_amount_usdt=trade_amt,
                            estimated_fees_usdt=trade_amt * port_config.taker_fee_pct,
                            estimated_slippage_usdt=trade_amt * slippage_rate,
                            reason=f"Position sur-pondérée par rapport à la cible (Dérive {drift_pct:.1f}%)",
                            confidence="medium",
                            generated_at_utc=now_utc,
                            no_execution=True,
                        )
                    )
                else:
                    # Dérive minime -> Maintien théorique
                    decisions_list.append(
                        ObservationDecision(
                            symbol=sym,
                            action=ObservationAction.HOLD,
                            current_weight_pct=curr_w,
                            target_weight_pct=target_w,
                            drift_pct=drift_pct,
                            estimated_trade_amount_usdt=0.0,
                            estimated_fees_usdt=0.0,
                            estimated_slippage_usdt=0.0,
                            reason="Allocation théorique alignée (dérive sous le seuil de tolérance)",
                            confidence="high",
                            generated_at_utc=now_utc,
                            no_execution=True,
                        )
                    )

            # Tri des décisions : Alertes Stop d'abord, puis Achats, Ventes, Hold
            action_priority = {
                ObservationAction.STOP_LOSS_WARNING: 0,
                ObservationAction.BUY_SIGNAL: 1,
                ObservationAction.SELL_SIGNAL: 2,
                ObservationAction.HOLD: 3,
                ObservationAction.DATA_UNAVAILABLE: 4,
            }
            decisions_list.sort(
                key=lambda d: (action_priority.get(d.action, 99), -abs(d.drift_pct))
            )

            # D. Sauvegarde du Snapshot d'Observation ISOLÉ
            # Seule la table observation_snapshots est écrite
            snapshot = ObservationSnapshot(
                timestamp_utc=datetime.now(UTC),
                markets_analyzed_count=len(signals_list),
                universe_mode="survivor_only",
                signals_json=json.dumps([s.model_dump() for s in signals_list], ensure_ascii=False),
                decisions_json=json.dumps(
                    [d.model_dump() for d in decisions_list], ensure_ascii=False
                ),
            )
            session.add(snapshot)
            await session.commit()
            await session.refresh(snapshot)

            # E. Purge automatique bornée aux 100 derniers snapshots
            subq = (
                select(ObservationSnapshot.id)
                .order_by(desc(ObservationSnapshot.timestamp_utc))
                .limit(self.MAX_HISTORY_SNAPSHOTS)
            )
            stmt_del = select(ObservationSnapshot).where(ObservationSnapshot.id.not_in(subq))
            res_del = await session.execute(stmt_del)
            for old_snap in res_del.scalars().all():
                await session.delete(old_snap)
            await session.commit()

            # Mise à jour du cache d'état
            self._cached_signals = signals_list
            self._cached_decisions = decisions_list
            self._markets_analyzed_count = len(signals_list)
            self._last_refresh_time = time.time()
            self._last_refresh_at_utc = now_utc

            logger.info(
                "✅ Rafraîchissement d'observation terminé (%d signaux, %d décisions)",
                len(signals_list),
                len(decisions_list),
            )
            return signals_list, decisions_list


# Instance singleton du service d'observation
observation_service = ObservationService()
