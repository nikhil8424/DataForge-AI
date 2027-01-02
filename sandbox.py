from privacy import ensure_safe
import subprocess, shutil, uuid, json, os, re
from pathlib import Path
import duckdb, pandas as pd, sqlglot
from sqlglot import exp
from gateway import decide
from engine import masked


def generate(s, r, name):
    from privacy import protect

    contract = (
        "Define clean(rows) in Python. rows is a list of dict[str,str]. Return list of dict[str,str]. Convert all numeric results to strings with str(). Python stdlib only, no input/output. Preserve blanks. No extra code outside function except imports."
        if r["language"] == "Python"
        else "One DuckDB SELECT FROM data. Explicitly return all columns with identical names and order. No subqueries, joins, files, CTEs, star exclude or ordering. Use only trim, lower, upper, regexp_replace, coalesce, cast, replace, case, arithmetic. Expressions must return VARCHAR strings. Preserve blanks."
    )
    if r["language"] == "SQL":
        contract += " For currency conversion, strip commas, then extract the number with regexp_extract(replace(price, ',', ''), '-?[0-9]+[.]?[0-9]*', 0) using the actual column name. TRY_CAST that extraction AS DOUBLE, multiply by CASE based on suffix (k, lakh, crore), then CAST to VARCHAR. Use coalesce to preserve unparsable input. Do not cast an entire string with a currency prefix. Do not hardcode rows. No initcap, no macros, no unsupported functions."
    payload = dict(
        contract=contract
        + " Keep row count, order and schema. Never change identifiers or fill missing cells.",
        schema=r["fields"],
        instruction=protect(r.get("request", ""), "instruction")[0],
        examples=[
            {"field": x["field"], "from": x["old"], "to": x["new"]}
            for x in r["issues"]
            if x["field"] in ("price", "amount", "quantity")
            and x["new"]
            and re.fullmatch(r"[₹\d\s.,A-Za-z+-]+", x["old"])
        ][:10],
    )
    if name == "Code Reviewer":
        payload["draft"] = r["script"]
    if r.get("repair"):
        payload.update(error=r["repair"], draft=r["script"])
    answer = decide(s, name, payload, r.get("script_mode", r["mode"]))[0]
    r["script"] = re.sub(
        r"^\x60{3}(?:sql|python)?\s*|\s*\x60{3}$", "", answer.value.strip(), flags=re.I
    )


def sql(code, rows):
    q = sqlglot.parse(code, read="duckdb")
    if len(q) != 1 or not isinstance(q[0], exp.Select):
        raise ValueError()
    # Preserve column identity when a provider omits AS on a single-field expression.
    fields = list(rows[0])
    expressions = q[0].expressions
    if len(expressions) == len(fields):
        for i, (expr, field) in enumerate(zip(expressions, fields)):
            if isinstance(expr, (exp.Column, exp.Star, exp.Alias)):
                continue
            sources = {col.name for col in expr.find_all(exp.Column)}
            if sources == {field}:
                expressions[i] = exp.alias_(expr, field, quoted=True)
    allowed = {
        "regexpextract",
        "regexpreplace",
        "regexp_extract",
        "regexp_replace",
        "regexplike",
        "coalesce",
        "cast",
        "trycast",
        "datatype",
        "datatypeparam",
        "round",
        "abs",
        "concat",
        "length",
        "substring",
        "nullif",
        "is",
        "like",
        "star",
        "if",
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
    for node in q[0].walk():
        if node.key not in allowed:
            raise ValueError("Unsupported SQL operation: " + node.key)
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
        records = (
            db.execute(q[0].sql(dialect="duckdb"))
            .df()
            .fillna("")
            .astype(str)
            .to_dict("records")
        )
        for row in records:
            for field in ("price", "quantity", "amount", "capacity", "stock", "value"):
                if field in row and re.fullmatch(r"[+-]?\d+\.0+", row[field]):
                    row[field] = row[field].split(".")[0]
        return records


def python(code, rows):
    if os.getenv("VERCEL") or os.getenv("OMNI_DESKTOP"):
        raise RuntimeError(
            "Python scripts need Docker, so they only run in the developer version on your own computer. Use SQL here."
        )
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
        cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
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
            raise ValueError(
                data.decode(errors="replace").strip().splitlines()[-1][:250]
                if data
                else "Python exceeded its time or resource limit."
            )
        return json.loads(data)
    finally:
        timer.cancel()


def preview(r, lang, code):
    ensure_safe(code)
    rows = r["rows"]
    out = (python if lang == "Python" else sql)(code, rows)
    if not isinstance(out, list) or len(rows) != len(out):
        raise ValueError()
    changes = []
    for i, (a, b) in enumerate(zip(rows, out)):
        if a.keys() != b.keys():
            raise ValueError(
                "The script must preserve all original field names. Alias expressions with AS and the original field."
            )
        for k, v in b.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                v = str(v)
            if not isinstance(v, str):
                raise ValueError("Each output value must be text.")
            if lang == "SQL" and k in {
                "price",
                "amount",
                "stock",
                "quantity",
                "capacity",
                "value",
            }:
                from decimal import Decimal

                if re.fullmatch(r"[+-]?\d+(?:\.\d+)?", v):
                    v = format(Decimal(v).normalize(), "f")
                    if re.fullmatch(r"[+-]?\d+(?:\.\d+)?", a[k]) and Decimal(
                        a[k]
                    ) == Decimal(v):
                        continue
            ensure_safe(v)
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


def install_preview(r, diff):
    r["issues"] = [x for x in r["issues"] if x["reason"] != "Script preview"] + diff
    r.update(
        preview=len(diff),
        affected=len({x["row"] for x in diff}),
        found=len(r["issues"]),
    )


def check_generated(s, r):
    for attempt in range(2):
        try:
            install_preview(r, preview(r, r["language"], r["script"]))
            r.pop("repair", None)
            return
        except RuntimeError as e:
            r["error"] = str(e)
            return
        except Exception as e:
            msg = (
                str(e).splitlines()[0][:250]
                if str(e)
                else "Invalid output shape, modified blank or unsupported statement."
            )
            r["error"] = msg
            if attempt or r.get("repair"):
                return
            summary = re.sub(r"""(["']).*?\1""", "[value]", msg)
            summary = re.sub(r"[^a-zA-Z0-9 :(),._-]", "", summary)
            r["repair"] = (
                type(e).__name__
                + ": "
                + summary
                + " Keep strings, schema, row count and allowed functions."
            )
            if hasattr(s, "progress"):
                s.progress("Repairing the script once")
            generate(s, r, "Code Generator")
            r["error"] = "First test failed: " + msg + ". Retested the repair."
