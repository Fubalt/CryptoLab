"""
Gestionnaire de tâches asynchrones.

Protège contre les analyses simultanées et permet l'annulation.
"""

import asyncio
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum

from app.core.exceptions import TaskAlreadyRunningError, TaskNotFoundError
from app.core.logger import get_logger

logger = get_logger(__name__)


class TaskStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class Task:
    id: str
    name: str
    status: TaskStatus = TaskStatus.PENDING
    progress: float = 0.0  # 0.0 – 1.0
    message: str = ""
    error: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    started_at: datetime | None = None
    completed_at: datetime | None = None
    cancel_event: asyncio.Event = field(default_factory=asyncio.Event)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status,
            "progress": self.progress,
            "message": self.message,
            "error": self.error,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }


class TaskManager:
    """
    Gestionnaire de tâches longues (analyses, backtests).

    Garantit qu'une seule tâche du même type tourne à la fois.
    """

    def __init__(self) -> None:
        self._tasks: dict[str, Task] = {}
        self._active_by_name: dict[str, str] = {}  # name -> task_id

    def create_task(self, name: str) -> Task:
        """
        Crée une nouvelle tâche.
        Lève TaskAlreadyRunningError si une tâche du même nom est en cours.
        """
        if name in self._active_by_name:
            active_id = self._active_by_name[name]
            active = self._tasks.get(active_id)
            if active and active.status in (TaskStatus.PENDING, TaskStatus.RUNNING):
                raise TaskAlreadyRunningError(
                    f"Tâche '{name}' déjà en cours (id={active_id}). "
                    "Annulez-la avant d'en lancer une nouvelle."
                )

        task_id = str(uuid.uuid4())
        task = Task(id=task_id, name=name)
        self._tasks[task_id] = task
        self._active_by_name[name] = task_id
        logger.info(f"📋 Tâche créée : {name} (id={task_id})")
        return task

    def get_task(self, task_id: str) -> Task:
        """Retourne une tâche par son ID."""
        if task_id not in self._tasks:
            raise TaskNotFoundError(f"Tâche introuvable : {task_id}")
        return self._tasks[task_id]

    def cancel_task(self, task_id: str) -> Task:
        """Demande l'annulation d'une tâche en cours."""
        task = self.get_task(task_id)
        if task.status in (TaskStatus.PENDING, TaskStatus.RUNNING):
            task.cancel_event.set()
            task.status = TaskStatus.CANCELLED
            task.completed_at = datetime.now(UTC)
            logger.info(f"🛑 Tâche annulée : {task.name} (id={task_id})")
        return task

    def mark_running(self, task: Task) -> None:
        task.status = TaskStatus.RUNNING
        task.started_at = datetime.now(UTC)

    def mark_completed(self, task: Task, message: str = "Terminé") -> None:
        task.status = TaskStatus.COMPLETED
        task.progress = 1.0
        task.message = message
        task.completed_at = datetime.now(UTC)
        logger.info(f"✅ Tâche terminée : {task.name} (id={task.id})")

    def mark_failed(self, task: Task, error: str) -> None:
        task.status = TaskStatus.FAILED
        task.error = error
        task.completed_at = datetime.now(UTC)
        logger.error(f"❌ Tâche échouée : {task.name} (id={task.id}) — {error}")

    def update_progress(self, task: Task, progress: float, message: str = "") -> None:
        task.progress = max(0.0, min(1.0, progress))
        task.message = message

    def list_tasks(self) -> list[dict]:
        return [t.to_dict() for t in self._tasks.values()]


# ─── Instance globale (singleton) ───────────────────────────
_task_manager: TaskManager | None = None


def get_task_manager() -> TaskManager:
    """Retourne l'instance globale du TaskManager."""
    global _task_manager
    if _task_manager is None:
        _task_manager = TaskManager()
    return _task_manager
