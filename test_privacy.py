from privacy import *


def test_privacy():
    for f, v in [
        ("product", "Samsung"),
        ("category", "Tea"),
        ("city", "Bangalore"),
        ("company", "Example Trading"),
    ]:
        assert masked(v, f) == v
    for f in ["name", "unknown", "address", "instruction", "customer name"]:
        text, parts = protect("Anita Rao, 54, anita@example.org 9876543210", f)
        assert not any(v in text for v in ["Anita", "9876", "anita@"])
    v = "Flat 9, Park Road"
    t, p = protect(v, "address")
    assert "9" not in t and restore(t, p) == v
    assert safe_header("Type") == "Type"
