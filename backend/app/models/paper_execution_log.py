"""
Modèle SQL pour le Journal d'Audit du Paper Trading (Étape 11).

Garanties :
- Immuabilité (Append-only) : aucune mise à jour ni suppression autorisée.
- Idempotence garantie par contrainte unique sur (portfolio_id, strategy_id, candle_timestamp, cycle_type).
- Traçabilité complète des cycles d'exécution simulée.
"""

from datetime import UTC, datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class PaperExecutionLog(Base):
    """Journal d'audit immuable des cycles de paper trading."""

    __tablename__ = "paper_execution_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cycle_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    portfolio_id: Mapped[int] = mapped_column(
        ForeignKey("portfolios.id"), nullable=False, index=True
    )
    strategy_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    cycle_type: Mapped[str] = mapped_column(
        String(32), default="scheduled", nullable=False
    )  # 'scheduled' | 'manual_run_once'

    # Timing & Bougie
    candle_timestamp: Mapped[str] = mapped_column(
        String(32), nullable=False, index=True
    )  # Clôture Close[t]
    signal_timestamp: Mapped[str] = mapped_column(
        String(32), nullable=False
    )  # Heure de détection du signal
    execution_timestamp: Mapped[str | None] = mapped_column(
        String(32), nullable=True
    )  # Ouverture Open[t+1]
    started_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(UTC), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Statut
    status: Mapped[str] = mapped_column(
        String(32), index=True, nullable=False
    )  # 'success' | 'skipped' | 'degraded' | 'error' | 'aborted' | 'already_processed'
    skip_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Données de marché
    data_source: Mapped[str] = mapped_column(
        String(64), default="coinbase_public_rest", nullable=False
    )
    candle_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Métriques d'exécution simulée
    orders_simulated_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    fees_usdt: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    slippage_usdt: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    cash_before: Mapped[float] = mapped_column(Float, nullable=False)
    cash_after: Mapped[float] = mapped_column(Float, nullable=False)
    portfolio_value_before: Mapped[float] = mapped_column(Float, nullable=False)
    portfolio_value_after: Mapped[float] = mapped_column(Float, nullable=False)

    # Erreurs
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Audit Trail JSON (décisions, pondérations cibles, détail des ordres)
    metadata_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(UTC), nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "portfolio_id",
            "strategy_id",
            "candle_timestamp",
            "cycle_type",
            name="uq_paper_execution_cycle",
        ),
    )
