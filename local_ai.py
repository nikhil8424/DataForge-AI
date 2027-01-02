"""Claude and ChatGPT on this computer, used with the person's own sign-in.

DataForge-AI has no AI account of its own here. It starts the official program
the person already installed (Claude Code or Codex), hands it the masked data
and reads the answer. It never reads, copies or stores a login. The AI gets no
tools, so text inside a spreadsheet cannot make it open files or run commands.
"""

import json, os, re, shutil, signal, subprocess, tempfile, threading, time
from pathlib import Path

PROGRAMS = {
    "claude": dict(
        name="Claude",
        program="Claude Code",
        login="claude auth login",
        link="https://code.claude.com/docs/en/setup",
    ),
    "codex": dict(
        name="ChatGPT",
        program="Codex",
        login="codex login",
        link="https://learn.chatgpt.com/docs/codex/cli",
    ),
}
WORDS = {
    "plan": "Ready. It uses your own {name} account.",
    "key": "Ready. It is signed in with an API key, so every call is charged to that key.",
    "missing": "{program} is not installed on this computer. Install it, then sign in with your {name} account.",
    "signed_out": "{name} is signed out on this computer. Open a terminal, run “{login}”, then try again.",
    "old": "{program} did not start correctly. Update it, then try again.",
    "limit": "Your {name} limit is reached for now.",
    "busy": "{name} is busy or cannot be reached right now.",
    "slow": "{name} took too long to answer.",
    "failed": "{name} could not finish this step.",
}
EFFORT = {"Fast": "low", "Balanced": "medium", "High Accuracy": "high"}
LONGEST = 180  # seconds to wait for one answer

# Codex features that let the AI act on this computer or reach the person's other services.
ACTIONS = {
    "apps",
    "browser_use",
    "browser_use_external",
    "computer_use",
    "goals",
    "hooks",
    "image_generation",
    "in_app_browser",
    "memories",
    "multi_agent",
    "multi_agent_v2",
    "plugins",
    "remote_plugin",
    "shell_snapshot",
    "shell_tool",
    "sleep_tool",
    "tool_suggest",
    "unbounded_connection_retries",  # Without this, Codex waits for the internet forever.
    "unified_exec",
    "view_image",
}
# This app's own secrets, and the marks of a Claude Code session the app was started from.
PRIVATE = re.compile(
    r"(DB_PASSWORD|DATABASE_URL|TEST_DB|(GEMINI|GROQ|OPENROUTER)_API_KEY"
    r"|CLAUDECODE|CLAUDE_(PID|EFFORT)|CLAUDE_CODE_(CHILD|ENTRYPOINT|EXECPATH|MESSAGING|SESSION|STARTER|TASK)\w*)"
)


class Problem(Exception):
    """Why there is no answer, in words the person can act on."""

    def __init__(self, p, kind, detail=""):
        super().__init__(WORDS[kind].format(**PROGRAMS[p]) + detail)
        self.kind = kind


def enabled():
    """Only on a person's own computer. A website cannot start programs on its visitors' computers."""
    return not (
        os.getenv("VERCEL")
        or os.getenv("OMNI_LOCAL_AI") == "0"
        or os.getenv("OMNI_DISABLE_LIVE") == "1"
    )


def find(p):
    """The installed program, from the PATH or the usual install folders."""
    home = Path.home()
    data = Path(os.getenv("LOCALAPPDATA") or home / "AppData/Local")
    folders = [
        os.getenv("PATH", ""),
        home / ".local/bin",
        home / ".npm-global/bin",
        data / "Programs/OpenAI/Codex/bin",
        data / "Microsoft/WinGet/Links",
        data.parent / "Roaming/npm",
        "/opt/homebrew/bin",
        "/usr/local/bin",
    ]
    return shutil.which(p, path=os.pathsep.join(map(str, folders)))


windows = os.name == "nt"
hidden = dict(creationflags=subprocess.CREATE_NO_WINDOW) if windows else {}
running = {}  # each program and its temporary folder
closing = threading.Event()


def stop(process):
    """Stop a program and everything it started."""
    if windows:
        tree = ["taskkill", "/F", "/T", "/PID", str(process.pid)]
        subprocess.run(tree, capture_output=True, **hidden)
    else:
        os.killpg(process.pid, signal.SIGKILL)


