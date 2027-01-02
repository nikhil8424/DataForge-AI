"""Durable run checkpoints. Each database operation commits before inference."""

import threading, time
from concurrent.futures import ThreadPoolExecutor
from gateway import Paused
from engine import run_graph
from sqlalchemy import select

pool = ThreadPoolExecutor(3)
active = set()
lock = threading.Lock()


class JobStore:
    def __init__(self, company, id):
        self.company, self.id = company, id

    def invoke(self, method, *args):
        from main import Store, engine

        with engine.begin() as c:
            return getattr(Store(c, self.company), method)(*args)

    def all(self, k):
        return self.invoke("all", k)

    def save(self, *args):
        return self.invoke("save", *args)

    def progress(self, message):
        labels = {
            "Schema": "Matching source columns",
            "Duplicate Matching": "Comparing possible duplicates",
            "Anomaly": "Checking unusual numbers",
            "Semantic Cleaning": "Standardizing labels",
            "Fix Planner": "Reviewing suggested changes",
            "Reporter": "Writing the report",
            "Code Generator": "Drafting a script",
            "Code Reviewer": "Checking the script",
        }
        self.r["beat"] = time.time()
        self.r["progress"] = labels.get(message.removeprefix("Running "), message)
        self.save("run", self.r, self.id)

    def work(self):
        with lock:
            if self.id in active:
                return
            active.add(self.id)
        try:
            r = self.r = self.invoke("get", "run", self.id)
            if r["status"] != "Queued":
                return
            self.choice = self.invoke("profile").get("ai", "auto")
            try:
                run_graph(self, r, r["job"])
                if r["job"] == "script":
                    from sandbox import check_generated

                    check_generated(self, r)
                r.update(status="Mapping" if r["job"] == "schema" else "Review")
            except Paused as e:
                r.update(status="Paused", error=str(e))
            except Exception as e:
                r.update(
                    status="Mapping" if r["job"] == "schema" else "Review",
                    error="This AI step could not finish. Review local results. "
                    + type(e).__name__,
                )
            self.progress("")
        finally:
            with lock:
                active.discard(self.id)


def recover():
    from main import engine, objects
    import os

    # Online, several copies of the app can start at once. See expire() instead.
    if os.getenv("OMNI_DISABLE_LIVE") == "1" or os.getenv("VERCEL"):
        return
    with engine.begin() as c:
        pending = c.execute(
            select(objects.c.company, objects.c.id).where(
                objects.c.kind == "run",
                objects.c.body["status"].as_string() == "Queued",
            )
        ).all()
    for company, id in pending:
        pool.submit(JobStore(company, id).work)


def expire(s, id, r):
    """Online, a job cannot outlive its request. Offer Resume if one was cut off."""
    import os

    if not os.getenv("VERCEL") or r["status"] != "Queued":
        return r
    if time.time() - r.get("beat", 0) < 320:
        return r
    r = s.get("run", id, True)
    if r["status"] == "Queued" and time.time() - r.get("beat", 0) >= 320:
        r.update(status="Paused", error="This step took too long. Press Resume.")
        s.save("run", r, id)
    return r
