"""The Windows app: its sign-in, its pages and its one data file. No window is opened."""

import os, subprocess, sys, threading
from types import SimpleNamespace as N
import pytest
from fastapi import FastAPI
from test_app import TestClient, app, client, main, uid

desktop = pytest.importorskip("desktop", reason="Windows only") if os.name == "nt" else None
pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows only")
KEY = "only-the-program-knows-this"


@pytest.fixture
def window(tmp_path):
    for name in ("index", "login", "workspace", "404"):
        (tmp_path / (name + ".html")).write_text("page " + name)
    # The website build also makes folders with these names.
    (tmp_path / "login" / "__next.login").mkdir(parents=True)
    (tmp_path / "login" / "__next.login" / "__PAGE__.txt").write_text("part of login")
    with main.engine.begin() as c:
        c.execute(main.users.delete())
    site = FastAPI()
    site.state.answers = [True, False]  # a copy that is running, then one that is closing
    desktop.add_pages(site, KEY, tmp_path, lambda: site.state.answers.pop(0))
    return TestClient(site, "http://127.0.0.1:47821", follow_redirects=False)


def test_signs_in_the_only_person(window):
    def enter(key=KEY):
        return window.get("/api/window", params=dict(given=key))

    assert enter().headers["location"] == "/signup"
    client()
    r = enter()
    assert r.headers["location"] == "/workspace"
    me = TestClient(app, cookies=dict(sid=r.cookies["sid"])).get("/api/me")
    assert me.is_success and me.json()["role"] == "owner"
    for wrong in ("", "guess", "é"):
        r = enter(wrong)
        assert r.status_code == 403 and "set-cookie" not in r.headers
    client()  # With two people on one computer, each signs in with a password.
    r = enter()
    assert r.headers["location"] == "/login" and "set-cookie" not in r.headers


def test_pages(window):
    assert window.get("/login").text == "page login"
    # The pages ask with HEAD before they open each other.
    assert window.head("/login").is_success
    assert window.get("/login/__next.login.__PAGE__.txt").text == "part of login"
    assert TestClient(app).head("/api/me").status_code != 403
    assert window.get("/workspace").text == "page workspace"
    assert window.get("/").headers["location"] == "/workspace"
    assert window.get("/nothing-here").status_code == 404
    assert window.get("/..%2f..%2frouting.json").status_code == 404


def test_refuses_another_name(window):
    for name in ("evil.example:47821", "localhost.evil.example"):
        assert window.get("/login", headers=dict(host=name)).status_code == 400


def test_only_one_copy_runs():
    name = uid()
    code = f"import desktop; print(desktop.first({name!r}), flush=True); input()"
    other = subprocess.Popen([sys.executable, "-c", code], stdin=-1, stdout=-1, text=True)
    assert other.stdout.readline() == "True\n"
    assert not desktop.first(name) and not desktop.first(name)
    other.communicate("\n")
    assert desktop.first(name)  # Free again once the other copy has ended.


def test_second_start_asks_for_a_window(window):
    def ask(key):
        return window.get("/api/window/more", params=dict(given=key)).status_code

    assert ask("guess") == 403
    assert [ask(KEY), ask(KEY)] == [200, 503]
    assert not desktop.asked("http://127.0.0.1:9/api/window?given=x")  # nobody there


def test_runs_until_the_last_window_is_closed(monkeypatch):
    ends = [threading.Event() for _ in range(3)]
    opened = iter(ends)
    monkeypatch.setattr(desktop, "show", lambda address: N(wait=next(opened).wait))
    windows = desktop.Windows("address")
    assert windows.more() and windows.more()
    program = threading.Thread(target=windows.wait)
    program.start()
    ends[0].set()
    assert windows.more()  # asked for while the first one was closing
    ends[1].set()
    program.join(0.3)
    assert program.is_alive()
    ends[2].set()
    program.join(5)
    assert not program.is_alive() and not windows.more()


def python(code, folder, **settings):
    """Run code the way the app starts, with its own data folder."""
    env = {k: v for k, v in os.environ.items() if k not in ("TEST_DB", "OMNI_DESKTOP")}
    done = subprocess.run(
        [sys.executable, "-c", code],
        env=env | dict(LOCALAPPDATA=str(folder)) | settings,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert done.returncode == 0, done.stderr[-2000:]
    return done.stdout


def test_settings_come_from_the_data_folder(tmp_path):
    (tmp_path / ".env").write_text("GEMINI_API_KEY=from-another-app\n")
    (tmp_path / "DataForge-AI").mkdir()
    settings = tmp_path / "DataForge-AI" / ".env"
    settings.write_text("GROQ_API_KEY=mine\nGEMINI_API_KEY=\n", encoding="utf-8-sig")
    out = python(
        """
import os, desktop
desktop.prepare()
import db, gateway, local_ai, sandbox
print(db.engine.url.database, os.environ["GROQ_API_KEY"], os.environ["GEMINI_API_KEY"], db.online, local_ai.enabled())
try: sandbox.python("def clean(rows): return rows", [])
except RuntimeError as e: print(e)
""",
        tmp_path,
        VERCEL="1",
        DATABASE_URL="postgresql://someone@else/where",
        OMNI_LOCAL_AI="1",
    )
    first, second = out.splitlines()
    assert first == f"{tmp_path / 'DataForge-AI' / 'data.db'} mine  False True"
    assert "Python scripts need Docker" in second


def test_makes_its_own_settings(tmp_path):
    python("import desktop; desktop.DATA.mkdir(); desktop.prepare()", tmp_path)
    made = (tmp_path / "DataForge-AI" / ".env").read_text()
    assert "GEMINI_API_KEY=\n" in made


def test_data_file_keeps_every_change_and_the_limits(tmp_path):
    out = python(
        """
import desktop
desktop.DATA.mkdir()
desktop.prepare()
import db, quota
from concurrent.futures import ThreadPoolExecutor
desktop.storage(db.engine)
db.meta.create_all(db.engine)
with db.engine.begin() as c:
    c.execute(db.objects.insert().values(id="a", company="c", kind="k", body=dict(n=0)))
def add(_):
    with db.engine.begin() as c:
        n = c.scalar(db.select(db.objects.c.body).where(db.objects.c.id == "a"))["n"]
        c.execute(db.objects.update().values(body=dict(n=n + 1)))
with ThreadPoolExecutor(8) as pool: list(pool.map(add, range(200)))
with db.engine.begin() as c: print(c.scalar(db.select(db.objects.c.body))["n"])
tickets = [quota.reserve("claude", 2, 5) for _ in range(3)]
print([type(x).__name__ for x in tickets])
for _ in range(4): quota.finish(quota.reserve("codex", 9, 9), "outage")
print(quota.reserve("codex", 9, 9))
""",
        tmp_path,
    )
    assert out.splitlines() == ["200", "['str', 'str', 'float']", "None"]
