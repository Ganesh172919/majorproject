param(
    [switch]$Lan,
    [switch]$Demo,
    [switch]$SkipBuild,
    [switch]$NativeWorkers,
    [ValidateRange(1, 65535)][int]$GatewayPort = 3000,
    [ValidateRange(1, 65535)][int]$MlPort = 8000,
    [ValidateRange(1, 65535)][int]$PortalPort = 8001,
    [ValidateRange(1, 65535)][int]$AgenticPort = 8020,
    [ValidateRange(1, 8)][int]$MlWorkers = 2,
    [ValidateRange(1, 8)][int]$PortalWorkers = 4,
    [string]$Database,
    [ValidateRange(0, 3600)][int]$SmokeSeconds = 0
)
$ErrorActionPreference = 'Stop'
$runner = Join-Path $PSScriptRoot 'scripts/platform_launcher.py'
$interpreter = (Get-Command python -ErrorAction Stop).Source
$platformArgs = @('--gateway-port', "$GatewayPort", '--ml-port', "$MlPort",
    '--portal-port', "$PortalPort", '--agentic-port', "$AgenticPort", '--ml-workers', "$MlWorkers",
    '--portal-workers', "$PortalWorkers", '--smoke-seconds', "$SmokeSeconds")
if ($Lan) { $platformArgs += '--lan' }
if ($Demo) { $platformArgs += '--demo' }
if ($SkipBuild) { $platformArgs += '--skip-build' }
if ($NativeWorkers) { $platformArgs += '--native-workers' }
if ($Database) { $platformArgs += @('--database', $Database) }
# A hidden console isolates Windows SIGBREAK from the user's PowerShell console.
# Ctrl+C in this wrapper executes finally and asks the supervisor to drain.
$projectRoot = Split-Path -Parent $PSScriptRoot
$controlDir = Join-Path $projectRoot ('.build/platform-control/' + [guid]::NewGuid().ToString('N'))
$null = New-Item -ItemType Directory -Path $controlDir -Force
$settingsFile = Join-Path $controlDir 'settings.json'
@{ arguments = @($platformArgs) } | ConvertTo-Json -Depth 3 | Set-Content -LiteralPath $settingsFile -Encoding UTF8
$processArgs = @('-u', ('"' + $runner + '"'), '--settings', ('"' + $settingsFile + '"'), '--control-dir', ('"' + $controlDir + '"'))
$platformProcess = $null
$platformExitCode = 1
try {
    $platformProcess = Start-Process -FilePath $interpreter -ArgumentList $processArgs -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $controlDir 'console.log') -RedirectStandardError (Join-Path $controlDir 'error.log')
    Write-Host "Starting local platform. Logs: $controlDir"
    $announced = $false
    while (-not $platformProcess.HasExited) {
        $statusFile = Join-Path $controlDir 'ready.json'
        if (-not $announced -and (Test-Path -LiteralPath $statusFile)) {
            $status = Get-Content -LiteralPath $statusFile -Raw | ConvertFrom-Json
            Write-Host "Platform ready: $($status.url)"
            Write-Host "Service logs: $($status.logs)"
            if ($Lan) {
                Write-Host "Private-LAN firewall command (admin shell; not executed):"
                Write-Host "New-NetFirewallRule -DisplayName `"Fraud Platform $GatewayPort`" -Direction Inbound -LocalPort $GatewayPort -Protocol TCP -Action Allow -Profile Private"
            }
            Write-Host 'Press Ctrl+C to stop every platform child.'
            $announced = $true
        }
        Start-Sleep -Milliseconds 250
        $platformProcess.Refresh()
    }
    $platformProcess.WaitForExit()
    $platformExitCode = $platformProcess.ExitCode
    if ($platformExitCode -ne 0) { Get-Content -LiteralPath (Join-Path $controlDir 'error.log') -ErrorAction SilentlyContinue | Write-Host }
} finally {
    if ($platformProcess -and -not $platformProcess.HasExited) {
        Set-Content -LiteralPath (Join-Path $controlDir 'stop.request') -Value 'stop' -Encoding ASCII
        if (-not $platformProcess.WaitForExit(45000)) { Stop-Process -Id $platformProcess.Id }
    }
}
exit $platformExitCode
