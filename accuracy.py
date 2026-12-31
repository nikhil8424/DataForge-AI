"""Evaluate suggestions before human edits. Use --live only with confirmed free accounts."""

import sys, json
from main import Store, engine, uid
from engine import domains, parse, mapping, mapped, detect, run_graph, Paused
from pathlib import Path
from gateway import providers, ready


def evaluate(s, mode):
    cfg = domains["commerce"]
    fields = cfg["entities"]["products"]
    rows = parse("products.csv", Path("samples/products.csv").read_bytes())
    truth = json.loads(Path("samples/key.json").read_text())
    from clean import stats

    r = dict(
        rows=rows,
        domain="commerce",
        stats=stats(rows),
        fields=fields,
        mode=mode,
        mapping=mapping(rows[0], fields, cfg),
    )
    if mode != "Rules only":
        run_graph(s, r, "schema")
    m = {k: v["value"] for k, v in r["mapping"].items()}
    r["rows"] = mapped(rows, m, fields)
    r["issues"] = detect(r["rows"], cfg)
    if mode != "Rules only":
        run_graph(s, r, "analyze")
    found = {(x["row"], x["field"]): x["new"] for x in r["issues"]}
    expected = {(i, k): v for i, k, v in truth["issues"]}
    correct = len(found.keys() & expected.keys())
    return dict(
        mapping_accuracy=sum(m[h] == v for h, v in truth["mapping"].items()) / len(m),
        precision=correct / max(1, len(found)),
        recall=correct / len(expected),
        fix_accuracy=sum(found.get(k) == v for k, v in expected.items())
        / len(expected),
        true_issues=len(expected),
        detected=len(found),
    )


if __name__ == "__main__":
    results = {"rules": evaluate(None, "Rules only")}
    for label, n in [("single", 1), ("multiple", 2)]:
        available = [p for p in providers if ready(p, "Balanced")]
        if "--live" not in sys.argv or len(available) < n:
            results[label] = "Not run. Requires --live and configured free providers."
            continue
        with engine.begin() as c:
            s = Store(c, uid())
            if n == 1:
                s.provider = available[0]
            try:
                results[label] = evaluate(s, "Balanced" if n == 1 else "High Accuracy")
            except Paused:
                results[label] = "Incomplete. Quota or provider unavailable."
    print(json.dumps(results, indent=2))
    Path("accuracy.json").write_text(json.dumps(results, indent=2))
