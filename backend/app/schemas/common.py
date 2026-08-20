"""
Schémas Pydantic communs réutilisables.
"""

from datetime import datetime
from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class PaginationParams(BaseModel):
    """Paramètres de pagination pour les endpoints de liste."""

    page: int = Field(default=1, ge=1, description="Numéro de page (commence à 1)")
    page_size: int = Field(default=20, ge=1, le=100, description="Nombre d'éléments par page")

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size


class PaginatedResponse(BaseModel, Generic[T]):
    """Réponse paginée générique."""

    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int

    @classmethod
    def from_list(cls, items: list[T], total: int, page: int, page_size: int):
        import math

        return cls(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=math.ceil(total / page_size) if page_size > 0 else 0,
        )


class TaskResponse(BaseModel):
    """Réponse pour une tâche asynchrone."""

    task_id: str
    name: str
    status: str
    progress: float = 0.0
    message: str = ""
    error: str | None = None
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None


class HealthResponse(BaseModel):
    """Réponse du health check."""

    status: str
    version: str
    mode: str
    exchange_id: str
    database: str
    timestamp: datetime


class ErrorResponse(BaseModel):
    """Réponse d'erreur standardisée."""

    error: str
    detail: str | None = None
    code: str | None = None
