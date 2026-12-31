$ErrorActionPreference="Stop"
.\check-setup.ps1
if (!(Test-Path .env)){ Copy-Item .env.example .env }
if (!(Select-String '^DB_PASSWORD=' .env)){ Add-Content .env ("`nDB_PASSWORD="+[guid]::NewGuid().ToString('N')) }
docker compose up -d --wait
if($LASTEXITCODE){throw "Database startup failed"}
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
if($LASTEXITCODE){throw "Backend install failed"}
npm.cmd ci
if($LASTEXITCODE){throw "Frontend install failed"}
