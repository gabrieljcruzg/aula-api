import pytest

from app.models import AttendanceStatus as S
from app.services.attendance import attendance_rate, is_at_risk, status_for_scan
from app.services.grading import final_grade, is_failing, truncate_1, validate_grade


@pytest.mark.parametrize(
    ("terms", "expected"),
    [([10, 9, 9], 9.3), ([6, 6, 5], 5.6), ([8.5, 9, 7.9], 8.4), ([], None), ([7], 7.0)],
)
def test_final_grade_truncates_not_rounds(terms, expected):
    assert final_grade(terms) == expected


def test_truncate():
    assert truncate_1(9.99) == 9.9


@pytest.mark.parametrize("bad", [4.9, 10.1, 7.25])
def test_validate_rejects(bad):
    with pytest.raises(ValueError):
        validate_grade(bad)


def test_failing_threshold():
    assert is_failing(5.9) and not is_failing(6.0) and not is_failing(None)


def test_attendance_rate_counts_late_and_excused():
    assert attendance_rate([S.present, S.late, S.excused, S.absent]) == 0.75
    assert attendance_rate([]) is None


def test_risk_rules():
    assert is_at_risk(0.79, 9.0)
    assert is_at_risk(0.95, 5.5)
    assert not is_at_risk(0.95, 8.0)
    assert not is_at_risk(None, None)


def test_late_after(monkeypatch):
    from datetime import datetime

    assert status_for_scan(datetime(2026, 9, 1, 7, 10), "07:15") is S.present
    assert status_for_scan(datetime(2026, 9, 1, 7, 16), "07:15") is S.late
