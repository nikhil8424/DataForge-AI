from test_app import client, send, main
from sqlalchemy import select
from types import SimpleNamespace
import jobs


def test_restart_skips_completed_step(monkeypatch):
    a = client()
    k = send(a)
    with main.engine.begin() as c:
        company = c.scalar(select(main.objects.c.company).where(main.objects.c.id == k))
        s = main.Store(c, company)
        r = s.get("run", k)
        r.update(status="Queued", job="schema", completed=["Orchestrator", "Schema"])
        s.save("run", r, k)
    monkeypatch.delenv("OMNI_DISABLE_LIVE", raising=False)
    monkeypatch.setattr(jobs, "pool", SimpleNamespace(submit=lambda fn: fn()))
    monkeypatch.setattr(
        "engine.mapping_ai",
        lambda *args: (_ for _ in ()).throw(AssertionError("repeated")),
    )
    jobs.recover()
    result = a.get("/api/run/" + k).json()
    assert result["status"] == "Mapping" and not result.get("error")


def test_resume_without_open_transaction(monkeypatch):
    a = client()
    k = send(a)
    import engine
    from sqlalchemy import event

    connections = set()
    event.listen(main.engine, "begin", lambda c: connections.add(c))
    event.listen(main.engine, "commit", lambda c: connections.discard(c))
    event.listen(main.engine, "rollback", lambda c: connections.discard(c))

    def fake(*args):
        assert not connections
        return []

    monkeypatch.setattr(engine, "decide", fake)
    monkeypatch.setattr(engine, "mapping_ai", lambda s, r: fake())
    a.post("/api/action/" + k + "/schema", json={})
    assert not a.get("/api/run/" + k).json()["error"]
