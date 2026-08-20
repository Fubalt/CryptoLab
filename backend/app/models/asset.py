"""
Modèle SQLAlchemy : Asset et cache OHLCV.
"""

import json
from datetime import UTC, datetime

from sqlalchemy import Boolean, Float, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Asset(Base):
    """Actif cryptographique disponible sur l'exchange."""

    __tablename__ = "assets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    exchange_id: Mapped[str] = mapped_column(String(50), nullable=False)
    base_currency: Mapped[str] = mapped_column(String(20), nullable=False)
    quote_currency: Mapped[str] = mapped_column(String(10), nullable=False, default="USDT")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    last_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    daily_volume_usdt: Mapped[float | None] = mapped_column(Float, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(UTC))

    __table_args__ = (Index("ix_assets_symbol_exchange", "symbol", "exchange_id", unique=True),)

    def __repr__(self) -> str:
        return f"<Asset {self.symbol} on {self.exchange_id}>"


class OHLCVCache(Base):
    """Cache local des données OHLCV pour éviter les requêtes répétées."""

    __tablename__ = "ohlcv_cache"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False)
    exchange_id: Mapped[str] = mapped_column(String(50), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(10), nullable=False, default="1d")
    # Timestamp UNIX en millisecondes (format CCXT)
    ts: Mapped[int] = mapped_column(Integer, nullable=False)
    open: Mapped[float] = mapped_column(Float, nullable=False)
    high: Mapped[float] = mapped_column(Float, nullable=False)
    low: Mapped[float] = mapped_column(Float, nullable=False)
    close: Mapped[float] = mapped_column(Float, nullable=False)
    volume: Mapped[float] = mapped_column(Float, nullable=False)

    __table_args__ = (
        Index(
            "ix_ohlcv_symbol_exchange_tf_ts",
            "symbol",
            "exchange_id",
            "timeframe",
            "ts",
            unique=True,
        ),
    )

    def __repr__(self) -> str:
        return f"<OHLCV {self.symbol} {self.timeframe} ts={self.ts}>"


class AssetMetrics(Base):
    """
    Métriques calculées et score risque/rendement pour un actif.

    Le champ score_breakdown est un JSON contenant le détail de chaque
    composante du score (pour affichage dans l'interface).
    """

    __tablename__ = "asset_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    exchange_id: Mapped[str] = mapped_column(String(50), nullable=False)
    computed_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(UTC))

    # ─── Rendements ─────────────────────────────────────────
    return_7d: Mapped[float | None] = mapped_column(Float, nullable=True)
    return_30d: Mapped[float | None] = mapped_column(Float, nullable=True)
    return_90d: Mapped[float | None] = mapped_column(Float, nullable=True)
    return_180d: Mapped[float | None] = mapped_column(Float, nullable=True)

    # ─── Risque ─────────────────────────────────────────────
    volatility_30d: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_drawdown: Mapped[float | None] = mapped_column(Float, nullable=True)
    sharpe_30d: Mapped[float | None] = mapped_column(Float, nullable=True)
    sortino_30d: Mapped[float | None] = mapped_column(Float, nullable=True)

    # ─── Volume ─────────────────────────────────────────────
    avg_volume_usdt: Mapped[float | None] = mapped_column(Float, nullable=True)
    volume_trend: Mapped[float | None] = mapped_column(Float, nullable=True)  # variation %

    # ─── Corrélation ────────────────────────────────────────
    btc_correlation: Mapped[float | None] = mapped_column(Float, nullable=True)

    # ─── Qualité des données ─────────────────────────────────
    data_quality: Mapped[float | None] = mapped_column(Float, nullable=True)  # 0.0–1.0
    data_completeness_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    slippage_est: Mapped[float | None] = mapped_column(Float, nullable=True)

    # ─── Score final & Confiance ─────────────────────────────
    score: Mapped[float | None] = mapped_column(Float, nullable=True)  # 0–100
    score_confidence: Mapped[str] = mapped_column(
        String(10), nullable=False, default="low"
    )  # "low", "medium", "high"
    warning_message: Mapped[str | None] = mapped_column(String(300), nullable=True)
    # JSON : {"reward_sharpe": 28.5, "penalty_drawdown": -10.0, ...}
    score_breakdown: Mapped[str | None] = mapped_column(Text, nullable=True)

    # ─── Statut de sélection ─────────────────────────────────
    is_eligible: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    exclusion_reason: Mapped[str | None] = mapped_column(String(200), nullable=True)

    __table_args__ = (
        Index("ix_asset_metrics_symbol_exchange", "symbol", "exchange_id", unique=True),
    )

    def get_score_breakdown(self) -> dict:
        """Retourne le score_breakdown désérialisé."""
        if self.score_breakdown:
            return json.loads(self.score_breakdown)
        return {}

    def __repr__(self) -> str:
        return f"<AssetMetrics {self.symbol} score={self.score}>"
