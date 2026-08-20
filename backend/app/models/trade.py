"""
Modèle SQLAlchemy : Trade (ordre simulé).

⚠️ Paper trading uniquement — aucun ordre réel.
"""

from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class TradeSide(StrEnum):
    BUY = "buy"
    SELL = "sell"


class TradeStatus(StrEnum):
    SIMULATED = "simulated"  # Ordre simulé (paper trading)
    CANCELLED = "cancelled"


class Trade(Base):
    """
    Ordre simulé dans le portefeuille fictif.

    Tous les trades sont du paper trading.
    Le champ 'status' sera toujours SIMULATED dans le MVP.
    """

    __tablename__ = "trades"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    portfolio_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("portfolios.id"), nullable=False, index=True
    )
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    side: Mapped[str] = mapped_column(String(10), nullable=False)  # buy | sell
    quantity: Mapped[float] = mapped_column(Float, nullable=False)
    # Prix de référence (cours de clôture)
    price_reference: Mapped[float | None] = mapped_column(Float, nullable=True)
    # Prix d'exécution effectif (avec slippage)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    # Frais simulés en USDT fictif (gross_amount * fee_pct)
    fees_usdt: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    # Slippage simulé en USDT fictif (|price - price_reference| * quantity)
    slippage_usdt: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=TradeStatus.SIMULATED)
    # Raison de l'ordre (ex: "signal_rebalance", "stop_loss", etc.)
    reason: Mapped[str | None] = mapped_column(String(200), nullable=True)
    executed_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(UTC))
    # Métadonnées supplémentaires (JSON)
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    @property
    def gross_amount_usdt(self) -> float:
        """Montant brut (prix d'exécution × quantité)."""
        return self.price * self.quantity

    @property
    def net_cash_impact_usdt(self) -> float:
        """
        Impact net sur le solde de cash :
        - Achat : -(gross_amount + fees_usdt)
        - Vente : +(gross_amount - fees_usdt)
        """
        if self.side == TradeSide.BUY:
            return -(self.gross_amount_usdt + self.fees_usdt)
        return self.gross_amount_usdt - self.fees_usdt

    def __repr__(self) -> str:
        return (
            f"<Trade {self.side.upper()} {self.quantity} {self.symbol} "
            f"@ {self.price} (ref={self.price_reference}) [PAPER]>"
        )
