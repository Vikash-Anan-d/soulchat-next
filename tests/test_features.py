from .conftest import enable, person


def test_private():
    a, b = person(), person("B")
    enable(a)
    enable(b)
    assert a.post("/api/journal", json={"body": "work ' OR 1=1 -- <script>"}).is_success
    assert not a.get("/api/insights").json()["themes"]
    enable(a, themes=True)
    assert a.get("/api/insights").json()["themes"] == {"work": 1}
    id = a.get("/api/journal").json()[0]["id"]
    assert b.delete(f"/api/journal/{id}").status_code == 404
    assert not b.get("/api/journal").json()
    res = a.post("/api/chat", json={"body": "I want to hurt myself"}).json()
    assert "emergency" in res["reply"]
    assert (
        b.post("/api/chat", json={"body": "hi", "thread": res["thread"]}).status_code
        == 404
    )
    assert a.put("/api/preferences", json={"consent": False}).is_success
    assert all(
        not a.get("/api/export").json()[k] for k in ("journal", "threads", "turns")
    )


def test_matches():
    a, b, c = person(), person("B"), person("C")
    enable(a, discoverable=True)
    assert a.get("/api/people").json() == []
    enable(b, discoverable=True)
    b.post("/api/journal", json={"body": "secret"})
    p = a.get("/api/people").json()[0]
    assert set(p) == {"id", "name", "status", "shared"} and len(p["shared"]) == 2
    path = f"/api/messages/{b.id}"
    assert a.post(path, json={"body": "hi"}).status_code == 403
    assert a.post(f"/api/people/{b.id}/request").is_success
    assert a.post(f"/api/people/{b.id}/accept").status_code == 403
    assert b.post(f"/api/people/{a.id}/accept").is_success
    assert a.post(path, json={"body": "hi"}).is_success
    assert b.get(f"/api/messages/{a.id}").json()["messages"][0]["body"] == "hi"
    assert c.get(path).status_code == 403
    assert b.post(f"/api/report/{a.id}", json={"body": "abuse"}).is_success
    assert b.post(f"/api/people/{a.id}/block").is_success
    assert a.get(path).status_code == 404
    assert a.post(f"/api/people/{b.id}/request").status_code == 404


def test_rooms():
    a, b = person(), person("B")
    assert a.post(
        "/api/communities", json=dict(name="Sea", topic="art", description="Ocean")
    ).is_success
    room = next(x["id"] for x in a.get("/api/communities").json() if x["name"] == "Sea")
    path = f"/api/communities/{room}"
    assert b.get(path).status_code == 403
    assert b.post(path + "/join").is_success
    assert a.post(f"/api/posts/{room}", json={"body": "hello"}).is_success
    id = b.get(path).json()["posts"][0]["id"]
    assert b.post(f"/api/posts/{room}", json={"parent": id, "body": "hi"}).is_success
    assert b.post(f"/api/react/{id}").is_success
    assert a.get(path).json()["posts"][0]["count"] == 1
    assert b.post(path + "/leave").is_success
    assert b.get(path).status_code == 403
    assert a.delete("/api/account").is_success
    assert not b.get("/api/export").json()["posts"]
