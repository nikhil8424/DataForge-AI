import csv, json, random
from pathlib import Path


def generate(folder="samples", n=50):
    path = Path(folder)
    path.mkdir(exist_ok=True)
    clean = [
        dict(
            sku=f"IN-{i:03}",
            product="Apple iPhone 17 Black 256GB",
            price="45000",
            category="Electronics",
        )
        for i in range(n)
    ]
    messy = [r.copy() for r in clean]
    key = []
    for i, r in enumerate(messy):
        for k, v in (
            {"product": "apple iphn 17 blk 256", "price": "INR 45k"}
            if i % 5 == 0
            else {"price": "-90"}
            if i % 7 == 0
            else {"category": ""}
            if i % 9 == 0
            else {}
        ).items():
            key.append([i, k, r[k]])
            r[k] = v
    for name, rows in [("clean", clean), ("products", messy)]:
        with open(path / (name + ".csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(
                list(clean[0])
                if name == "clean"
                else ["sku", "product name", "unit price", "category"]
            )
            w.writerows(r.values() for r in rows)
    (path / "key.json").write_text(
        json.dumps(
            dict(
                mapping=dict(
                    zip(["sku", "product name", "unit price", "category"], clean[0])
                ),
                issues=key,
            )
        )
    )
    (path / "customers.csv").write_text(
        "name,email,city\nAsha Rao,asha@example.org,Pune\nAsha R.,asha@example.org,Pune\n"
    )
    (path / "orders.csv").write_text(
        "order,supplier,quantity\nPO-102,Lotus Foods,2 quintals\n"
    )


if __name__ == "__main__":
    generate()
