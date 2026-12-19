import os
import tempfile
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ.update(
    APP_ENV="test",
    SOCIAL_ENABLED="1",
    DATABASE_URL=os.getenv("SOUL_TEST_URL")
    or "sqlite:///" + str(Path(temp.name) / "unit.db"),
)
from sqlalchemy import inspect

from app.core import engine
from app.main import app, limits
from app.schema import groups, metadata, seeds

if inspect(engine).get_table_names():
    raise RuntimeError("Use an empty disposable test database")
command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture(autouse=True)
def reset():
    limits.clear()
    with engine.begin() as conn:
        for table in reversed(metadata.sorted_tables):
            conn.execute(table.delete())
        conn.execute(
            groups.insert(), [dict(name=n, topic=t, description=d) for n, t, d in seeds]
        )


@pytest.fixture
def client():
    return TestClient(app, headers={"x-soul": "1"})


def person(name="Alex"):
    c = TestClient(app, headers={"x-soul": "1"})
    c.data = {"email": name + "@example.com", "password": "strong-password-123"}
    res = c.post("/api/register", json=dict(**c.data, adult=True, display_name=name))
    assert res.status_code == 201, res.text
    c.code = res.json()["recovery"]
    assert c.post("/api/login", json=c.data).is_success
    c.id = c.get("/api/me").json()["id"]
    return c


def enable(c, **kw):
    assert c.put(
        "/api/preferences", json=dict(consent=True, interests=["music", "books"], **kw)
    ).is_success
