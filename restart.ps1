# Stops this app's two servers, rebuilds the website and starts everything again.
$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
foreach($port in 3000,8000){
 $c=Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
 if($c){Stop-Process -Id $c[0].OwningProcess -Force -Confirm:$false}
}
npm.cmd run build
if($LASTEXITCODE){throw "Build failed"}
.\start.ps1
