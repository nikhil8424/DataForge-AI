import hashlib, hmac, secrets, time
from fastapi import FastAPI, Request, Response, HTTPException, Depends
from fastapi.responses import JSONResponse
from db import *

from contextlib import asynccontextmanager


@asynccontextmanager
async def startup(app):
    recover()
    yield


app = FastAPI(title="DataForge-AI", lifespan=startup)


def require(ok, msg="Invalid input", status=400):
    if not ok:
        raise HTTPException(status, msg)


@app.middleware("http")
async def guard(req, call_next):
    if req.method not in ("GET", "HEAD") and req.headers.get("x-omni") != "1":
        return JSONResponse({"detail": "Missing request header"}, 403)
    response = await call_next(req)
    response.headers["Cache-Control"] = "no-store"
    return response


def connection():
    with engine.begin() as conn:
        yield conn


def password(p, salt):
    return hashlib.pbkdf2_hmac("sha256", p.encode(), salt.encode(), 600000).hex()


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def lock_password(p):
    salt = secrets.token_hex(16)
    return salt + "$" + password(p, salt)


def check_password(p, user):
    """New hashes carry their own salt. Older accounts used the company ID."""
    salt, _, stored = user.secret.rpartition("$")
    return hmac.compare_digest(password(p, salt or user.company), stored)


failures = {}


def throttle(email):
    now = time.time()
    failures[email] = [t for t in failures.get(email, []) if now - t < 300]
    require(
        len(failures[email]) < 8,
        "Too many attempts. Wait five minutes and try again.",
        429,
    )


class Store:
    def __init__(self, c, company, email="", role="owner"):
        self.c, self.company, self.email, self.role = c, company, email, role

    def owner(self):
        require(self.role == "owner", "Only a workspace owner can do this.", 403)

    def me(self):
        return dict(self.profile(), email=self.email, role=self.role)

    def scope(self, kind):
        return and_(objects.c.company == self.company, objects.c.kind == kind)

    def save(self, kind, data, id=None):
        if self.email and (kind == "activity" or kind.startswith("audit:")):
            data = dict(data, by=self.email)
        if id:
            require(
                self.c.execute(
                    objects.update()
                    .where(self.scope(kind), objects.c.id == id)
                    .values(body=data)
                ).rowcount,
                "Missing record",
                404,
            )
        else:
            id = uid()
            self.c.execute(
                objects.insert().values(
                    id=id,
                    company=self.company,
                    kind=kind,
                    body=data,
                    created=time.time(),
                )
            )
        return id

    def all(self, kind):
        return [
            dict(r.body, id=r.id, created=r.created)
            for r in self.c.execute(
                select(objects)
                .where(self.scope(kind))
                .order_by(objects.c.created.desc())
            )
        ]

    def get(self, kind, id, lock=False):
        q = select(objects.c.body).where(self.scope(kind), objects.c.id == id)
        data = self.c.scalar(q.with_for_update() if lock else q)
        require(data is not None, "Missing record", 404)
        return data

    def profile(self, lock=False):
        return self.get("profile", self.company, lock)


def current(req: Request, c=Depends(connection, scope="function")):
    user = c.execute(
        select(users.c.company, users.c.email, users.c.role)
        .join(sessions, sessions.c.email == users.c.email)
        .where(
            sessions.c.token == digest(req.cookies.get("sid", "")),
            sessions.c.expires > time.time(),
        )
    ).first()
    require(user, "Sign in", 401)
    return Store(c, user.company, user.email, user.role)


S = Depends(current, scope="function")


def sign_in(c, res, company, email, seconds=86400):
    token = secrets.token_urlsafe(40)
    c.execute(
        sessions.insert().values(
            company=company,
            token=digest(token),
            expires=time.time() + seconds,
            email=email,
        )
    )
    res.set_cookie(
        "sid", token, httponly=True, samesite="strict", max_age=seconds, secure=online
    )


