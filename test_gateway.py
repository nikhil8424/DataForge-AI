from types import SimpleNamespace as N
import os

os.environ["TEST_DB"] = "sqlite://"
import gateway as g


def test_repair(monkeypatch):
    rows = {}
    s = N(
        all=lambda k: rows.get(k, []),
        save=lambda k, x: rows.setdefault(k, []).append(dict(x, created=g.time.time())),
    )
    replies = iter(["bad", '{"decisions":[]}'])

    def create(**kw):
        return N(
            model="mock", usage=None, choices=[N(message=N(content=next(replies)))]
        )

    monkeypatch.setattr(g, "ready", lambda *a: True)
    monkeypatch.setattr(g, "client", lambda p: N(chat=N(completions=N(create=create))))
    for i in range(2):
        assert g.decide(s, "Schema", {}, "Fast") == []
    assert [r["status"] for r in rows["call"]] == ["invalid", "ok"]
