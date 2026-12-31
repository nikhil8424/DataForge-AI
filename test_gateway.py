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


def test_fenced(monkeypatch):
    replies = iter([1.0, "test"])
    monkeypatch.setattr(g, "reserve", lambda *a: next(replies))
    monkeypatch.setattr(g.time, "sleep", lambda n: None)
    monkeypatch.setattr(g, "ready", lambda *a: True)
    raw = '```json {"decisions":[{"key":1,"value":12,"reason":"numeric","confidence":0.9}]} ```'

    def create(**kw):
        return N(model="mock", usage=None, choices=[N(message=N(content=raw))])

    monkeypatch.setattr(g, "client", lambda p: N(chat=N(completions=N(create=create))))
    assert (
        g.decide(N(all=lambda k: [], save=lambda *args: None), "Schema", {}, "Fast")[
            0
        ].value
        == "12"
    )


def test_same_provider(monkeypatch):
    replies = []

    def fake(store, agent, payload, mode, *args):
        replies.append(payload)
        return g.Answer(decisions=[]), "gemini"

    monkeypatch.setattr(g, "ask", fake)
    monkeypatch.setattr(g, "ready", lambda p, m: p == "gemini")
    g.decide(N(), "Schema", {}, "High Accuracy")
    assert "same-provider review" in replies[-1]["task"]
