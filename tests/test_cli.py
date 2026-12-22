from sqlalchemy import func, select

from app import cli
from app.db import SessionLocal
from app.models import Student


def test_seed_creates_demo_school(capsys):
    cli.seed()
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Student)) == 4
    assert "teacher@demo.mx" in capsys.readouterr().out
