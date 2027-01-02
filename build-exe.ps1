# Makes dist\DataForge-AI.exe, one file that runs without Docker, Python or Node.js.
$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
if(Get-NetTCPConnection -LocalPort 3000 -State Listen -ErrorAction SilentlyContinue){throw "Close the running website first. Both use the .next folder."}
if(!(Test-Path .venv)){python -m venv .venv}
.\.venv\Scripts\python.exe -m pip install --quiet --disable-pip-version-check -r requirements-dev.txt pyinstaller
if($LASTEXITCODE){throw "Install failed"}
if(!(Test-Path node_modules)){npm.cmd ci; if($LASTEXITCODE){throw "Website install failed"}}
$env:OMNI_DESKTOP="1"
try{
 npm.cmd run build
 if($LASTEXITCODE){throw "Website build failed"}
}finally{
 Remove-Item Env:OMNI_DESKTOP
 # start.ps1 makes the normal website again when it is needed.
 if(Test-Path .next){Remove-Item .next -Recurse -Force}
}
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --log-level WARN --distpath dist --workpath build windows\DataForge-AI.spec
if($LASTEXITCODE){throw "Packing failed"}
.\.venv\Scripts\python.exe windows\licenses.py
if($LASTEXITCODE){throw "The list of licences failed"}
Get-Item dist\DataForge-AI.exe | ForEach-Object {"$($_.FullName) ($([math]::Round($_.Length/1MB)) MB)"}
