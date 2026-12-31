"""Read-only aggregate inspection. Never output values or credentials."""

from db import engine, objects
from sqlalchemy import select
from collections import Counter
import time, re, json

counts = Counter()


def check(kind, ref, value):
    if re.search(r"\[\s*private\s*\]|\[\[\s*p\s*\d+\s*\]\]", str(value), re.I):
        counts[kind] += 1
        print(kind, ref)


with engine.connect() as c:
    if c.dialect.name == "postgresql":
        c.exec_driver_sql("SET TRANSACTION READ ONLY")
        print(
            "Gemini ledger, rolling day",
            c.exec_driver_sql(
                "select status,count(*) from provider_requests where provider='gemini' and at>extract(epoch from now())-86400 group by status"
            ).all(),
        )
    for (company,) in c.execute(select(objects.c.company).distinct()):
        for id, k, b in c.execute(
            select(objects.c.id, objects.c.kind, objects.c.body).where(
                objects.c.company == company
            )
        ):
            if k.startswith("record:"):
                check("record", id, b.get("values"))
            if k.startswith("approved:"):
                check("saved approval", id, b.get("new"))
            if k == "run" or k.startswith("version:"):
                for i, row in enumerate(b.get("rows", [])):
                    check(
                        "version row" if k != "run" else "run row", f"{id}/{i + 1}", row
                    )
                for x in b.get("issues", []):
                    check(
                        ("approved" if x.get("decision") == "Approved" else "suggested")
                        + " change",
                        f"{id}/{x['row'] + 1}/{x['field']}",
                        x.get("new"),
                    )
            if k.startswith("audit:"):
                check("audit entry", id, b.get("changes"))
print("Flagged entries", dict(counts))
