"""`python -m app.cli init-db` creates tables; `seed` loads a demo school."""

import sys

from app.db import Base, SessionLocal, engine
from app.models import Group, Role, School, Student, User
from app.security import hash_password


def init_db() -> None:
    Base.metadata.create_all(engine)


def seed() -> None:
    init_db()
    db = SessionLocal()
    school = School(name="Demo Secondary School", cct="14DES9999Z")
    db.add(school)
    db.flush()
    teacher = User(
        school_id=school.id,
        email="teacher@demo.mx",
        full_name="Demo Teacher",
        role=Role.teacher,
        password_hash=hash_password("demo1234"),
    )
    db.add(teacher)
    db.flush()
    group = Group(school_id=school.id, grade=2, letter="A", teacher_id=teacher.id)
    db.add(group)
    db.flush()
    for name in ["Ana López", "Beto Ruiz", "Carla Díaz", "Diego Mora"]:
        db.add(Student(school_id=school.id, group_id=group.id, full_name=name))
    db.commit()
    print("Seeded: teacher@demo.mx / demo1234")


if __name__ == "__main__":
    {"init-db": init_db, "seed": seed}[sys.argv[1]]()
