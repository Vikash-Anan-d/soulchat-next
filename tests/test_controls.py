from datetime import timedelta

from sqlalchemy import select

from app import account, social
from app.core import SessionLocal, now
from app.schema import users

from .conftest import enable, person


def test_disabled(monkeypatch):
    monkeypatch.setattr(account, "social", False)
    monkeypatch.setattr(social, "social", False)
    a = person()
    assert a.get("/api/people").status_code == 403
    assert (
        a.put(
            "/api/preferences", json=dict(consent=False, discoverable=True)
        ).status_code
        == 403
    )
    id = a.get("/api/communities").json()[0]["id"]
    assert a.post(f"/api/communities/{id}/join").status_code == 403


def test_plan_and_context():
    a = person()
    enable(a, goals=["Learn"], context=True)
    for i in range(3):
        day = (now().date() - timedelta(days=i)).isoformat()
        assert a.post(
            "/api/checkins",
            json=dict(day=day, mood="low", energy=i + 1, activity="walk"),
        ).is_success
    x = a.get("/api/insights").json()
    assert x["average_energy"] == 2 and x["energy_change"] == -2
    assert x["activities"] == {"walk": {"low": 3}}
    assert x["week"]["days"] == 3 and x["needed"] == 2
    assert "low" in a.post("/api/chat", json={"body": "Hello"}).json()["reply"]
    enable(a, goals=["Learn"])
    assert not a.get("/api/chat").json()["threads"]
    assert "low" not in a.post("/api/chat", json={"body": "Hello"}).json()["reply"]
    path = "/api/activity-plan"

    def ideas():
        return a.get(path).json()["suggestions"]

    idea = next(x for x in ideas() if "learn" in x["idea"])
    for state in ("planned", "done", "dismissed"):
        assert a.put(
            path, json=dict(idea=idea["idea"], title="Read", state=state)
        ).is_success
        assert ideas()[-1]["state"] == state
    assert a.put("/api/preferences", json={"consent": False}).is_success
    assert not a.get("/api/export").json()["plans"]
    assert not a.get("/api/export").json()["checkins"]


def test_denied_and_moderation(monkeypatch):
    from app.moderate import main

    a, b = person(), person("Bee")
    for c in (a, b):
        enable(c, discoverable=True)
    path = f"/api/people/{b.id}/request"
    assert a.post(path).is_success
    assert b.post(f"/api/people/{a.id}/decline").is_success
    assert a.post(path).status_code == 403
    assert b.post(f"/api/report/{a.id}", json={"body": "test"}).is_success
    report = b.get("/api/export").json()["reports"][0]
    monkeypatch.setattr("sys.argv", ["moderate", "suspend", str(report["id"])])
    main()
    assert a.get("/api/me").status_code == 401
    with SessionLocal() as db:
        assert db.scalar(select(users.c.suspended).where(users.c.id == a.id))


def test_logout_and_validation():
    a = person()
    enable(a)
    assert a.post("/api/journal", json={"body": "  "}).status_code == 422
    assert (
        a.post("/api/journal", json={"body": "ok", "user_id": 123}).status_code == 422
    )
    assert (
        a.put(
            "/api/preferences", json={"consent": True, "zone": "Invalid/Zone"}
        ).status_code
        == 422
    )
    assert a.post("/api/logout").is_success
    assert a.get("/api/export").status_code == 401
