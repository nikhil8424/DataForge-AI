from test_app import client, review, main
from types import SimpleNamespace as N
import engine as e, gateway as g, pytest
from sandbox import preview
from sqlalchemy import select


def test_planner(monkeypatch):
    rows = [dict(email="PERSON@example.org")]
    r = dict(
        domain="crm",
        mode="High Accuracy",
        rows=rows,
        issues=e.detect(rows, e.domains["crm"]),
    )
    sent = []

    def answer(s, a, p, m):
        sent.append(p)
        return [N(key="0", value="[private]", confidence=1, reason="normalize")]

    monkeypatch.setattr(e, "decide", answer)
    e.enrich(None, r, "Fix Planner")
    assert r["issues"][0]["new"] == "person@example.org"
    assert not sent


@pytest.mark.parametrize("value", ["[private]", "x[[P11]]y"])
def test_no_placeholders(value):
    with pytest.raises(ValueError):
        preview(
            dict(rows=[{"city": "Paris"}]), "SQL", f"select '{value}' as city from data"
        )


@pytest.mark.parametrize("value", ["[private]", "x[[P11]]y"])
def test_approve(value):
    a = client()
    k = review(a)
    assert (
        a.post(
            f"/api/action/{k}/decide", json={"0": dict(new=value, decision="Approved")}
        ).status_code
        == 400
    )


def test_stored_apply():
    a = client()
    k = review(a)
    with main.engine.begin() as c:
        co = c.scalar(select(main.objects.c.company).where(main.objects.c.id == k))
        s = main.Store(c, co)
        r = s.get("run", k)
        r["issues"][0].update(decision="Approved", new="[[P0]]")
        s.save("run", r, k)
    assert a.post(f"/api/action/{k}/apply", json={}).status_code == 400
    assert not a.get("/api/records/commerce/products").json()


def test_script_agent():
    with pytest.raises(ValueError):
        g.decode('{"code":"select \'[private]\' as name from data"}', "Code Generator")
