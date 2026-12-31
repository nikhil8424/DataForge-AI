from clean import *
from gateway import Paused
from langgraph.graph import StateGraph, START, END
from decimal import Decimal


from rules import detect, phone_key, canonical_city
from privacy import masked, protect, restore, personal, unsafe
from collections import defaultdict, Counter


def mapping_ai(s, r):
    headers = list(r["stats"])
    names = {row[h] for row in r["rows"][:3] for h in headers if personal.search(h)}
    columns = {}
    for i, h in enumerate(headers):
        match = r["mapping"][h]
        field = (
            match["value"]
            if match["confidence"] >= 0.9 and not personal.search(h)
            else ""
        )
        columns[str(i)] = dict(
            header=safe_header(h),
            examples=[protect(row[h], field, names)[0] for row in r["rows"][:3]],
            **r["stats"][h],
        )
    for d in decide(s, "Schema", dict(fields=r["fields"], columns=columns), r["mode"]):
        if d.key.isdigit() and int(d.key) < len(headers) and d.value in r["fields"]:
            h = headers[int(d.key)]
            if r["mapping"][h]["confidence"] < 1:
                r["mapping"][h] = d.model_dump()


def enrich(s, r, agent):
    groups = defaultdict(list)
    rows = r["rows"]
    names = {row.get("name", "") for row in rows}
    known = {(x["row"], x["field"]): x for x in r["issues"]}
    if agent == "Semantic Cleaning":
        for i, row in enumerate(rows):
            for f in (
                "product",
                "category",
                "address",
                "city",
                "supplier",
                "company",
                "warehouse",
                "role",
                "course",
                "stage",
                "status",
            ):
                old = row.get(f, "")
                if not old.strip() or old.strip().casefold() in {
                    "n/a",
                    "null",
                    "-",
                    "na",
                }:
                    continue
                prior = known.get((i, f))
                if prior and prior.get("new"):
                    continue
                if len(old) > 200:
                    continue
                val, tokens = protect(old, f, names)
                groups[(f, val)].append((i, tokens))
    elif agent == "Anomaly":
        for x in r["issues"]:
            if x.get("type") != "Anomaly":
                continue
            f = x["field"]
            from rules import number

            rules = domains[r["domain"]]["rules"]
            group = (
                rows[x["row"]].get("category", "").strip().casefold()
                if f == "price"
                else ""
            )
            values = [
                float(v)
                for row in rows
                if (f != "price" or row.get("category", "").strip().casefold() == group)
                and (v := number(row.get(f, ""), f, rules)) is not None
            ]
            if not values:
                continue
            series = pd.Series(values)
            q1, q3 = map(float, series.quantile([0.25, 0.75]))
            value = number(x["old"], f, rules)
            if value is not None:
                groups[(f, float(value), float(series.median()), q1, q3)].append(
                    (x["row"], {})
                )
    elif agent == "Duplicate Matching":
        for x in r["issues"]:
            if x["merge"] is None:
                continue
            a, b = rows[x["row"]], rows[x["merge"]]
            groups[
                (
                    x["field"],
                    round(fuzz.ratio(a.get("name", ""), b.get("name", ""))),
                    bool(a.get("email"))
                    and a.get("email", "").strip().casefold()
                    == b.get("email", "").strip().casefold(),
                    bool(phone_key(a.get("phone", "")))
                    and phone_key(a.get("phone", "")) == phone_key(b.get("phone", "")),
                )
            ].append((x["row"], {}))
    elif agent == "Fix Planner":
        if r["mode"] != "High Accuracy":
            return
        for x in r["issues"]:
            if x["field"] in domains[r["domain"]]["rules"][
                "private"
            ] or personal.search(x["field"]):
                continue
            if x.get("type") == "Text" and x["field"] != "address":
                if any(
                    unsafe(protect(x[z], x["field"], names)[0]) for z in ("old", "new")
                ):
                    continue
                groups[
                    (
                        x["field"],
                        protect(x["old"], x["field"], names)[0],
                        protect(x["new"], x["field"], names)[0],
                    )
                ].append((x["row"], {}))
    keys = list(groups)
    for start in range(0, len(keys), 45):
        batch = keys[start : start + 45]
        labels = {
            "Anomaly": ["field", "value", "median", "normal_q1", "normal_q3"],
            "Duplicate Matching": [
                "field",
                "name_similarity",
                "same_email",
                "same_phone",
            ],
            "Fix Planner": ["field", "original", "proposal"],
        }.get(agent, ["field", "text"])
        data = {str(j): dict(zip(labels, k)) for j, k in enumerate(batch)}
        for d in decide(s, agent, dict(values=data), r["mode"]):
            if not d.key.isdigit() or int(d.key) >= len(batch):
                continue
            if unsafe(d.reason):
                continue
            k = batch[int(d.key)]
            f = k[0]
            for i, tokens in groups[k]:
                x = known.get((i, f))
                old = rows[i][f]
                if agent in ["Semantic Cleaning", "Fix Planner"]:
                    new = restore(d.value, tokens)
                    if f == "city":
                        canonical = canonical_city(old, domains[r["domain"]]["rules"])
                        if new.casefold() != canonical.casefold():
                            continue
                        if (
                            canonical != old.strip()
                            or canonical.casefold()
                            in domains[r["domain"]]["rules"]["aliases"]["city"]
                        ):
                            new = canonical
                    if (
                        not new.strip()
                        or new == old
                        or new.casefold() in {"none", "null", "unchanged", "n/a"}
                    ):
                        continue
                    if not x:
                        x = dict(
                            row=i,
                            field=f,
                            old=old,
                            sensitive=False,
                            decision="Pending",
                            merge=None,
                        )
                        known[i, f] = x
                        r["issues"].append(x)
                    x.update(
                        type="Text", new=new, reason=d.reason, confidence=d.confidence
                    )
                else:
                    if not x:
                        x = dict(
                            row=i,
                            field=f,
                            old=old,
                            sensitive=True,
                            decision="Pending",
                            merge=None,
                            type="Anomaly",
                            new="",
                            reason="",
                            confidence=0,
                        )
                        known[i, f] = x
                        r["issues"].append(x)
                    if (
                        agent != "Duplicate Matching"
                        or x.get("type") != "Possible duplicate"
                    ):
                        x["reason"] += " · " + d.reason


