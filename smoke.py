import httpx, uuid
from pathlib import Path

a = httpx.Client(base_url="http://127.0.0.1:3000", headers={"x-omni": "1"}, timeout=30)


def post(path, data):
    req = a.post("/api/" + path, json=data)
    req.raise_for_status()
    return req.json()


assert "DataForge-AI" in a.get("/").text
d = dict(
    email=uuid.uuid4().hex + "@example.invalid",
    password=uuid.uuid4().hex,
    name="Smoke test",
    modules=["commerce", "supply", "crm"],
)
post("auth/signup", d)
post("auth/logout", {})
post("auth/login", d)
k = (
    a.post(
        "/api/upload",
        files={"file": ("sample.csv", Path("samples/products.csv").read_bytes())},
        data={"domain": "commerce", "entity": "products"},
    )
    .raise_for_status()
    .json()["id"]
)


def run():
    return a.get("/api/run/" + k).raise_for_status().json()


url = "action/" + k + "/"
post(url + "confirm", {"mapping": {h: v["value"] for h, v in run()["mapping"].items()}})
issues = run()["issues"]
i = next(i for i, x in enumerate(issues) if x["new"] == "45000")
post(url + "decide", {str(i): dict(new="45000", decision="Approved")})
post(url + "test", dict(language="SQL", script="SELECT * FROM data"))
post(url + "apply", {})
assert len(a.get("/api/records/commerce/products").json()) == 50
assert a.get("/api/download/" + k + "/" + run()["version"]).is_success
post(url + "rollback", {})
assert not a.get("/api/records/commerce/products").json()
post("auth/logout", {})
print("PostgreSQL smoke passed through Next.js")
