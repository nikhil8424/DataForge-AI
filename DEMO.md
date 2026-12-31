# Five-minute walkthrough

**0:00–0:40** Create a company with all modules checked. Show the empty overview. Open Import data, choose E-commerce and Products, then upload samples/products.csv in Rules only mode.

**0:40–1:20** Inspect the original and completeness score. Show the mapping of unit price to price. Confirm and analyze. Point out product abbreviations, missing categories, negative prices and INR notation. With verified free providers, optionally repeat in Balanced mode and select Suggest with AI before confirming.

**1:20–2:15** Approve a conversion from INR 45k to 45000. Reject an unsupported correction or leave it pending. Show how high-confidence bulk approval excludes financial changes. For an interactive script preview use this SQL in Script Studio.

```sql
SELECT sku, product, price, lower(category) AS category FROM data
```

Test on a copy. Inspect a script difference in the findings and approve one. Blank categories require manual review.

**2:15–3:05** Apply approved fixes. Download the CSV, open E-commerce and search Products for IN-000. Inspect details. Return to Runs and roll back before making manual record edits. The audit history retains the version.

**3:05–4:00** Import samples/customers.csv into CRM Customers. Approve the email match to merge the duplicate. For Supply chain Orders use samples/orders.csv and review the conversion of 2 quintals to 200 kg. Open a template and download its sample.

**4:00–5:00** Show Plans and the demo limit change. Review AI monitor. With no keys the monitor should be empty. Explain the measured outcomes in accuracy.json, including unresolved issues and any skipped model runs.
