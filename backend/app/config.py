"""
Configuration de l'application via pydantic-settings.
Toutes les valeurs sont chargées depuis les variables d'environnement ou le fichier .env.
"""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Paramètres globaux de CryptoLab.
    Les valeurs par défaut peuvent être surchargées via .env.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ─── Serveur ───────────────────────────────────────────
    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    debug: bool = False

    # ─── Base de données ───────────────────────────────────
    database_url: str = "sqlite+aiosqlite:///./cryptolab.db"

    # Exchange (public uniquement, sans clé API) ────────
    # coinbase : Coinbase Advanced Trade (endpoints publics) — ID CCXT = 'coinbase'
    # kraken : futur support
    exchange_id: Literal["coinbase", "kraken"] = "coinbase"

    # ─── Univers de marchés ────────────────────────────────
    universe_quote_currency: str = "USDT"
    universe_max_assets: int = 20  # MVP : 20, extensible à 50+
    universe_min_volume_usdt: float = 1_000_000.0  # 1M USDT quotidien
    universe_min_history_days: int = 90

    # ─── Analyse ───────────────────────────────────────────
    analysis_timeframe: Literal["1d", "4h", "1h"] = "1d"

    # ─── Portefeuille fictif ───────────────────────────────
    portfolio_initial_capital: float = 10_000.0  # USDT fictifs
    portfolio_max_positions: int = 5
    portfolio_max_allocation_pct: float = 0.20  # 20% max par actif
    portfolio_min_cash_pct: float = 0.20  # 20% min en cash
    portfolio_max_drawdown_pct: float = 0.25  # Arrêt à -25%
    portfolio_fee_pct: float = 0.001  # 0.1% maker/taker
    portfolio_slippage_pct: float = 0.001  # 0.1% slippage estimé

    # ─── CORS (frontend local) ────────────────────────────
    allowed_origins: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    # ─── Sécurité ─────────────────────────────────────────
    # Rappel : aucune clé API secrète dans ce projet MVP
    # Ces champs sont là pour préparer une éventuelle auth future
    secret_key: str = "replace-with-a-local-development-secret"

    @property
    def is_paper_trading(self) -> bool:
        """Toujours True dans le MVP — aucun ordre réel."""
        return True


@lru_cache
def get_settings() -> Settings:
    """Retourne les paramètres de l'application (mis en cache)."""
    return Settings()