@app.post("/api/auth/{action}")
def auth(
    action: str,
    d: dict,
    res: Response,
    req: Request,
    c=Depends(connection, scope="function"),
):
    require(action in ["signup", "login", "logout"], "Unknown action", 404)
    if action == "logout":
        c.execute(
            sessions.delete().where(
                sessions.c.token == digest(req.cookies.get("sid", ""))
            )
        )
        res.delete_cookie("sid")
        return {}
    email = str(d.get("email", "")).strip().lower()
    p = str(d.get("password", ""))
    require(
        "@" in email and 8 <= len(p) <= 256,
        "Use an email and at least 8 password characters",
    )
    role = "owner"
    throttle(email)
    if action == "signup" and d.get("invite"):
        from account import open_invite

        s, invite = open_invite(c, d["invite"], True)
        company = s.company
        role = "member"
        try:
            c.execute(
                users.insert().values(
                    email=email,
                    secret=lock_password(p),
                    company=company,
                    role=role,
                    joined=time.time(),
                )
            )
        except exc.IntegrityError:
            raise HTTPException(409, "Email already registered")
        c.execute(objects.delete().where(s.scope("invite"), objects.c.id == invite))
        Store(c, company, email).save("activity", dict(action="Joined the workspace"))
    elif action == "signup":
        modules = d.get("modules", [])
        require(
            d.get("name", "").strip()
            and modules
            and set(modules) <= set(["commerce", "crm", "supply"]),
            "Enter company and select modules",
        )
        company = uid()
        try:
            c.execute(
                users.insert().values(
                    email=email,
                    secret=lock_password(p),
                    company=company,
                    role=role,
                    joined=time.time(),
                )
            )
        except exc.IntegrityError:
            raise HTTPException(409, "Email already registered")
        c.execute(
            objects.insert().values(
                company=company,
                id=company,
                kind="profile",
                created=time.time(),
                body=dict(name=d["name"], modules=modules, plan="Starter"),
            )
        )
    else:
        u = c.execute(select(users).where(users.c.email == email)).first()
        if not u or not check_password(p, u):
            failures.setdefault(email, []).append(time.time())
            raise HTTPException(401, "The email or password is not correct.")
        failures.pop(email, None)
        company, role = u.company, u.role
    sign_in(c, res, company, email)
    return Store(c, company, email, role).me()


@app.get("/api/me")
def me(s=S):
    return s.me()


from account import router

app.include_router(router)


from clean import *
from fastapi import UploadFile, Form


def catalog(s):
    modules = s.profile()["modules"]
    return {
        d: v["entities"]
        for d, v in domains.items()
        if d in modules or d not in ["commerce", "crm", "supply"]
    }


@app.get("/api/catalog")
def choices(s=S):
    return catalog(s)


def summary(r):
    from collections import Counter

    issues = r.get("issues", [])
    r = dict(
        r,
        analyzed="confirmed" in r,
        before=r.get("before", r["score"]),
        pending=sum(x["decision"] == "Pending" for x in issues)
        if r["status"] != "Applied"
        else r.get("remaining", 0),
        types=dict(Counter(x.get("type", x["reason"].split(" · ")[0]) for x in issues)),
    )
    return {
        k: v
        for k, v in r.items()
        if k
        in [
            "before",
            "pending",
            "types",
            "analyzed",
            "id",
            "created",
            "name",
            "domain",
            "entity",
            "score",
            "status",
            "count",
            "found",
            "fixed",
            "mode",
            "estimate",
            "error",
        ]
    }


@app.get("/api/runs")
def runs(s=S):
    return list(map(summary, s.all("run")))


@app.get("/api/run/{id}")
def detail(id: str, s=S):
    r = expire(s, id, s.get("run", id))
    preview_rows = (
        s.get("version:" + id, r["version"])["rows"]
        if r["status"] == "Applied"
        else r["rows"]
    )
    return dict(r, id=id, rows=preview_rows[:10], audit=s.all("audit:" + id))


@app.post("/api/upload")
def upload(
    file: UploadFile,
    domain: str = Form(),
    entity: str = Form(),
    mode: str = Form("Rules only"),
    s=S,
):
    profile = s.profile(True)
    require(mode in ["Rules only", "Fast", "Balanced", "High Accuracy"])
    require(entity in catalog(s).get(domain, {}))
    raw = file.file.read(10000001)
    try:
        rows = parse(file.filename, raw)
    except ValueError as e:
        raise HTTPException(
            400,
            str(e)
            if str(e).startswith(("Cannot read", "This looks"))
            else "Choose a CSV or Excel file with data, up to 100 columns and 10 MB.",
        )
    except Exception:
        raise HTTPException(
            400, "Use a nonempty CSV or Excel file under 10 MB with up to 100 columns"
        )
    require(
        len(rows) + usage(s) <= limits[profile["plan"]], "Plan record limit exceeded"
    )
    fields = domains[domain]["entities"][entity]
    profile_data = stats(rows)
    score = round(
        100
        * (
            1
            - sum(x["missing"] for x in profile_data.values())
            / (len(rows) * len(profile_data))
        ),
        1,
    )
    source = s.save(
        "source", dict(raw=base64.b64encode(raw).decode(), name=file.filename)
    )
    r = dict(
        name=file.filename,
        domain=domain,
        entity=entity,
        fields=fields,
        source=source,
        mode=mode,
        rows=rows,
        count=len(rows),
        stats=profile_data,
        score=score,
        completeness=score,
        status="Mapping",
        mapping=mapping(rows[0], fields, domains[domain]),
        estimate=0 if mode == "Rules only" else (12 if mode == "High Accuracy" else 8),
    )
    return dict(id=s.save("run", r))


