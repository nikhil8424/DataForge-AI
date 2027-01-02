"""Claude and ChatGPT on this computer. Stand-in programs replace the real ones."""

import json, os, subprocess, sys, threading, time
from pathlib import Path
from types import SimpleNamespace as N
import pytest
from test_app import client, main, uid, TestClient, app
import gateway as g, local_ai

ANSWER = '{"mappings":[{"key":"0","value":"price","reason":"Same thing","confidence":0.9}]}'
SECRETS = ["DB_PASSWORD", "DATABASE_URL", "GEMINI_API_KEY", "CLAUDECODE", "CLAUDE_CODE_SESSION_ID"]
STAND_IN = r'''
import json, os, sys, time
from pathlib import Path

name, args = sys.argv[1], sys.argv[2:]
home = Path(__file__).parent
how = json.loads((home / "how.json").read_text(encoding="utf8")).get(name, {})
say = lambda x: print(json.dumps(x))
if args[:2] == ["auth", "status"]:
    say({"loggedIn": how.get("login", True), "authMethod": how.get("method", "claude.ai"), "email": "person@example.org"})
    sys.exit(0 if how.get("login", True) else 1)
if args[:2] == ["login", "status"]:
    words = {"plan": "Logged in using ChatGPT", "key": "Logged in using an API key - sk-***"}[how.get("method", "plan")]
    print(words if how.get("login", True) else "Not logged in", file=sys.stderr)
    sys.exit(0 if how.get("login", True) else 1)
if args[:2] == ["features", "list"]:
    print(how.get("features", "shell_tool stable true\nunified_exec stable true\napps stable true\nold_thing removed false"))
    sys.exit()
text = sys.stdin.buffer.read().decode("utf8")
files = {p.name: p.read_text(encoding="utf8") for p in Path.cwd().iterdir()}
with open(home / "calls.jsonl", "a", encoding="utf8") as f:
    f.write(json.dumps(dict(name=name, args=args, text=text, files=files, folder=str(Path.cwd()), env=sorted(os.environ))) + "\n")
if how.get("sleep"):
    import subprocess
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    (home / "child.txt").write_text(str(child.pid))
    time.sleep(60)
if how.get("crash"):
    print(how["crash"], file=sys.stderr)
    sys.exit(2)
error, answer = how.get("error"), how.get("answer", "{}")
field = json.loads(text[text.rindex("DATA\n") + 5 :] if name == "codex" else text)
if answer == "auto":
    # Answers the way a real one would, for whichever step is asking.
    rules = text if name == "codex" else files["note.txt"]
    if '"mappings"' in rules:
        answer = json.dumps({"mappings": [dict(key=k, value=v["header"], confidence=1, reason="Same word") for k, v in field["columns"].items()]})
    elif '"summary"' in rules:
        answer = json.dumps({"summary": "One price was written in words."})
    elif '"code"' in rules:
        answer = json.dumps({"code": "SELECT " + ", ".join(field["schema"]) + " FROM data"})
    else:
        answer = json.dumps({next(k for k in ("suggestions", "matches", "explanations", "plans") if f'"{k}"' in rules): []})
if name == "claude":
    say(dict(type="result", subtype="success", is_error=bool(error), result=error or answer, api_error_status=how.get("code"),
        usage=dict(input_tokens=100, cache_creation_input_tokens=20, cache_read_input_tokens=30, output_tokens=50),
        modelUsage={"small-helper": dict(outputTokens=1), "claude-sonnet-test": dict(outputTokens=50)}))
    sys.exit(1 if error else 0)
say(dict(type="thread.started", thread_id="t"))
if error:
    say(dict(type="turn.failed", error=dict(message=error)))
    sys.exit(1)
say(dict(type="item.completed", item=dict(type="reasoning", text="thinking")))
say(dict(type="item.completed", item=dict(type="agent_message", text=answer)))
say(dict(type="turn.completed", usage=dict(input_tokens=200, cached_input_tokens=50, output_tokens=40)))
'''


