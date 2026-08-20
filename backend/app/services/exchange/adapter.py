"""
Interface abstraite ExchangeAdapter.

Toute intégration d'exchange (Coinbase Advanced, Kraken, etc.) doit implémenter
cette interface. Cela garantit que le reste de l'application est découplé
de l'exchange spécifique utilisé.

RÈGLES ABSOLUES pour toutes les implémentations :
- Endpoints publics uniquement (pas de clé API).
- Aucun ordre réel.
- Aucune connexion à un compte utilisateur.
- Données en lecture seule.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass

# ─── Types de données ────────────────────────────────────────


@dataclass(frozen=True)
class MarketInfo:
    """Information sur un marché spot."""

    symbol: str  # Ex: "BTC/USDT"
    base: str  # Ex: "BTC"
    quote: str  # Ex: "USDT"
    is_active: bool
    is_spot: bool
    min_amount: float | None  # Quantité minimale
    min_cost: float | None  # Valeur minimale en quote
    # Précision
    amount_precision: int | None
    price_precision: int | None
    daily_volume_usdt: float | None = None


@dataclass(frozen=True)
class Ticker:
    """Prix et volume en temps réel d'un marché."""

    symbol: str
    last: float | None  # Dernier prix
    bid: float | None
    ask: float | None
    high_24h: float | None
    low_24h: float | None
    volume_24h: float | None  # Volume en base currency
    quote_volume_24h: float | None  # Volume en quote currency (ex: USDT)
    change_24h_pct: float | None


# Format CCXT : [timestamp_ms, open, high, low, close, volume]
OHLCVRow = list[float]


# ─── Interface abstraite ─────────────────────────────────────


class ExchangeAdapter(ABC):
    """
    Interface abstraite pour les adaptateurs d'exchange.

    Implémentations disponibles :
    - CoinbaseAdvancedAdapter (MVP, par défaut)
    - KrakenAdapter (futur)

    IMPORTANT : Cette interface ne doit jamais exposer de méthodes
    permettant de passer des ordres réels.
    """

    @property
    @abstractmethod
    def exchange_id(self) -> str:
        """Identifiant de l'exchange (ex: 'coinbaseadvanced')."""
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """Nom lisible de l'exchange (ex: 'Coinbase Advanced')."""
        ...

    @property
    @abstractmethod
    def supported_timeframes(self) -> list[str]:
        """Timeframes disponibles sur cet exchange (ex: ['1d', '4h', '1h'])."""
        ...

    @abstractmethod
    async def fetch_markets(
        self,
        quote_currency: str = "USDT",
    ) -> list[MarketInfo]:
        """
        Récupère la liste des marchés spot actifs.

        Args:
            quote_currency: Devise de cotation à filtrer (ex: 'USDT').

        Returns:
            Liste de MarketInfo pour les marchés correspondants.

        Raises:
            ExchangeError: En cas d'erreur réseau ou de réponse invalide.
            ExchangeRateLimitError: Si le rate limit est atteint.
        """
        ...

    @abstractmethod
    async def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str = "1d",
        since: int | None = None,  # Timestamp UNIX en ms
        limit: int | None = None,
    ) -> list[OHLCVRow]:
        """
        Récupère les données OHLCV pour un symbole.

        IMPORTANT : Retourne uniquement les bougies clôturées.
        La bougie en cours (incomplète) doit être exclue pour éviter
        d'utiliser des données futures (look-ahead bias).

        Args:
            symbol: Symbole du marché (ex: 'BTC/USDT').
            timeframe: Granularité (ex: '1d', '4h').
            since: Timestamp de début en millisecondes (None = depuis le début).
            limit: Nombre maximum de bougies à retourner.

        Returns:
            Liste de [timestamp_ms, open, high, low, close, volume].

        Raises:
            ExchangeError: En cas d'erreur.
            InsufficientDataError: Si le symbole n'a pas d'historique.
        """
        ...

    @abstractmethod
    async def fetch_ticker(self, symbol: str) -> Ticker:
        """
        Récupère le prix et le volume actuels d'un symbole.

        Args:
            symbol: Symbole du marché (ex: 'BTC/USDT').

        Returns:
            Ticker avec prix et volume.

        Raises:
            ExchangeError: En cas d'erreur.
        """
        ...

    @abstractmethod
    async def close(self) -> None:
        """Libère les ressources (connexion HTTP, etc.)."""
        ...

    # ─── Méthodes interdites (pas dans l'interface MVP) ─────

    def create_order(self, *args, **kwargs):
        """⛔ INTERDIT dans le MVP. Paper trading uniquement."""
        raise NotImplementedError(
            "CryptoLab ne passe JAMAIS d'ordres réels. "
            "Utilisez le PortfolioManager pour simuler des ordres fictifs."
        )

    def withdraw(self, *args, **kwargs):
        """⛔ INTERDIT. Aucun retrait dans CryptoLab."""
        raise NotImplementedError("Les retraits sont interdits dans CryptoLab.")
