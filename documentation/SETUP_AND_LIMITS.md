# Setup details, testing and limits

The short version is in the [README](../README.md). This page holds the finer details. Run every command from the project's main folder.

## Windows app

`DataForge-AI.exe` is the same app packed into one file of 78 MB. It needs 64-bit Windows 10 or 11. It opens in its own window through Microsoft Edge, which is part of Windows, or through Chrome. Without either it uses your normal browser.

| Topic | What to know |
|---|---|
| Starting | The file unpacks itself every time, so a start takes 5 to 10 seconds. A slower or busy computer needs longer. |
| Your data | Everything is in `%LOCALAPPDATA%\DataForge-AI`. Paste that into the address bar of File Explorer to open it. |
| Backup | Close the app and copy `data.db` from that folder. |
| Start again from zero | Close the app and delete that folder. This deletes all workspaces on this computer. |
| Settings | Keys and options are in the `.env` file in the same folder. Restart the app after a change. |
| Signing in | Automatic while the computer has one account. With two or more, each person uses a password. Anyone who uses your Windows account can open the app. |
| Team invites | A link opens on this computer only, because the app cannot be reached from another one. |
| Scripts | SQL only. Python scripts need Docker and the developer version. |
| Closing during AI work | The AI program is stopped at once. The file goes on by itself at the next start, and the step that was cut off is asked again. |
| Ending it by force | Your data is safe. About 130 MB of unpacked files can stay behind in `%TEMP%`, in a folder named `_MEI` and a number. Delete it while the app is closed. |
| Problems | The reason for a failed start is in `app.log` in the same folder. |

**The Windows warning.** "Windows protected your PC" can appear for a downloaded program that is not signed. Choose **More info**, then **Run anyway**. The browser may ask before that, so choose **Keep**. A file signed with a paid certificate gets this warning less often. Some virus scanners also distrust files that unpack themselves.

**Make the file.** `.\build-exe.ps1` needs Python and Node.js, but not Docker. Close the running website first. It takes a few minutes and writes `dist\DataForge-AI.exe`, and `dist\LICENSES.txt` with the licences of the open-source parts inside. The file has no keys and no data in it, so it can be copied to another computer.

**Publish a new version.** Create a release on GitHub and add both files from the `dist` folder. The download buttons on the website and in the README always open the newest release, so keep the name `DataForge-AI.exe`.

## Your own Claude or ChatGPT

This works only when DataForge-AI runs on your own computer. The steps to turn it on are in the [README](../README.md#turn-on-ai).

**Your data and your login**

- For each AI step the app starts Claude Code or Codex in an empty temporary folder, hands it the masked data and reads the answer. The folder is then deleted.
- The program uses the login you already made. DataForge-AI never reads, copies or stores it.
- The AI gets no tools for opening files or running commands, so text inside a spreadsheet cannot make it do that.
- Your personal Claude settings and notes are not used. Codex can still see a personal AGENTS.md file, so it is told to ignore it.

**Which AI is used.** Choose in Settings:

| Choice | What it does |
|---|---|
| Automatic | Tries Claude first, then ChatGPT, then a free web key. |
| Only Claude or Only ChatGPT | Never sends your data to another AI. If it is not available, the file pauses and shows why. |
| Only free web keys | Never touches your own plan. |

In High Accuracy the second check goes to the other program when both are ready.

**What it costs.** Each file uses part of your plan's normal limit. If the program is signed in with an API key, every call is charged to that key. Settings tells you which one it is.

**Optional settings in .env.** Restart after changing them.

| Setting | Meaning |
|---|---|
| OMNI_LOCAL_AI=0 | Switches this off. Do this if other people use your copy, because their files would use your plan. |
| CLAUDE_MODEL | Another Claude model. Normally Haiku for Fast and Sonnet for the rest. |
| CODEX_MODEL | Another ChatGPT model. Normally Codex chooses. |

**If you offer this app to other people.** The simple case is you, with your own account, on your own computer. For other people, read the rules first:

- Anthropic lets a product run the unmodified Claude Code if each person signs in with their own account and you accept its commercial terms. The [same page](https://code.claude.com/docs/en/legal-and-compliance) also says developers should use API keys and may not send requests through people's Claude plans. It does not say which rule covers an app like this, so ask Anthropic first.
- OpenAI has an official way for open-source apps on a person's own computer to use their ChatGPT plan, called [Sign in with ChatGPT](https://developers.openai.com/siwc/quickstart). It does not need Codex. It is a preview and is not built here. A hosted website has to apply first.

## AI configuration

This part is about the free web keys. Edit local .env in a text editor. Keep DB_PASSWORD unchanged and never share or commit credentials. Use free accounts only. Set the appropriate API keys and set GROQ_FREE_TIER or GEMINI_FREE_TIER to 1 only after confirming the account has no paid billing. OpenRouter is restricted to openrouter/free. The application cannot inspect your billing agreement. [Google pricing](https://ai.google.dev/gemini-api/docs/pricing) lists gemini-3.5-flash-lite with a free tier. Model availability depends on account and region. Update the allowed models in gateway.py only after checking pricing. Restart the backend after editing .env.

```powershell
.\.venv\Scripts\python.exe gateway.py
```

The diagnostic lists available models and sends one small completion per configured provider. For Claude and ChatGPT it only shows the sign-in and sends nothing. It is separate from the in-app usage dashboard. Fast defaults to the smaller Groq model. Balanced prefers the larger one for reviews. High Accuracy prefers another provider for important decisions. With only one provider it requests an independent second pass labeled same-provider review. See routing.json for limits and preferences. The free account limits are project-specific. Check [Google AI Studio](https://aistudio.google.com/rate-limit) before changing routing.json. Successful batches are cached by company. The worker executes queued database jobs in the API process. Startup recovers queued jobs from the last durable step. A short-term request limit waits automatically. A paused run can be resumed after the provider recovers. Estimates are rough and exclude retries.

## Verification and demonstration

```powershell
.\check-setup.ps1
.\verify.ps1
.\.venv\Scripts\python.exe smoke.py
.\.venv\Scripts\python.exe samples.py
.\.venv\Scripts\python.exe accuracy.py
.\check-browser.ps1
```

Verification runs offline tests with SQLite and fake provider responses, applies PostgreSQL migrations, checks the unauthenticated API and checks TypeScript. Smoke requires both servers and creates a disposable isolated company with a random login. Its imported records are rolled back. The account and audit trail remain in the local database. For the real comparison run `.\.venv\Scripts\python.exe accuracy.py --final --live` with a confirmed free Gemini account. A configured second provider enables the additional comparison. This consumes quota. It compares the free web AIs only and never uses your Claude or ChatGPT plan. The single-provider benchmark pins one provider. Multi-provider uses High Accuracy.

[View the benchmark output](../accuracy.json). Mapping accuracy measures correct source-to-target assignments. Precision and recall compare unique flagged cells against the answer key. Fix accuracy counts exact proposed replacements over all seeded errors, including abstentions. The benchmark has disjoint development and final draws with 80 products, 80 customers and 80 orders each. Each file has its own keyed bad cells and a clean reference CSV. The final set is synthetic. The answer key is read after prediction. An exact replacement counts as correct only at the expected row and canonical field. A cell with two findings is counted once. Metrics are pooled across files. Running without --final writes development.json. Automated browser testing requires Chrome and a running app. It uses a temporary database and simulated AI answers, so your own data and AI quota are not touched. It does not establish real-world model performance. Negative prices and missing values deliberately require review.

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