@app.get("/api/original/{id}")
def original(id: str, s=S):
    src = s.get("source", s.get("run", id)["source"])
    return Response(base64.b64decode(src["raw"]), media_type="application/octet-stream")


from engine import *
from privacy import unsafe
from fastapi import BackgroundTasks


from jobs import JobStore, expire, recover


def queue(s, r, id, job, tasks):
    if r["status"] not in ["Paused", "Queued"]:
        r["completed"] = []
    r.update(
        status="Queued",
        job=job,
        error="",
        progress="Preparing analysis",
        using="",
        beat=time.time(),
    )
    tasks.add_task(JobStore(s.company, id).work)


@app.post("/api/action/{id}/{action}")
def change(id: str, action: str, d: dict, tasks: BackgroundTasks, s=S):
    r = s.get("run", id, True)
    status = r["status"]
    if action == "resume" and status == "Paused":
        queue(s, r, id, r["job"], tasks)
    elif action == "local" and status == "Paused":
        r.update(
            status="Mapping" if r["job"] == "schema" else "Review",
            error="",
            mode="Rules only",
        )
    elif action == "schema" and status == "Mapping":
        queue(s, r, id, "schema", tasks)
    elif action == "confirm" and status == "Mapping":
        m = d["mapping"]
        values = [v for v in m.values() if v]
        require(
            values
            and set(m) == set(r["mapping"])
            and len(values) == len(set(values))
            and set(values) <= set(r["fields"]),
            "Choose a distinct target for each mapped column",
        )
        rows = mapped(r["rows"], m, r["fields"])
        issues = detect(rows, domains[r["domain"]], r["entity"])
        prior = {
            (x["field"], x["old"]): x["new"]
            for x in reversed(s.all("approved:" + r["entity"]))
            if x["field"] != "city"
            and not unsafe(x["new"])
            and x["field"] not in domains[r["domain"]]["rules"]["private"]
        }
        for i in issues:
            if (i["field"], i["old"]) in prior and i["old"] and not i["sensitive"]:
                i.update(
                    new=prior[i["field"], i["old"]],
                    confidence=1,
                    reason="Previously approved",
                )
        r.update(
            rows=rows,
            confirmed=m,
            issues=issues,
            found=len(issues),
            score=quality(rows, issues),
            status="Review",
        )
        if r["mode"] != "Rules only":
            queue(s, r, id, "analyze", tasks)
    elif action == "decide" and status == "Review":
        for k, v in d.items():
            require(k.isdigit() and int(k) < len(r["issues"]))
            item = r["issues"][int(k)]
            require(v["decision"] in ["Approved", "Rejected", "Pending"])
            if len(d) > 1:
                require(
                    not item["sensitive"]
                    and item["merge"] is None
                    and v["new"] == item["new"]
                )
            if v["decision"] == "Approved":
                require(not unsafe(v["new"]), "A privacy marker cannot be approved.")
                require(
                    str(v["new"]).strip() or item["merge"] is not None,
                    "Provide a verified replacement first",
                )
            item.update(decision=v["decision"], new=str(v["new"]))
    else:
        advanced(s, r, id, action, d, tasks)
    if action in ["confirm", "decide", "schema", "local", "resume"]:
        s.save("audit:" + id, dict(action=action, score=r["score"], changes=d))
    s.save("run", r, id)
    return summary(r)


from sandbox import preview


def bucket(r):
    return "record:" + r["domain"] + ":" + r["entity"]


