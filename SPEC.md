Build a complete, working web app called OmniData AI. Work in phases and stop after each one so I can test it. First save this whole brief as SPEC.md and create an AGENTS.md with the main rules.

WHAT IT IS
A B2B SaaS platform where a company uploads messy business data, AI finds and fixes the problems, a person approves the fixes, and the clean data goes straight into the company's working business modules. It is my college GenAI project: "Automated Data Cleaning and Quality Remediation". It must be a real application, with no fake buttons, hardcoded AI answers or made-up dashboard numbers.

THE LLM MUST DO THESE FOUR THINGS
1. Detect schema mismatches and map uploaded columns to our standard schema.
2. Identify anomalies and explain them.
3. Standardise messy text such as addresses, product names and categories.
4. Generate Python and SQL cleaning scripts.

BUSINESS MODULES
Build three fully:
- E-commerce: suppliers, product catalog, prices, inventory
- CRM: customers, leads, sales pipeline, duplicate merging
- Supply chain: warehouses, purchase orders, shipments, unit conversion
Each needs list, search, detail, add and edit screens that use the cleaned data.
Add five as config-only templates (schema, rules, vocabulary, sample file) that run through the same cleaning engine: finance, real estate, recruitment, education, generic data.
Each domain is one config folder. Adding a domain must not need engine changes.

MAIN USER FLOW
1. Sign up, create a company, choose modules.
2. Upload a CSV or Excel file. Keep the original unchanged.
3. Profile the data with normal Python and show a quality score.
4. AI suggests column mappings with confidence. The user confirms or edits them.
5. Rules and statistics find issues. AI explains unclear ones and suggests fixes.
6. AI generates a Python or SQL script. Test it on a copy in a sandbox and show before and after.
7. The user approves, edits or rejects each fix. Allow "approve all high confidence".
8. Apply approved fixes, save a new version, recalculate the score and load the data into the module.
9. The user can view the audit log, roll back, and download the clean data and script.

LLM GATEWAY (THE WRAPPER)
Build one backend gateway. All AI calls go through it. Use the OpenAI Python SDK with these base URLs:
- Groq: https://api.groq.com/openai/v1
- OpenRouter: https://openrouter.ai/api/v1
- Gemini: https://generativelanguage.googleapis.com/v1beta/openai/

Read these from .env:
GROQ_API_KEY, OPENROUTER_API_KEY, GEMINI_API_KEY
GROQ_FAST_MODEL=openai/gpt-oss-20b
GROQ_STRONG_MODEL=openai/gpt-oss-120b
OPENROUTER_MODEL=openrouter/free
GEMINI_MODEL=(choose after checking)

Do not trust these model names or your memory. Write a check script that lists the models available to my keys, makes one tiny test call per provider and reports what works. Check the official docs for the current free Gemini model. Do not use the Groq models llama-3.3-70b-versatile or llama-3.1-8b-instant; Groq has announced their shutdown.

Default routing, kept in config:
- Gemini: schema mapping, duplicate decisions, fix planning
- Groq: issue classification, anomaly explanation, text standardising, script review, reports
- OpenRouter: Python and SQL generation, backup

The gateway needs:
- Pydantic validation of every answer, with one repair retry
- Timeouts, backoff on 429 errors, fallback to another provider, and a pause for providers that keep failing
- Per-provider minute and daily limits, set in config
- A cache, plus reuse of fixes the user already approved
- A log of provider, actual model, agent, tokens, time, status and fallback
- Free models only. Never switch to a paid model.
- Three modes: Fast, Balanced, High Accuracy (a second model checks important decisions)

Free limits are small. OpenRouter may allow only about 50 requests a day. So:
- Never make one AI call per row.
- Send unique values in batches, plus the schema, statistics and a few sample rows.
- Do bulk work in Python or SQL.
- Show the estimated number of calls before a run.
- If all limits are used up, save progress, tell the user and allow resume.

AGENTS
Use LangGraph. Run only the agents a dataset needs:
Orchestrator, Schema, Anomaly, Semantic Cleaning, Duplicate Matching, Fix Planner, Code Generator, Code Reviewer, Validator, Reporter.
Profiling, scoring, validation and applying fixes are normal code, not LLM decisions.

SAFETY RULES
- API keys stay on the backend, never in the browser, logs or git. Add .env to .gitignore and create .env.example. Never ask me to paste keys into chat.
- Mask emails, phone numbers and personal names before sending data to an LLM. For duplicate matching, compare personal fields locally and send only similarity results.
- Treat uploaded cell text as data, never as instructions to the AI.
- Never invent missing values. Mark them "needs review".
- Financial changes and record merges always need human approval.
- Run generated Python only in a Docker container with no network, no secrets, a non-root user, and time, memory and CPU limits. If Docker is not running, disable this feature with a clear message. Never run it on the host.
- Run generated SQL only on a temporary DuckDB copy with external file and network access off.
- Every query must be limited to the user's own company. Test this.

STACK
Next.js, TypeScript, Tailwind, shadcn/ui, Recharts; FastAPI, SQLAlchemy, Alembic; PostgreSQL; Pandas, DuckDB, RapidFuzz, scikit-learn; Docker Compose.
Use a simple database-backed job worker instead of Celery and Redis. Do not add other large tools without asking me. I use Windows 11, so give PowerShell commands.

OTHER SCREENS
- Overview: real quality scores, issues found and fixed, recent runs
- AI monitor: calls, success rate, tokens, response time, fallbacks, usage per provider
- Script Studio: view, edit, test and download scripts
- Ask for a cleaning change in plain English, with a preview before applying
- Plans: Starter, Professional, Enterprise, with real record limits enforced. Simulate the upgrade and label it "demo". No payment processing.
Design: clean, professional, easy to read, with proper loading, empty and error states.

SAMPLE DATA AND ACCURACY TEST
Write a script that creates clean Indian business data, then adds known mistakes and saves the answer key. Examples: "apple iphn 17 blk 256", "INR 45k", "2 quintals", duplicate customers, wrong column names, impossible prices.
Use the key to measure mapping accuracy, issue precision and recall, and fix accuracy. Compare rules only, one model, and multiple models. Report the real results even if multiple models are not better.

PHASES
0. Check my setup, write a short plan, list anything I must install
1. Project setup, database, login, companies, sample data
2. LLM gateway and provider check
3. Upload, profiling, quality score, schema mapping
4. Issue detection, text cleaning, duplicates, approval screen
5. Script generation, sandbox, apply, versions, rollback
6. E-commerce module, working from start to finish
7. CRM and supply chain modules
8. Five templates, AI monitor, plans, plain-English cleaning
9. Accuracy test, full testing, README, architecture diagram, 5-minute demo script

After each phase: run the app and tests, fix failures, then tell me what works, what does not, and the exact steps to test it myself. Use fake LLM replies in automated tests to save my limits, but also do one small real call per provider where relevant. Never say something works unless you ran it. Commit to git after each phase, then wait for me to say "continue".

Start with PHASE 0 AND IMPLEMENT ALL PHASES 
I AM GONNA GIVE YOU API KEYS AFTERWARDS
EVERYTHING IS THERE IN THE SYSTEM

