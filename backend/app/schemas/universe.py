"""
Schémas Pydantic pour les endpoints de l'univers de marchés.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class MarketItem(BaseModel):
    """Représentation d'un marché filtré de l'univers."""

    model_config = ConfigDict(from_attributes=True)

    symbol: str = Field(description="Symbole du marché (ex: BTC/USDT)")
    exchange_id: str = Field(description="Identifiant de l'exchange (ex: coinbase)")
    base_currency: str = Field(description="Crypto de base (ex: BTC)")
    quote_currency: str = Field(description="Devise de cotation (ex: USDT)")
    is_active: bool = Field(description="Statut actif du marché")
    last_price: float | None = Field(default=None, description="Dernier prix public connu")
    daily_volume_usdt: float | None = Field(default=None, description="Volume estimé sur 24h")
    updated_at: datetime | None = Field(default=None, description="Dernière mise à jour")


class UniverseScanRequest(BaseModel):
    """Demande de lancement d'un scan de marché."""

    max_assets: int | None = Field(
        default=None,
        ge=1,
        le=50,
        description="Nombre maximum d'actifs à scanner (max 50, défaut: configuration)",
    )
    timeframe: Literal["1d", "6h"] | None = Field(
        default=None,
        description="Timeframe des chandeliers (1d recommandé, 6h option secondaire)",
    )
    force_refresh: bool = Field(
        default=False,
        description="Forcer le téléchargement et ignorer le cache OHLCV existant",
    )


class UniverseConfigResponse(BaseModel):
    """Configuration actuelle de l'univers de trading."""

    exchange_id: str
    quote_currency: str
    max_assets: int
    min_volume_usdt: float
    min_history_days: int
    timeframe: str
    supported_timeframes: list[str]
    supported_exchanges: list[str]


class UniverseConfigUpdate(BaseModel):
    """Mise à jour des paramètres de l'univers."""

    quote_currency: str | None = Field(default=None, description="Devise de cotation")
    max_assets: int | None = Field(
        default=None,
        ge=1,
        le=50,
        description="Nombre maximal d'actifs analysés (1-50)",
    )
    min_volume_usdt: float | None = Field(
        default=None,
        ge=0.0,
        description="Volume quotidien minimal en USDT",
    )
    min_history_days: int | None = Field(
        default=None,
        ge=1,
        description="Historique minimum en jours",
    )
    timeframe: Literal["1d", "6h"] | None = Field(
        default=None,
        description="Timeframe par défaut (1d ou 6h)",
    )
    exchange_id: Literal["coinbase", "kraken"] | None = Field(
        default=None,
        description="Identifiant de l'exchange",
    )
