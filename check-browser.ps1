$ErrorActionPreference="Stop"
$env:OMNI_CHECK_MODES="1"
$env:OMNI_DISABLE_LIVE="1"
$env:OMNI_FINAL_CAP="0"
$fixture=Start-Process -FilePath .\.venv\Scripts\python.exe -ArgumentList "browser_fixture.py" -PassThru -WindowStyle Hidden -RedirectStandardError fixture.log -RedirectStandardOutput fixture-output.log
try{
 $ready=$false
 for($attempt=0;$attempt -lt 120;$attempt++){
  if($fixture.HasExited){throw "Test fixture failed. See fixture.log."}
  try{
   $api=Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8012/openapi.json -TimeoutSec 3
   $web=Invoke-WebRequest -UseBasicParsing http://127.0.0.1:3000 -TimeoutSec 3
   if($api.StatusCode -eq 200 -and $web.StatusCode -eq 200){$ready=$true;break}
  }catch{}
  Start-Sleep -Seconds 2
 }
 if(!$ready){throw "Start the web app before the check."}
 .\node_modules\.bin\playwright.cmd test privacy-flow.spec.ts --output=test-results/mode-check
 if($LASTEXITCODE){throw "Browser test failed"}
} finally {
 if(!$fixture.HasExited){$fixture.Kill($true)}
}