@pytest.fixture
def pc(tmp_path, monkeypatch):
    """A computer with stand-in programs. Change `how` to change how they behave."""
    folder = tmp_path / "my programs"
    folder.mkdir()
    (folder / "stand_in.py").write_text(STAND_IN, encoding="utf8")
    for name in local_ai.PROGRAMS:
        start = f'"{sys.executable}" "{folder / "stand_in.py"}" {name}'
        if os.name == "nt":
            (folder / (name + ".cmd")).write_text(f"@{start} %*\n")
        else:
            (folder / name).write_text(f'#!/bin/sh\nexec {start} "$@"\n')
            (folder / name).chmod(0o755)
    for k in ["HOME", "USERPROFILE", "LOCALAPPDATA"]:
        monkeypatch.setenv(k, str(tmp_path / "home"))
    for k in ["VERCEL", "OMNI_DISABLE_LIVE", "OMNI_LOCAL_AI", "CLAUDE_MODEL", "CODEX_MODEL"]:
        monkeypatch.delenv(k, raising=False)
    for k in SECRETS:
        monkeypatch.setenv(k, "secret")
    monkeypatch.setenv("PATH", str(folder))
    monkeypatch.setattr(local_ai, "seen", {})
    monkeypatch.setattr(g, "client", lambda p: pytest.fail("A web AI was asked"))

    class Computer:
        def set(self, **how):
            (folder / "how.json").write_text(json.dumps(how), encoding="utf8")
            local_ai.seen.clear()

        def remove(self, name):
            (folder / (name + (".cmd" if os.name == "nt" else ""))).unlink()
            local_ai.seen.clear()

        @property
        def calls(self):
            file = folder / "calls.jsonl"
            return [json.loads(x) for x in file.read_text(encoding="utf8").splitlines()] if file.exists() else []

    Computer.folder = folder
    computer = Computer()
    computer.set()
    return computer


def store(choice="auto"):
    rows = {}
    return N(
        r={},
        rows=rows,
        choice=choice,
        all=lambda k: rows.get(k, []),
        save=lambda k, x: rows.setdefault(k, []).append(x),
        progress=lambda message: None,
    )


COLUMNS = dict(columns={"0": dict(header="Rate")}, fields=["price"])


def value(s, mode="Balanced"):
    return g.decide(s, "Schema", COLUMNS, mode)[0].value


@pytest.mark.parametrize("p", ["claude", "codex"])
def test_what_settings_says(pc, p):
    name = local_ai.PROGRAMS[p]["name"]
    say = lambda: local_ai.describe(p)
    assert say()["state"] == "ready" and "your own " + name in say()["text"]
    pc.set(**{p: dict(method="api_key" if p == "claude" else "key")})
    assert say()["state"] == "ready" and "charged" in say()["text"]
    pc.set(**{p: dict(login=False, method="none" if p == "claude" else "plan")})
    assert say()["state"] == "signed_out" and local_ai.PROGRAMS[p]["login"] in say()["text"]
    pc.remove(p)
    assert say()["state"] == "missing" and "not installed" in say()["text"]
    assert not pc.calls, "Looking must never ask the AI anything"
    assert "person@example.org" not in str(local_ai.seen)


def test_status_is_remembered_until_checked_again(pc):
    assert local_ai.ready("claude")
    pc_state = dict(local_ai.seen)
    pc.set(claude=dict(login=False, method="none"))
    local_ai.seen.update(pc_state)
    assert local_ai.ready("claude")
    assert local_ai.describe("claude", fresh=True)["state"] == "signed_out"


def test_claude_gets_only_the_question(pc):
    pc.set(claude=dict(answer="Here you go:\n```json\n" + ANSWER + "\n```"))
    raw, model, tokens = local_ai.ask("claude", "Balanced", "Rules é", '{"a": 1}', {})
    assert (raw, model, tokens) == (ANSWER, "claude-sonnet-test", 200)
    call = pc.calls[0]
    after = lambda flag: call["args"][call["args"].index(flag) + 1]
    assert call["text"] == '{"a": 1}' and call["files"] == {"note.txt": "Rules é"}
    assert after("--tools") == "" and after("--setting-sources") == ""
    assert "--strict-mcp-config" in call["args"] and "--no-session-persistence" in call["args"]
    assert (after("--model"), after("--effort")) == ("sonnet", "medium")
    assert not set(SECRETS) & set(call["env"])
    assert not Path(call["folder"]).exists(), "The temporary folder must be removed"


