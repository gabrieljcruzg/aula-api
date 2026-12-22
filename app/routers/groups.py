from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Group, Role, Student, User
from app.schemas import GroupOut, StudentOut
from app.security import require
from app.tenancy import get_owned

router = APIRouter(prefix="/groups", tags=["groups"])
staff = require(Role.principal, Role.teacher)


@router.get("", response_model=list[GroupOut])
def list_groups(user: User = Depends(staff), db: Session = Depends(get_db)) -> list[Group]:
    q = select(Group).where(Group.school_id == user.school_id)
    if user.role is Role.teacher:
        q = q.where(Group.teacher_id == user.id)
    return list(db.scalars(q.order_by(Group.grade, Group.letter)))


@router.get("/{group_id}/students", response_model=list[StudentOut])
def list_students(group_id: int, user: User = Depends(staff), db: Session = Depends(get_db)) -> list[Student]:
    group = get_owned(db, Group, group_id, user)
    return group.students
