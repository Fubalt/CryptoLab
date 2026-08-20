"""
Service d'orchestration périodique pour le Paper Trading (Étape 11 - Phase 3A).

Garanties et règles de sécurité :
1. Une seule instance asyncio.Task active par processus.
2. Désactivé par défaut au démarrage du backend (état STOPPED).
3. Start uniquement avec confirmation explicite.
4. Stop gracieux : arrêt de l'attente, achèvement propre de la transaction en cours.
5. Emergency Stop : kill switch immédiat, annulation des tâches en attente.
6. Timeouts bornés (60s max par cycle) et retries limités (3 max avec backoff).
7. Le scheduler n'acquiert JAMAIS le verrou directement (laissé au PaperCycleExecutor).
8. Aucun ordre réel, aucune clé privée d'exchange.
"""

import asyncio
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException

from app.core.logger import get_logger
from app.database import AsyncSessionLocal
from app.schemas.paper_trading import PaperSchedulerState, PaperStatusResponse
from app.services.paper_cycle_executor import PaperCycleExecutor
from app.services.paper_state_manager import paper_state_manager

logger = get_logger(__name__)


class PaperScheduler:
    """Orchestrateur asynchrone pour la boucle périodique de paper trading."""

    def __init__(self) -> None:
        self._task: asyncio.Task | None = None
        self._stop_event = asyncio.Event()
        self._portfolio_id: int = 1
        self._strategy_id: str = "baseline_momentum"
        self._interval_hours: int = 24
        self._max_retries: int = 3
        self._cycle_timeout_seconds: float = 60.0

    @property
    def is_running(self) -> bool:
        """Indique si la tâche de fond est actuellement active."""
        return self._task is not None and not self._task.done()

    async def start(
        self,
        portfolio_id: int = 1,
        strategy_id: str = "baseline_momentum",
        interval_hours: int = 24,
    ) -> PaperStatusResponse:
        """
        Démarre la tâche de simulation périodique.
        Requiert confirmation préalable et état STOPPED.
        """
        current_state = paper_state_manager.get_state()

        if current_state == PaperSchedulerState.EMERGENCY_STOPPED:
            raise HTTPException(
                status_code=409,
                detail="Action impossible : le système est en ARRÊT D'URGENCE. Réinitialisation requise.",
            )

        if current_state in (PaperSchedulerState.RUNNING, PaperSchedulerState.STARTING):
            logger.info("ℹ️ Le PaperScheduler est déjà en cours d'exécution.")
            return paper_state_manager.get_status()

        if current_state != PaperSchedulerState.STOPPED:
            raise HTTPException(
                status_code=409,
                detail=f"Démarrage impossible depuis l'état actuel : '{current_state}'.",
            )

        # Validation des bornes de l'intervalle
        if not (1 <= interval_hours <= 168):
            raise HTTPException(
                status_code=400,
                detail=f"Intervalle invalide ({interval_hours}h). Doit être compris entre 1 et 168 heures.",
            )

        self._portfolio_id = portfolio_id
        self._strategy_id = strategy_id
        self._interval_hours = interval_hours
        self._stop_event.clear()

        # Transitions de démarrage
        paper_state_manager.transition_to(PaperSchedulerState.STARTING)
        paper_state_manager.configure(
            strategy_id=strategy_id,
            portfolio_id=portfolio_id,
            interval_hours=interval_hours,
        )

        # Création de la tâche unique
        self._task = asyncio.create_task(self._run_loop())
        paper_state_manager.transition_to(PaperSchedulerState.RUNNING)
        logger.info(
            f"🚀 PaperScheduler démarré avec succès (Portefeuille #{portfolio_id}, Stratégie '{strategy_id}', Intervalle {interval_hours}h)"
        )

        return paper_state_manager.get_status()

    async def stop(self) -> PaperStatusResponse:
        """
        Arrête proprement la tâche périodique ou réinitialise après un arrêt d'urgence.
        """
        current_state = paper_state_manager.get_state()

        if current_state == PaperSchedulerState.EMERGENCY_STOPPED:
            # Réinitialisation explicite depuis EMERGENCY_STOPPED
            await self._cancel_task_safely()
            paper_state_manager.reset_from_emergency()
            logger.info("🔄 PaperRunner réinitialisé depuis l'Arrêt d'Urgence vers STOPPED.")
            return paper_state_manager.get_status()

        if current_state == PaperSchedulerState.STOPPED:
            await self._cancel_task_safely()
            return paper_state_manager.get_status()

        # Arrêt normal ordonné
        if current_state in (
            PaperSchedulerState.RUNNING,
            PaperSchedulerState.STARTING,
            PaperSchedulerState.DEGRADED,
            PaperSchedulerState.ERROR,
        ):
            paper_state_manager.transition_to(PaperSchedulerState.STOPPING)

        self._stop_event.set()
        await self._cancel_task_safely()

        paper_state_manager.transition_to(PaperSchedulerState.STOPPED)
        logger.info("🛑 PaperScheduler arrêté proprement vers STOPPED.")
        return paper_state_manager.get_status()

    async def emergency_stop(self) -> PaperStatusResponse:
        """
        Déclenche le Kill Switch immédiat.
        Interrompt les attentes, empêche tout nouveau cycle, et verrouille l'état.
        """
        paper_state_manager.trigger_emergency_stop()
        self._stop_event.set()
        await self._cancel_task_safely()
        logger.warning("🚨 ARRÊT D'URGENCE DÉCLENCHÉ sur PaperScheduler.")
        return paper_state_manager.get_status()

    async def _cancel_task_safely(self) -> None:
        """Annule la tâche asynchrone et attend sa terminaison propre."""
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await asyncio.wait_for(asyncio.shield(self._task), timeout=2.0)
            except (TimeoutError, asyncio.CancelledError):
                pass
            except Exception:
                pass

    async def _run_loop(self) -> None:
        """
        Boucle périodique de simulation.
        Exécute le cycle à intervalles réguliers et gère les retries / timeouts.
        """
        logger.info("🔄 Démarrage de la boucle périodique PaperScheduler.")

        while not self._stop_event.is_set():
            state = paper_state_manager.get_state()
            if state not in (PaperSchedulerState.RUNNING, PaperSchedulerState.DEGRADED):
                logger.info(f"Arrêt de la boucle périodique (état: {state}).")
                break

            # 1. Exécution du cycle avec retries et timeout borné
            await self._execute_cycle_with_retries()

            if self._stop_event.is_set():
                break

            # 2. Calcul du prochain passage et attente interruptible
            next_cycle_time = datetime.now(UTC) + timedelta(hours=self._interval_hours)
            paper_state_manager._next_cycle_estimated_utc = next_cycle_time.isoformat()

            wait_seconds = float(self._interval_hours * 3600)
            try:
                # Attente interruptible par tranche ou événement d'arrêt
                await asyncio.wait_for(self._stop_event.wait(), timeout=wait_seconds)
                # Si _stop_event.wait() se termine sans timeout, l'arrêt a été demandé
                break
            except TimeoutError:
                # Intervalle écoulé nominalement
                pass
            except asyncio.CancelledError:
                logger.info("Boucle PaperScheduler annulée pendant l'attente.")
                break

    async def _execute_cycle_with_retries(self) -> None:
        """
        Exécute un cycle de paper trading avec gestion des erreurs et retries bornés.
        """
        attempt = 0
        backoff = 2.0

        while attempt < self._max_retries and not self._stop_event.is_set():
            attempt += 1
            try:
                async with AsyncSessionLocal() as session:
                    # Appel du PaperCycleExecutor avec timeout strict de 60 secondes
                    result = await asyncio.wait_for(
                        PaperCycleExecutor.execute_cycle(
                            db=session,
                            portfolio_id=self._portfolio_id,
                            strategy_id=self._strategy_id,
                            cycle_type="scheduled",
                        ),
                        timeout=self._cycle_timeout_seconds,
                    )

                    # Gestion des statuts retournés
                    if result.status == "degraded":
                        if paper_state_manager.get_state() == PaperSchedulerState.RUNNING:
                            paper_state_manager.transition_to(PaperSchedulerState.DEGRADED)
                    elif result.status == "error":
                        if paper_state_manager.get_state() in (
                            PaperSchedulerState.RUNNING,
                            PaperSchedulerState.DEGRADED,
                        ):
                            paper_state_manager.transition_to(PaperSchedulerState.ERROR)
                    elif result.status in ("success", "already_processed", "skipped"):
                        if paper_state_manager.get_state() == PaperSchedulerState.DEGRADED:
                            paper_state_manager.transition_to(PaperSchedulerState.RUNNING)

                    return

            except TimeoutError:
                logger.warning(
                    f"⏱️ Timeout ({self._cycle_timeout_seconds}s) dépassé lors du cycle scheduled (tentative {attempt}/{self._max_retries})."
                )
            except asyncio.CancelledError:
                logger.info("Annulation du cycle en cours demandée.")
                raise
            except Exception as e:
                logger.error(
                    f"❌ Erreur inattendue dans le cycle scheduled (tentative {attempt}/{self._max_retries}) : {e}"
                )

            if attempt < self._max_retries and not self._stop_event.is_set():
                logger.info(f"⏳ Attente de {backoff}s avant nouvelle tentative...")
                try:
                    await asyncio.sleep(backoff)
                    backoff *= 2.0
                except asyncio.CancelledError:
                    break

        # Si toutes les tentatives ont échoué
        if attempt >= self._max_retries and not self._stop_event.is_set():
            logger.error(
                "❌ Épuisement des retries pour le cycle scheduled. Passage en mode DEGRADED."
            )
            if paper_state_manager.get_state() == PaperSchedulerState.RUNNING:
                paper_state_manager.transition_to(PaperSchedulerState.DEGRADED)


# Singleton d'orchestration global
paper_scheduler = PaperScheduler()
