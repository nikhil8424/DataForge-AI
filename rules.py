from decimal import Decimal
from datetime import datetime
from collections import Counter, defaultdict
from rapidfuzz import fuzz, process
import re, statistics
from bisect import bisect_left, bisect_right


def number(raw, field, rules):
    s = raw.casefold().strip()
    money = field in rules["financial"]
    if money:
        s = re.sub(r"^(?:inr|rs\.?|₹)\s*", "", s)
        s = re.sub(r"\s*/\s*-\s*$", "", s)
        units = {
            "crore": 10000000,
            "crores": 10000000,
            "cr": 10000000,
            "l": 100000,
            "lac": 100000,
            "lakh": 100000,
            "lakhs": 100000,
            "thousand": 1000,
            "k": 1000,
        }
        parts = re.findall(r"(\d+(?:\.\d+)?)\s*([a-z]+)", s)
        if len(parts) > 1:
            if "".join(n + u for n, u in parts) != re.sub(r"\s", "", s) or any(
                u not in units for _, u in parts
            ):
                return None
            if any(units[a] <= units[b] for (_, a), (_, b) in zip(parts, parts[1:])):
                return None
            s = format(sum(Decimal(n) * units[u] for n, u in parts), "f")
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
            l=100000,
            thousand=1000,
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


def phone_key(v):
    digits = re.sub(r"[^0-9]", "", v)
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return digits if re.fullmatch(r"[6-9]\d{9}", digits) else ""


def canonical_city(v, rules):
    clean = v.strip()
    return rules["aliases"]["city"].get(clean.casefold(), clean)


def anomalies(rows, field, pairs):
    # Avoid extrapolating a global median across unrelated product ranges.
    by = defaultdict(list)
    for i, v in pairs:
        group = (
            rows[i].get("category", "").strip().casefold() if field == "price" else ""
        )
        by[group].append((i, v))
    for group, items in by.items():
        if len(items) < 3:
            continue
        values = [v for i, v in items]
        mid = statistics.median(values)
        lo, _, hi = statistics.quantiles(values, method="inclusive")
        if field == "price":
            if min(values) <= 0:
                continue
            import math

            logs = sorted(map(math.log, values))
            center = statistics.median(logs)
            mad = statistics.median(abs(z - center) for z in logs)
            threshold = max(math.log(4), 4.5 * 1.4826 * mad)
            for i, v in items:
                z = math.log(v)
                if abs(z - center) <= threshold:
                    continue
                # A second cluster is not an isolated decimal-entry error.
                if (
                    bisect_right(logs, z + math.log(1.8))
                    - bisect_left(logs, z - math.log(1.8))
                    > 1
                ):
                    continue
                if not group and len(by) > 1:
                    continue
                yield i, v, mid, lo, hi, group
        else:
            for i, v in items:
                if (mid > 0 and v >= 3 * mid) or (
                    len(items) >= 8
                    and not lo - 1.5 * (hi - lo) <= v <= hi + 1.5 * (hi - lo)
                ):
                    yield i, v, mid, lo, hi, group


def detect(rows, cfg, entity=None):
    rules = cfg["rules"]
    if entity is None and rows:
        fields = set(rows[0])
        entity = max(
            cfg["entities"], key=lambda e: len(fields.intersection(cfg["entities"][e]))
        )
    unique = rules.get("unique_by", {}).get(entity, [])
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

        key = tuple(row.get(k, "").strip().casefold() for k in unique)
        if key and all(v not in {"", "null", "n/a", "na", "-"} for v in key):
            if key in seen:
                flag(
                    unique[0],
                    "Repeated ID",
                    " + ".join(unique) + " also used on row " + str(seen[key] + 1),
                )
            else:
                seen[key] = n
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
                if f == "city":
                    canonical = canonical_city(v, rules)
                if f != "city" and not canonical and len(v) >= 4:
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
            phone = phone_key(row.get("phone", ""))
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
            for j in sorted(
                candidates,
                key=lambda j: (
                    not (email and email == rows[j].get("email", "").strip().lower()),
                    not (phone and phone == phone_key(rows[j].get("phone", ""))),
                    j,
                ),
            ):
                b = rows[j]
                similarity = fuzz.ratio(name, b["name"].strip().lower()) / 100
                sameemail = "@" in email and email == b.get("email", "").strip().lower()
                samephone = len(phone) == 10 and phone == phone_key(b.get("phone", ""))
                samecity = bool(city and city == b.get("city", "").strip().lower())
                score = (
                    0.99
                    if sameemail
                    else 0.55 * similarity + 0.35 * samephone + 0.1 * samecity
                )
                if samecity and similarity == 1 and not samephone and not sameemail:
                    flag(
                        "name",
                        "Possible duplicate",
                        f"Same name and city as row {j + 1}, no matching contact. Verify separately.",
                        "",
                        0.25,
                        j,
                        pair=[b, row],
                    )
                    continue
                if score >= 0.8:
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
        for n, v, mid, lo, hi, group in anomalies(rows, f, pairs):
            reason = (
                f"Outlier ({group or f}): {v:g} vs median {mid:g}, central range {lo:g}–{hi:g}"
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
