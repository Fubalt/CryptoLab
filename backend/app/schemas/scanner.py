"""
Schémas Pydantic pour les endpoints du scanner de marché (/api/scanner/*).
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ScoreBreakdownResponse(BaseModel):
    """Décomposition transparente du score risque/rendement."""

    base_score: float = Field(description="Score de base neutre (50.0)")
    reward_sharpe: float = Field(description="Récompense Sharpe ratio (+0 à +25)")
    reward_sortino: float = Field(description="Récompense Sortino ratio (+0 à +15)")
    reward_momentum: float = Field(description="Récompense Momentum 30d (+0 à +10)")
    reward_volume: float = Field(description="Récompense Liquidité/Volume (+0 à +10)")
    penalty_drawdown: float = Field(description="Pénalité Maximum Drawdown (0 à -25)")
    penalty_volatility: float = Field(description="Pénalité Volatilité excessive (0 à -15)")
    penalty_data_quality: float = Field(description="Pénalité Qualité des données (0 à -10)")
    penalty_btc_correlation: float = Field(description="Pénalité Corrélation BTC élevée (0 à -5)")
    total_rewards: float = Field(description="Somme des récompenses")
    total_penalties: float = Field(description="Somme des pénalités")
    final_score: float = Field(description="Score final borné entre 0.0 et 100.0")
    score_confidence: str = Field(
        default="low", description="Niveau de confiance : 'low', 'medium', 'high'"
    )
    warning_message: str | None = Field(
        default=None, description="Avertissements éventuels sur la fiabilité"
    )
    eligibility: str = Field(description="'eligible' ou 'excluded'")
    reason: str | None = Field(default=None, description="Raison de l'exclusion le cas échéant")


class AssetMetricsResponse(BaseModel):
    """Métriques quantitatives et score pour un actif du scanner."""

    model_config = ConfigDict(from_attributes=True)

    symbol: str
    exchange_id: str
    computed_at: datetime

    # Rendements
    return_7d: float | None = None
    return_30d: float | None = None
    return_90d: float | None = None
    return_180d: float | None = None

    # Risque
    volatility_30d: float | None = None
    max_drawdown: float | None = None
    sharpe_30d: float | None = None
    sortino_30d: float | None = None

    # Liquidité & Volume
    avg_volume_usdt: float | None = None
    volume_trend: float | None = None
    slippage_est: float | None = None

    # Corrélation
    btc_correlation: float | None = None

    # Qualité des données
    data_quality: float | None = None
    data_completeness_pct: float | None = None

    # Score & Confiance
    score: float | None = None
    score_confidence: str = Field(
        default="low", description="Niveau de confiance : 'low', 'medium', 'high'"
    )
    warning_message: str | None = Field(
        default=None, description="Avertissement si confiance basse ou données partielles"
    )
    score_breakdown: dict[str, Any] | None = None

    # Statut
    is_eligible: bool = False
    exclusion_reason: str | None = None


class OHLCVCandle(BaseModel):
    """Chandelier OHLCV individuel."""

    timestamp: int = Field(description="Timestamp UNIX en millisecondes")
    open: float = Field(description="Prix d'ouverture")
    high: float = Field(description="Prix le plus haut")
    low: float = Field(description="Prix le plus bas")
    close: float = Field(description="Prix de clôture")
    volume: float = Field(description="Volume négocié")
