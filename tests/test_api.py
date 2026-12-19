from datetime import date, timedelta

from sqlalchemy import update

from app.core import SessionLocal
from app.schema import sessions

from .conftest import enable, person


def test_headers(client):
    r = client.get("/")
    assert (
        r.status_code == 200
        and "SoulChat" in r.text
        and r.headers["x-frame-options"] == "DENY"
    )
    assert (
        client.get("/api/health").json()
        == client.get("/api/ready").json()
        == {"status": "ok"}
    )
    assert client.get("/openapi.json").is_success


def test_auth(client):
    a = person()
    assert (
        client.post("/api/login", json=dict(a.data, password="bad")).status_code == 401
    )
    assert (
        client.post(
            "/api/register", json=dict(a.data, adult=False, display_name="A")
        ).status_code
        == 422
    )
    assert (
        a.post("/api/logout", headers={"origin": "https://evil.invalid"}).status_code
        == 403
    )
    assert a.post("/api/logout", headers={"x-soul": ""}).status_code == 403
    assert client.post("/api/recover", json=dict(a.data, code=a.code)).is_success
    assert (
        client.post("/api/recover", json=dict(a.data, code=a.code)).status_code == 400
    )
    assert a.get("/api/me").status_code == 401
    client.post("/api/login", json=a.data)
    with SessionLocal.begin() as db:
        db.execute(update(sessions).values(expires=0))
    assert client.get("/api/me").status_code == 401


def test_throttle(client):
    for _ in range(12):
        assert client.post("/api/login", json={}).status_code == 422
    assert client.post("/api/login", json={}).status_code == 429


def test_end_to_end(client):
    a = person()
    day = date.today() - timedelta(days=2)
    data = dict(day=day.isoformat(), mood="good", energy=4)
    assert a.post("/api/checkins", json=data).status_code == 403
    for path in ("activity-plan", "timeline", "journal", "chat", "insights"):
        assert a.get("/api/" + path).status_code == 403
    enable(a)
    assert a.get("/api/timeline").json()["entries"] == []
    for i in range(5):
        assert not a.get("/api/insights").json()["ready"]
        assert (
            a.post(
                "/api/checkins",
                json=dict(data, day=(day - timedelta(days=i)).isoformat()),
            ).status_code
            == 201
        )
    assert a.post("/api/checkins", json=data).status_code == 409
    assert a.post("/api/checkins", json=dict(data, day="2099-01-01")).status_code == 422
    assert a.get("/api/insights").json()["ready"]
    assert a.get("/api/communities").json()[0]["recommended"]
    assert any(
        "playlist" in x["title"]
        for x in a.get("/api/activity-plan").json()["suggestions"]
    )
    rows = a.get("/api/export").json()["checkins"]
    assert len(rows) == 5
    url = "/api/checkins/" + str(rows[0]["id"])
    assert a.put(url, json=dict(data, mood="low", day=rows[0]["day"])).is_success
    assert a.delete(url).is_success and not a.get("/api/insights").json()["ready"]
    client.cookies.update(a.cookies)
    assert a.delete("/api/account").json()["deleted"]
    person()
    assert client.get("/api/me").status_code == 401


def test_dates(monkeypatch):
    from datetime import datetime, timezone

    from app import core

    a = person()
    monkeypatch.setattr(
        core, "now", lambda: datetime(2026, 1, 1, 18, 30, tzinfo=timezone.utc)
    )
    enable(a, zone="Asia/Kolkata")
    assert a.get("/api/me").json()["today"] == "2026-01-02"
    enable(a, zone="America/New_York")
    assert a.get("/api/me").json()["today"] == "2026-01-01"
