# Five-minute DataForge-AI demonstration

**0:00–0:40 • Establish the baseline**

Open http://127.0.0.1:3000. Move the lens over the messy sheet, then choose Start free. Sign up with a fresh demo company and select all modules. The overview offers a sample file with mistakes already in it. To use your own example instead: Open Import data, E-commerce, Products. Select browser/check.csv. Choose Balanced if the note below the choice names an AI, such as “Checked by Claude, with your own account”. Settings shows which AI is ready. Use Rules only for the offline demonstration.

**0:40–1:20 • Inspect schema and privacy**

Show the original file download and the completeness measure. Explain how a filled cell can still be wrong. Ask for AI suggestions when enabled. Check that source fields correspond to SKU, product, price and category, then click Confirm and analyze. Explain that personal contact fields stay local and the duplicate agent receives similarities.

**1:20–2:15 • Review corrections**

Use the type and column filters to find prices. Show each old value and its suggested amount in rupees. Explain why an outlier can be valid even when the unit conversion is correct. Question the unusually large tea price before approving anything. Use a single approval only after checking the original. Reject a proposed change to demonstrate human control.

**2:15–3:10 • Inspect code and previews**

Open Script Studio below the findings. Request "Trim surrounding whitespace and normalize product capitalization". Choose SQL and generate. Inspect the output and test on a copy. Repeat with Python if Docker is available. For an offline preview use this SQL.

```sql
SELECT sku, product, price, lower(category) AS category FROM data
```

Show the affected row count. Approve one script change on an untouched cell. Keep other proposals pending. Scripts and ordinary findings targeting the same cell must not both be approved.

**3:10–4:05 • Trace changes**

Apply the selected changes, download the quality report and CSV, and open E-commerce → products. Search by SKU. Return to Runs, open the run, confirm rollback and verify that imported products disappeared. Show the historical download. Avoid manually editing these products before rollback.

**4:05–5:00 • Evaluate the work**

Use samples/customers.csv for the duplicate comparison and samples/orders.csv for quintal conversion. Open the monitor and identify actual usage or an empty state. Open accuracy.json for the held-out metrics. Explain why a model can identify an issue without knowing the correct value, and why exact fix accuracy includes abstentions. Do not claim an AI result when the comparison reports incomplete.
