$ErrorActionPreference = "Stop"
$Here = Split-Path -Parent $MyInvocation.MyCommand.Path
$KitRoot = Split-Path -Parent (Split-Path -Parent $Here)
$Python = Join-Path $KitRoot ".venv-paper-search\Scripts\python.exe"
if (-not (Test-Path $Python)) {
  $Python = Join-Path (Split-Path -Parent $KitRoot) ".venv-paper-search\Scripts\python.exe"
}
if (-not (Test-Path $Python)) {
  $Python = "python"
}
& $Python (Join-Path $Here "server.py")
