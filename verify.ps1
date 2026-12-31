$py=".\.venv\Scripts\python.exe"
& $py -m pytest -q
if ($LASTEXITCODE){exit 1}
& $py -m alembic upgrade head
if ($LASTEXITCODE){exit 1}
& $py -c "from main import app;from fastapi.testclient import TestClient;assert TestClient(app).get('/api/me').status_code==401"
if ($LASTEXITCODE){exit 1}
if(Test-Path node_modules/.bin/tsc.cmd){.\node_modules\.bin\tsc.cmd --noEmit; if ($LASTEXITCODE){exit 1}}