def test_codex_gets_only_the_question(pc):
    pc.set(codex=dict(answer=ANSWER))
    shape = g.format_for("Schema")[2].model_json_schema()
    raw, model, tokens = local_ai.ask("codex", "High Accuracy", "Rules", '{"a": 1}', shape)
    assert (raw, model, tokens) == (ANSWER, "default", 240)
    call = pc.calls[0]
    args = call["args"]
    assert args[args.index("--sandbox") + 1] == "read-only"
    assert args[args.index("--effort") + 1] == "high" and "--model" not in args
    off = [args[i + 1] for i, x in enumerate(args) if x == "--disable"]
    assert off == ["apps", "shell_tool", "unified_exec"], "Only switch off what this version has"
    assert call["text"].startswith("Rules") and call["text"].endswith('DATA\n{"a": 1}')
    sent = json.loads(call["files"]["note.txt"])
    item = sent["$defs"]["Decision"]
    assert sent["required"] == ["mappings"] and sent["additionalProperties"] is False
    assert item["required"] == ["key", "value", "reason", "confidence"]
    assert not set(SECRETS) & set(call["env"])


def test_codex_without_a_command_switch_is_not_used(pc):
    pc.set(codex=dict(features="something_new stable true"))
    assert local_ai.status("codex")["state"] == "old" and not local_ai.ready("codex")


def test_code_answers_keep_their_shape_rules():
    shape = local_ai.strict(g.ScriptAnswer.model_json_schema())
    assert shape == dict(
        properties={"code": {"type": "string"}},
        type="object",
        required=["code"],
        additionalProperties=False,
    )


@pytest.mark.parametrize(
    "p,how,kind,words",
    [
        ("claude", dict(error="You've hit your session limit · resets 3pm (Asia/Calcutta)", code=429), "limit", "resets 3pm (Asia/Calcutta)"),
        ("claude", dict(error="Not logged in · Please run /login"), "signed_out", "claude auth login"),
        ("claude", dict(error="OAuth token has expired", code=401), "signed_out", "claude auth login"),
        ("claude", dict(error="API Error: 529 Overloaded. Try again in a moment.", code=529), "busy", "busy"),
        ("claude", dict(error="API Error: Connection refused (ECONNREFUSED)"), "busy", "cannot be reached"),
        ("claude", dict(crash="error: unknown option '--effort'"), "old", "Update it"),
        ("claude", dict(error="Prompt is too long for sk-ant-abc me@example.org"), "failed", "Prompt is too long for … …"),
        ("codex", dict(error="You’ve hit your usage limit. Upgrade to Pro (https://chatgpt.com) or try again at 3:45 PM."), "limit", "try again at 3:45 PM"),
        ("codex", dict(error="Your refresh token was already used. Please log out and sign in again."), "signed_out", "codex login"),
        ("codex", dict(error="unexpected status 503 Service Unavailable"), "busy", "busy"),
        ("codex", dict(crash="Error: Unknown feature flag: shell_tool"), "old", "Update it"),
    ],
)
def test_problems_are_explained(pc, p, how, kind, words):
    pc.set(**{p: how})
    with pytest.raises(local_ai.Problem) as e:
        local_ai.ask(p, "Fast", "Rules", "{}", {})
    assert e.value.kind == kind and words in str(e.value)
    assert "sk-ant" not in str(e.value) and "@" not in str(e.value)
    assert (p in local_ai.seen) == (kind != "signed_out"), "A lost sign-in must be checked again"


def alive(pid):
    if os.name == "nt":
        seen = subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True)
        return str(pid) in seen.stdout
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def test_a_slow_program_is_stopped_with_everything_it_started(pc, monkeypatch):
    pc.set(claude=dict(sleep=True))
    assert local_ai.ready("claude")
    monkeypatch.setattr(local_ai, "LONGEST", 3)
    started = time.time()
    with pytest.raises(local_ai.Problem, match="too long"):
        local_ai.ask("claude", "Fast", "Rules", "{}", {})
    assert time.time() - started < 15
    child = int((pc.folder / "child.txt").read_text())
    for _ in range(20):
        if not alive(child):
            break
        time.sleep(0.1)
    assert not alive(child)


