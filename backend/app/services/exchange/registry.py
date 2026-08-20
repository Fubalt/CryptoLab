"""
Registre des adaptateurs d'exchange disponibles.

Ajouter une nouvelle implémentation ici suffit à l'enregistrer
dans toute l'application.
"""

from typing import TYPE_CHECKING

from app.config import get_settings
from app.core.exceptions import ExchangeError

if TYPE_CHECKING:
    from app.services.exchange.adapter import ExchangeAdapter

# ─── Mapping id → classe ────────────────────────────────────
_REGISTRY: dict[str, str] = {
    # ID CCXT réel : 'coinbase' (affiché comme "Coinbase Advanced")
    "coinbase": "app.services.exchange.coinbase_adapter.CoinbaseAdvancedAdapter",
    # Futur : "kraken": "app.services.exchange.kraken_adapter.KrakenAdapter",
}


def get_adapter(exchange_id: str | None = None) -> "ExchangeAdapter":
    """
    Instancie et retourne l'adaptateur correspondant à l'exchange_id.

    Args:
        exchange_id: Identifiant de l'exchange. Si None, utilise la config.

    Returns:
        Instance de l'adaptateur (implémente ExchangeAdapter).

    Raises:
        ExchangeError: Si l'exchange n'est pas supporté.
    """
    settings = get_settings()
    eid = exchange_id or settings.exchange_id

    if eid not in _REGISTRY:
        supported = ", ".join(_REGISTRY.keys())
        raise ExchangeError(f"Exchange '{eid}' non supporté. Exchanges disponibles : {supported}")

    # Import dynamique pour éviter les dépendances circulaires
    import importlib

    module_path, class_name = _REGISTRY[eid].rsplit(".", 1)
    module = importlib.import_module(module_path)
    adapter_class = getattr(module, class_name)

    return adapter_class()


def list_supported_exchanges() -> list[str]:
    """Retourne la liste des exchanges supportés."""
    return list(_REGISTRY.keys())
