"""Deterministic independent cohorts. All email addresses are reserved examples."""

from pathlib import Path
import csv, random, json
from datetime import date, timedelta

brands = "Sony Dell Philips Logitech Lenovo Asus JBL Canon Nikon Acer Panasonic Epson Bosch Whirlpool Bajaj Havells".split()
cities = "Pune Jaipur Ahmedabad Kochi Lucknow Surat Nagpur Indore Patna Mysuru Chandigarh Nashik Ranchi Agra".split()
first = (
    "Riya Abhay Aman Priya Kiran Suhani Nitin Jay Tara Vivek Anil Kavya Om Neha".split()
)
last = "Rao Verma Gupta Patil Jain Kapoor Das Shah Iyer Ghosh".split()
categories = [
    "Electronics",
    "Home Appliances",
    "Office Supplies",
    "Kitchenware",
    "Accessories",
    "Photography",
    "Audio",
]


def generate(split="development"):
    rng = random.Random({"development": 367, "final": 91823}[split])
    base = Path("samples") / split
    base.mkdir(parents=True, exist_ok=True)
    for entity, domain, fields, headers in [
        (
            "products",
            "commerce",
            "sku product price category",
            ["Product ID", "Item Name", "Selling Price", "Product Type"],
        ),
        (
            "customers",
            "crm",
            "name email city phone",
            ["Full Name", "Email Address", "Town", "Mobile Number"],
        ),
        (
            "orders",
            "supply",
            "order supplier quantity date status warehouse",
            ["PO Number", "Vendor", "Qty", "Order Date", "Status", "Warehouse"],
        ),
    ]:
        fields = fields.split()
        rows = []
        clean = []
        key = []
        for i in range(80):
            city = rng.choice(cities)
            if entity == "products":
                row = [
                    f"SKU-{i + 10}",
                    rng.choice(brands)
                    + " "
                    + rng.choice(
                        ["Monitor", "Charger", "Speaker", "Adapter", "Printer", "Fan"]
                    )
                    + " "
                    + str(1 + i % 9),
                    str(rng.randrange(1200, 6400, 100)),
                    rng.choice(categories),
                ]
            elif entity == "customers":
                row = [
                    first[i % len(first)] + " " + last[i // len(first)],
                    f"contact{i}@example.org",
                    city,
                    str(7000000100 + i),
                ]
            else:
                row = [
                    f"PO-{4200 + i}",
                    rng.choice(brands) + " Trading",
                    str(rng.randint(20, 90)),
                    str(date(2025, 1, 1) + timedelta(days=i)),
                    rng.choice(["Received", "Open", "In transit"]),
                    city,
                ]
            clean.append(row.copy())

            def corrupt(j, dirty):
                if dirty != row[j]:
                    key.append([i, fields[j], row[j]])
                    row[j] = dirty

            if rng.random() < 0.5:
                k = rng.randrange(6)
                if entity == "products":
                    if k == 0:
                        corrupt(2, "Rs. " + row[2])
                    elif k == 1:
                        corrupt(2, str(int(row[2]) / 1000) + "k")
                    elif k == 2:
                        corrupt(3, row[3][:2] + row[3][3:])
                    elif k == 3:
                        corrupt(1, row[1].upper())
                    elif k == 4:
                        corrupt(2, "-" + row[2])
                    else:
                        corrupt(3, "NULL")
                if entity == "customers":
                    if k == 0:
                        corrupt(1, row[1].replace("@", ""))
                    elif k == 1:
                        corrupt(3, row[3][:-2])
                    elif k == 2:
                        corrupt(2, row[2].lower())
                    elif k == 3:
                        corrupt(1, row[1].upper())
                    elif k == 4:
                        corrupt(0, " " + row[0])
                    else:
                        corrupt(2, "N/A")
                if entity == "orders":
                    if k == 0:
                        corrupt(2, str(int(row[2]) * 1000) + " g")
                    elif k == 1:
                        corrupt(2, str(int(row[2]) / 100) + " quintals")
                    elif k == 2:
                        corrupt(3, date.fromisoformat(row[3]).strftime("%d/%m/%Y"))
                    elif k == 3:
                        corrupt(4, "-")
                    elif k == 4:
                        corrupt(1, row[1].lower())
                    elif i:
                        corrupt(0, rows[i - 1][0])
            rows.append(row)
        for suffix, data, cols in [("", rows, headers), ("-clean", clean, fields)]:
            with (base / (entity + suffix + ".csv")).open(
                "w", newline="", encoding="utf8"
            ) as f:
                w = csv.writer(f)
                w.writerow(cols)
                w.writerows(data)
        (base / (entity + ".json")).write_text(
            json.dumps(
                dict(domain=domain, mapping=dict(zip(headers, fields)), issues=key),
                indent=2,
            )
        )


if __name__ == "__main__":
    for split in ["development", "final"]:
        generate(split)