def test_closing_the_app_stops_the_work_and_reports_no_failure(pc):
    pc.set(claude=dict(sleep=True))
    assert local_ai.ready("claude")
    ended = []

    def work():
        try:
            local_ai.ask("claude", "Fast", "Rules", "{}", {})
        except local_ai.Problem as e:
            ended.append(e)

    job = threading.Thread(target=work)
    job.start()
    while not (pc.folder / "child.txt").exists():
        time.sleep(0.1)
    time.sleep(0.2)
    child = int((pc.folder / "child.txt").read_text())
    try:
        local_ai.stop_all()
        assert not alive(child) and not os.path.exists(pc.calls[0]["folder"])
        time.sleep(0.5)
        assert not ended  # A failure here would be saved as the file's result.
    finally:
        local_ai.closing.clear()
        job.join()
    assert ended


def test_order_follows_the_choice(pc, monkeypatch):
    web = ["gemini", "groq", "openrouter"]
    assert g.order("auto", "Schema") == ["claude", "codex", *web]
    assert g.order("claude", "Schema") == ["claude"]
    assert g.order("codex", "Schema") == ["codex"]
    assert g.order("web", "Schema") == web
    for k, v in [("VERCEL", "1"), ("OMNI_LOCAL_AI", "0"), ("OMNI_DISABLE_LIVE", "1")]:
        with monkeypatch.context() as m:
            m.setenv(k, v)
            assert g.order("auto", "Schema") == web and g.order("claude", "Schema") == []
            assert not g.ready("claude", "Fast")


def test_claude_first_then_chatgpt(pc):
    pc.set(claude=dict(answer=ANSWER), codex=dict(answer=ANSWER))
    s = store()
    assert value(s) == "price" and s.r["ai"] == ["claude"]
    assert [x["name"] for x in pc.calls] == ["claude"]
    assert value(s) == "price" and len(pc.calls) == 1, "The same question is answered from memory"
    pc.set(claude=dict(error="You've hit your limit · resets 3pm", code=429), codex=dict(answer=ANSWER))
    s = store()
    assert value(s) == "price" and s.r["ai"] == ["codex"]
    assert [(x["provider"], x["status"], x["fallback"]) for x in s.rows["call"]] == [
        ("claude", "429", False),
        ("codex", "ok", True),
    ]


def test_only_claude_never_goes_anywhere_else(pc, monkeypatch):
    monkeypatch.setenv("GEMINI_FREE_TIER", "1")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    pc.set(claude=dict(error="You've hit your limit · resets 3pm", code=429), codex=dict(answer=ANSWER))
    with pytest.raises(g.Paused, match="Claude limit is reached.*resets 3pm"):
        value(store("claude"))
    pc.set(claude=dict(login=False, method="none"), codex=dict(answer=ANSWER))
    with pytest.raises(g.Paused, match="Claude is signed out"):
        value(store("claude"))
    assert {x["name"] for x in pc.calls} == {"claude"}


def test_free_key_is_the_last_resort(pc, monkeypatch):
    monkeypatch.setenv("GEMINI_FREE_TIER", "1")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    reply = N(model="mock", usage=None, choices=[N(message=N(content=ANSWER))])
    web = N(chat=N(completions=N(create=lambda **kw: reply)))
    monkeypatch.setattr(g, "client", lambda p: web)
    pc.set(claude=dict(login=False, method="none"), codex=dict(error="usage limit"))
    s = store()
    assert value(s) == "price" and s.r["ai"] == ["gemini"]
    s = store("web")
    pc.set(claude=dict(answer=ANSWER))
    assert value(s) == "price" and s.r["ai"] == ["gemini"]


def test_nothing_ready(pc):
    pc.set(claude=dict(login=False, method="none"), codex=dict(login=False))
    with pytest.raises(g.Paused, match="Connect one in Settings"):
        value(store())


def test_high_accuracy_asks_the_other_ai(pc):
    second = ANSWER.replace("price", "amount")
    pc.set(claude=dict(answer=ANSWER), codex=dict(answer=second))
    s = store()
    assert value(s, "High Accuracy") == "amount"
    assert [x["name"] for x in pc.calls] == ["claude", "codex"]
    assert "cross-provider review" in pc.calls[1]["text"] and '"value": "price"' in pc.calls[1]["text"]
    assert s.r["ai"] == ["claude", "codex"] and s.r["reviewer"] == "cross-provider review"


