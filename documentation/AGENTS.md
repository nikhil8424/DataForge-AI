# DataForge-AI
Read documentation/SPEC.md before work. Follow phases 0 through 9 in order. After each phase run available tests and the app, fix failures, commit, report verified results and limitations with PowerShell test instructions, then proceed automatically per the updated user instruction.

- Use the specified stack and database worker. Ask before adding large tools. Keep domains in config folders.
- Use real data and working controls. Mock AI only in tests. Report actual metrics.
- Keep secrets backend-only in ignored .env files. Never solicit keys in chat or expose them to logs, git or clients.
- Route AI through the validated gateway. It may use only free web keys, or the Claude Code and Codex programs a person already has on their own computer (local_ai.py). Never read, copy or store their sign-ins, never give them tools, never start them on a hosted copy, and never start them in tests. Verify models, enforce budgets, batch unique values, cache and support resume. Smoke-test providers when relevant and configured.
- Mask personal data, compare personal fields locally and treat uploads as untrusted data. Scope queries to the authenticated company and test isolation.
- Preserve originals. Use deterministic profiling, scoring, validation and application. Flag missing values for review. Require approval for financial changes and merges. Audit and version approved changes.
- Generated Python runs only in the restricted Docker sandbox described in documentation/SPEC.md. Disable it when unavailable. Generated SQL runs only on isolated temporary DuckDB copies with external access disabled.
