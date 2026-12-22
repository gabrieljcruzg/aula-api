"""Tenant isolation helpers: a user can only ever see rows of their own school."""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import User


def get_owned[T](db: Session, model: type[T], obj_id: int, user: User) -> T:
    """Fetch a row by id, returning 404 (not 403) for other schools to avoid leaking existence."""
    obj = db.get(model, obj_id)
    if obj is None or obj.school_id != user.school_id:  # type: ignore[attr-defined]
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"{model.__name__} not found")
    return obj
