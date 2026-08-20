"""
Modèle SQLAlchemy pour le Strategy Lab et la comparaison multi-stratégies (Étape 10).
"""

from datetime import UTC, datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class StrategyComparisonSession(Base):
    """
    Session d'évaluation comparative de plusieurs stratégies quantitatives.
    Table isolée dédiée à l'audit et à la recherche scientifique.
    """

    __tablename__ = "strategy_comparison_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(UTC), nullable=False
    )
    start_date: Mapped[str] = mapped_column(String(10), nullable=False)
    end_date: Mapped[str] = mapped_column(String(10), nullable=False)
    universe_mode: Mapped[str] = mapped_column(String(20), default="survivor_only")
    results_json: Mapped[str] = mapped_column(Text, nullable=False)
    benchmark_btc_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return f"<StrategyComparisonSession id={self.id} period={self.start_date}->{self.end_date}>"
