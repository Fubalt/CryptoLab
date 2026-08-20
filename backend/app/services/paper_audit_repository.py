"""
Dépôt d'audit immuable pour le Paper Trading (Étape 11).

Garanties :
- Append-only : aucune méthode de modification (UPDATE) ni de suppression (DELETE).
- Isolation transactionnelle : enregistrement des erreurs et abandons via une session DB dédiée (AsyncSessionLocal) même après rollback de la transaction principale.
"""

import json
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import desc, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logger import get_logger
from app.database import AsyncSessionLocal
from app.models.paper_execution_log import PaperExecutionLog
from app.schemas.paper_trading import PaperLogItem

logger = get_logger(__name__)


class PaperAuditRepository:
    """Gestionnaire de persistance pour les journaux d'audit de paper trading."""

    @staticmethod
    async def create_log(
        db: AsyncSession,
        cycle_id: str,
        portfolio_id: int,
        strategy_id: str,
        cycle_type: str,
        candle_timestamp: str,
        signal_timestamp: str,
        execution_timestamp: str | None,
        started_at: datetime,
        completed_at: datetime | None,
        status: str,
        skip_reason: str | None,
        data_source: str,
        candle_count: int,
        orders_simulated_count: int,
        fees_usdt: float,
        slippage_usdt: float,
        cash_before: float,
        cash_after: float,
        portfolio_value_before: float,
        portfolio_value_after: float,
        error_code: str | None = None,
        error_message: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> PaperExecutionLog:
        """Enregistre une nouvelle entrée de journal d'audit (Append-only)."""
        log_entry = PaperExecutionLog(
            cycle_id=cycle_id,
            portfolio_id=portfolio_id,
            strategy_id=strategy_id,
            cycle_type=cycle_type,
            candle_timestamp=candle_timestamp,
            signal_timestamp=signal_timestamp,
            execution_timestamp=execution_timestamp,
            started_at=started_at,
            completed_at=completed_at,
            status=status,
            skip_reason=skip_reason,
            data_source=data_source,
            candle_count=candle_count,
            orders_simulated_count=orders_simulated_count,
            fees_usdt=fees_usdt,
            slippage_usdt=slippage_usdt,
            cash_before=cash_before,
            cash_after=cash_after,
            portfolio_value_before=portfolio_value_before,
            portfolio_value_after=portfolio_value_after,
            error_code=error_code,
            error_message=error_message,
            metadata_json=json.dumps(metadata or {}, ensure_ascii=False),
        )
        db.add(log_entry)
        await db.flush()
        return log_entry

    @staticmethod
    async def log_error_isolated(
        cycle_id: str,
        portfolio_id: int,
        strategy_id: str,
        cycle_type: str,
        candle_timestamp: str,
        signal_timestamp: str,
        cash_before: float,
        portfolio_value_before: float,
        error_code: str,
        error_message: str,
        metadata: dict[str, Any] | None = None,
        session_factory: Any = None,
    ) -> None:
        """
        Persiste un journal d'échec ou d'incident dans une session DB isolée.
        Garantit la traçabilité de l'erreur même après un rollback complet de la session de calcul.
        """
        try:
            factory = session_factory or AsyncSessionLocal
            async with factory() as audit_db:
                log_entry = PaperExecutionLog(
                    cycle_id=cycle_id,
                    portfolio_id=portfolio_id,
                    strategy_id=strategy_id,
                    cycle_type=cycle_type,
                    candle_timestamp=candle_timestamp,
                    signal_timestamp=signal_timestamp,
                    execution_timestamp=None,
                    started_at=datetime.now(UTC),
                    completed_at=datetime.now(UTC),
                    status="error",
                    skip_reason=None,
                    data_source="coinbase_public_rest",
                    candle_count=0,
                    orders_simulated_count=0,
                    fees_usdt=0.0,
                    slippage_usdt=0.0,
                    cash_before=cash_before,
                    cash_after=cash_before,  # Inchangé suite au rollback
                    portfolio_value_before=portfolio_value_before,
                    portfolio_value_after=portfolio_value_before,  # Inchangé
                    error_code=error_code,
                    error_message=error_message,
                    metadata_json=json.dumps(metadata or {}, ensure_ascii=False),
                )
                audit_db.add(log_entry)
                await audit_db.commit()
        except IntegrityError:
            logger.warning(
                f"⚠️ Un log d'audit existe déjà pour le cycle {cycle_id}. Idempotence préservée."
            )
        except Exception as e:
            logger.error(f"❌ Impossible de consigner le journal d'erreur isolé : {e}")

    @staticmethod
    async def check_cycle_exists(
        db: AsyncSession,
        portfolio_id: int,
        strategy_id: str,
        candle_timestamp: str,
        cycle_type: str,
    ) -> bool:
        """Vérifie si un cycle a déjà été traité pour ce tuple d'idempotence."""
        stmt = select(func.count(PaperExecutionLog.id)).where(
            PaperExecutionLog.portfolio_id == portfolio_id,
            PaperExecutionLog.strategy_id == strategy_id,
            PaperExecutionLog.candle_timestamp == candle_timestamp,
            PaperExecutionLog.cycle_type == cycle_type,
        )
        count = (await db.execute(stmt)).scalar_one()
        return count > 0

    @staticmethod
    async def get_logs(
        db: AsyncSession,
        limit: int = 50,
        offset: int = 0,
        status: str | None = None,
    ) -> tuple[int, list[PaperLogItem]]:
        """Récupère la liste paginée des journaux d'audit ordonnés par ID décroissant."""
        # Total
        count_stmt = select(func.count(PaperExecutionLog.id))
        if status:
            count_stmt = count_stmt.where(PaperExecutionLog.status == status)
        total = (await db.execute(count_stmt)).scalar_one()

        # Items
        stmt = (
            select(PaperExecutionLog)
            .order_by(desc(PaperExecutionLog.id))
            .limit(limit)
            .offset(offset)
        )
        if status:
            stmt = stmt.where(PaperExecutionLog.status == status)

        records = (await db.execute(stmt)).scalars().all()

        items = []
        for r in records:
            meta = {}
            if r.metadata_json:
                try:
                    meta = json.loads(r.metadata_json)
                except Exception:
                    pass

            items.append(
                PaperLogItem(
                    id=r.id,
                    cycle_id=r.cycle_id,
                    portfolio_id=r.portfolio_id,
                    strategy_id=r.strategy_id,
                    cycle_type=r.cycle_type,
                    candle_timestamp=r.candle_timestamp,
                    signal_timestamp=r.signal_timestamp,
                    execution_timestamp=r.execution_timestamp,
                    started_at=r.started_at,
                    completed_at=r.completed_at,
                    status=r.status,
                    skip_reason=r.skip_reason,
                    data_source=r.data_source,
                    candle_count=r.candle_count,
                    orders_simulated_count=r.orders_simulated_count,
                    fees_usdt=r.fees_usdt,
                    slippage_usdt=r.slippage_usdt,
                    cash_before=r.cash_before,
                    cash_after=r.cash_after,
                    portfolio_value_before=r.portfolio_value_before,
                    portfolio_value_after=r.portfolio_value_after,
                    error_code=r.error_code,
                    error_message=r.error_message,
                    metadata=meta,
                    created_at=r.created_at,
                )
            )

        return total, items

    @staticmethod
    async def get_log_by_cycle_id(db: AsyncSession, cycle_id: str) -> PaperLogItem | None:
        """Récupère un journal par son cycle_id unique."""
        stmt = select(PaperExecutionLog).where(PaperExecutionLog.cycle_id == cycle_id)
        r = (await db.execute(stmt)).scalar_one_or_none()
        if not r:
            return None

        meta = {}
        if r.metadata_json:
            try:
                meta = json.loads(r.metadata_json)
            except Exception:
                pass

        return PaperLogItem(
            id=r.id,
            cycle_id=r.cycle_id,
            portfolio_id=r.portfolio_id,
            strategy_id=r.strategy_id,
            cycle_type=r.cycle_type,
            candle_timestamp=r.candle_timestamp,
            signal_timestamp=r.signal_timestamp,
            execution_timestamp=r.execution_timestamp,
            started_at=r.started_at,
            completed_at=r.completed_at,
            status=r.status,
            skip_reason=r.skip_reason,
            data_source=r.data_source,
            candle_count=r.candle_count,
            orders_simulated_count=r.orders_simulated_count,
            fees_usdt=r.fees_usdt,
            slippage_usdt=r.slippage_usdt,
            cash_before=r.cash_before,
            cash_after=r.cash_after,
            portfolio_value_before=r.portfolio_value_before,
            portfolio_value_after=r.portfolio_value_after,
            error_code=r.error_code,
            error_message=r.error_message,
            metadata=meta,
            created_at=r.created_at,
        )
