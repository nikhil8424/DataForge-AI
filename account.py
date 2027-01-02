"""Workspace settings, team members and the activity log."""

import os, secrets, time
from fastapi import APIRouter, Depends
from db import *

router = APIRouter()
WEEK = 7 * 86400


def core():
    import main

    return main


S = Depends(core().current, scope="function")


def open_invite(c, token, lock=False):
    m = core()
    company, _, secret = str(token).partition(".")
    s = m.Store(c, company)
    for item in s.all("invite"):
        if item["token"] == m.digest(secret) and item["expires"] > time.time():
            if lock:
                s.get("invite", item["id"], True)
            return s, item["id"]
    m.require(False, "This invite link has expired or was already used.", 404)


@router.get("/api/invite/{token}")
def invite_info(token: str, c=Depends(core().connection, scope="function")):
    s, _ = open_invite(c, token)
    return dict(company=s.profile()["name"])


@router.get("/api/team")
def team(s=S):
    people = s.c.execute(
        select(users.c.email, users.c.role, users.c.joined)
        .where(users.c.company == s.company)
        .order_by(users.c.joined)
    )
    return dict(
        members=[dict(p._mapping) for p in people],
        invites=[
            dict(id=i["id"], expires=i["expires"])
            for i in s.all("invite")
            if i["expires"] > time.time()
        ]
        if s.role == "owner"
        else [],
    )


@router.post("/api/team/invite")
def invite(d: dict, s=S):
    s.owner()
    core().require(len(s.all("invite")) < 50, "Cancel old invites first.")
    secret = secrets.token_urlsafe(24)
    s.save(
        "invite", dict(token=core().digest(secret), expires=time.time() + WEEK)
    )
    s.save("activity", dict(action="Created an invite link"))
    return dict(token=s.company + "." + secret)


@router.post("/api/team/cancel")
def cancel(d: dict, s=S):
    s.owner()
    s.get("invite", str(d.get("id", "")), True)
    s.c.execute(objects.delete().where(s.scope("invite"), objects.c.id == d["id"]))
    return {}


@router.post("/api/team/remove")
def remove(d: dict, s=S):
    s.owner()
    email = str(d.get("email", ""))
    core().require(email != s.email, "You cannot remove yourself.")
    found = s.c.execute(
        users.delete().where(users.c.company == s.company, users.c.email == email)
    ).rowcount
    core().require(found, "Missing member", 404)
    s.c.execute(sessions.delete().where(sessions.c.email == email))
    s.save("activity", dict(action="Removed " + email))
    return {}


@router.post("/api/settings")
def settings(d: dict, s=S):
    s.owner()
    m = core()
    profile = s.profile(True)
    name = str(d.get("name", "")).strip()
    modules = d.get("modules")
    m.require(0 < len(name) <= 80, "Enter a workspace name up to 80 characters.")
    m.require(
        isinstance(modules, list)
        and modules
        and set(modules) <= {"commerce", "crm", "supply"},
        "Keep at least one module switched on.",
    )
    order = [x for x in ["commerce", "crm", "supply"] if x in modules]
    s.save("profile", dict(profile, name=name, modules=order), s.company)
    s.save("activity", dict(action="Updated workspace settings"))
    return s.me()


def ai_state(s, fresh=False):
    import gateway, local_ai

    choice = s.profile().get("ai", "auto")
    here = local_ai.enabled()
    return dict(
        here=here,
        choice=choice,
        file=os.path.join(desktop, ".env") if desktop else "",
        programs=[local_ai.describe(p, fresh) for p in local_ai.PROGRAMS] if here else [],
        next=next(
            (p for p in gateway.order(choice, "Schema") if gateway.ready(p, "Balanced")),
            "",
        ),
    )


@router.get("/api/ai")
def ai(fresh: bool = False, s=S):
    return ai_state(s, fresh)


@router.post("/api/ai")
def choose_ai(d: dict, s=S):
    import local_ai

    s.owner()
    m = core()
    m.require(
        local_ai.enabled(),
        "Claude and ChatGPT can only be used when DataForge-AI runs on your own computer.",
    )
    m.require(
        d.get("choice") in ["auto", "web", *local_ai.PROGRAMS], "Choose one of the listed options."
    )
    s.save("profile", dict(s.profile(True), ai=d["choice"]), s.company)
    s.save("activity", dict(action="Changed which AI is used"))
    return ai_state(s)


@router.post("/api/password")
def change_password(d: dict, s=S):
    m = core()
    m.throttle(s.email)
    user = s.c.execute(select(users).where(users.c.email == s.email)).first()
    new = str(d.get("new", ""))
    m.require(8 <= len(new) <= 256, "Use at least 8 characters.")
    if not m.check_password(str(d.get("current", "")), user):
        m.failures.setdefault(s.email, []).append(time.time())
        m.require(False, "Your current password is not correct.")
    s.c.execute(
        users.update().where(users.c.email == s.email).values(secret=m.lock_password(new))
    )
    s.save("activity", dict(action="Changed their password"))
    return {}


@router.post("/api/signout-others")
def signout_others(d: dict, req: core().Request, s=S):
    keep = core().digest(req.cookies.get("sid", ""))
    n = s.c.execute(
        sessions.delete().where(sessions.c.email == s.email, sessions.c.token != keep)
    ).rowcount
    return dict(ended=n)


WORDS = {
    "schema": "Asked AI to match columns",
    "confirm": "Confirmed columns",
    "decide": "Reviewed fixes",
    "apply": "Applied approved fixes",
    "rollback": "Rolled back an import",
    "generate": "Generated a script",
    "test": "Tested a script",
    "resume": "Resumed a run",
    "local": "Continued without AI",
    "Merge customers": "Merged two customers",
}


@router.get("/api/activity")
def activity(s=S):
    found = s.c.execute(
        select(objects.c.kind, objects.c.body, objects.c.created)
        .where(
            objects.c.company == s.company,
            or_(objects.c.kind == "activity", objects.c.kind.like("audit:%")),
        )
        .order_by(objects.c.created.desc())
        .limit(60)
    ).all()
    names = {r["id"]: r["name"] for r in s.all("run")}
    return [
        dict(
            what=WORDS.get(x.body["action"], x.body["action"]).replace(
                "Save ", "Saved a record in "
            ),
            by=x.body.get("by", ""),
            file=names.get(x.kind.partition(":")[2], ""),
            at=x.created,
        )
        for x in found
    ]
