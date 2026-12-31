$dockerBin = "$HOME\AppData\Local\Programs\DockerDesktop\resources\bin"
if (!(Get-Command docker -ErrorAction SilentlyContinue) -and (Test-Path "$dockerBin\docker.exe")) {
    $env:Path = "$dockerBin;$env:Path"
}
$failed = @()
foreach ($check in 'git --version','node --version','npm.cmd --version','python --version','docker compose version','docker info --format {{.OSType}}') {
    $command, $parameters = $check.Split(' ')
    $parameters = @($parameters)
    try {
        $result = & $command @parameters
        if ($LASTEXITCODE -ne 0 -or ($check.StartsWith('docker info') -and $result -ne 'linux')) { throw "Check failed" }
        Write-Output "$check -> $result"
    } catch {
        Write-Warning "$check failed. $($_.Exception.Message)"
        $failed += $check
    }
}
if ($failed.Count) { exit 1 }

