from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.models import Attendance, Role, Student, User
from app.schemas import AttendanceIn, AttendanceOut, QRScan
from app.security import require
from app.services.attendance import status_for_scan
from app.tenancy import get_owned

router = APIRouter(prefix="/attendance", tags=["attendance"])
staff = require(Role.principal, Role.teacher)
TZ = ZoneInfo("America/Mexico_City")


def _now() -> datetime:
    return datetime.now(TZ)


@router.post("/scan", response_model=AttendanceOut, status_code=status.HTTP_201_CREATED)
def scan_qr(body: QRScan, user: User = Depends(staff), db: Session = Depends(get_db)) -> Attendance:
    """Check a student in at the school gate by scanning the QR on their ID card."""
    student = db.scalar(select(Student).where(Student.qr_token == body.token, Student.school_id == user.school_id))
    if student is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown card")
    now = _now()
    record = Attendance(
        school_id=user.school_id,
        student_id=student.id,
        day=now.date(),
        status=status_for_scan(now, get_settings().late_after),
        recorded_by=user.id,
    )
    db.add(record)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Already checked in today") from exc
    return record


@router.put("", response_model=AttendanceOut)
def set_attendance(body: AttendanceIn, user: User = Depends(staff), db: Session = Depends(get_db)) -> Attendance:
    """Manual roll call: create or correct a record (idempotent upsert)."""
    student = get_owned(db, Student, body.student_id, user)
    day = body.day or _now().date()
    record = db.scalar(select(Attendance).where(Attendance.student_id == student.id, Attendance.day == day))
    if record is None:
        record = Attendance(
            school_id=user.school_id, student_id=student.id, day=day, status=body.status, recorded_by=user.id
        )
        db.add(record)
    else:
        record.status, record.recorded_by = body.status, user.id
    db.commit()
    return record
