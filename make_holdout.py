"""One-time evaluation inputs. No dependency on application code or predictions."""

import random, json, csv, hashlib, secrets
from pathlib import Path
from datetime import date, timedelta

out = Path("samples/holdout-v2")


def generate():
    out.mkdir(exist_ok=False)
    seed = secrets.randbits(64)
    rnd = random.Random(seed)
    cohorts = {
        "products": (
            "commerce",
            ["sku", "product", "category", "price"],
            ["SKU", "Item Name", "Type", "Cost"],
        ),
        "prices": (
            "commerce",
            ["sku", "supplier", "currency", "price"],
            ["Product ID", "Vendor", "Currency", "Unit Price"],
        ),
        "customers": (
            "crm",
            ["name", "email", "city", "phone"],
            ["Full Name", "Email", "Town", "Phone Number"],
        ),
        "orders": (
            "supply",
            ["order", "supplier", "quantity", "date", "status", "warehouse"],
            ["PO Number", "Vendor", "Qty", "Order Date", "Status", "Warehouse"],
        ),
    }
    categories = {
        "Pantry": (
            ["Oolong Tea", "Chilli Powder", "Rice Flour", "Flax Seeds"],
            70,
            240,
        ),
        "Computers": (
            ["Gaming Laptop", "Mini Desktop", "Studio Monitor", "Workstation"],
            34000,
            89000,
        ),
        "Audio": (["BT Speaker", "Earphones", "Stereo Receiver"], 1400, 7600),
        "Stationery": (["Ink Pen", "Notebook", "Binder"], 15, 130),
        "Mobile": (["Smartphone", "Flip Phone", "Handset"], 21000, 75000),
    }
    towns = [
        "Nagaur",
        "Nagpur",
        "Kota",
        "Kochi",
        "Pune",
        "Patna",
        "Patan",
        "Surat",
        "Surathkal",
        "Lucknow",
        "Bengaluru",
        "Jaipur",
    ]
    vendors = [
        "River Trading",
        "Beacon Supply",
        "North Retail",
        "Delta Industries",
        "Acorn Wholesale",
        "Oak Stores",
    ]
    products = list(categories)
    manifest = {"seed": seed, "files": {}}
    for entity, (domain, fields, headers) in cohorts.items():
        data = []
        labels = []
        for i in range(90):
            cat = products[i % 5]
            names, low, high = categories[cat]
            amount = rnd.randint(low, high)
            vendor = vendors[i % 6]
            j = i // 2
            city = towns[j % len(towns)]
            person = (
                [
                    "Kiran",
                    "Sana",
                    "Pooja",
                    "Ajay",
                    "Meera",
                    "Aditya",
                    "Priya",
                    "Farah",
                    "Devi",
                ][j % 9]
                + " "
                + ["Roy", "Patel", "Das", "Kapoor", "Seth"][j // 9]
            )
            iso = date(2025, 1, 1) + timedelta(days=i)
            row = {
                "products": [
                    f"IT-{i + 100}",
                    rnd.choice(
                        ["Orion", "Juniper", "Indigo", "Mango", "Crest", "East"]
                        if i % 4
                        else ["Amber"]
                    )[0:]
                    + " "
                    + rnd.choice(names),
                    cat,
                    str(amount),
                ],
                "prices": [f"Q-{i // 6}", vendor, "INR", str(amount)],
                "customers": [
                    person,
                    f"contact{i}@example.org",
                    city,
                    str(8100000000 + i),
                ],
                "orders": [
                    f"ORD-{i}",
                    vendor,
                    str(rnd.randint(20, 200)),
                    iso.isoformat(),
                    rnd.choice(["Open", "Dispatched", "Received"]),
                    rnd.choice(towns),
                ],
            }[entity]

            def change(field, dirty, fixable, kind):
                col = fields.index(field)
                assert dirty != row[col]
                labels.append(
                    dict(
                        row=i,
                        field=field,
                        fixable=fixable,
                        kind=kind,
                        target=row[col] if fixable else None,
                    )
                )
                row[col] = dirty

            if i % 3 != 0:
                choice = rnd.randrange(8)
                if entity in ("prices", "products"):
                    if choice < 3:
                        change(
                            "price",
                            [
                                "Rs " + str(amount) + "/-",
                                "₹" + format(amount, ","),
                                "INR " + str(amount),
                            ][choice],
                            True,
                            "currency",
                        )
                    elif choice == 3:
                        change("price", str(amount / 1000) + "k", True, "abbreviation")
                    elif choice == 4:
                        change("price", "-", False, "missing price")
                    elif choice == 5:
                        change("price", str(amount * 10), False, "extra zero")
                    elif choice == 6:
                        change("price", str(-amount), False, "invalid price")
                    elif entity == "products":
                        change(
                            "category",
                            cat[:-2] + cat[-1] + cat[-2],
                            True,
                            "category typo",
                        )
                    else:
                        change("supplier", "  " + vendor, True, "spacing")
                elif entity == "customers":
                    if choice < 2:
                        change("phone", row[3][:-1], False, "short phone")
                    elif choice == 2:
                        change("email", "NULL", False, "unknown email")
                    elif choice == 3:
                        change("city", "N/A", False, "missing city")
                    elif choice == 4:
                        change("name", " " + person, True, "spacing")
                    elif choice == 5:
                        change(
                            "email",
                            row[1].replace("example", "EXAMPLE"),
                            True,
                            "domain case",
                        )
                    elif choice == 6:
                        change(
                            "email", row[1].replace("@", ""), False, "ambiguous email"
                        )
                    else:
                        change("city", city.lower(), True, "city capitalization")
                else:
                    if choice < 2:
                        change("date", iso.strftime("%d/%m/%Y"), True, "Indian date")
                    elif choice == 2:
                        change("status", "-", False, "missing status")
                    elif choice == 3:
                        change("quantity", str(int(row[2]) * 1000) + " g", True, "mass")
                    elif choice == 4:
                        change(
                            "quantity",
                            str(int(row[2]) / 100) + " quintals",
                            True,
                            "mass",
                        )
                    elif choice == 5:
                        change("date", "31/02/2025", False, "impossible date")
                    elif choice == 6:
                        change("supplier", vendor + " ", True, "spacing")
                    else:
                        change("order", data[i - 1][0], False, "repeated identifier")
            data.append(row)
        with (out / (entity + ".csv")).open("w", newline="", encoding="utf8") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(headers)
            w.writerows(data)
        (out / (entity + ".json")).write_text(
            json.dumps(
                dict(mapping=dict(zip(headers, fields)), domain=domain, issues=labels),
                indent=2,
            )
        )
    for path in sorted(out.iterdir()):
        manifest["files"][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    generate()
