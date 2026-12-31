from clean import *
from gateway import Paused
from langgraph.graph import StateGraph, START, END
from decimal import Decimal


def detect(rows, cfg):
    issues = []
    seen = {}
    numeric = {}
    rules = cfg["rules"]
    for n, row in enumerate(rows):
        for f, raw in row.items():
            v = raw.strip()

            def flag(reason, new="", conf=0, merge=None):
                issues.append(
                    dict(
                        row=n,
                        field=f,
                        old=raw,
                        new=new,
                        reason=reason,
                        confidence=conf,
                        merge=merge,
                        sensitive=f in rules["financial"] or merge is not None,
                        decision="Pending",
                    )
                )

            if not v:
                flag("Missing · needs review")
            elif f in rules["positive"]:
                match = re.fullmatch(
                    r"(?:inr\s*|₹\s*)?(\d+(?:\.\d+)?)\s*(k|quintals?|kg)?",
                    v.replace(",", ""),
                    re.I,
                )
                if not match or (
                    f in rules["financial"]
                    and (match[2] or "").lower() not in ["", "k"]
                ):
                    flag("Invalid number or unit · needs review")
                    continue
                unit = (match[2] or "").lower()
                number = Decimal(match[1]) * (
                    1000 if unit == "k" else 100 if unit.startswith("quintal") else 1
                )
                if number > 10**15 or (not number and f in rules["financial"]):
                    flag("Impossible amount · needs review")
                else:
                    numeric.setdefault(f, []).append((n, float(number)))
                    if raw != str(number):
                        flag(
                            "Convert to kg" if f == "quantity" else "Normalize number",
                            str(number),
                            0.99,
                        )
            elif f == "email":
                if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", v):
                    flag("Invalid email · needs review")
                elif v.lower() in seen:
                    first = seen[v.lower()]
                    flag(
                        f"Duplicate email · merge into row {first + 1}", v, 0.99, first
                    )
                else:
                    seen[v.lower()] = n
                    if raw != v.lower():
                        flag("Normalize email", v.lower(), 1)
            elif raw != v:
                flag("Trim spaces", v, 1)
            elif f == "product" and re.search(r"\b(iphn|blk)\b", v, re.I):
                flag("Product abbreviation · needs review")
    for f, pairs in numeric.items():
        if len(pairs) < 8:
            continue
        series = pd.Series([v for _, v in pairs])
        lo, hi = series.quantile([0.25, 0.75])
        for i, v in pairs:
            if not lo - 1.5 * (hi - lo) <= v <= hi + 1.5 * (hi - lo):
                issues.append(
                    dict(
                        row=i,
                        field=f,
                        old=rows[i][f],
                        new="",
                        reason="Statistical outlier · needs review",
                        confidence=0,
                        merge=None,
                        sensitive=True,
                        decision="Pending",
                    )
                )
    return issues


def mapping_ai(s, r):
    headers = list(r["stats"])
    samples = [
        {
            str(i): "empty"
            if not row[h]
            else "numeric"
            if row[h].isnumeric()
            else "[masked]"
            for i, h in enumerate(headers)
        }
        for row in r["rows"][:3]
    ]
    payload = dict(
        samples=samples,
        task="Map column IDs to fields, empty for uncertain",
        fields=r["fields"],
        columns={
            str(i): dict(header=safe_header(h), **r["stats"][h])
            for i, h in enumerate(headers)
        },
    )
    for d in decide(s, "Schema", payload, r["mode"]):
        if d.key.isdigit() and int(d.key) < len(headers) and d.value in r["fields"]:
            r["mapping"][headers[int(d.key)]] = d.model_dump()


def enrich(s, r, agent):
    groups = {}
    for item in r["issues"]:
        f = item["field"]
        if not item["old"].strip() or item["reason"] == "Previously approved":
            continue
        if item["merge"] is not None:
            a, b = [r["rows"][j].get("name", "") for j in [item["row"], item["merge"]]]
            group = "Duplicate Matching"
            v = {"same_email": True, "name_similarity": round(fuzz.ratio(a, b))}
        elif f in ["product", "category", "address", "city"]:
            group = "Semantic Cleaning"
            v = masked(item["old"])
        elif f in domains[r["domain"]]["rules"]["positive"]:
            group = "Anomaly"
            v = re.sub("[0-9]", "#", item["old"])[:30]
            v = re.sub("[a-zA-Z]+", "unit", v)
        else:
            continue
        if agent not in [group, "Fix Planner"]:
            continue
        if agent == "Fix Planner" and (item["new"] or group != "Semantic Cleaning"):
            continue
        groups.setdefault((f, str(v)), []).append(item)
    keys = list(groups)
    for start in range(0, len(keys), 40):
        batch = keys[start : start + 40]
        payload = dict(
            task="Explain anomalies, suggest standardized text where supported. Preserve placeholders. Never fill missing values.",
            schema=r["fields"],
            stats=stats(r["rows"]),
            values={str(i): k for i, k in enumerate(batch)},
        )
        for d in decide(s, agent, payload, r["mode"]):
            if not d.key.isdigit() or int(d.key) >= len(batch):
                continue
            k = batch[int(d.key)]
            for item in groups[k]:
                item["reason"] += " · " + d.reason
                if (
                    agent in ["Semantic Cleaning", "Fix Planner"]
                    and d.value
                    and k[1] == item["old"]
                ):
                    item.update(new=d.value, confidence=d.confidence)


def masked(v):
    v = re.sub(r"(?:\+?\d[\s().-]*){7,}", "[redacted]", v)
    # Deny unknown words by default, including potential personal names.
    return re.sub(
        r"[\w@.+-]+",
        lambda m: (
            m[0]
            if re.fullmatch(
                r"(?i)apple|iphn|iphone|blk|black|electronics|street|road|rd|st|kg|gb|256gb|128gb|512gb|trim|whitespace|spaces|leading|trailing|remove|convert|to|and|standardize|replace|format|uppercase|lowercase|title|case|normalize|inr|quintals|prices?|product|category|city|currency|email|address|quantity|stock|status|all|columns?|in|the|of|\d{1,3}",
                m[0],
            )
            else "[masked]"
        ),
        v[:140],
    )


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
        nodes += ["Code Generator", "Code Reviewer"]

    def process(name, state):
        if name in r.get("completed",[]):return {"done":name}
        if hasattr(s,"progress"):s.progress("Running "+name)
        if name == "Schema":
            mapping_ai(s, r)
        elif name == "Validator":
            r["score"] = quality(r["rows"], r["issues"])
        elif name == "Reporter":
            if r["issues"]:
                result = decide(
                    s,
                    name,
                    dict(
                        task="Summarize quality",
                        score=r["score"],
                        issues=len(r["issues"]),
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
        r.setdefault("completed",[]).append(name)
        if hasattr(s,"progress"):s.progress("Finished "+name)
        return {"done": name}

    graph = StateGraph(dict)
    prev = START
    for name in nodes:
        graph.add_node(name, lambda state, n=name: process(n, state))
        graph.add_edge(prev, name)
        prev = name
    graph.add_edge(prev, END)
    graph.compile().invoke({})
