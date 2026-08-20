"""
CryptoLab Backend — Point d'entrée FastAPI.

⚠️  MODE PAPER TRADING UNIQUEMENT.
Aucun ordre réel, aucune connexion à un compte réel, aucune clé API secrète.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.core.logger import get_logger
from app.database import init_db
from app.routers import (
    backtest,
    health,
    observation,
    paper_trading,
    portfolio,
    scanner,
    strategy_lab,
    universe,
)

logger = get_logger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestion du cycle de vie de l'application."""
    logger.info("🚀 CryptoLab backend démarrage...")
    logger.info("⚠️  MODE PAPER TRADING — Aucun ordre réel")
    logger.info(f"📊 Exchange configuré : {settings.exchange_id}")
    logger.info(f"🌐 Univers MVP : {settings.universe_max_assets} actifs max")

    # Initialiser la base de données SQLite
    await init_db()
    logger.info("✅ Base de données initialisée")

    yield

    logger.info("🛑 CryptoLab backend arrêt...")


app = FastAPI(
    title="CryptoLab API",
    description=(
        "API éducative de paper trading crypto. ⚠️ Aucun ordre réel — Données publiques uniquement."
    ),
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ─────────────────────────── CORS ───────────────────────────
# Autorise le frontend Next.js en développement local
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "Accept"],
)

# ─────────────────────────── Routes ─────────────────────────
app.include_router(health.router, prefix="/api", tags=["Health"])
app.include_router(universe.router, prefix="/api/universe", tags=["Universe"])
app.include_router(scanner.router, prefix="/api/scanner", tags=["Scanner"])
app.include_router(portfolio.router)
app.include_router(backtest.router)
app.include_router(observation.router)
app.include_router(strategy_lab.router)
app.include_router(paper_trading.router)


# ─────────────────────────── Root ───────────────────────────
@app.get("/", include_in_schema=False)
async def root() -> JSONResponse:
    return JSONResponse(
        {
            "name": "CryptoLab API",
            "version": "0.1.0",
            "mode": "PAPER_TRADING_ONLY",
            "disclaimer": (
                "Outil éducatif uniquement. Aucun ordre réel, aucune garantie de profit."
            ),
            "docs": "/docs",
        }
    )