def advanced(s, r, id, action, d, tasks):
    if action == "rollback":
        require(r["status"] == "Applied")
        for key in r["loaded"]:
            obj = s.get(bucket(r), key, True)
            require(
                obj.get("run") == id and not obj.get("edited"),
                "A module record was edited. Rollback would lose changes.",
                409,
            )
            s.c.execute(objects.delete().where(s.scope(bucket(r)), objects.c.id == key))
        r.update(status="Review", score=r["before"], fixed=0, loaded=[])
    else:
        require(r["status"] == "Review", "Complete the mapping first")
        if action in ["generate", "test"]:
            require(d["language"] in ["SQL", "Python"])
            r.update(language=d["language"], request=d.get("request", ""))
            if action == "generate":
                require(
                    r["mode"] != "Rules only" or d.get("script_ai") == "yes",
                    "Select an AI mode when importing to generate scripts",
                )
                r["script_mode"] = (
                    "Balanced" if r["mode"] == "Rules only" else r["mode"]
                )
                r.pop("repair", None)
                queue(s, r, id, "script", tasks)
            else:
                r["script"] = d["script"]
                try:
                    diff = preview(r, r["language"], r["script"])
                except RuntimeError as e:
                    raise HTTPException(503, str(e))
                except Exception as e:
                    raise HTTPException(
                        400,
                        str(e)[:300]
                        or "Invalid result. Preserve columns, rows and blanks.",
                    )
                from sandbox import install_preview

                install_preview(r, diff)
                r["error"] = ""
        elif action == "apply":
            import copy

            rows = copy.deepcopy(r["rows"])
            merged = set()
            changed = set()
            for x in r["issues"]:
                if x["decision"] != "Approved":
                    continue
                require(
                    not unsafe(x["new"]),
                    "Unsafe saved approval. Review this change first.",
                )
                i, f = x["row"], x["field"]
                require(
                    (i, f) not in changed, "Two approved changes target the same field"
                )
                changed.add((i, f))
                if x["merge"] is None:
                    rows[i][f] = x["new"]
                    if (
                        x["old"].strip()
                        and not x["sensitive"]
                        and f not in domains[r["domain"]]["rules"]["private"]
                    ):
                        s.save("approved:" + r["entity"], x)
            for x in r["issues"]:
                if x["decision"] == "Approved" and x["merge"] is not None:
                    src = rows[x["row"]]
                    dest = rows[x["merge"]]
                    for k in src:
                        if not dest[k]:
                            dest[k] = src[k]
                    merged.add(x["row"])
            rows = [v for i, v in enumerate(rows) if i not in merged]
            require(
                not any(unsafe(v) for row in rows for v in row.values()),
                "Unresolved privacy marker. Review the affected data.",
            )
            left = detect(rows, domains[r["domain"]], r["entity"])
            score = quality(rows, left)
            version = s.save(
                "version:" + id,
                dict(
                    rows=rows,
                    issues=r["issues"],
                    score=score,
                    script=r.get("script", ""),
                ),
            )
            loaded = [
                s.save(bucket(r), dict(values=row, run=id, version=version))
                for row in rows
            ]
            r.update(
                status="Applied",
                version=version,
                before=r["score"],
                score=score,
                loaded=loaded,
                fixed=len(changed),
                remaining=len(left),
            )
        else:
            raise HTTPException(400, "Unknown action")
    s.save(
        "audit:" + id,
        dict(action=action, version=r.get("version", ""), score=r["score"]),
    )


@app.get("/api/audit/{id}")
def audit(id: str, s=S):
    s.get("run", id)
    return s.all("audit:" + id)


@app.get("/api/download/{id}/{version}")
def download(id: str, version: str, s=S):
    rows = s.get("version:" + id, version)["rows"]
    import csv

    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0]))
    w.writeheader()
    for row in rows:
        w.writerow(
            {
                k: ("'" + v if v.lstrip().startswith(("=", "+", "-", "@")) else v)
                for k, v in row.items()
            }
        )
    return Response(buf.getvalue(), media_type="text/csv")


def entity_info(s, domain, entity):
    require(
        domain in s.profile()["modules"] and entity in catalog(s).get(domain, {}),
        "Unavailable module",
        404,
    )
    return "record:" + domain + ":" + entity, domains[domain]["entities"][entity]


@app.get("/api/records/{domain}/{entity}")
def records(domain: str, entity: str, s=S):
    kind, _ = entity_info(s, domain, entity)
    return s.all(kind)


