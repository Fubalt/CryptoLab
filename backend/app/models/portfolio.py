"""
Modèles SQLAlchemy : Portfolio, Position et PortfolioSnapshot.

⚠️ Paper trading uniquement — argent fictif, aucun ordre réel.
"""

import json
from datetime import UTC, datetime

from sqlalchemy import Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Portfolio(Base):
    """
    Portefeuille fictif de paper trading.

    ⚠️ Argent fictif uniquement — aucun ordre réel.
    """

    __tablename__ = "portfolios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, default="Mon Portefeuille")
    initial_capital: Mapped[float] = mapped_column(Float, nullable=False, default=10_000.0)
    current_cash: Mapped[float] = mapped_column(Float, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(UTC))
    updated_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(UTC))
    # Configuration JSON : max_positions, cash_reserve_pct, max_weight_pct, fees, etc.
    config: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relations avec chargement selectin pour éviter les erreurs async greenlet
    positions: Mapped[list["Position"]] = relationship(
        "Position", back_populates="portfolio", cascade="all, delete-orphan", lazy="selectin"
    )
    snapshots: Mapped[list["PortfolioSnapshot"]] = relationship(
        "PortfolioSnapshot",
        back_populates="portfolio",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def get_config(self) -> dict:
        if self.config:
            try:
                return json.loads(self.config)
            except Exception:
                return {}
        return {}

    @property
    def total_value(self) -> float:
        """Valeur totale fictive = cash + valeur des positions actives."""
        positions_value = sum(
            p.quantity * (p.current_price or p.avg_entry_price)
            for p in self.positions
            if not p.is_closed
        )
        return self.current_cash + positions_value

    @property
    def positions_value(self) -> float:
        return sum(
            p.quantity * (p.current_price or p.avg_entry_price)
            for p in self.positions
            if not p.is_closed
        )

    @property
    def total_pnl(self) -> float:
        return self.total_value - self.initial_capital

    @property
    def total_pnl_pct(self) -> float:
        if self.initial_capital == 0:
            return 0.0
        return self.total_pnl / self.initial_capital

    def __repr__(self) -> str:
        return f"<Portfolio '{self.name}' capital={self.initial_capital}>"


class Position(Base):
    """Position ouverte ou fermée dans un portefeuille fictif."""

    __tablename__ = "positions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    portfolio_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("portfolios.id"), nullable=False, index=True
    )
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    quantity: Mapped[float] = mapped_column(Float, nullable=False)
    avg_entry_price: Mapped[float] = mapped_column(Float, nullable=False)
    current_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_closed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    opened_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(UTC))
    closed_at: Mapped[datetime | None] = mapped_column(nullable=True)

    # Relation inverse
    portfolio: Mapped["Portfolio"] = relationship("Portfolio", back_populates="positions")

    @property
    def market_value(self) -> float:
        price = self.current_price or self.avg_entry_price
        return self.quantity * price

    @property
    def unrealized_pnl(self) -> float:
        if self.current_price is None:
            return 0.0
        return self.quantity * (self.current_price - self.avg_entry_price)

    @property
    def unrealized_pnl_pct(self) -> float:
        if self.avg_entry_price == 0:
            return 0.0
        return (self.current_price or self.avg_entry_price) / self.avg_entry_price - 1.0

    def __repr__(self) -> str:
        return f"<Position {self.symbol} qty={self.quantity} entry={self.avg_entry_price}>"


class PortfolioSnapshot(Base):
    """
    Instantané historique de la valeur du portefeuille.
    Généré à chaque opération de rééquilibrage ou valorisation périodique.
    """

    __tablename__ = "portfolio_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    portfolio_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("portfolios.id"), nullable=False, index=True
    )
    snapshot_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(UTC), index=True)
    total_value: Mapped[float] = mapped_column(Float, nullable=False)
    cash_value: Mapped[float] = mapped_column(Float, nullable=False)
    positions_value: Mapped[float] = mapped_column(Float, nullable=False)
    realized_pnl: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    unrealized_pnl: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    positions_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Relation inverse
    portfolio: Mapped["Portfolio"] = relationship("Portfolio", back_populates="snapshots")

    def __repr__(self) -> str:
        return f"<PortfolioSnapshot {self.snapshot_at.isoformat()} total={self.total_value}>"
