"""
Initialisation de la base de données SQLite via SQLAlchemy (async).
"""

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import get_settings
from app.core.logger import get_logger

logger = get_logger(__name__)
settings = get_settings()

# ─── Moteur async SQLAlchemy ────────────────────────────────
engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,  # Log SQL uniquement en mode debug
    connect_args={"check_same_thread": False},
)

# ─── Session factory ────────────────────────────────────────
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)
async_session_maker = AsyncSessionLocal


# ─── Base déclarative ───────────────────────────────────────
class Base(DeclarativeBase):
    """Base commune pour tous les modèles SQLAlchemy."""

    pass


# ─── Initialisation des tables ──────────────────────────────
async def init_db() -> None:
    """Crée toutes les tables si elles n'existent pas encore."""
    # Import des modèles pour que SQLAlchemy les découvre
    from app.models import (  # noqa: F401
        asset,
        backtest,
        observation,
        paper_execution_log,
        portfolio,
        strategy_lab,
        trade,
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        from sqlalchemy import text

        # Assurer l'existence de l'index unique pour ON CONFLICT DO UPDATE
        await conn.execute(
            text(
                "CREATE UNIQUE INDEX IF NOT EXISTS ix_asset_metrics_symbol_exchange "
                "ON asset_metrics (symbol, exchange_id);"
            )
        )
        try:
            await conn.execute(
                text("ALTER TABLE strategy_comparison_sessions ADD COLUMN benchmark_btc_json TEXT;")
            )
        except Exception:
            pass
        # Migration automatique des colonnes pour SQLite
        for col_def in [
            "ALTER TABLE asset_metrics ADD COLUMN score_confidence VARCHAR(10) DEFAULT 'low';",
            "ALTER TABLE asset_metrics ADD COLUMN warning_message VARCHAR(300);",
            "ALTER TABLE trades ADD COLUMN price_reference FLOAT;",
            "ALTER TABLE backtest_runs ADD COLUMN name VARCHAR(100) DEFAULT 'Backtest';",
            "ALTER TABLE backtest_runs ADD COLUMN start_date VARCHAR(20);",
            "ALTER TABLE backtest_runs ADD COLUMN end_date VARCHAR(20);",
            "ALTER TABLE backtest_runs ADD COLUMN initial_capital FLOAT DEFAULT 10000.0;",
            "ALTER TABLE backtest_runs ADD COLUMN progress_pct FLOAT DEFAULT 0.0;",
            "ALTER TABLE backtest_runs ADD COLUMN current_simulated_date VARCHAR(30);",
            "ALTER TABLE backtest_runs ADD COLUMN universe_mode VARCHAR(30) DEFAULT 'survivor_only';",
            "ALTER TABLE backtest_runs ADD COLUMN survivorship_warning TEXT;",
            "ALTER TABLE backtest_runs ADD COLUMN config_json TEXT;",
            "ALTER TABLE backtest_runs ADD COLUMN train_split_pct FLOAT DEFAULT 0.60;",
            "ALTER TABLE backtest_runs ADD COLUMN val_split_pct FLOAT DEFAULT 0.20;",
            "ALTER TABLE backtest_runs ADD COLUMN test_split_pct FLOAT DEFAULT 0.20;",
            "ALTER TABLE backtest_results ADD COLUMN cagr FLOAT;",
            "ALTER TABLE backtest_results ADD COLUMN volatility_ann FLOAT;",
            "ALTER TABLE backtest_results ADD COLUMN calmar FLOAT;",
            "ALTER TABLE backtest_results ADD COLUMN max_drawdown_duration_days INTEGER;",
            "ALTER TABLE backtest_results ADD COLUMN total_fees_usdt FLOAT;",
            "ALTER TABLE backtest_results ADD COLUMN total_slippage_usdt FLOAT;",
            "ALTER TABLE backtest_results ADD COLUMN turnover_annual FLOAT;",
            "ALTER TABLE backtest_results ADD COLUMN benchmark_btc_return FLOAT;",
            "ALTER TABLE backtest_results ADD COLUMN benchmark_btc_cagr FLOAT;",
            "ALTER TABLE backtest_results ADD COLUMN benchmark_btc_sharpe FLOAT;",
            "ALTER TABLE backtest_results ADD COLUMN benchmark_btc_max_drawdown FLOAT;",
            "ALTER TABLE backtest_results ADD COLUMN benchmark_equal_weight_return FLOAT;",
            "ALTER TABLE backtest_results ADD COLUMN benchmark_equal_weight_cagr FLOAT;",
            "ALTER TABLE backtest_results ADD COLUMN benchmark_equal_weight_sharpe FLOAT;",
            "ALTER TABLE backtest_results ADD COLUMN benchmark_equal_weight_max_drawdown FLOAT;",
            "ALTER TABLE backtest_results ADD COLUMN alpha_btc FLOAT;",
            "ALTER TABLE backtest_results ADD COLUMN beta_btc FLOAT;",
            "ALTER TABLE backtest_results ADD COLUMN equity_curve_json TEXT;",
            "ALTER TABLE backtest_results ADD COLUMN split_metrics_json TEXT;",
            "ALTER TABLE backtest_results ADD COLUMN conclusion_json TEXT;",
            "ALTER TABLE backtest_results ADD COLUMN limitations_json TEXT;",
        ]:
            try:
                await conn.execute(text(col_def))
            except Exception:
                pass  # Colonne déjà existante
    logger.info("✅ Tables SQLite créées ou déjà existantes")


# ─── Dépendance FastAPI ─────────────────────────────────────
async def get_db() -> AsyncSession:
    """
    Générateur de session de base de données pour les dépendances FastAPI.

    Utilisation dans un router :
        async def my_endpoint(db: AsyncSession = Depends(get_db)):
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
