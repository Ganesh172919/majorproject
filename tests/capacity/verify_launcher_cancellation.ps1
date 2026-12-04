param(
    [Parameter(Mandatory=$true)][string]$Database,
    [Parameter(Mandatory=$true)][string]$EvidenceDirectory
)
$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '../..')).Path
$fixture = (Resolve-Path -LiteralPath $Database).Path
$privateRoot = [IO.Path]::GetFullPath((Join-Path $projectRoot '.build')) + [IO.Path]::DirectorySeparatorChar
if (-not $fixture.StartsWith($privateRoot, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Cancellation verification requires a disposable database under .build.'
}
$null = New-Item -ItemType Directory -Path $EvidenceDirectory -Force
$controlRoot = Join-Path $projectRoot '.build/platform-control'
$previous = @(Get-ChildItem -LiteralPath $controlRoot -Directory -ErrorAction SilentlyContinue | ForEach-Object FullName)
$pipeline = [PowerShell]::Create()
$null = $pipeline.AddCommand((Join-Path $projectRoot 'submission/START_PLATFORM.ps1')).
    AddParameter('Database', $fixture).AddParameter('GatewayPort', 13010).
    AddParameter('MlPort', 18110).AddParameter('PortalPort', 18101).
    AddParameter('AgenticPort', 18120).AddParameter('SkipBuild', $true)
$pending = $pipeline.BeginInvoke()
$control = $null
$logs = $null
try {
    $deadline = [DateTime]::UtcNow.AddSeconds(150)
    while ([DateTime]::UtcNow -lt $deadline) {
        $newDirs = @(Get-ChildItem -LiteralPath $controlRoot -Directory | Where-Object { $previous -notcontains $_.FullName })
        if ($newDirs.Count -gt 1) { throw 'Ambiguous concurrent launcher; refusing to target another run.' }
        if ($newDirs.Count -eq 1) {
            $control = $newDirs[0].FullName
            $readyFile = Join-Path $control 'ready.json'
            if (Test-Path -LiteralPath $readyFile) {
                $ready = Get-Content -LiteralPath $readyFile -Raw | ConvertFrom-Json
                $logs = $ready.logs
                break
            }
        }
        if ($pending.IsCompleted) { throw 'Launcher pipeline exited before readiness.' }
        Start-Sleep -Milliseconds 250
    }
    if (-not $logs) { throw 'Cancellation fixture never became ready.' }
    $started = [DateTime]::UtcNow
    # PowerShell's pipeline cancellation exercises the same finally cleanup
    # path used when Ctrl+C stops a running script, without sending desktop keys.
    $pipeline.Stop()
    $life = Get-Content -LiteralPath (Join-Path $logs 'lifecycle.json') -Raw | ConvertFrom-Json
    $passed = @($life.shutdown | Where-Object { -not $_.graceful -or $_.exit_code -ne 0 }).Count -eq 0
    $report = @{ passed=$passed; mechanism='PowerShell pipeline cancellation';
        shutdown_seconds=([DateTime]::UtcNow-$started).TotalSeconds;
        services=$life.shutdown; process_mode=$life.process_mode }
    $report | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $EvidenceDirectory 'cancellation.json') -Encoding UTF8
    if (-not $passed) { throw 'A platform process did not drain cleanly after pipeline cancellation.' }
    Write-Output 'PASS: launcher pipeline cancellation drained all six platform processes.'
} finally {
    if ($control) { [IO.File]::WriteAllText((Join-Path $control 'stop.request'), 'stop') }
    if (-not $pending.IsCompleted) { $pipeline.Stop() }
    $pipeline.Dispose()
}
