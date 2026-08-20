"""
Modèle SQLAlchemy : ObservationSnapshot.

⚠️ Mode Observation Pure :
- Table d'archive isolée pour les instantanés d'observation du marché.
- Aucune écriture ni relation avec les tables de portefeuille (portfolios, positions, trades, portfolio_snapshots).
- Purge automatique bornée aux 100 derniers snapshots.
"""

import json
from datetime import UTC, datetime

from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ObservationSnapshot(Base):
    """
    Snapshot historique d'observation de marché (données publiques, signaux théoriques et décisions simulées).
    """

    __tablename__ = "observation_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp_utc: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(UTC), index=True, nullable=False
    )
    markets_analyzed_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    universe_mode: Mapped[str] = mapped_column(String(50), default="survivor_only", nullable=False)
    signals_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    decisions_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(UTC), nullable=False)

    def get_signals(self) -> list[dict]:
        """Désérialise les signaux JSON en gérant les anomalies sans crash."""
        if not self.signals_json:
            return []
        try:
            parsed = json.loads(self.signals_json)
            return parsed if isinstance(parsed, list) else []
        except Exception:
            return []

    def get_decisions(self) -> list[dict]:
        """Désérialise les décisions JSON en gérant les anomalies sans crash."""
        if not self.decisions_json:
            return []
        try:
            parsed = json.loads(self.decisions_json)
            return parsed if isinstance(parsed, list) else []
        except Exception:
            return []
