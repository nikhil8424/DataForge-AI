"""Loopback-only browser test server. Uses disposable SQLite and no provider credentials."""

import os, tempfile, json
from pathlib import Path
from types import SimpleNamespace as N

if __name__ != "__main__":
    raise RuntimeError("Only execute as an isolated test process")
os.environ["OMNI_DISABLE_LIVE"] = "1"
os.environ["OMNI_FINAL_CAP"] = "0"
for provider in ("GEMINI", "GROQ", "OPENROUTER"):
    os.environ[provider + "_API_KEY"] = ""
with tempfile.TemporaryDirectory() as folder:
    os.environ["TEST_DB"] = "sqlite:///" + (Path(folder) / "test.db").as_posix()
    import main, gateway, local_ai, uvicorn

    assert main.engine.dialect.name == "sqlite"
    main.meta.create_all(main.engine)

    def answer(shape, question):
        field = next(iter(shape["properties"]))
        incoming = json.loads(question)
        assert "customer@example.org" not in str(incoming).lower()
        assert "9876543210" not in str(incoming)
        if field == "plans":
            raise AssertionError("Private fields sent to planner")
        if field == "summary":
            data = "Test summary for pending local findings."
        elif field == "mappings":
            data = [
                dict(
                    key=key,
                    value=col["header"].lower(),
                    confidence=1,
                    reason="Exact match",
                )
                for key, col in incoming["columns"].items()
            ]
        else:
            data = []
        return json.dumps({field: data})

    def fake(**kw):
        shape = kw["response_format"]["json_schema"]["schema"]
        text = answer(shape, kw["messages"][-1]["content"])
        return N(model="fixture", usage=None, choices=[N(message=N(content=text))])

    gateway.client = lambda p: N(chat=N(completions=N(create=fake)))
    gateway.ready = lambda p, mode: p in ("claude", "gemini")
    # A computer where Claude is signed in and Codex is not installed. Neither is started.
    local_ai.enabled = lambda: True
    local_ai.status = lambda p, fresh=False: (
        dict(state="ready", account="plan") if p == "claude" else dict(state="missing")
    )
    local_ai.ask = lambda p, mode, system, data, shape: (answer(shape, data), "fixture", 0)
    uvicorn.run(main.app, host="127.0.0.1", port=8012, access_log=False)
