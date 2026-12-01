param([switch]$IncludeLegacyStack, [switch]$Production)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$interpreter = (Get-Command python -ErrorAction Stop).Source
$env:OMP_NUM_THREADS = '2'
$env:MKL_NUM_THREADS = '2'
$env:OPENBLAS_NUM_THREADS = '2'

if ($IncludeLegacyStack) {
    Write-Host 'Optional React stack: start these services in separate terminals:'
    Write-Host 'python -m uvicorn app.main:app --app-dir ml-service --host 127.0.0.1 --port 8000'
    Write-Host 'python -m uvicorn app.main:app --app-dir Approach-3-Agentic-AI --host 127.0.0.1 --port 8020'
    Write-Host 'npm --prefix backend/node-api run start'
    Write-Host 'npm --prefix frontend run dev'
}
$previousDemoSetting = $env:ENABLE_DEMO_LOGIN
$previousHost = $env:WEBAPP_HOST
try {
    if ($Production) {
        $env:ENABLE_DEMO_LOGIN = 'false'
        $env:WEBAPP_HOST = '127.0.0.1'
        Write-Host "Starting the local account-only service with $interpreter"
    } else {
        Write-Host "Starting the combined student demo with $interpreter"
    }
    Write-Host 'Press Ctrl+C to stop. This launcher does not install packages or contact cloud providers.'
    & $interpreter -u (Join-Path $projectRoot 'Approch-1/scripts/run_webapp.py')
} finally {
    $env:ENABLE_DEMO_LOGIN = $previousDemoSetting
    $env:WEBAPP_HOST = $previousHost
}

