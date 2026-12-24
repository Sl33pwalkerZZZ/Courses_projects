# Windows launcher. Without arguments: the LMS with the staff AI course generator, if it is authorized. "mvp": the isolated AI course generator.
#   .\run.ps1
#   .\run.ps1 mvp [check|start|status|stop|authorize|index] [options]
$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { Write-Error 'Create the virtual environment first, see README.md'; exit 1 }
Set-Location $PSScriptRoot
if ($args.Count -gt 0) {
  if ($args[0] -ne 'mvp') { Write-Host "Unknown command: $($args[0]). Use .\run.ps1 or .\run.ps1 mvp"; exit 2 }
  $rest = @($args | Select-Object -Skip 1)
  $action = 'start'
  if ($rest.Count -gt 0 -and $rest[0] -match '^[a-z]+$') { $action = $rest[0]; $rest = @($rest | Select-Object -Skip 1) }
  & $python scripts/agent_demo/launch.py $action @rest
  exit $LASTEXITCODE
}
$services = @('runserver', 'agent_worker') | ForEach-Object { Start-Process $python -ArgumentList 'manage.py', $_ -NoNewWindow -PassThru }
try {
  Set-Location (Join-Path $PSScriptRoot 'frontend')
  & npm.cmd run dev
} finally {
  # The interpreter runs as a child process, so stop the whole trees that were started here.
  $services | Where-Object { -not $_.HasExited } | ForEach-Object { & taskkill.exe /PID $_.Id /T /F | Out-Null }
  Set-Location $PSScriptRoot
}
