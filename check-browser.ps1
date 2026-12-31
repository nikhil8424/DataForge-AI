# Runs every browser check on a temporary database with simulated AI. Start the app first.
$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
$old=@($env:OMNI_DISABLE_LIVE,$env:OMNI_FINAL_CAP,$env:OMNI_CHECK_MODES)
$env:OMNI_DISABLE_LIVE="1"
$env:OMNI_FINAL_CAP="0"
$env:OMNI_CHECK_MODES="1"
$fixture=Start-Process -FilePath .\.venv\Scripts\python.exe -ArgumentList "browser_fixture.py" -PassThru -WindowStyle Hidden -RedirectStandardError fixture.log -RedirectStandardOutput fixture-output.log
$proxy=Start-Process -FilePath node.exe -ArgumentList "browser/proxy.mjs" -PassThru -WindowStyle Hidden
try{
 $ready=$false
 for($attempt=0;$attempt -lt 60;$attempt++){
  if($fixture.HasExited){throw "Test server failed. See fixture.log."}
  try{
   $api=Invoke-WebRequest -UseBasicParsing http://127.0.0.1:3012/api/sample/x/y -TimeoutSec 3
  }catch{if($_.Exception.Response -and [int]$_.Exception.Response.StatusCode -eq 401){$ready=$true;break}}
  Start-Sleep -Seconds 1
 }
 if(!$ready){throw "Start the app with start.ps1 before this check."}
 .\node_modules\.bin\playwright.cmd test --workers=4 --fully-parallel
 if($LASTEXITCODE){throw "Browser test failed"}
} finally {
 foreach($p in $fixture,$proxy){if(!$p.HasExited){taskkill /PID $p.Id /T /F | Out-Null}}
 $env:OMNI_DISABLE_LIVE,$env:OMNI_FINAL_CAP,$env:OMNI_CHECK_MODES=$old
}
