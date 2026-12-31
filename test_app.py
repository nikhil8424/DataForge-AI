import os

os.environ["TEST_DB"] = "sqlite://"
from main import *
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
import main

main.engine = create_engine(
    "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
)
meta.create_all(main.engine)


def client():
    a = TestClient(app, headers={"x-omni": "1"})
    d = dict(
        email=uid() + "@example.org",
        password="demo-test",
        name="Lotus",
        modules=["commerce", "crm", "supply"],
    )
    assert a.post("/api/auth/signup", json=d).is_success
    return a


def test_auth():
    a, b = client(), client()
    assert a.get("/api/me").json()["name"] == "Lotus"
    a.post("/api/auth/logout", json={})
    assert a.get("/api/me").status_code == 401 and b.get("/api/me").is_success


def send(a):
    return a.post(
        "/api/upload",
        files={"file": ("demo.csv", open("samples/products.csv", "rb").read())},
        data={"domain": "commerce", "entity": "products"},
    ).json()["id"]


def test_scope():
    a, b = client(), client()
    k = send(a)
    assert a.get("/api/run/" + k).json()["mapping"]["unit price"]["value"] == "price"
    assert b.get("/api/run/" + k).status_code == 404
    assert b.get("/api/original/" + k).status_code == 404
    assert b.get("/api/runs").json() == []


def review(a):
    k = send(a)
    m = {h: v["value"] for h, v in a.get("/api/run/" + k).json()["mapping"].items()}
    assert a.post("/api/action/" + k + "/confirm", json={"mapping": m}).is_success
    return k


def test_decision():
    a = client()
    k = review(a)
    issues = a.get("/api/run/" + k).json()["issues"]
    assert any(x["new"] == "45000" for x in issues)
    assert not a.post(
        "/api/action/" + k + "/decide",
        json={
            str(i): dict(decision="Approved", new=x["new"])
            for i, x in enumerate(issues)
        },
    ).is_success


def test_version():
    a, b = client(), client()
    k = review(a)
    url = "/api/action/" + k + "/"
    assert a.post(
        url + "test", json=dict(language="SQL", script="SELECT * FROM data")
    ).is_success
    assert not a.post(
        url + "test",
        json=dict(language="SQL", script="SELECT * FROM read_csv('secret')"),
    ).is_success
    assert a.post(url + "apply", json={}).is_success
    v = a.get("/api/run/" + k).json()["version"]
    assert b.get("/api/download/" + k + "/" + v).status_code == 404
    assert a.post(url + "rollback", json={}).is_success


def test_commerce():
    a, b = client(), client()
    k = review(a)
    url = "/api/records/commerce/products"
    assert a.post("/api/action/" + k + "/apply", json={}).is_success
    rows = a.get(url).json()
    assert len(rows) == 50 and b.get(url).json() == []
    assert b.post(url, json=rows[0]).status_code == 404
    rows[0]["values"]["price"] = "9000"
    assert a.post(url, json=rows[0]).is_success
    assert a.post("/api/action/" + k + "/rollback", json={}).status_code == 409


def test_modules():
    a = client()
    url = "/api/records/crm/customers"
    ids = [
        a.post(
            url, json=dict(values=dict(name=name, email="a@example.org", city="Pune"))
        ).json()["id"]
        for name in ["A", "B"]
    ]
    data = dict(keep=ids[0], other=ids[1])
    assert not a.post("/api/merge", json=data).is_success
    assert a.post("/api/merge", json=dict(data, approved=True)).is_success
    assert len(a.get(url).json()) == 1
    from engine import detect

    assert detect([{"quantity": "2 quintals"}], domains["supply"])[0]["new"] == "200"
    for d in ["supply", "crm", "commerce"]:
        for k, fields in domains[d]["entities"].items():
            uri = "/api/records/" + d + "/" + k
            assert a.post(
                uri,
                json={
                    "values": {
                        x: {
                            "price": "100",
                            "amount": "200",
                            "phone": "9876543210",
                            "quantity": "2",
                            "stock": "4",
                            "email": "demo@example.org",
                            "date": "2026-01-01",
                            "capacity": "4",
                        }.get(x, "sample")
                        for x in fields
                    }
                },
            ).is_success
            assert a.get(uri).json()


