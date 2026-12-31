import re

contacts = re.compile(
    r"(?i)[^\s,;<>]+@[^\s,;<>]+|(?:\+?\d[\s().-]*){7,}|\b(?:mr|mrs|ms|dr|shri|attn|care of|c/o|recipient|contact)\.?\s*:?\s*[^,;\n]+"
)
personal = re.compile(
    r"(?i)\b(?:first|last|full|customer|student|employee|candidate|contact|person|user|recipient|client|lead)[ _-]*name\b|^(?:name|email|phone|mobile|whatsapp|contact|customer|student|employee|candidate|person|recipient|owner)$"
)


def protect(value, field="", names=()):
    v = str(value)
    tokens = {}

    def hide(m):
        token = f"[[P{len(tokens)}]]"
        tokens[token] = m[0]
        return token

    if personal.search(field) or not field:
        return "[private]", {}
    if field in {"product", "category", "company", "supplier"}:
        v = re.sub(
            r"[^\s,;<>]+@[^\s,;<>]+|(?:\+?\d[\s().-]*){7,}|(?i:\b(?:mr|mrs|dr|ms)\.\s+[^,;]+|\bcontact\s*:\s*[^,;]+)",
            hide,
            v,
        )
    else:
        v = contacts.sub(hide, v)
    for name in names:
        if len(name) > 2:
            v = re.sub(r"(?i)\b" + re.escape(name) + r"\b", hide, v)
    if field == "address":
        # Protect the whole initial apartment/recipient segment, including lower-case names.
        v = re.sub(
            r"(?i)(?:^|(?<=,))\s*(?:flat|unit|house|apt|apartment|plot|door|block|no\.?|#)?\s*\d[\w/-]*(?:\s+[^,;\n]+)?",
            hide,
            v,
        )
        v = re.sub(
            r"(?i)\b(?:flat|unit|house|block|plot|apt|apartment|door|no\.?)?\s*#?\d[\w/-]*\b",
            hide,
            v,
        )
        v = re.sub(r"(?:^|,\s*)(?:[A-Z][a-z]+\s+){1,3}[A-Z][a-z]+(?=,|$)", hide, v)
    elif field == "instruction":
        v = re.sub(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+\b", hide, v)
        v = re.sub(r"""['"][^'"]+['"]""", hide, v)
    elif field not in {
        "product",
        "category",
        "city",
        "company",
        "supplier",
        "warehouse",
        "status",
        "stage",
        "role",
        "course",
        "currency",
        "header",
        "price",
        "amount",
        "quantity",
        "stock",
        "capacity",
    }:
        return "[private]", {}
    return v[:240], tokens


def restore(text, tokens):
    if any(text.count(k) != 1 for k in tokens):
        return ""
    for k, v in tokens.items():
        text = text.replace(k, v)
    return "" if unsafe(text) else text


def masked(v, field=""):
    return protect(v, field)[0]


def safe_header(h):
    if contacts.search(h):
        return "[private]"
    if re.fullmatch(r"[A-Z][a-z]+(?: [A-Z][a-z]+){1,3}", h) and not re.search(
        r"(?i)\b(name|amount|cost|price|id|number|code|unit|city|town|order|product|vendor|date|type|phone|email|address|total|status|category|quantity|item|stock|sales|supplier)\b",
        h,
    ):
        return "[private]"
    return h[:100]


PLACEHOLDER = re.compile(r"\[\s*private\s*\]|\[\[\s*p\s*\d+\s*\]\]", re.I)


def unsafe(value):
    return bool(PLACEHOLDER.search(str(value)))


def ensure_safe(value):
    if unsafe(value):
        raise ValueError("Unresolved privacy marker. Supply a verified value.")
    return value
