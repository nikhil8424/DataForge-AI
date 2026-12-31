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
    df = reader(io.BytesIO(raw), dtype=str, keep_default_na=False, nrows=100001)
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
            missing=sum(not str(x[k]).strip() for x in rows),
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
    result = {}
    for h in headers:
        conf, f = max(
            (fuzz.ratio(h.lower().replace("_", " ").strip(), a), f)
            for f in fields
            for a in [f, *cfg["vocabulary"].get(f, [])]
        )
        result[h] = dict(value=f if conf >= 60 else "", confidence=round(conf / 100, 2))
    return result


def mapped(rows, m, fields):
    rev = {v: k for k, v in m.items() if v}
    return [{f: r.get(rev.get(f), "") for f in fields} for r in rows]


def safe_header(h):
    return (
        h.lower()
        if re.fullmatch(
            r"(?i)(?:product|name|item|id|number|unit|cost|price|qty|category|email|phone|address|city|supplier|code|stock|order|quantity|amount|sku|customer|full|mail|mrp|[ _-])+",
            h,
        )
        else "unknown"
    )
