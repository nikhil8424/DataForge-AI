"""Evaluate held-out cell-level errors. Truth is loaded only for evaluation."""

import sys, json
from collections import Counter
from pathlib import Path
from engine import domains, run_graph, stats, mapping, parse, mapped, detect
from jobs import JobStore
from db import uid
from gateway import ready, order, Paused


def score(c):
    return dict(
        mapping_accuracy=c["mapped"] / c["columns"],
        precision=c["tp"] / max(1, c["flagged"]),
        recall=c["tp"] / max(1, c["errors"]),
        fix_accuracy=c["correct"] / max(1, c["errors"]),
        counts=dict(c),
    )


def evaluate(s, mode, split="development"):
    base = Path("samples") / split
    total = Counter()
    results = {}
    for entity, domain in [
        ("products", "commerce"),
        ("customers", "crm"),
        ("orders", "supply"),
    ]:
        rows = parse(entity + ".csv", (base / (entity + ".csv")).read_bytes())
        cfg = domains[domain]
        fields = cfg["entities"][entity]
        r = dict(
            rows=rows,
            domain=domain,
            entity=entity,
            mode=mode,
            stats=stats(rows),
            mapping=mapping(rows[0], fields, cfg),
            fields=fields,
        )
        if s:
            run_graph(s, r, "schema")
        m = {k: x["value"] for k, x in r["mapping"].items()}
        r.update(rows=mapped(rows, m, fields), completed=[])
        r["issues"] = detect(r["rows"], cfg)
        if s:
            run_graph(s, r, "analyze")
        truth = json.loads((base / (entity + ".json")).read_text())
        expected = {(i, k): v for i, k, v in truth["issues"]}
        found = {(x["row"], x["field"]): x["new"] for x in r["issues"]}
        counts = Counter(
            rows=len(rows),
            columns=len(m),
            mapped=sum(m[h] == v for h, v in truth["mapping"].items()),
            errors=len(expected),
            flagged=len(found),
            tp=len(found.keys() & expected.keys()),
            correct=sum(found.get(k) == v for k, v in expected.items()),
        )
        results[entity] = score(counts)
        total.update(counts)
    return dict(**score(total), datasets=results)


class EvalStore(JobStore):
    def progress(self, message):
        print(message, flush=True)


def summarize_cells(expected, found):
    fixable = {k for k, (_, can) in expected.items() if can}
    review = set(expected) - fixable
    suggested = {k for k, v in found.items() if v}
    return Counter(
        errors=len(expected),
        detected=len(found),
        true_flags=len(set(expected) & set(found)),
        false_flags=len(set(found) - set(expected)),
        fixable=len(fixable),
        unfixable=len(review),
        review_correct=sum(k in found and not found[k] for k in review),
        correct=sum(found.get(k) == expected[k][0] for k in fixable),
        proposed=len(suggested),
        wrong_fixes=sum(
            k not in fixable or found[k] != expected[k][0] for k in suggested
        ),
    )


def metrics(counts):
    def ratio(a, b):
        return counts[a] / counts[b] if counts[b] else None

    return dict(
        mapping_accuracy=ratio("mapped", "columns"),
        precision=ratio("true_flags", "detected"),
        recall=ratio("true_flags", "errors"),
        fixable_accuracy=ratio("correct", "fixable"),
        review_accuracy=ratio("review_correct", "unfixable"),
        overall=ratio("correct", "errors"),
        counts=dict(counts),
    )


if __name__ == "__main__":
    split = "final" if "--final" in sys.argv else "development"
    results = {"set": split, "rules": evaluate(None, "Rules only", split)}
    output = Path("accuracy.json" if split == "final" else "development.json")
    output.write_text(json.dumps(results, indent=2))
    if "--live" in sys.argv:
        # Compares the free web AIs. It never uses your own Claude or ChatGPT plan.
        web = order("web", "Schema")
        for label in ["gemini", "multiple"]:
            if label == "multiple" and sum(ready(p, "Balanced") for p in web) < 2:
                continue
            s = EvalStore(uid(), uid())
            s.choice = "web"
            if label == "gemini":
                if not ready("gemini", "Balanced"):
                    results[label] = "Unavailable"
                    continue
                s.provider = "gemini"
            try:
                results[label] = evaluate(
                    s, "Balanced" if label == "gemini" else "High Accuracy", split
                )
            except Exception as e:
                results[label] = "Incomplete: " + type(e).__name__
            results[label + "_calls"] = len(s.all("call"))
    output.write_text(json.dumps(results, indent=2))
    print(json.dumps(results))
