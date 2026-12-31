from test_app import *


def join(owner, email="mate@example.org"):
    token = owner.post("/api/team/invite", json={}).json()["token"]
    b = TestClient(app, headers={"x-omni": "1"})
    assert b.get("/api/invite/" + token).json()["company"] == "Lotus"
    r = b.post(
        "/api/auth/signup",
        json=dict(email=email, password="mate-pass-1", invite=token),
    )
    return b, r, token


def test_team_shares_data_and_roles():
    a, outsider = client(), client()
    b, r, token = join(a, uid() + "@example.org")
    assert r.is_success and r.json()["role"] == "member"
    k = send(b)
    assert a.get("/api/run/" + k).is_success
    assert outsider.get("/api/run/" + k).status_code == 404
    for path, body in [
        ("plan", dict(plan="Professional")),
        ("team/invite", {}),
        ("team/remove", dict(email="x")),
        ("settings", dict(name="X", modules=["crm"])),
    ]:
        assert b.post("/api/" + path, json=body).status_code == 403
    # An invite works once.
    again = TestClient(app, headers={"x-omni": "1"}).post(
        "/api/auth/signup",
        json=dict(email=uid() + "@example.org", password="mate-pass-1", invite=token),
    )
    assert again.status_code == 404
    mail = r.json()["email"]
    assert outsider.post("/api/team/remove", json=dict(email=mail)).status_code == 404
    assert a.post("/api/team/remove", json=dict(email=mail)).is_success
    assert b.get("/api/me").status_code == 401


def test_expired_invite():
    a = client()
    token = a.post("/api/team/invite", json={}).json()["token"]
    with main.engine.begin() as c:
        s = Store(c, token.split(".")[0])
        item = s.all("invite")[0]
        s.save("invite", dict(token=item["token"], expires=1), item["id"])
    assert a.get("/api/invite/" + token).status_code == 404


def test_settings_password_activity():
    a = client()
    mail = a.get("/api/me").json()["email"]
    r = a.post("/api/settings", json=dict(name="New name", modules=["crm"]))
    assert r.json()["name"] == "New name" and r.json()["modules"] == ["crm"]
    assert not a.post("/api/settings", json=dict(name="x", modules=[])).is_success
    assert not a.post(
        "/api/password", json=dict(current="wrong", new="another-pass")
    ).is_success
    assert a.post(
        "/api/password", json=dict(current="demo-test", new="another-pass")
    ).is_success
    b = TestClient(app, headers={"x-omni": "1"})
    assert (
        b.post("/api/auth/login", json=dict(email=mail, password="demo-test")).status_code
        == 401
    )
    assert b.post(
        "/api/auth/login", json=dict(email=mail, password="another-pass")
    ).is_success
    assert a.post("/api/signout-others", json={}).json()["ended"] == 1
    assert b.get("/api/me").status_code == 401 and a.get("/api/me").is_success
    log = a.get("/api/activity").json()
    assert log[0]["by"] == mail and len(log) == 2


def test_old_accounts_and_throttle():
    a = client()
    mail = a.get("/api/me").json()["email"]
    with main.engine.begin() as c:
        u = c.execute(select(users).where(users.c.email == mail)).first()
        c.execute(
            users.update()
            .where(users.c.email == mail)
            .values(secret=password("demo-test", u.company))
        )
    login = lambda p: a.post("/api/auth/login", json=dict(email=mail, password=p))
    assert login("demo-test").is_success
    for _ in range(8):
        assert login("nope-nope").status_code == 401
    assert login("demo-test").status_code == 429
