from typing import Generic, TypeVar
from uuid import UUID

from sqlalchemy.orm import Session

ModelT = TypeVar("ModelT")


class BaseRepository(Generic[ModelT]):
    """Base class for repository implementations."""

    model: type[ModelT]

    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, record_id: UUID) -> ModelT | None:
        """Fetch a record by primary key."""

        return self.session.get(self.model, record_id)

    def add(self, instance: ModelT) -> ModelT:
        """Add and flush a model instance.

        Flushing assigns Python-side defaults such as UUID primary keys before
        the caller commits the transaction.
        """

        self.session.add(instance)
        self.session.flush()
        return instance