def test_templates():
    a, b = client(), client()
    assert len(a.get("/api/catalog").json()) == 8
    for domain in ["finance", "education", "recruitment", "real_estate", "generic"]:
        entity = next(iter(domains[domain]["entities"]))
        sample = a.get("/api/sample/" + domain + "/" + entity)
        assert a.post(
            "/api/upload",
            files={"file": ("x.csv", sample.content)},
            data=dict(domain=domain, entity=entity),
        ).is_success
    assert (
        a.post(
            "/api/upload",
            files={"file": ("x.csv", b"sku\na\n" + b"x\n" * 1000)},
            data=dict(domain="commerce", entity="products"),
        ).status_code
        == 400
    )
    assert (
        a.post("/api/plan", json=dict(plan="Professional")).json()["plan"]
        == "Professional"
    )
    assert b.get("/api/metrics").json()["plan"] == "Starter"


def test_pause(monkeypatch):
    monkeypatch.setattr("gateway.ready", lambda *a: False)
    a = client()
    k = send(a)
    assert a.post("/api/action/" + k + "/schema", json={}).is_success
    assert a.get("/api/run/" + k).json()["status"] == "Paused"


def test_graph(monkeypatch):
    import engine as graph
    from gateway import Decision

    seen = []

    def reply(s, agent, payload, mode):
        seen.append((agent, str(payload)))
        return (
            [
                Decision(
                    key="0",
                    value="Apple iPhone 17 Black 256GB",
                    reason="Expand abbreviation",
                    confidence=0.92,
                )
            ]
            if agent == "Semantic Cleaning"
            else []
        )

    monkeypatch.setattr(graph, "decide", reply)
    a = client()
    k = a.post(
        "/api/upload",
        files={"file": ("sample.csv", open("samples/products.csv", "rb").read())},
        data=dict(domain="commerce", entity="products", mode="Balanced"),
    ).json()["id"]
    url = "/api/action/" + k + "/"
    a.post(url + "schema", json={})
    m = {h: v["value"] for h, v in a.get("/api/run/" + k).json()["mapping"].items()}
    a.post(url + "confirm", json=dict(mapping=m))
    run = a.get("/api/run/" + k).json()
    assert run["status"] == "Review" and any(
        x["new"].startswith("Apple") for x in run["issues"]
    )
    assert sum(agent == "Semantic Cleaning" for agent, payload in seen) == 1
    assert "Asha" not in graph.masked("Asha Rao, asha@example.org 9800012345")


def test_excel():
    from io import BytesIO

    buf = BytesIO()
    pd.DataFrame([dict(sku="IN", product="Tea", price="90", category="Food")]).to_excel(
        buf, index=False
    )
    a = client()
    k = a.post(
        "/api/upload",
        files={"file": ("items.xlsx", buf.getvalue())},
        data=dict(domain="commerce", entity="products"),
    ).json()["id"]
    assert a.get("/api/original/" + k).content == buf.getvalue()


def test_score():
    from accuracy import evaluate

    assert evaluate(None, "Rules only")["counts"]["rows"] == 240


def test_reporting_and_many():
    a = client()
    k = a.post(
        "/api/upload",
        files={
            "file": (
                "many.csv",
                (
                    "sku,product,price,category\n"
                    + "".join(f"Q{i},Book,INR 3k,Media\n" for i in range(1000))
                ).encode(),
            )
        },
        data={"domain": "commerce", "entity": "products"},
    ).json()["id"]
    url = "/api/action/" + k + "/"
    a.post(
        url + "confirm",
        json={"mapping": {x: x for x in ["sku", "product", "price", "category"]}},
    )
    r = a.get("/api/run/" + k).json()
    assert r["id"] == k and len(r["issues"]) == 1000
    assert a.get("/api/report/" + k).json()["found"] == 1000
    assert client().get("/api/report/" + k).status_code == 404


def test_hosted_job_that_was_cut_off_can_be_resumed(monkeypatch):
    import time
    from jobs import expire

    run = dict(status="Queued", beat=time.time() - 400)

    class Fake:
        def get(self, *a):
            return run

        def save(self, *a):
            pass

    assert expire(Fake(), "x", dict(run))["status"] == "Queued"
    monkeypatch.setenv("VERCEL", "1")
    assert expire(Fake(), "x", dict(run, beat=time.time()))["status"] == "Queued"
    assert expire(Fake(), "x", dict(run))["status"] == "Paused"
