"""
Logging centralisé pour CryptoLab.

Règle de sécurité : les logs ne doivent jamais contenir de secrets,
de clés API, ni de données personnelles.
"""

import logging
import sys


def get_logger(name: str) -> logging.Logger:
    """
    Retourne un logger configuré pour le module donné.

    Usage :
        from app.core.logger import get_logger
        logger = get_logger(__name__)
        logger.info("Message")
    """
    logger = logging.getLogger(name)

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    # Niveau de log par défaut : INFO
    # Le mode DEBUG est activé uniquement si settings.debug est True
    logger.setLevel(logging.INFO)

    return logger


def configure_root_logger(debug: bool = False) -> None:
    """Configure le logger racine au démarrage de l'application."""
    level = logging.DEBUG if debug else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stdout,
    )
    # Réduire le bruit des bibliothèques tierces
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.DEBUG if debug else logging.WARNING)
    logging.getLogger("ccxt").setLevel(logging.WARNING)