@app.post("/api/records/{domain}/{entity}")
def edit(domain: str, entity: str, d: dict, s=S):
    profile = s.profile(True)
    kind, fields = entity_info(s, domain, entity)
    data = d["values"]
    require(not unsafe(data), "Privacy markers cannot be saved.")
    require(
        set(data) <= set(fields)
        and set(fields) - set(data) <= set(domains[domain]["rules"].get("optional", []))
        and all(isinstance(v, str) for v in data.values())
        and any(data.values()),
        "Enter valid record fields",
    )
    old = s.get(kind, d["id"], True)["values"] if d.get("id") else {}
    errors = {
        x["field"]: x["reason"]
        for x in detect([data], domains[domain], entity)
        if x.get("type")
        in ["Invalid number", "Invalid email", "Invalid phone", "Missing"]
        or (x.get("type") == "Date" and not x["new"])
    }
    errors = {k: v for k, v in errors.items() if k not in old or old[k] != data.get(k)}
    if errors:
        raise HTTPException(422, errors)
    id = d.get("id")
    if not id:
        require(usage(s) < limits[profile["plan"]], "Plan record limit exceeded")
    obj = s.get(kind, id, True) if id else {}
    id = s.save(kind, dict(obj, values=data, edited=True), id)
    s.save("activity", dict(action="Save " + entity, record=id))
    return dict(id=id)


def usage(s):
    return sum(r["count"] for r in s.all("run")) + sum(
        1
        for domain in s.profile()["modules"]
        for entity in domains[domain]["entities"]
        for o in s.all("record:" + domain + ":" + entity)
        if not o.get("run")
    )


@app.post("/api/merge")
def merge(d: dict, s=S):
    s.profile(True)
    kind, _ = entity_info(s, "crm", "customers")
    require(d["keep"] != d["other"] and d.get("approved") is True)
    a, b = [s.get(kind, d[k], True) for k in ["keep", "other"]]
    require(
        a["values"]["email"].strip()
        and a["values"]["email"].strip().lower()
        == b["values"]["email"].strip().lower(),
        "Emails must match",
    )
    s.save("activity", dict(action="Merge customers", before=[a, b]))
    a["values"] = {k: v or b["values"][k] for k, v in a["values"].items()}
    a["edited"] = True
    s.save(kind, a, d["keep"])
    s.c.execute(objects.delete().where(s.scope(kind), objects.c.id == d["other"]))
    return {"merged": True}


@app.get("/api/metrics")
def metrics(s=S):
    import gateway, local_ai

    calls = s.all("call")
    providers = []
    for name in gateway.providers:
        own = name in local_ai.PROGRAMS
        if own and not local_ai.enabled():
            continue
        group = [x for x in calls if x["provider"] == name]
        n = len(group)
        providers.append(
            dict(
                provider=name,
                configured=gateway.ready(name, "Balanced"),
                note=local_ai.describe(name)["text"] if own else "",
                calls=n,
                success=f"{100 * sum(x['status'] == 'ok' for x in group) / n:.1f}%"
                if n
                else "—",
                tokens=sum(x["tokens"] for x in group),
                avg_ms=round(sum(x["ms"] for x in group) / n) if n else "—",
                fallbacks=sum(x["fallback"] for x in group),
            )
        )
    return dict(
        providers=providers,
        calls=calls[:100],
        limits=limits,
        used=usage(s),
        plan=s.profile()["plan"],
    )


@app.post("/api/plan")
def plan(d: dict, s=S):
    s.owner()
    p = s.profile(True)
    require(
        d.get("plan") in limits and limits[d["plan"]] >= usage(s),
        "Plan too small for current records",
    )
    s.save("profile", dict(p, plan=d["plan"]), s.company)
    return metrics(s)


@app.get("/api/sample/{domain}/{entity}")
def sample(domain: str, entity: str, s=S):
    require(entity in catalog(s).get(domain, {}))
    return Response(
        (Path("domains") / domain / (entity + ".csv")).read_bytes(),
        media_type="text/csv",
    )


@app.get("/api/report/{id}")
def report(id: str, s=S):
    r = s.get("run", id)
    from collections import Counter

    result = {
        "file": r["name"],
        "score_before": r.get("before", r["score"]) if "confirmed" in r else None,
        "score_after": r["score"] if r["status"] == "Applied" else None,
        "found": r.get("found", 0),
        "approved": sum(x["decision"] == "Approved" for x in r.get("issues", [])),
        "applied": r.get("fixed", 0),
        "remaining": r.get("remaining"),
        "breakdown": summary(r)["types"],
        "analysis": r.get("report", ""),
        "audit": s.all("audit:" + id),
    }
    return Response(
        json.dumps(result, indent=2, ensure_ascii=False),
        media_type="application/json",
        headers={"Content-Disposition": "attachment; filename=quality-report.json"},
    )


@app.get("/api/report/{id}/print")
def print_report(id: str, s=S):
    from print_report import render

    return render(s.get("run", id), json.loads(report(id, s).body), id)
