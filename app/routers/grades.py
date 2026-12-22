from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Grade, Role, Student, User
from app.schemas import GradeIn
from app.security import require
from app.tenancy import get_owned

router = APIRouter(prefix="/grades", tags=["grades"])
staff = require(Role.principal, Role.teacher)


@router.put("", status_code=204)
def upsert_grade(body: GradeIn, user: User = Depends(staff), db: Session = Depends(get_db)) -> None:
    student = get_owned(db, Student, body.student_id, user)
    grade = db.scalar(
        select(Grade).where(Grade.student_id == student.id, Grade.subject == body.subject, Grade.term == body.term)
    )
    if grade is None:
        db.add(
            Grade(
                school_id=user.school_id, student_id=student.id, subject=body.subject, term=body.term, value=body.value
            )
        )
    else:
        grade.value = body.value
    db.commit()
