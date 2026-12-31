# DataForge-AI development plan

## Phase 0 readiness
Windows 11 Home x64. Git 2.55, Node 24.18, npm 10.9, Python 3.15.2, Docker Desktop 4.103 and Compose 5.8.1 detected. Docker returned linux. No additional installation required for the next phase. WSL reported missing separately, but the Docker engine responded. PostgreSQL will run in Compose.

From the project directory with Docker Desktop running, run in PowerShell

```powershell
.\check-setup.ps1
$LASTEXITCODE
```

Expect six results ending in linux and exit code 0. The check adds the per-user Docker CLI directory to this shell's PATH if needed. It does not start containers. Phase 1 will verify actual container startup and database connectivity.

## Delivery checkpoints
1. Set up Next.js, FastAPI, PostgreSQL and migrations. Verify login, company isolation, module selection and reproducible sample data.
2. Build the free-only gateway and provider checks. Use local backend secrets when available.
3. Preserve uploads, profile and score data, then confirm schema mappings.
4. Detect issues, standardize values and review duplicates and proposed fixes.
5. Sandbox scripts, preview changes, apply approvals and verify rollback and downloads.
6. Exercise the full e-commerce workflow with cleaned data.
7. Connect CRM and supply chain and test their workflows.
8. Add five templates, monitoring, plan enforcement and natural-language previews.
9. Measure accuracy against the answer key, test end to end and prepare documentation and demo.

Each phase ends with verification, a Git commit, PowerShell test instructions and a pause for review.
