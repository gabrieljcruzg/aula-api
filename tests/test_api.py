from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from app.routers import attendance as attendance_router
from tests.conftest import login


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_login_rejects_bad_password(client, world):
    r = client.post("/auth/token", data={"username": "maestro@a.mx", "password": "nope"})
    assert r.status_code == 401


def test_requires_token(client):
    assert client.get("/groups").status_code == 401


def test_teacher_sees_only_own_groups(client, world):
    r = client.get("/groups", headers=login(client, "maestro@a.mx"))
    assert [g["letter"] for g in r.json()] == ["A"]


def test_principal_sees_all_school_groups(client, world):
    r = client.get("/groups", headers=login(client, "director@a.mx"))
    assert len(r.json()) == 2


def test_tenant_isolation_returns_404(client, world):
    h = login(client, "maestro@b.mx")
    assert client.get(f"/groups/{world['g1'].id}/students", headers=h).status_code == 404
    r = client.put(
        "/grades", headers=h, json={"student_id": world["ana"].id, "subject": "Física", "term": 1, "value": 9}
    )
    assert r.status_code == 404


def test_parent_cannot_use_staff_endpoints(client, world):
    assert client.get("/groups", headers=login(client, "mama@a.mx")).status_code == 403


@pytest.mark.parametrize(("hour", "minute", "expected"), [(7, 5, "present"), (7, 40, "late")])
def test_qr_scan(client, world, monkeypatch, hour, minute, expected):
    monkeypatch.setattr(
        attendance_router, "_now", lambda: datetime(2026, 9, 1, hour, minute, tzinfo=ZoneInfo("America/Mexico_City"))
    )
    h = login(client, "maestro@a.mx")
    r = client.post("/attendance/scan", headers=h, json={"token": world["ana"].qr_token})
    assert r.status_code == 201 and r.json()["status"] == expected
    dup = client.post("/attendance/scan", headers=h, json={"token": world["ana"].qr_token})
    assert dup.status_code == 409


def test_qr_from_other_school_is_unknown(client, world):
    h = login(client, "maestro@a.mx")
    r = client.post("/attendance/scan", headers=h, json={"token": world["zoe"].qr_token})
    assert r.status_code == 404


def test_manual_roll_call_is_idempotent(client, world):
    h = login(client, "maestro@a.mx")
    body = {"student_id": world["beto"].id, "status": "absent", "day": "2026-09-02"}
    assert client.put("/attendance", headers=h, json=body).json()["status"] == "absent"
    body["status"] = "excused"
    assert client.put("/attendance", headers=h, json=body).json()["status"] == "excused"


def test_grade_validation(client, world):
    h = login(client, "maestro@a.mx")
    bad = client.put(
        "/grades", headers=h, json={"student_id": world["ana"].id, "subject": "Física", "term": 1, "value": 11}
    )
    assert bad.status_code == 422


def test_group_report_flags_students_at_risk(client, world):
    h = login(client, "maestro@a.mx")
    ana, beto = world["ana"].id, world["beto"].id
    for term, (a, b) in enumerate([(10, 6), (9, 5), (9, 5)], start=1):
        client.put("/grades", headers=h, json={"student_id": ana, "subject": "Física", "term": term, "value": a})
        client.put("/grades", headers=h, json={"student_id": beto, "subject": "Física", "term": term, "value": b})
    for d in range(1, 6):
        client.put(
            "/attendance", headers=h, json={"student_id": ana, "status": "present", "day": str(date(2026, 9, d))}
        )
    r = client.get(f"/reports/groups/{world['g1'].id}", headers=h).json()
    by_name = {s["full_name"]: s for s in r["students"]}
    assert by_name["Ana López"] == {
        "student_id": ana,
        "full_name": "Ana López",
        "attendance_rate": 1.0,
        "final_grade": 9.3,
        "at_risk": False,
    }
    assert by_name["Beto Ruiz"]["final_grade"] == 5.3 and by_name["Beto Ruiz"]["at_risk"] is True
    assert r["at_risk_count"] == 1


def test_parent_sees_only_their_children(client, world):
    r = client.get("/reports/my-children", headers=login(client, "mama@a.mx"))
    assert [s["full_name"] for s in r.json()] == ["Ana López"]
    assert client.get("/reports/my-children", headers=login(client, "maestro@a.mx")).status_code == 403
