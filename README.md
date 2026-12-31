# DataForge-AI

Automated Data Cleaning and Quality Remediation.

**Live site:** https://dataforge-ai-silk.vercel.app (use sample data only)

## Hosted version

The live site runs on Vercel: the Next.js website and the FastAPI backend are two services in one project (`vercel.json`), with a free Neon PostgreSQL database in Singapore. Each push to `main` deploys again. Settings such as `DATABASE_URL` and `GEMINI_API_KEY` live in the Vercel project, never in this repository. After adding a migration, run `vercel env run -e production -- .\.venv\Scripts\python.exe -m alembic upgrade head`.

Differences from the local version: uploads are limited to 4 MB, Python scripts are off because they need Docker (SQL works), and accounts and data are separate from your computer.

## Run it on your computer

Windows with Docker Desktop. Start Docker Desktop. Use PowerShell from this repository.

## First setup

```powershell
.\setup.ps1
docker pull python:3.13-alpine
.\start.ps1
```

Open [DataForge-AI](http://127.0.0.1:3000). Create a workspace with an email and a password of at least eight characters. Choose all three modules to use all examples. No AI credentials are needed for Rules only. On subsequent launches run just `.\start.ps1`. After changing the code run `.\restart.ps1`, which stops both servers, rebuilds the website and starts them again. The scripts use the installed Python, Node, npm and Docker CLI. Startup uses ports 3000, 8000 and 55432. The first build takes longer.

Startup prints the two process IDs. To stop a server, verify its ID and use `Stop-Process -Id <ID>`. For a virtual environment launcher with a child process, stop the uvicorn server PID printed in api.log as well. Use `docker compose stop` to stop PostgreSQL while preserving its volume. Rebuild with `npm.cmd run build` after UI edits while the frontend is stopped. For development run `npm.cmd run dev` and `.\.venv\Scripts\python.exe -m uvicorn main:app --reload` in separate terminals after migration.

## What is inside

- **Website** at `/` with sign-up, login and private invite links
- **Workspace** at `/workspace`: overview, import, review, Script Studio, business modules
- **Account**: team, activity log, AI monitor, plans, settings, password, sign out other devices
- **Design**: liquid glass, light and dark. Edge refraction appears in Chrome and Edge. Other browsers show frosted glass. Styles are in `app/style.css`.

## AI configuration

Edit local .env in a text editor. Keep DB_PASSWORD unchanged and never share or commit credentials. Use free accounts only. Set the appropriate API keys and set GROQ_FREE_TIER or GEMINI_FREE_TIER to 1 only after confirming the account has no paid billing. OpenRouter is restricted to openrouter/free. The application cannot inspect your billing agreement. [Google pricing](https://ai.google.dev/gemini-api/docs/pricing) lists gemini-3.5-flash-lite with a free tier. Model availability depends on account and region. Update the allowed models in gateway.py only after checking pricing. Restart the backend after editing .env.

```powershell
.\.venv\Scripts\python.exe gateway.py
```

The diagnostic lists available models and sends one small completion per configured provider. It is separate from the in-app usage dashboard. Fast defaults to the smaller Groq model. Balanced prefers the larger one for reviews. High Accuracy prefers another provider for important decisions. With only one provider it requests an independent second pass labeled same-provider review. See routing.json for limits and preferences. The free account limits are project-specific. Check [Google AI Studio](https://aistudio.google.com/rate-limit) before changing routing.json. Successful batches are cached by company. The worker executes queued database jobs in the API process. Startup recovers queued jobs from the last durable step. A short-term request limit waits automatically. A paused run can be resumed after the provider recovers. Estimates are rough and exclude retries.

## Verification and demonstration

```powershell
.\check-setup.ps1
.\verify.ps1
.\.venv\Scripts\python.exe smoke.py
.\.venv\Scripts\python.exe samples.py
.\.venv\Scripts\python.exe accuracy.py
.\check-browser.ps1
```

Verification runs offline tests with SQLite and fake provider responses, applies PostgreSQL migrations, checks the unauthenticated API and checks TypeScript. Smoke requires both servers and creates a disposable isolated company with a random login. Its imported records are rolled back. The account and audit trail remain in the local database. For the real comparison run `.\.venv\Scripts\python.exe accuracy.py --final --live` with a confirmed free Gemini account. A configured second provider enables the additional comparison. This consumes quota. The single-provider benchmark pins one provider. Multi-provider uses High Accuracy.

[View the benchmark output](accuracy.json). Mapping accuracy measures correct source-to-target assignments. Precision and recall compare unique flagged cells against the answer key. Fix accuracy counts exact proposed replacements over all seeded errors, including abstentions. The benchmark has disjoint development and final draws with 80 products, 80 customers and 80 orders each. Each file has its own keyed bad cells and a clean reference CSV. The final set is synthetic. The answer key is read after prediction. An exact replacement counts as correct only at the expected row and canonical field. A cell with two findings is counted once. Metrics are pooled across files. Running without --final writes development.json. Automated browser testing requires Chrome and a running app. It uses a temporary database and simulated AI answers, so your own data and AI quota are not touched. It does not establish real-world model performance. Negative prices and missing values deliberately require review.

See [the five-minute demo](DEMO.md) and [architecture](ARCHITECTURE.md).

## Scope and limitations

- Local college demonstration. One owner plus invited members per company, local HTTP cookies, no emails and so no password reset. Invite links work once, for 7 days. Prices are planned amounts and no payment is taken. Do not expose the local servers publicly.
- Source files are preserved in PostgreSQL. Completeness measures populated cells before validation. After mapping, quality measures cells without findings. Apply imports the entire mapped dataset including unchanged unresolved cells. Review before using the records. CSV exports prefix potentially active spreadsheet formulas with an apostrophe.
- File limits are 10 MB and 100 columns. Excel uses the first sheet. Data is processed in memory. Plan limits count uploaded source rows plus manual additions. Large jobs have not been load-tested. Rollback removes an import unless its records were subsequently edited.
- Duplicate suggestions use local email, name, phone and city evidence. Unit handling supports grams, kilograms, quintals and tonnes. Pieces retain their unit. Numeric sign policy, optional fields and identifier rules live in each domain config. Domain screens use shared record forms. Templates provide a cleaning and export flow only. New domains are discovered from domains/<name>/config.json and matching sample CSV files after restart.
- The SQL preview permits a restricted SELECT from data and runs with external access disabled. Python preview needs the local Alpine image and a working Docker engine. Both expect the same row order, row count and fields. Scripts cannot fill blank values. Every script diff requires individual approval.
- AI inputs are deliberately restricted. Unrecognized words can be masked, including in plain-language requests. AI quality, live quotas and billing status require independent verification with real keys. Do not use sensitive production data in this demo.


## Review and reporting

Use the review filters to inspect a column, type or decision. Pages show 25 issues. Approve group applies to eligible results across the filtered group. Financial changes, merges, anomaly checks and script edits stay individual. Download the JSON quality report from the run to inspect its history. Stock by warehouse is entered in kilograms. Received shipment totals are separate from on-hand stock. The inventory alert threshold is under 10 units. Dates use day-first parsing and ISO output.

Data masking is heuristic. Named personal columns and unknown values are withheld. Free text, addresses and mislabeled columns can still contain ambiguous names. Do not send confidential production data. Script generation depends on provider access and sandbox availability. Account quotas, API versions and response quality may vary. To restrict a controlled final run across processes set OMNI_FINAL_CAP to 30 before launching both processes. Local ignored .live-token-* markers count attempted calls conservatively, including failed requests.

## Replay the generated SQL without any AI calls

The saved regression fixture is the original generated SELECT, including the omitted aliases. The sandbox restores an omitted expression alias only for a single matching source column at its original position. Use the browser controls to approve proposed changes. Script generation can also be enabled separately on a rules-only run.

```powershell
$env:OMNI_REPLAY_SQL = "1"
.\node_modules\.bin\playwright.cmd test flow.spec.ts
Remove-Item Env:OMNI_REPLAY_SQL
```

See [verification notes and limitations](VERIFICATION.md) for the measured results.


## Latest regression and evaluation report

See [data-integrity checks, browser tests, and the independent 360-row evaluation](CHECKS.md). This supersedes the earlier benchmark for the current code. Open a run and choose **Print / Save as PDF** to view charts, approved changes and audit events. The original JSON download remains available.
