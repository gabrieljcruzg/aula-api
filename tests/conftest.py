import os

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://postgres@localhost:5432/aula_test")
os.environ.setdefault("JWT_SECRET", "test-secret-with-at-least-32-bytes!!")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import Base, SessionLocal, engine
from app.main import app
from app.models import Group, Role, School, Student, User
from app.security import hash_password

PASSWORD = "secret-123"


@pytest.fixture(scope="session", autouse=True)
def _schema():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def _clean():
    yield
    with engine.begin() as conn:
        names = ", ".join(t.name for t in reversed(Base.metadata.sorted_tables))
        conn.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def world():
    """Two schools so every test can also check tenant isolation."""
    db = SessionLocal()
    a = School(name="Secundaria 18", cct="14DES0018A")
    b = School(name="Secundaria 113", cct="14DES0113B")
    db.add_all([a, b])
    db.flush()

    def user(school, email, role):
        u = User(
            school_id=school.id,
            email=email,
            full_name=email.split("@")[0],
            role=role,
            password_hash=hash_password(PASSWORD),
        )
        db.add(u)
        db.flush()
        return u

    principal = user(a, "director@a.mx", Role.principal)
    teacher = user(a, "maestro@a.mx", Role.teacher)
    other_teacher = user(a, "otro@a.mx", Role.teacher)
    parent = user(a, "mama@a.mx", Role.parent)
    foreign = user(b, "maestro@b.mx", Role.teacher)

    g1 = Group(school_id=a.id, grade=2, letter="A", teacher_id=teacher.id)
    g2 = Group(school_id=a.id, grade=3, letter="B", teacher_id=other_teacher.id)
    gb = Group(school_id=b.id, grade=1, letter="A", teacher_id=foreign.id)
    db.add_all([g1, g2, gb])
    db.flush()
    ana = Student(school_id=a.id, group_id=g1.id, full_name="Ana López", parent_id=parent.id)
    beto = Student(school_id=a.id, group_id=g1.id, full_name="Beto Ruiz")
    zoe = Student(school_id=b.id, group_id=gb.id, full_name="Zoé Pérez")
    db.add_all([ana, beto, zoe])
    db.commit()
    w = {k: v for k, v in locals().items() if k not in {"db", "user"}}
    db.close()
    return w


def login(client: TestClient, email: str) -> dict[str, str]:
    r = client.post("/auth/token", data={"username": email, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
