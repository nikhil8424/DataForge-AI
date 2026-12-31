import subprocess, shutil, uuid, json, os, re
from pathlib import Path
import duckdb, pandas as pd, sqlglot
from sqlglot import exp
from gateway import decide
from engine import masked


def generate(s, r, name):
    task = "Return one decision with complete code as value, no markdown. " + (
        "Define clean(rows) returning list of string dictionaries with same order, keys and count. Python standard library."
        if r["language"] == "Python"
        else "Single DuckDB SELECT from data preserving columns and order. Only trim, lower, upper, replace and arithmetic functions."
    )
    payload = dict(
        task=task,
        schema=r["fields"],
        instruction=masked(r.get("request", "")),
        issues=[
            dict(field=x["field"], reason=x["reason"].split(" · ")[0])
            for x in r["issues"][:20]
        ],
    )
    if name == "Code Reviewer":
        payload["draft"] = r["script"]
    answers = decide(s, name, payload, r["mode"])
    if not answers:
        raise ValueError()
    r["script"] = answers[0].value


def sql(code, rows):
    q = sqlglot.parse(code, read="duckdb")
    if len(q) != 1 or not isinstance(q[0], exp.Select):
        raise ValueError()
    allowed = {
        "select",
        "from",
        "table",
        "identifier",
        "column",
        "star",
        "alias",
        "literal",
        "trim",
        "lower",
        "upper",
        "replace",
        "add",
        "sub",
        "mul",
        "div",
        "paren",
        "case",
        "if",
        "eq",
        "neq",
        "gt",
        "gte",
        "lt",
        "lte",
        "and",
        "or",
        "null",
        "not",
        "boolean",
        "neg",
    }
    if any(n.key not in allowed for n in q[0].walk()):
        raise ValueError()
    if [x.name for x in q[0].find_all(exp.Table)] != ["data"]:
        raise ValueError()
    with duckdb.connect(
        ":memory:",
        config={
            "enable_external_access": "false",
            "allow_unsigned_extensions": "false",
            "threads": "1",
            "memory_limit": "256MB",
        },
    ) as db:
        db.register("data", pd.DataFrame(rows))
        db.execute("SET lock_configuration=true")
        return (
            db.execute(q[0].sql(dialect="duckdb"))
            .df()
            .fillna("")
            .astype(str)
            .to_dict("records")
        )


def python(code, rows):
    docker = shutil.which("docker") or str(
        Path.home() / "AppData/Local/Programs/DockerDesktop/resources/bin/docker.exe"
    )
    name = "omni-" + uuid.uuid4().hex
    runner = "import json,sys,resource\nresource.setrlimit(resource.RLIMIT_CPU,(4,4))\nc,r=json.load(sys.stdin)\ng={}\nexec(c,g)\nprint(json.dumps(g['clean'](r)))"
    cmd = [
        docker,
        "run",
        "--pull=never",
        "--rm",
        "--name",
        name,
        "-i",
        "--network=none",
        "--read-only",
        "--user=65534:65534",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--pids-limit=20",
        "--memory=128m",
        "--cpus=0.5",
        "--log-driver=none",
        "python:3.13-alpine",
        "python",
        "-ISB",
        "-c",
        runner,
    ]
    try:
        subprocess.run(
            [docker, "info", "--format", "{{.OSType}}"],
            check=True,
            capture_output=True,
            timeout=8,
        )
        subprocess.run(
            [docker, "image", "inspect", "python:3.13-alpine"],
            check=True,
            capture_output=True,
            timeout=8,
        )
    except (OSError, subprocess.SubprocessError):
        raise RuntimeError(
            "Python disabled. Start Docker Desktop and pull python:3.13-alpine."
        )
    import threading

    proc = subprocess.Popen(
        cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
    )

    def feed():
        try:
            proc.stdin.write(json.dumps([code, rows]).encode())
            proc.stdin.close()
        except OSError:
            pass

    def kill():
        proc.kill()
        subprocess.run([docker, "rm", "-f", name], capture_output=True, timeout=8)

    timer = threading.Timer(14, kill)
    timer.start()
    try:
        threading.Thread(target=feed, daemon=True).start()
        data = proc.stdout.read(12000001)
        if len(data) > 12000000:
            kill()
            raise ValueError()
        if proc.wait(timeout=16):
            raise ValueError()
        return json.loads(data)
    finally:
        timer.cancel()


def preview(r, lang, code):
    rows = r["rows"]
    out = (python if lang == "Python" else sql)(code, rows)
    if not isinstance(out, list) or len(rows) != len(out):
        raise ValueError()
    changes = []
    for i, (a, b) in enumerate(zip(rows, out)):
        if a.keys() != b.keys():
            raise ValueError()
        for k, v in b.items():
            if not isinstance(v, str):
                raise ValueError()
            if v != a[k]:
                if not a[k].strip() or not v.strip():
                    raise ValueError()
                changes.append(
                    dict(
                        row=i,
                        field=k,
                        old=a[k],
                        new=v,
                        reason="Script preview",
                        decision="Pending",
                        sensitive=True,
                        confidence=0,
                        merge=None,
                    )
                )
    return changes
