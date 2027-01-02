"""Non-tenant operational counters, shared by all jobs using the same free keys."""

from db import desktop, engine, uid
from sqlalchemy import text
import time


def reserve(p, minute, day):
    postgres = engine.dialect.name == "postgresql"
    if not postgres and not desktop:
        return "test"
    now = time.time()
    with engine.begin() as c:
        if postgres:  # The Windows app's data file lets in one writer at a time anyway.
            c.execute(text("SELECT pg_advisory_xact_lock(741202)"))

        recent = c.execute(
            text(
                "SELECT at,status FROM provider_requests WHERE provider=:p AND at>=:start AND status!='skipped' ORDER BY at DESC"
            ),
            {"p": p, "start": now - 86400},
        ).all()
        if len(recent) >= day:
            return None
        if len(recent) >= 4 and all(
            x.status == "failed" and now - x.at < 180 for x in recent[:4]
        ):
            return None
        if len(recent) >= minute and now - recent[minute - 1].at < 60:
            return 60.1 - now + recent[minute - 1].at
        i = uid()
        c.execute(
            text("INSERT INTO provider_requests VALUES (:i,:p,:t,'pending')"),
            {"i": i, "p": p, "t": now},
        )
        return i


def finish(i, status):
    if i == "test":
        return
    with engine.begin() as c:
        c.execute(
            text("UPDATE provider_requests SET status=:s WHERE id=:i"),
            {"i": i, "s": "failed" if status in ["429", "outage"] else status},
        )