def stop_all():
    """The app is closing. A step cut off here is asked again at the next start."""
    closing.set()
    for process, folder in list(running.items()):
        stop(process)
        for _ in range(20):
            if not folder or not os.path.exists(folder):
                break
            shutil.rmtree(folder, ignore_errors=True)
            time.sleep(0.05)


def hold():
    """While the app closes, start nothing new and report no failure it caused."""
    while closing.is_set():
        time.sleep(0.1)


def run(command, text="", seconds=20, folder=None):
    """Run a program without a window. When time is up, stop it."""
    hold()
    process = subprocess.Popen(
        command,
        cwd=folder,
        env={k: v for k, v in os.environ.items() if not PRIVATE.fullmatch(k)}
        | dict(
            CLAUDE_CODE_DISABLE_CLAUDE_MDS="1",
            CLAUDE_CODE_DISABLE_AUTO_MEMORY="1",
            CLAUDE_CODE_MAX_RETRIES="3",
        ),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=not windows,
        **hidden,
    )
    running[process] = folder
    try:
        found = process.communicate(text.encode("utf8"), timeout=seconds)
    except subprocess.TimeoutExpired:
        stop(process)
        process.communicate()
        raise
    finally:
        hold()
        running.pop(process, None)
    return process.returncode, *[x.decode("utf8", "replace") for x in found]


def look(p):
    """Ask the program itself whether it is signed in. This makes no AI call."""
    program = find(p)
    if not program:
        return dict(state="missing")
    try:
        if p == "claude":
            found = json.loads(run([program, "auth", "status"])[1])
            signed_in = found.get("loggedIn") is True
            plan = found.get("authMethod") in ("claude.ai", "oauth_token")
            off = []
        else:
            code, out, err = run([program, "login", "status"])
            signed_in, plan = code == 0, "chatgpt" in (out + err).lower()
            listed = run([program, "features", "list"])[1].splitlines()
            known = {x.split()[0] for x in listed if x.strip() and "removed" not in x}
            # Unless commands can be switched off, a spreadsheet could ask for one.
            if "shell_tool" not in known:
                return dict(state="old")
            off = sorted(ACTIONS & known)
    except (OSError, ValueError, AttributeError, subprocess.TimeoutExpired):
        return dict(state="old")
    if not signed_in:
        return dict(state="signed_out")
    return dict(state="ready", account="plan" if plan else "key", off=off)


seen = {}
locks = {p: threading.Lock() for p in PROGRAMS}


def status(p, fresh=False):
    """Remembered for a while, because every look starts the program."""
    with locks[p]:
        known = seen.get(p)
        if known and not fresh:
            if time.time() - known["at"] < (600 if known["state"] == "ready" else 30):
                return known
        seen[p] = dict(look(p), at=time.time())
        return seen[p]


def ready(p):
    return enabled() and status(p)["state"] == "ready"


def describe(p, fresh=False):
    """What Settings shows about one program."""
    now = status(p, fresh)
    words = WORDS[now.get("account", now["state"])].format(**PROGRAMS[p])
    return dict(
        id=p,
        name=PROGRAMS[p]["name"],
        link=PROGRAMS[p]["link"],
        state=now["state"],
        text=words,
    )


def model(p, mode):
    """Claude's small model is enough for Fast. Codex chooses its own model."""
    usual = ("haiku" if mode == "Fast" else "sonnet") if p == "claude" else ""
    return os.getenv(p.upper() + "_MODEL") or usual


def strict(shape):
    """The answer's JSON schema in the form Codex accepts: every field required, no extras."""
    if isinstance(shape, list):
        return [strict(x) for x in shape]
    if not isinstance(shape, dict):
        return shape
    result = {
        k: {name: strict(x) for name, x in v.items()}
        if k in ("properties", "$defs")
        else strict(v)
        for k, v in shape.items()
        if k not in ("title", "default", "minLength")
    }
    if "properties" in result:
        result.update(required=list(result["properties"]), additionalProperties=False)
    return result


def explain(p, text, code=None):
    """Turn a program's own error into one of ours."""
    low = str(text).lower()
    if re.search(r"unknown option|unexpected argument|unknown feature", low):
        return Problem(p, "old")
    if code == 401 or re.search(
        r"not logged in|/login|(log ?|sign )in again|\b401\b|invalid api key", low
    ):
        seen.pop(p, None)
        return Problem(p, "signed_out")
    if code == 429 or re.search(r"\blimit\b|\b429\b|credit|quota", low):
        when = re.search(
            r"(?i)\b(?:resets?|try again)\b[^.|·\n]{0,20}\d[^.|·\n]{0,40}", str(text)
        )
        return Problem(
            p, "limit", " It says: " + when[0].strip() + "." if when else ""
        )
    if (code or 0) >= 500 or re.search(
        r"overload|\b5\d\d\b|connect|network|unavailable|timed out|capacity", low
    ):
        return Problem(p, "busy")
    # Keep the program's own reason, without anything that looks like a key or an email.
    reason = re.sub(r"\S*(?:sk-|@)\S*", "…", " ".join(str(text).split()))[:160]
    return Problem(p, "failed", " It says: " + reason if reason else "")


def ask(p, mode, system, data, shape):
    """One question, one answer, no tools. Returns the JSON text, the model and the tokens."""
    now = status(p)
    program = find(p)
    if now["state"] != "ready" or not program:
        raise Problem(p, now["state"] if now["state"] != "ready" else "missing")
    chosen = model(p, mode)
    effort = EFFORT.get(mode, "medium")
    # An empty folder, so the program finds no project files or notes.
    with tempfile.TemporaryDirectory(
        prefix="dataforge-", ignore_cleanup_errors=True
    ) as folder:
        note = Path(folder) / "note.txt"
        if p == "claude":
            note.write_text(system, encoding="utf8")
            text = data
            command = [
                *[program, "-p", "--output-format", "json"],
                *["--model", chosen, "--effort", effort],
                *["--system-prompt-file", str(note)],
                *["--tools", "", "--strict-mcp-config", "--setting-sources", ""],
                *["--disable-slash-commands", "--no-session-persistence"],
                *["--permission-mode", "dontAsk"],
            ]
        else:
            note.write_text(json.dumps(strict(shape)), encoding="utf8")
            text = (
                system
                + "\n\nThis is the whole task. Personal notes and project notes do not apply to it. Use no tools and ask no questions. Write reasons in plain English.\n\nDATA\n"
                + data
            )
            command = [
                *[program, "exec", "--json", "--ephemeral", "--skip-git-repo-check"],
                *["--ignore-user-config", "--ignore-rules", "--sandbox", "read-only"],
                *["--web-search", "disabled", "--effort", effort],
                *(["--model", chosen] if chosen else []),
                *[x for name in now["off"] for x in ("--disable", name)],
                *["--output-schema", str(note), "--cd", folder, "-"],
            ]
        try:
            code, out, err = run(command, text, LONGEST, folder)
        except subprocess.TimeoutExpired:
            raise Problem(p, "slow")
        except OSError:
            raise Problem(p, "old")
    events = []
    for line in out.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            events.append(event)
    if p == "claude":
        last = next((x for x in reversed(events) if x.get("type") == "result"), {})
        if not last or last.get("is_error"):
            raise explain(p, last.get("result") or err, last.get("api_error_status"))
        answer = str(last.get("result", ""))
        usage = last.get("usage") or {}
        models = last.get("modelUsage") or {}
        chosen = max(
            models, key=lambda x: models[x].get("outputTokens", 0), default=chosen
        )
        counted = (
            "input_tokens",
            "cache_creation_input_tokens",
            "cache_read_input_tokens",
            "output_tokens",
        )
    else:
        failed = [x["error"] for x in events if x.get("type") == "turn.failed"]
        said = [
            x["item"].get("text", "")
            for x in events
            if x.get("type") == "item.completed"
            and x["item"].get("type") == "agent_message"
        ]
        if code or failed or not said:
            raise explain(p, failed[-1].get("message", "") if failed else err)
        answer = said[-1]
        usage = next((x["usage"] for x in reversed(events) if "usage" in x), {})
        counted = ("input_tokens", "output_tokens")
    tokens = sum(usage.get(k) or 0 for k in counted)
    # Drop anything written around the JSON, such as a code fence.
    return answer[answer.find("{") : answer.rfind("}") + 1], chosen or "default", tokens
