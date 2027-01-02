import os

os.environ["TEST_DB"] = "sqlite://"
import gateway as g, engine as e, openai, pytest, httpx
from types import SimpleNamespace as N
from privacy import protect, restore
from rules import number
from sandbox import preview
from test_app import client, review


def analyze(rows, domain="commerce"):
    return e.detect(rows, e.domains[domain])


def test_prices():
    rows = [
        dict(category=c, price=str(p))
        for c, p in [("Beverage", 100)] * 9
        + [("Computers", 61500)] * 4
        + [("Computers", 615000)]
    ]
    assert [x["row"] for x in analyze(rows)] == [13]


def test_distributed():
    assert not analyze([dict(price=str(p)) for p in [12, 120, 1200, 12000, 120000]])


@pytest.mark.parametrize(
    "d,rows",
    [
        ("commerce", [dict(sku="A", warehouse=x, stock="3") for x in ["w", "s", "s"]]),
        (
            "commerce",
            [
                dict(sku="A", supplier=x, price="2", currency="INR")
                for x in ["w", "s", "s"]
            ],
        ),
        (
            "supply",
            [
                dict(shipment=x, order="O1", quantity="2", status="open")
                for x in ["w", "s", "s"]
            ],
        ),
    ],
)
def test_uniqueness(d, rows):
    assert [x["row"] for x in analyze(rows, d)] == [2]


def test_city():
    rows = [
        dict(city=x) for x in ["Nagpur", "Nagpur", "Nagaur", "Banglore", "Bangalore"]
    ]
    assert [(x["row"], x["new"]) for x in analyze(rows, "crm")] == [
        (3, "Bengaluru"),
        (4, "Bengaluru"),
    ]


def test_ai_city(monkeypatch):
    monkeypatch.setattr(
        e,
        "decide",
        lambda *a: [N(key="0", value="Nagpur", reason="similar", confidence=0.99)],
    )
    r = dict(domain="crm", rows=[dict(city="Nagaur")], issues=[], mode="Balanced")
    e.enrich(None, r, "Semantic Cleaning")
    assert not r["issues"]


def contacts(phone):
    return [
        dict(name="Asha Sen", email=f"p{i}@example.org", city="Agra", phone=p)
        for i, p in enumerate(["98123 45678", phone])
    ]


def test_namesakes():
    x = analyze(contacts("9876543210"), "crm")[0]
    assert x["confidence"] < 0.5 and x["type"] == "Possible duplicate" and not x["new"]


def test_clean_phone(monkeypatch):
    rows = contacts("+91-9812345678")
    r = dict(domain="crm", rows=rows, issues=analyze(rows, "crm"), mode="Balanced")
    sent = []

    def fake(s, a, p, m):
        sent.extend(p["values"].values())
        return []

    monkeypatch.setattr(e, "decide", fake)
    e.enrich(None, r, "Duplicate Matching")
    assert sent[0]["same_phone"] and "98123" not in str(sent)


def fake_gateway(monkeypatch, replies):
    log = []
    monkeypatch.setattr(g, "ready", lambda p, m: p == "gemini")
    monkeypatch.setattr(g.time, "sleep", lambda n: log.append(n))

    def create(**kw):
        reply = next(replies)
        if isinstance(reply, Exception):
            raise reply
        return N(model="mock", usage=None, choices=[N(message=N(content=reply))])

    monkeypatch.setattr(g, "client", lambda p: N(chat=N(completions=N(create=create))))
    return N(all=lambda k: [], save=lambda *a: None, progress=log.append), log


def test_response_keys(monkeypatch):
    good = (
        '{"matches":[{"key":"0","value":"review","reason":"check","confidence":0.7}]}'
    )
    s, log = fake_gateway(
        monkeypatch, iter([good.replace('"0"', '"name_similarity"'), good])
    )
    assert (
        g.decide(s, "Duplicate Matching", {"values": {"0": {}}}, "Balanced")[0].key
        == "0"
    )


@pytest.mark.parametrize("status", [503, 0])
def test_busy(monkeypatch, status):
    req = httpx.Request("POST", "https://example.org")
    err = (
        openai.APIStatusError(
            "busy", response=httpx.Response(status, request=req), body=None
        )
        if status
        else openai.APIConnectionError(request=req)
    )
    s, log = fake_gateway(monkeypatch, iter([err] * 4))
    with pytest.raises(g.Paused, match="busy"):
        g.decide(s, "Schema", {}, "Fast")
    assert [i for i in log if isinstance(i, int)] == [1, 2, 4]
    assert log.count("Google is busy, retrying") == 3


def test_address():
    v = "flat 7 Nitin Singh, park road"
    t, k = protect(v, "address")
    assert "Nitin" not in t and restore(t, k) == v


@pytest.mark.parametrize("p", ["MS Office 2021", "Contact Lens Solution"])
def test_product(p):
    assert protect(p, "product")[0] == p


@pytest.mark.parametrize(
    "p,n",
    [("Rs 3400/-", "3400"), ("2.2 L", "220000"), ("4 lakh 50 thousand", "450000")],
)
def test_rupees(p, n):
    assert number(p, "price", e.domains["commerce"]["rules"]) == n


def test_no_decimal_noise():
    a = preview(
        {"rows": [{"price": "3499"}, {"price": "Rs 51"}]},
        "SQL",
        "SELECT cast(replace(price,'Rs ','') AS DOUBLE) as price FROM data",
    )
    assert [x["new"] for x in a] == ["51"]


def test_print():
    a = client()
    k = review(a)
    r = a.get("/api/report/" + k + "/print")
    assert r.status_code == 200 and "@media print" in r.text and "<progress" in r.text
    assert client().get("/api/report/" + k + "/print").status_code == 404


def test_separate_accuracy():
    from accuracy import summarize_cells

    report = summarize_cells(
        {(0, "a"): ("7", True), (1, "a"): ("secret", False)},
        {(0, "a"): "8", (1, "a"): "", (2, "a"): "3"},
    )
    assert (
        report["wrong_fixes"] == 2
        and report["false_flags"] == 1
        and report["review_correct"] == 1
    )


def test_a_new_database_can_be_set_up(tmp_path):
    import subprocess, sys

    env = dict(os.environ, TEST_DB="sqlite:///" + (tmp_path / "new.db").as_posix())
    done = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        env=env,
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr
