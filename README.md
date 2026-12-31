# OmniData AI

A local Windows demo of Automated Data Cleaning and Quality Remediation. Start Docker Desktop. Use PowerShell from this repository.

## First setup

```powershell
.\setup.ps1
docker pull python:3.13-alpine
.\start.ps1
```

Open [OmniData AI](http://127.0.0.1:3000). Create a workspace with an email and a password of at least eight characters. Choose all three modules to use all examples. No AI credentials are needed for Rules only. On subsequent launches run just `.\start.ps1`. The scripts use the installed Python, Node, npm and Docker CLI. Startup uses ports 3000, 8000 and 55432. The first build takes longer.

Startup prints the two process IDs. To stop a server, verify its ID and use `Stop-Process -Id <ID>`. For a virtual environment launcher with a child process, stop the uvicorn server PID printed in api.log as well. Use `docker compose stop` to stop PostgreSQL while preserving its volume. Rebuild with `npm.cmd run build` after UI edits while the frontend is stopped. For development run `npm.cmd run dev` and `.\.venv\Scripts\python.exe -m uvicorn main:app --reload` in separate terminals after migration.

## AI configuration

Edit local .env in a text editor. Keep DB_PASSWORD unchanged and never share or commit credentials. Use free accounts only. Set the appropriate API keys and set GROQ_FREE_TIER or GEMINI_FREE_TIER to 1 only after confirming the account has no paid billing. OpenRouter is restricted to openrouter/free. The application cannot inspect your billing agreement. [Google pricing](https://ai.google.dev/gemini-api/docs/pricing) lists gemini-3.5-flash-lite with a free tier. Model availability depends on account and region. Update the allowed models in gateway.py only after checking pricing. Restart the backend after editing .env.

```powershell
.\.venv\Scripts\python.exe gateway.py
```

The diagnostic lists available models and sends one small completion per configured provider. It is separate from the in-app usage dashboard. Fast defaults to the smaller Groq model. Balanced prefers the larger one for reviews. High Accuracy requires another provider for important decisions. See routing.json for limits and preferences. A paused run can resume after configuration or quota recovery. Successful batches are cached by company. The worker executes queued database jobs in the API process. If it stops mid-job, reopen the run and select Resume. Estimates are rough and exclude retries.

## Verification and demonstration

```powershell
.\check-setup.ps1
.\verify.ps1
.\.venv\Scripts\python.exe smoke.py
.\.venv\Scripts\python.exe samples.py
.\.venv\Scripts\python.exe accuracy.py
```

Verification runs offline tests with SQLite and fake provider responses, applies PostgreSQL migrations, checks the unauthenticated API and checks TypeScript. Smoke requires both servers and creates a disposable isolated company with a random login. Its imported records are rolled back. The account and audit trail remain in the local database. For the real comparison run `.\.venv\Scripts\python.exe accuracy.py --live` with at least two verified free providers. This consumes quota. The single-provider benchmark pins one provider. Multi-provider uses High Accuracy.

[View the benchmark output](accuracy.json). Mapping accuracy measures correct source-to-target assignments. Precision and recall compare unique flagged cells against the answer key. Fix accuracy counts exact proposed replacements over all seeded errors, including abstentions. The 50-row product fixture is a small deterministic regression sample. It does not establish real-world model performance. Negative prices and missing values deliberately require review.

See [the five-minute demo](DEMO.md) and [architecture](ARCHITECTURE.md).

## Scope and limitations

- Local college demonstration. One owner per company, local HTTP cookies, no password reset or invitation system. Do not expose these servers publicly.
- Source files are preserved in PostgreSQL. The first quality score measures nonblank cells. After mapping, quality measures cells without findings. Apply imports the entire mapped dataset including unchanged unresolved cells. Review before using the records. CSV exports prefix potentially active spreadsheet formulas with an apostrophe.
- File limits are 10 MB and 100 columns. Excel uses the first sheet. Data is processed in memory. Plan limits count uploaded source rows plus manual additions. Large jobs have not been load-tested. Rollback removes an import unless its records were subsequently edited.
- Duplicate suggestions use matching email and local name similarity. Unit handling covers kg and quintals. Domain screens use shared record forms. Templates provide a cleaning and export flow only. New domains are discovered from domains/<name>/config.json and matching sample CSV files after restart.
- The SQL preview permits a restricted SELECT from data and runs with external access disabled. Python preview needs the local Alpine image and a working Docker engine. Both expect the same row order, row count and fields. Scripts cannot fill blank values. Every script diff requires individual approval.
- AI inputs are deliberately restricted. Unrecognized words can be masked, including in plain-language requests. AI quality, live quotas and billing status require independent verification with real keys. Do not use sensitive production data in this demo.
