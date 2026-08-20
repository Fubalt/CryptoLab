"""
Gestionnaire d'état et Machine à États pour le Paper Trading (Étape 11).

Garanties :
- État initial forcé à STOPPED après chaque initialisation ou redémarrage du backend.
- Validation stricte des transitions autorisées (rejet avec HTTP 409 en cas de transition interdite).
- Gestion atomique du Kill Switch (Arrêt d'Urgence).
"""

import asyncio
from datetime import UTC, datetime

from fastapi import HTTPException

from app.core.logger import get_logger
from app.schemas.paper_trading import PaperSchedulerState, PaperStatusResponse

logger = get_logger(__name__)


class PaperRunnerStateManager:
    """Gestionnaire singleton de la machine à états du Paper Runner."""

    # Matrice stricte des transitions autorisées (Source -> Destinations valides)
    ALLOWED_TRANSITIONS: dict[PaperSchedulerState, set[PaperSchedulerState]] = {
        PaperSchedulerState.STOPPED: {
            PaperSchedulerState.STARTING,
            PaperSchedulerState.EMERGENCY_STOPPED,
        },
        PaperSchedulerState.STARTING: {
            PaperSchedulerState.RUNNING,
            PaperSchedulerState.STOPPING,
            PaperSchedulerState.EMERGENCY_STOPPED,
            PaperSchedulerState.ERROR,
        },
        PaperSchedulerState.RUNNING: {
            PaperSchedulerState.STOPPING,
            PaperSchedulerState.STOPPED,
            PaperSchedulerState.EMERGENCY_STOPPED,
            PaperSchedulerState.DEGRADED,
            PaperSchedulerState.ERROR,
        },
        PaperSchedulerState.STOPPING: {
            PaperSchedulerState.STOPPED,
            PaperSchedulerState.EMERGENCY_STOPPED,
            PaperSchedulerState.ERROR,
        },
        PaperSchedulerState.EMERGENCY_STOPPED: {
            PaperSchedulerState.STOPPED,  # Reset explicite requis
        },
        PaperSchedulerState.DEGRADED: {
            PaperSchedulerState.RUNNING,
            PaperSchedulerState.STOPPING,
            PaperSchedulerState.STOPPED,
            PaperSchedulerState.EMERGENCY_STOPPED,
            PaperSchedulerState.ERROR,
        },
        PaperSchedulerState.ERROR: {
            PaperSchedulerState.STOPPED,  # Reset explicite requis
            PaperSchedulerState.EMERGENCY_STOPPED,
        },
    }

    def __init__(self) -> None:
        self._state: PaperSchedulerState = PaperSchedulerState.STOPPED
        self._lock = asyncio.Lock()
        self._emergency_abort: bool = False

        # Configuration courante
        self._strategy_id: str = "baseline_momentum"
        self._portfolio_id: int = 1
        self._interval_hours: int = 24

        # Métadonnées de suivi
        self._last_cycle_at_utc: str | None = None
        self._last_cycle_status: str | None = None
        self._last_candle_timestamp: str | None = None
        self._next_cycle_estimated_utc: str | None = None

        # Compteurs de cycles
        self._success_count: int = 0
        self._skipped_count: int = 0
        self._degraded_count: int = 0
        self._error_count: int = 0

    @property
    def lock(self) -> asyncio.Lock:
        """Verrou asynchrone partagé pour les opérations d'exécution."""
        return self._lock

    def get_state(self) -> PaperSchedulerState:
        """Retourne l'état courant."""
        return self._state

    def is_abort_requested(self) -> bool:
        """Vérifie si l'arrêt d'urgence a été déclenché."""
        return self._emergency_abort

    def can_transition_to(self, target_state: PaperSchedulerState) -> bool:
        """Vérifie si la transition de l'état actuel vers target_state est autorisée."""
        allowed = self.ALLOWED_TRANSITIONS.get(self._state, set())
        return target_state in allowed

    def transition_to(self, target_state: PaperSchedulerState) -> None:
        """
        Effectue la transition vers target_state.
        Lève HTTP 409 Conflict si la transition est illégale.
        """
        if not self.can_transition_to(target_state):
            msg = (
                f"Transition d'état invalide : impossible de passer de "
                f"'{self._state.value}' à '{target_state.value}'."
            )
            logger.warning(f"🚫 {msg}")
            raise HTTPException(status_code=409, detail=msg)

        logger.info(
            f"🔄 Transition d'état Paper Runner : {self._state.value} -> {target_state.value}"
        )
        self._state = target_state

        if target_state == PaperSchedulerState.STOPPED:
            self._emergency_abort = False

    def trigger_emergency_stop(self) -> None:
        """
        Déclenche immédiatement l'Arrêt d'Urgence (Kill Switch).
        Met l'état à EMERGENCY_STOPPED et active le drapeau d'interruption.
        """
        logger.critical("🛑 DÉCLENCHEMENT DE L'ARRÊT D'URGENCE DU PAPER RUNNER")
        self._emergency_abort = True
        self._state = PaperSchedulerState.EMERGENCY_STOPPED

    def reset_from_emergency(self) -> None:
        """Réinitialise l'arrêt d'urgence pour revenir à STOPPED."""
        if self._state != PaperSchedulerState.EMERGENCY_STOPPED:
            raise HTTPException(
                status_code=409,
                detail=f"Impossible de réinitialiser : l'état actuel n'est pas emergency_stopped (actuel: {self._state.value}).",
            )
        logger.info("🔄 Réinitialisation de l'arrêt d'urgence -> STOPPED")
        self._emergency_abort = False
        self._state = PaperSchedulerState.STOPPED

    def configure(self, strategy_id: str, portfolio_id: int, interval_hours: int) -> None:
        """Configure les paramètres d'exécution."""
        self._strategy_id = strategy_id
        self._portfolio_id = portfolio_id
        self._interval_hours = interval_hours

    def record_cycle_result(
        self,
        status: str,
        candle_timestamp: str,
        completed_at_utc: str | None = None,
        next_cycle_utc: str | None = None,
    ) -> None:
        """Met à jour les métadonnées et compteurs suite à un cycle."""
        self._last_cycle_status = status
        self._last_candle_timestamp = candle_timestamp
        self._last_cycle_at_utc = completed_at_utc or datetime.now(UTC).isoformat()
        self._next_cycle_estimated_utc = next_cycle_utc

        if status == "success":
            self._success_count += 1
        elif status == "skipped" or status == "already_processed":
            self._skipped_count += 1
        elif status == "degraded":
            self._degraded_count += 1
        elif status == "error" or status == "aborted":
            self._error_count += 1

    def get_status(self) -> PaperStatusResponse:
        """Génère la réponse de statut complète."""
        return PaperStatusResponse(
            mode="PAPER_TRADING_STRICT_SIMULATION",
            state=self._state,
            strategy_id=self._strategy_id,
            portfolio_id=self._portfolio_id,
            interval_hours=self._interval_hours,
            last_cycle_at_utc=self._last_cycle_at_utc,
            last_cycle_status=self._last_cycle_status,
            last_candle_timestamp=self._last_candle_timestamp,
            next_cycle_estimated_utc=self._next_cycle_estimated_utc,
            success_count=self._success_count,
            skipped_count=self._skipped_count,
            degraded_count=self._degraded_count,
            error_count=self._error_count,
            is_emergency_stopped=(self._state == PaperSchedulerState.EMERGENCY_STOPPED),
            lock_active=self._lock.locked(),
        )


# Instance Singleton globale pour l'application
paper_state_manager = PaperRunnerStateManager()