def run_graph(s, r, job):
    nodes = ["Orchestrator"]
    if job == "schema":
        nodes += ["Schema"]
    if job == "analyze":
        nodes += [
            "Anomaly",
            "Semantic Cleaning",
            "Duplicate Matching",
            "Fix Planner",
            "Validator",
            "Reporter",
        ]
    if job == "script":
        nodes += (
            ["Code Generator"]
            if r.get("repair") or r["mode"] == "High Accuracy"
            else ["Code Generator", "Code Reviewer"]
        )

    def process(name, state):
        if name in r.get("completed", []):
            return {"done": name}
        if hasattr(s, "progress"):
            s.progress("Running " + name)
        if name == "Schema":
            mapping_ai(s, r)
        elif name == "Validator":
            r["found"] = len(r["issues"])
            r["score"] = quality(r["rows"], r["issues"])
        elif name == "Reporter":
            if r["issues"]:
                result = decide(
                    s,
                    name,
                    dict(
                        task="Summarize quality",
                        score=r["score"],
                        issues=dict(
                            Counter(
                                x.get("type", x["reason"].split(" · ")[0])
                                for x in r["issues"]
                            )
                        ),
                        fixed=0,
                        schema=r["fields"],
                    ),
                    r["mode"],
                )
                r["report"] = " ".join(x.reason for x in result)
        elif name.startswith("Code"):
            from sandbox import generate

            generate(s, r, name)
        elif name != "Orchestrator":
            enrich(s, r, name)
        r.setdefault("completed", []).append(name)
        if hasattr(s, "progress"):
            s.progress("Finished " + name)
        return {"done": name}

    graph = StateGraph(dict)
    prev = START
    for name in nodes:
        graph.add_node(name, lambda state, n=name: process(n, state))
        graph.add_edge(prev, name)
        prev = name
    graph.add_edge(prev, END)
    graph.compile().invoke({})
