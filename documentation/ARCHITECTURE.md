# Architecture

```mermaid
flowchart TD
  Browser[Next.js UI] -->|Same origin /api| API[FastAPI and session checks]
  API --> Store[Company-scoped SQLAlchemy store]
  Store --> DB[(PostgreSQL)]
  API --> Profile[Pandas and RapidFuzz]
  Profile --> Review[Human review]
  API --> Jobs[Database-backed background jobs]
  Jobs --> Graph[LangGraph orchestration]
  Graph --> Gateway[Validated gateway and quotas]
  Gateway --> Models[Free web providers]
  Gateway --> Own[Claude Code or Codex on this computer]
  Graph --> Review
  Review --> Preview{Test on copy}
  Preview --> Duck[Restricted in-memory DuckDB]
  Preview --> Docker[Non-root offline Docker]
  Duck --> Approval[Individual approvals]
  Docker --> Approval
  Review --> Approval
  Approval --> Versions[Versions and audit]
  Versions --> Store
  Store --> Modules[Commerce, CRM, supply chain]
```

A session resolves a company before business records are queried. Users and session token hashes support authentication. Shared quota counters contain only operational request metadata. The local analysis path works independently of the model gateway. Uploads keep original bytes apart from mapped rows. A transaction commits applied versions and module records together. Rollback retains historical exports and refuses to overwrite edited records.

## Accounts

Each user belongs to one company and is its owner or a member. Only the owner can manage people, plan and settings. Passwords are salted PBKDF2 hashes. Eight wrong tries lock an email for five minutes. Invite tokens are stored as hashes, work once and expire after 7 days. Removing a person ends their sessions. Migration 0003 adds roles and links each session to a user.

## Your own Claude or ChatGPT

local_ai.py adds two providers, claude and codex, to the same gateway. Masking, validation, caching, limits and the outage rule are the same for every provider. A call starts the installed program as a child process, sends the masked data on its standard input and reads JSON back. The program runs in an empty temporary folder without tools that open files or run commands. After 180 seconds it is stopped together with everything it started.

The sign-in is checked with the program's own status command and remembered for ten minutes. No login is read or stored. A job reads the company's choice when it starts, and the run records which AI answered. The feature is off when VERCEL, OMNI_DISABLE_LIVE=1 or OMNI_LOCAL_AI=0 is set.

## Windows app

desktop.py runs the same backend as one program, without Docker, Python or Node.js. PyInstaller packs it. The website is built as plain files, and the backend serves them itself at 127.0.0.1. Requests that name another host are refused. The window is Microsoft Edge in app mode with its own profile. When the last window closes, the program stops any AI program it started and ends. A step that was cut off is not saved as a failure, so the file goes on at the next start.

One SQLite file replaces PostgreSQL. SQLite has no row locks, so each change takes the write lock when it begins. Quotas work as they do with PostgreSQL. Tables are created at the start, and Alembic is not used. A later version that changes a table therefore needs its own upgrade step for existing data files.

Every start makes a new random key, and only the window gets it. With that key the backend signs in the only person on the computer. With several people it shows the sign-in page. A named lock lets only one copy use the data. A second start asks the running copy for another window. If that copy is just closing, the new start waits and takes over.

Settings come only from the .env file in the data folder. Variables for the hosted version are ignored.

## Recovery and review

Each job stores its status, pending step, completed graph nodes and current results in the existing tenant-scoped run JSON. Each write commits separately. No migration or volume reset is required. The worker releases the connection before calling the provider or sleeping. A startup scan reads queued IDs and tenant IDs, then dispatches scoped workers. Run one API process locally. A process-local lock prevents duplicate execution within that process. This is not a distributed job lease.

The shared quota ledger uses a short PostgreSQL transaction. Minute limits delay execution. Only network failures, server errors and throttling contribute to the outage threshold. Invalid model answers get one schema repair. The validated result cache is company-specific. The script worker checks code on an isolated copy before exposing diffs. A failed generated test gets one repair request. Manual tests display errors without executing on the host. A final transactional apply stores a version, imports records, and saves an audit event. Review does not delete original uploads.
