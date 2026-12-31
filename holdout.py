"""One pass through frozen, pre-labelled inputs. No network, no key-derived predictions."""

import csv, json, hashlib
from pathlib import Path
from collections import Counter
from accuracy import metrics, summarize_cells
from clean import domains, parse, mapped, mapping
from rules import detect


def verify_files(base):
    manifest = json.loads((base / "manifest.json").read_text())
    for name, expected in manifest["files"].items():
        raw = (base / name).read_bytes().replace(b"\r\n", b"\n")
        if expected not in {hashlib.sha256(b).hexdigest() for b in (raw, raw.replace(b"\n",b"\r\n"))}:
            raise ValueError("Frozen file changed: " + name)


def run():
    root = Path("samples/holdout-v2")
    verify_files(root)
    output = Path("holdout-results.json")
    if output.exists():
        raise SystemExit("This frozen evaluation has already run.")
    counts = Counter()
    results = {}
    for domain, entity in (
        ("commerce", "products"),
        ("commerce", "prices"),
        ("crm", "customers"),
        ("supply", "orders"),
    ):
        cfg = domains[domain]
        fields = cfg["entities"][entity]
        raw = parse(entity + ".csv", (root / (entity + ".csv")).read_bytes())
        m = {k: v["value"] for k, v in mapping(raw[0], fields, cfg).items()}
        data = mapped(raw, m, fields)
        findings = detect(data, cfg, entity)
        predictions = {}
        for x in findings:
            key = x["row"], x["field"]
            # A merge is a destructive suggestion, never a successful abstention.
            value = (
                "<merge>"
                if x.get("merge") is not None and x.get("new")
                else x.get("new", "")
            )
            predictions[key] = value or predictions.get(key, "")
        truth = json.loads((root / (entity + ".json")).read_text())
        expected = {
            (x["row"], x["field"]): (x["target"], x["fixable"]) for x in truth["issues"]
        }
        c = summarize_cells(expected, predictions)
        clean = set(range(len(raw))) - {i for i, k in expected}
        c.update(
            rows=len(raw),
            clean_rows=len(clean),
            clean_rows_flagged=len(clean & {i for i, k in predictions}),
            columns=len(m),
            mapped=sum(v == truth["mapping"].get(k) for k, v in m.items()),
        )
        results[entity] = metrics(c)
        counts.update(c)
    result = dict(method="Local rules, no LLM", **metrics(counts), datasets=results)
    with output.open("x", encoding="utf8") as f:
        json.dump(result, f, indent=2)
    print(json.dumps(metrics(counts)))


if __name__ == "__main__":
    run()
