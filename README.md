# DataForge-AI

**Messy data in. Trusted data out.**

DataForge-AI finds mistakes in business spreadsheets, suggests a fix for each one with a reason, and changes nothing until a person approves. The clean rows then open in working product, customer and order screens.

**[Open the live site](https://dataforge-ai-silk.vercel.app)** (please use sample data only) or **[download the Windows app](https://github.com/nikhil8424/DataForge-AI/releases/latest/download/DataForge-AI.exe)**

![DataForge-AI home page](documentation/images/home.png)

A college GenAI project on *Automated Data Cleaning and Quality Remediation*.

## How it works

1. **Upload** a CSV or Excel file. The original is kept untouched.
2. **Match the columns.** "Rate" becomes price, "Town" becomes city.
3. **Review the fixes.** See the old value, the new value and the reason. Approve or reject.
4. **Use the clean data** in the app, or download it as CSV. Any import can be undone.

| Review fixes | See the results |
|---|---|
| ![Review screen](documentation/images/review.png) | ![Overview screen](documentation/images/overview.png) |

## Features

- **Finds** wrong prices, units, dates, spellings, emails, phone numbers, missing values and possible duplicates
- **Understands Indian formats** such as `INR 45k`, `1.5 lakh` and quintals
- **AI with limits:** emails, phone numbers and customer names are masked before AI is used, and AI can only suggest
- **Your own Claude or ChatGPT:** on your own computer it can use the Claude Code or Codex program you already have, with your own account
- **Windows app:** one file that runs the whole app on your computer, with nothing else to install
- **Script Studio:** clean a whole file with SQL or Python, tested on a copy first
- **Business modules:** E-commerce, CRM and Supply chain
- **Teams:** invite links, owner and member roles, and an activity log
- **Quality report** to print, save as PDF or download

## Built with

| Part | Technology |
|---|---|
| Website | Next.js, React, TypeScript, Tailwind CSS, Recharts |
| Backend | Python, FastAPI, SQLAlchemy, Alembic |
| Data cleaning | Pandas, RapidFuzz, DuckDB |
| AI | LangGraph agents with your own Claude or ChatGPT, or Google Gemini (Groq and OpenRouter optional) |
| Database | PostgreSQL, or one SQLite file in the Windows app |
| Hosting | Vercel and Neon |

## Run it on your computer

There are two ways. Both keep your data on your computer.

### As a Windows app

**[Download DataForge-AI.exe](https://github.com/nikhil8424/DataForge-AI/releases/latest/download/DataForge-AI.exe)** (78 MB). It is one file for Windows 10 and 11. It needs no Docker, Python or Node.js. Double-click it and the app opens in its own window after 5 to 10 seconds. Close the window to stop it.

- **The first time**, you may see a warning, because the file is not signed. In the browser choose **Keep**. When Windows says "Windows protected your PC", choose **More info**, then **Run anyway**.
- **Your data** stays in the folder `%LOCALAPPDATA%\DataForge-AI`. While there is one account on the computer, you are signed in automatically.
- **Scripts:** SQL works. Python scripts need Docker, so they only run in the developer version.

To make the file yourself, install Python and Node.js and run this from the project folder. It takes a few minutes, and the file appears in the `dist` folder.

```powershell
.\build-exe.ps1
```

### As a developer

You need Windows, [Docker Desktop](https://www.docker.com/products/docker-desktop/), Python and Node.js. Start Docker Desktop, then run this in PowerShell from the project folder:

```powershell
.\setup.ps1
docker pull python:3.13-alpine
.\start.ps1
```

Open http://127.0.0.1:3000 and create a workspace. Next time, only `.\start.ps1` is needed. After changing the code, use `.\restart.ps1`.

### Turn on AI

"Rules only" mode works without any of this. To use AI, pick one.

**Use your own Claude or ChatGPT.** No key is needed. Install the program for your account, then sign in once from a terminal:

| Your account | Program | Sign in with |
|---|---|---|
| Claude Pro or higher | [Claude Code](https://code.claude.com/docs/en/setup) | `claude auth login` |
| ChatGPT Plus or higher | [Codex](https://learn.chatgpt.com/docs/codex/cli) | `codex login` |

DataForge-AI finds the program by itself. **Settings** shows if it is ready and lets you choose which AI is used. Each file uses a little of your plan. The chat website or chat app alone is not enough.

<img src="documentation/images/own-ai.png" alt="Your own Claude or ChatGPT in Settings" width="480">

**Use a free key.** Add a free Gemini key to the `.env` file, set `GEMINI_FREE_TIER=1`, and restart. In the Windows app this file is in the data folder. Never commit `.env`.

## Test it

```powershell
.\verify.ps1          # backend tests and type checks
.\check-browser.ps1   # full browser tests, with the app running
```

The browser tests use a temporary database and simulated AI, so they do not touch your data or AI limit.

## Results

The built-in rules, without AI, were tested once on 360 made-up rows with 240 planted mistakes.

| Measure | Result |
|---|---|
| Mistakes found | 221 of 240 (92%) |
| Fixable mistakes given the right fix | 130 of 138 (94%) |
| Wrong fixes suggested | 0 of 130 |
| Correct values flagged by mistake | 30 |

This is synthetic data, so real files may give different results. The [full report](documentation/CHECKS.md) explains the method.

## Hosting

`vercel.json` runs the website and the backend as two services in one Vercel project. Every push to `main` updates the live site. Keys and the database address are stored in Vercel, not in this repository.

After adding a database migration, run:

```powershell
npx vercel env run -e production -- .\.venv\Scripts\python.exe -m alembic upgrade head
```

The live site differs from the local version in four ways: uploads are limited to 4 MB instead of 10 MB, Python scripts are off because they need Docker (SQL works), your own Claude or ChatGPT cannot be used because a website cannot start programs on your computer, and its accounts and data are separate.

## Project layout

| Path | What is inside |
|---|---|
| `app/` | Website and workspace screens |
| `main.py`, `account.py` | Backend API |
| `clean.py`, `rules.py` | Finding and fixing mistakes |
| `engine.py`, `gateway.py`, `jobs.py` | AI agents, providers and background work |
| `local_ai.py` | Uses your own Claude or ChatGPT on this computer |
| `sandbox.py` | Safe script runs |
| `desktop.py`, `windows/`, `build-exe.ps1` | The Windows app |
| `domains/` | Settings for each business area |
| `migrations/` | Database changes |
| `samples/`, `public/` | Sample files |
| `browser/`, `test_*.py` | Tests |
| `documentation/` | All other documents |

## Documentation

- [Five-minute demo](documentation/DEMO.md)
- [Architecture](documentation/ARCHITECTURE.md)
- [Setup details, testing and limits](documentation/SETUP_AND_LIMITS.md)
- [Checks and accuracy report](documentation/CHECKS.md)
- [Earlier verification notes](documentation/VERIFICATION.md)
- [Original project brief](documentation/SPEC.md), [development plan](documentation/PLAN.md) and [rules for coding assistants](documentation/AGENTS.md)

## Good to know

- This is a demo. Prices on the site are planned amounts and no payment is taken.
- There are no emails, so a forgotten password cannot be reset.
- Masking can miss personal details in unusual columns. Do not upload confidential data.