def test_high_accuracy_with_one_ai(pc, monkeypatch):
    monkeypatch.setenv("GEMINI_FREE_TIER", "1")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    pc.set(claude=dict(answer=ANSWER), codex=dict(login=False))
    s = store()
    assert value(s, "High Accuracy") == "price"
    assert [x["name"] for x in pc.calls] == ["claude", "claude"]
    assert s.r["reviewer"] == "same-provider review"
    pc.set(claude=dict(answer=ANSWER), codex=dict(error="usage limit"))
    s = store()
    assert value(s, "High Accuracy") == "price"
    assert s.r["reviewer"] == "same-provider review", "Say who really did the second check"


def test_bad_answer_is_repaired_once(pc):
    pc.set(claude=dict(answer="I think the column is a price."), codex=dict(login=False))
    s = store("claude")
    with pytest.raises(ValueError, match="Invalid response format"):
        value(s)
    assert [x["status"] for x in s.rows["call"]] == ["invalid", "invalid"]
    assert "Repair response format" in pc.calls[1]["files"]["note.txt"]


def test_settings_choice(pc):
    a = client()
    found = a.get("/api/ai").json()
    assert found["here"] and found["choice"] == "auto" and found["next"] == "claude"
    assert [(x["name"], x["state"]) for x in found["programs"]] == [("Claude", "ready"), ("ChatGPT", "ready")]
    assert a.post("/api/ai", json=dict(choice="codex")).json()["next"] == "codex"
    assert a.get("/api/ai").json()["choice"] == "codex"
    assert not a.post("/api/ai", json=dict(choice="anything")).is_success
    assert a.post("/api/settings", json=dict(name="New name", modules=["crm"])).is_success
    assert a.get("/api/ai").json()["choice"] == "codex", "Saving the name must keep the AI choice"
    assert a.get("/api/activity").json()[1]["what"] == "Changed which AI is used"
    shown = {x["provider"]: x for x in a.get("/api/metrics").json()["providers"]}
    assert shown["claude"]["configured"] and shown["codex"]["configured"]
    token = a.post("/api/team/invite", json={}).json()["token"]
    b = TestClient(app, headers={"x-omni": "1"})
    b.post("/api/auth/signup", json=dict(email=uid() + "@example.org", password="mate-pass-1", invite=token))
    assert b.get("/api/ai").is_success
    assert b.post("/api/ai", json=dict(choice="auto")).status_code == 403
    assert client().get("/api/ai").json()["choice"] == "auto", "Each workspace has its own choice"


def test_website_never_offers_it(pc, monkeypatch):
    a = client()
    monkeypatch.setenv("VERCEL", "1")
    found = a.get("/api/ai").json()
    assert not found["here"] and found["programs"] == [] and found["next"] == ""
    assert not a.post("/api/ai", json=dict(choice="claude")).is_success
    assert [x["provider"] for x in a.get("/api/metrics").json()["providers"]] == ["gemini", "groq", "openrouter"]
    assert not pc.calls


def test_whole_file_with_claude(pc):
    pc.set(claude=dict(answer="auto"), codex=dict(answer="auto"))
    a = client()
    sheet = b"product,price,category,sku\nTea box,INR 3k,Food,T-1\nAsha Rao asha@example.org,90,Food,T-2\n"
    k = a.post(
        "/api/upload",
        files={"file": ("x.csv", sheet)},
        data=dict(domain="commerce", entity="products", mode="Balanced"),
    ).json()["id"]
    url = "/api/action/" + k + "/"
    assert a.post(url + "schema", json={}).is_success
    run = a.get("/api/run/" + k).json()
    assert run["status"] == "Mapping" and not run["error"] and run["ai"] == ["claude"]
    m = {h: v["value"] for h, v in run["mapping"].items()}
    assert a.post(url + "confirm", json=dict(mapping=m)).is_success
    run = a.get("/api/run/" + k).json()
    assert run["status"] == "Review" and not run["error"]
    assert run["report"] == "One price was written in words."
    assert {x["name"] for x in pc.calls} == {"claude"} and len(pc.calls) >= 3
    assert "asha@example.org" not in str(pc.calls), "Personal details stay masked"
    a.post("/api/ai", json=dict(choice="codex"))
    a.post(url + "generate", json=dict(language="SQL", request="Trim spaces"))
    run = a.get("/api/run/" + k).json()
    assert run["script"].startswith("SELECT sku, product") and not run["error"]
    assert run["ai"] == ["claude", "codex"]
