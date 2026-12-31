from decimal import Decimal
from datetime import datetime
from collections import Counter, defaultdict
from rapidfuzz import fuzz, process
import re, statistics


def number(raw, field, rules):
    s = raw.casefold().strip()
    money = field in rules["financial"]
    if money:
        s = re.sub(r"^(?:inr|rs\.?|₹)\s*", "", s)
    m = re.fullmatch(
        r"([+-]?(?:\d+|\d{1,3}(?:,\d{2})*,\d{3}|\d{1,3}(?:,\d{3})+)(?:\.\d+)?)\s*([a-z]*)",
        s,
    )
    if not m:
        return None
    multipliers = {"": 1}
    if money:
        multipliers.update(
            k=1000,
            lakh=100000,
            lakhs=100000,
            lac=100000,
            crore=10000000,
            crores=10000000,
            cr=10000000,
        )
    if field in rules.get("mass", []):
        multipliers.update(
            g=Decimal(".001"),
            grams=Decimal(".001"),
            kg=1,
            kgs=1,
            quintal=100,
            quintals=100,
            tonne=1000,
            tonnes=1000,
        )
    if m[2] not in multipliers:
        return None
    v = Decimal(m[1].replace(",", "")) * multipliers[m[2]]
    if (
        (v < 0 and field not in rules.get("signed", []))
        or (money and not v and field not in rules.get("signed", []))
        or abs(v) > 10**15
    ):
        return None
    return format(v.normalize(), "f")


def day(v):
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d", "%d %b %Y", "%d.%m.%Y"):
        try:
            return datetime.strptime(v, fmt).date().isoformat()
        except ValueError:
            pass


def detect(rows, cfg):
    rules = cfg["rules"]
    issues = []
    seen = {}
    numbers = defaultdict(list)
    lookup = defaultdict(list)
    vocab = {
        f: Counter(row.get(f, "").strip() for row in rows) for f in ["category", "city"]
    }
    for n, row in enumerate(rows):

        def flag(f, t, reason, new="", conf=0, merge=None, **extra):
            issues.append(
                dict(
                    row=n,
                    field=f,
                    old=row.get(f, ""),
                    type=t,
                    new=new,
                    reason=reason,
                    confidence=conf,
                    merge=merge,
                    sensitive=f in rules["financial"] or merge is not None,
                    decision="Pending",
                    **extra,
                )
            )

        for f, raw in row.items():
            v = raw.strip()
            if v.casefold() in {"", "n/a", "null", "na", "-", "none", "n.a."}:
                if v or f not in rules.get("optional", []):
                    flag(f, "Missing", "Missing or placeholder · needs review")
                continue
            if f in rules["positive"]:
                if f in rules.get("mass", []) and re.fullmatch(
                    r"\d+\s*(?:pieces?|pcs?|units?)", v, re.I
                ):
                    continue
                value = number(v, f, rules)
                if value is None:
                    flag(f, "Invalid number", "Check amount, sign or unit")
                    continue
                numbers[f].append((n, float(value)))
                if value != raw:
                    flag(
                        f,
                        "Conversion",
                        "Convert mass to kg"
                        if f in rules.get("mass", [])
                        else "Normalize amount",
                        value,
                        0.99,
                    )
            elif f in rules.get("identifiers", []):
                key = (f, v.casefold())
                if key in seen:
                    flag(f, "Repeated ID", "Also used on row " + str(seen[key] + 1))
                else:
                    seen[key] = n
            elif f == "phone" and not re.fullmatch(
                r"(?:91|0)?[6-9]\d{9}", re.sub(r"[\s()+-]", "", v)
            ):
                flag(f, "Invalid phone", "Expected a 10-digit Indian mobile number")
            elif f == "email":
                if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", v):
                    flag(f, "Invalid email", "Check email address")
                elif v.lower() != raw:
                    flag(f, "Text", "Normalize email", v.lower(), 1)
            elif "date" in f:
                dt = day(v)
                if not dt:
                    flag(f, "Date", "Invalid date")
                elif dt != raw:
                    flag(f, "Date", "Use ISO date (day first)", dt, 0.96)
            elif f in vocab:
                choices = vocab[f]
                canonical = rules.get("aliases", {}).get(f, {}).get(v.casefold())
                if not canonical and len(v) >= 4:
                    common = [
                        a
                        for a, count in choices.most_common(300)
                        if count > choices[v] and len(a) > 3
                    ]
                    hit = process.extractOne(
                        v,
                        common,
                        processor=str.casefold,
                        scorer=fuzz.ratio,
                        score_cutoff=82,
                    )
                    if hit:
                        canonical = hit[0]
                if canonical and canonical != v:
                    flag(f, "Spelling", "Likely spelling variant", canonical, 0.86)
                elif raw != v:
                    flag(f, "Text", "Trim spaces", v, 1)
            elif raw != v:
                flag(f, "Text", "Trim spaces", v, 1)
        if "name" in row:
            email = row.get("email", "").strip().lower()
            phone = re.sub(r"\D", "", row.get("phone", ""))[-10:]
            name = row["name"].strip().lower()
            city = row.get("city", "").strip().lower()
            keys = [
                k
                for k in [
                    ("email", email) if "@" in email else None,
                    ("phone", phone) if len(phone) == 10 else None,
                    ("name", name, city) if name and city else None,
                ]
                if k
            ]
            candidates = {j for key in keys for j in lookup[key][:5]}
            for j in sorted(candidates):
                b = rows[j]
                similarity = fuzz.ratio(name, b["name"].strip().lower()) / 100
                sameemail = "@" in email and email == b.get("email", "").strip().lower()
                samephone = (
                    len(phone) == 10
                    and phone == re.sub(r"\D", "", b.get("phone", ""))[-10:]
                )
                samecity = bool(city and city == b.get("city", "").strip().lower())
                score = (
                    0.99
                    if sameemail
                    else 0.55 * similarity + 0.35 * samephone + 0.1 * samecity
                )
                if score >= 0.8 or (samecity and similarity == 1):
                    flag(
                        "name",
                        "Duplicate",
                        f"Possible match with row {j + 1}",
                        row["name"],
                        round(score, 2),
                        j,
                        pair=[b, row],
                    )
                    break
            else:
                for key in keys:
                    lookup[key].append(n)
    index = {(x["row"], x["field"]): x for x in issues}
    for f, pairs in numbers.items():
        if len(pairs) < 3:
            continue
        vals = [v for _, v in pairs]
        mid = statistics.median(vals)
        lo, _, hi = statistics.quantiles(vals, method="inclusive")
        for n, v in pairs:
            if (mid > 0 and v >= 3 * mid) or (
                len(vals) >= 8
                and (v < lo - 1.5 * (hi - lo) or v > hi + 1.5 * (hi - lo))
            ):
                reason = (
                    f"Outlier: {v:g} vs median {mid:g}, central range {lo:g}–{hi:g}"
                    + (f" ({v / mid:.1f}× median)" if mid else "")
                )
                if (n, f) in index:
                    x = index[n, f]
                    x.update(
                        reason=x["reason"] + " · " + reason,
                        type="Anomaly",
                        sensitive=True,
                    )
                else:
                    issues.append(
                        dict(
                            row=n,
                            field=f,
                            old=rows[n][f],
                            type="Anomaly",
                            new="",
                            reason=reason,
                            confidence=0,
                            merge=None,
                            sensitive=True,
                            decision="Pending",
                        )
                    )
    return issues
