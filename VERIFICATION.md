# DataForge-AI verification

## Browser and API evidence

| Area | Evidence | Scope |
| --- | --- | --- |
| Run identifiers | browser/flow.spec.ts asserts four mappings and detects undefined URLs | Chrome, Next.js, local FastAPI and PostgreSQL |
| Approval and versions | The offline flow changed INR 3k to 3000, opened the product, downloaded CSV and rolled back | Separate test company |
| CRM | browser/controls.spec.ts downloaded the original and report, rejected then approved a merge, checked one customer and rolled back | Matching email |
| AI | A live run on browser/check.csv mapped all columns, suggested Samsung Galaxy S25 Ultra 512 GB, Mobile Accessories and Electronics, and reported a 3.33× median outlier | Suggestions were inspected. Only prices were approved. |
| Script preview | Generated Python returned three changes in Docker. The initial SQL cast failed. Another generated query omitted two aliases. After fixing single-source alias handling, the saved query passed in DuckDB. | Separate browser runs. No claim of a fresh one-shot success for both languages. |
| Limits | The final benchmark reached the minute limit, waited and resumed. | 11 real requests for the benchmark, 16 for browser checks, including two early mapping retries |
| Scale | The API test imports 1,000 affected rows. The UI renders 25 findings at once. | No browser performance benchmark |

The real count is 27 completed provider requests. Three fake calls in the early gateway tests also consumed local test markers. A reservation blocked by the final check cap did not reach the provider. The final-check cap was scoped to verification processes.

## Held-out results

| Approach | Mapping | Precision | Recall | Exact fixes |
| --- | ---: | ---: | ---: | ---: |
| Rules | 14/14 | 96/96 | 96/111 | 52/111 |
| Rules and Gemini | 14/14 | 111/111 | 111/111 | 67/111 |

Both sets contain 80 products, 80 customers and 80 orders. The final draw had 111 seeded errors. Missing values and unverifiable corrections count against exact fix accuracy. The AI-assisted route includes local synonyms and validation. These figures do not isolate model performance. No second free provider was available. See accuracy.json for each dataset and development.json for the separate development baseline.

## Remaining limits

- Free-tier account-specific limits were not independently visible. Routing limits were retained. Usage may vary by account and time.
- Personal-data filtering uses field types, matching patterns and known names. Ambiguous names in mislabeled text remain a risk. Use synthetic data.
- Restart recovery is tested with a simulated startup and mocked inference. No process was killed during a live provider request.
- Existing test companies and audit records remain in PostgreSQL. No volume reset or schema change was needed.
