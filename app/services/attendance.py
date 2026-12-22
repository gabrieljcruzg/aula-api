"""Attendance rules and risk detection."""

from datetime import datetime, time

from app.models import AttendanceStatus

AT_RISK_ATTENDANCE = 0.80  # below 80 % attendance triggers an alert


def status_for_scan(scanned_at: datetime, late_after: str) -> AttendanceStatus:
    hh, mm = (int(x) for x in late_after.split(":"))
    return AttendanceStatus.late if scanned_at.time() > time(hh, mm) else AttendanceStatus.present


def attendance_rate(statuses: list[AttendanceStatus]) -> float | None:
    """Present, late and excused count as attended. ``None`` when there is no data."""
    if not statuses:
        return None
    attended = sum(s is not AttendanceStatus.absent for s in statuses)
    return round(attended / len(statuses), 3)


def is_at_risk(rate: float | None, final: float | None) -> bool:
    low_attendance = rate is not None and rate < AT_RISK_ATTENDANCE
    failing = final is not None and final < 6.0
    return low_attendance or failing
