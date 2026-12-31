$ErrorActionPreference="Stop"
$env:Path="$HOME\AppData\Local\Programs\DockerDesktop\resources\bin;$env:Path"
docker compose up -d --wait
if($LASTEXITCODE){throw "Start Docker Desktop first"}
$py=".\.venv\Scripts\python.exe"
& $py -m alembic upgrade head
if($LASTEXITCODE){throw "Migration failed"}
if(!(Test-Path .next/BUILD_ID)){npm.cmd run build; if($LASTEXITCODE){throw "Build failed"}}
$api=Start-Process -FilePath $py -ArgumentList "-m uvicorn main:app --host 127.0.0.1 --port 8000" -PassThru -WindowStyle Hidden -RedirectStandardError api.log -RedirectStandardOutput api-out.log
$web=Start-Process -FilePath node.exe -ArgumentList "node_modules/next/dist/bin/next start -H 127.0.0.1 -p 3000" -PassThru -WindowStyle Hidden -RedirectStandardError web.log -RedirectStandardOutput web-out.log
$ready=$false
for($tryNumber=1; $tryNumber -le 180; $tryNumber++){
    if($api.HasExited -or $web.HasExited){throw "Server exited. Check api.log and web.log."}
    try {
        $response=Invoke-WebRequest -UseBasicParsing -Uri http://127.0.0.1:8000/openapi.json -TimeoutSec 2
        if($response.StatusCode -eq 200 -and (Invoke-WebRequest -UseBasicParsing -Uri http://127.0.0.1:3000 -TimeoutSec 3).StatusCode -eq 200){$ready=$true;break}
    } catch {}
    Start-Sleep -Seconds 1
}
if(!$ready){throw "Startup timed out. Check api.log and web.log."}
Write-Output "http://127.0.0.1:3000 | API PID $($api.Id) | Web PID $($web.Id)"
