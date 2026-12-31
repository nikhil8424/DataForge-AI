import io, json, re, base64, zipfile
from pathlib import Path
import pandas as pd
from rapidfuzz import fuzz
from gateway import decide

domains = {
    p.parent.name: json.loads(p.read_text(encoding="utf-8-sig"))
    for p in Path("domains").glob("*/config.json")
}
limits = {"Starter": 1000, "Professional": 25000, "Enterprise": 100000}


def parse(name, raw):
    ext = Path(name).suffix.lower()
    if ext not in [".csv", ".xls", ".xlsx"] or not 0 < len(raw) <= 10000000:
        raise ValueError()
    if ext == ".xlsx":
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if sum(i.file_size for i in z.infolist()) > 50000000:
                raise ValueError()
    reader = pd.read_csv if ext == ".csv" else pd.read_excel
    args = {}
    if ext == ".csv":
        import csv

        for codec in ["utf-8-sig", "cp1252", "latin1"]:
            try:
                text = raw.decode(codec)
                break
            except UnicodeDecodeError:
                continue
        if b"\0" in raw:
            if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
                text = raw.decode("utf-16")
            else:
                raise ValueError(
                    "This looks like a binary file. Export as CSV or Excel."
                )
        line = text.splitlines()[0] if text else ""
        separator = max([",", ";", "\t", "|"], key=line.count)
        args = {"sep": separator}
        stream = io.StringIO(text)
    else:
        stream = io.BytesIO(raw)
    try:
        df = reader(stream, dtype=str, keep_default_na=False, nrows=100001, **args)
    except Exception:
        raise ValueError(
            "Cannot read the file. Check the delimiter, quotes, and number of cells on each row."
        )
    if df.empty or len(df.columns) > 100:
        raise ValueError()
    df.columns = df.columns.map(str)
    if not df.columns.is_unique or any(
        h in ["__proto__", "constructor", "prototype"] for h in df.columns
    ):
        raise ValueError()
    return df.fillna("").to_dict("records")


def stats(rows):
    if not rows:
        return {}
    return {
        k: dict(
            missing=sum(
                str(x[k]).strip().casefold() in {"", "n/a", "null", "na", "-", "none"}
                for x in rows
            ),
            unique=len({x[k] for x in rows}),
        )
        for k in rows[0]
    }


def quality(rows, issues):
    if not rows:
        return 0
    return round(
        100
        * (
            1
            - len({(i["row"], i["field"]) for i in issues}) / (len(rows) * len(rows[0]))
        ),
        1,
    )


def mapping(headers, fields, cfg):
    """Best match first. Each field is offered to one column only."""
    scores = sorted(
        (
            (
                max(
                    fuzz.ratio(h.lower().replace("_", " ").strip(), a)
                    for a in [f, *cfg["vocabulary"].get(f, [])]
                ),
                h,
                f,
            )
            for h in headers
            for f in fields
        ),
        key=lambda x: -x[0],
    )
    result = {}
    used = set()
    for conf, h, f in scores:
        if conf >= 60 and h not in result and f not in used:
            result[h] = dict(value=f, confidence=round(conf / 100, 2))
            used.add(f)
    return {h: result.get(h, dict(value="", confidence=0)) for h in headers}


def mapped(rows, m, fields):
    rev = {v: k for k, v in m.items() if v}
    return [{f: r.get(rev.get(f), "") for f in fields} for r in rows]


from privacy import safe_header
