"""Generic CRUD repository — works with any SQLAlchemy model."""

import logging
from typing import Any, TypeVar

from sqlalchemy.orm import Session

from app.core.database import Base

logger = logging.getLogger(__name__)

ModelType = TypeVar("ModelType", bound=Base)


class CRUDRepository:
    """Reusable database operations for any SQLAlchemy model."""

    def __init__(self, model: type[ModelType]):
        self.model = model

    def get_all(self, db: Session) -> list[ModelType]:
        logger.debug("Fetching all %s records", self.model.__tablename__)
        return db.query(self.model).all()

    def get_by_id(self, db: Session, record_id: int) -> ModelType | None:
        logger.debug("Fetching %s id=%s", self.model.__tablename__, record_id)
        return db.query(self.model).filter(self.model.id == record_id).first()

    def create(self, db: Session, obj: ModelType) -> ModelType:
        db.add(obj)
        db.commit()
        db.refresh(obj)
        logger.info("Created %s id=%s", self.model.__tablename__, obj.id)
        return obj

    def update(self, db: Session, record_id: int, data: dict[str, Any]) -> ModelType | None:
        obj = self.get_by_id(db, record_id)
        if obj is None:
            return None
        for key, value in data.items():
            setattr(obj, key, value)
        db.commit()
        db.refresh(obj)
        logger.info("Updated %s id=%s fields=%s", self.model.__tablename__, record_id, list(data))
        return obj

    def delete(self, db: Session, record_id: int) -> bool:
        obj = self.get_by_id(db, record_id)
        if obj is None:
            return False
        db.delete(obj)
        db.commit()
        logger.info("Deleted %s id=%s", self.model.__tablename__, record_id)
        return True
