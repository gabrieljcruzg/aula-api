from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Attendance, Grade, Group, Role, Student, User
from app.schemas import GroupReport, StudentReport
from app.security import current_user, require
from app.services.attendance import attendance_rate, is_at_risk
from app.services.grading import final_grade
from app.tenancy import get_owned

router = APIRouter(prefix="/reports", tags=["reports"])
staff = require(Role.principal, Role.teacher)


def _report_for(db: Session, students: list[Student], subject: str | None) -> list[StudentReport]:
    ids = [s.id for s in students]
    statuses: dict[int, list] = defaultdict(list)
    for a in db.scalars(select(Attendance).where(Attendance.student_id.in_(ids))):
        statuses[a.student_id].append(a.status)
    grades: dict[int, list[float]] = defaultdict(list)
    q = select(Grade).where(Grade.student_id.in_(ids))
    if subject:
        q = q.where(Grade.subject == subject)
    for g in db.scalars(q):
        grades[g.student_id].append(float(g.value))
    out = []
    for s in students:
        rate, final = attendance_rate(statuses[s.id]), final_grade(grades[s.id])
        out.append(
            StudentReport(
                student_id=s.id,
                full_name=s.full_name,
                attendance_rate=rate,
                final_grade=final,
                at_risk=is_at_risk(rate, final),
            )
        )
    return out


@router.get("/groups/{group_id}", response_model=GroupReport)
def group_report(
    group_id: int, subject: str | None = None, user: User = Depends(staff), db: Session = Depends(get_db)
) -> GroupReport:
    group = get_owned(db, Group, group_id, user)
    rows = _report_for(db, group.students, subject)
    return GroupReport(group_id=group.id, students=rows, at_risk_count=sum(r.at_risk for r in rows))


@router.get("/my-children", response_model=list[StudentReport])
def parent_report(user: User = Depends(current_user), db: Session = Depends(get_db)) -> list[StudentReport]:
    """Parents only see their own children."""
    if user.role is not Role.parent:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Parents only")
    kids = list(db.scalars(select(Student).where(Student.parent_id == user.id)))
    return _report_for(db, kids, None)
