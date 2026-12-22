"""Request/response models (Pydantic v2)."""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import AttendanceStatus
from app.services.grading import validate_grade


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class GroupOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    grade: int
    letter: str
    shift: str


class StudentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
    group_id: int


class QRScan(BaseModel):
    token: str = Field(min_length=10, max_length=64)


class AttendanceIn(BaseModel):
    student_id: int
    status: AttendanceStatus
    day: date | None = None


class AttendanceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    student_id: int
    day: date
    status: AttendanceStatus


class GradeIn(BaseModel):
    student_id: int
    subject: str = Field(min_length=2, max_length=80)
    term: int = Field(ge=1, le=3)
    value: float

    @field_validator("value")
    @classmethod
    def _check(cls, v: float) -> float:
        return validate_grade(v)


class StudentReport(BaseModel):
    student_id: int
    full_name: str
    attendance_rate: float | None
    final_grade: float | None
    at_risk: bool


class GroupReport(BaseModel):
    group_id: int
    students: list[StudentReport]
    at_risk_count: int
