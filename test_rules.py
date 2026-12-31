from test_app import client
from clean import domains, parse
from rules import *


def test_units():
    for v, n in [
        ("Rs. 250", "250"),
        ("₹1,23,000", "123000"),
        ("INR 3k", "3000"),
        ("2.5 lakh", "250000"),
        ("1 crore", "10000000"),
    ]:
        assert number(v, "price", domains["commerce"]["rules"]) == n
    for v, n in [
        ("5 g", "0.005"),
        ("1 tonne", "1000"),
        ("2 quintals", "200"),
        ("10 pieces", None),
    ]:
        assert number(v, "quantity", domains["supply"]["rules"]) == n
    assert number("-20", "amount", domains["finance"]["rules"]) == "-20"


def test_formats():
    assert (
        parse("a.csv", "name;city\nRené;Mumbai".encode("cp1252"))[0]["name"] == "René"
    )
    assert day("25/06/2025") == "2025-06-25"
    rows = [
        dict(name="Ravi Kumar", email=e, phone="9876543210", city="Pune")
        for e in ["a@example.org", "b@example.org"]
    ]
    assert detect(rows, domains["crm"])[0]["merge"] == 0


def test_manual():
    a = client()
    assert (
        "price"
        in a.post(
            "/api/records/commerce/products",
            json=dict(
                values=dict(price="banana", sku="1", product="Book", category="Paper")
            ),
        ).json()["detail"]
    )


def test_safe_sql():
    from sandbox import sql

    result = sql(
        "SELECT coalesce(cast(try_cast(regexp_extract(price, '[0-9]+[.]?[0-9]*',0) AS DOUBLE) AS VARCHAR), price) AS price FROM data",
        [{"price": "Rs. 123"}],
    )
    assert float(result[0]["price"]) == 123


def test_alias_preservation():
    from sandbox import sql

    row = dict(item="NOTEBOOK", price="Rs. 100")
    assert sql("SELECT lower(item), trim(price) FROM data", [row]) == [
        dict(item="notebook", price="Rs. 100")
    ]
    assert "item" not in sql("SELECT lower(price), price FROM data", [row])[0]


def test_each_field_is_matched_to_one_column():
    import json
    from clean import mapping

    cfg = json.load(open("domains/commerce/config.json", encoding="utf8"))
    fields = cfg["entities"]["products"]
    found = mapping(["Item Code", "Item Name", "Rate", "Type"], fields, cfg)
    assert [x["value"] for x in found.values()] == fields
    twice = mapping(["Product", "Product Name", "Notes"], fields, cfg)
    assert [x["value"] for x in twice.values()].count("product") == 1
    assert twice["Notes"]["value"] == ""
