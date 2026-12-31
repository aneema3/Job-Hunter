# Windows installer. Safe to run again: it updates the app and keeps your data.
$ErrorActionPreference = 'Stop'; Set-Location -LiteralPath $env:USERPROFILE # not in the download, which is moved
function Find-Python {
  $c = @(); if (Get-Command py -ErrorAction SilentlyContinue) { $c += ,@('py', '-3') }; $c += ,@('python')
  $c += Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe" -ErrorAction SilentlyContinue | ForEach-Object { ,@($_.FullName) }
  foreach ($x in $c) { try { $p = & $x[0] @($x | Select-Object -Skip 1) -c "import sys; print(sys.executable if sys.version_info >= (3, 9) else '')" 2>$null; if ($LASTEXITCODE -eq 0 -and $p) { return $p } } catch {} }
}
$py = Find-Python
if (-not $py) {
  Write-Host 'Job Hunter needs Python, which is free.'
  if (-not (Get-Command winget -ErrorAction SilentlyContinue)) { Write-Host 'Install it from https://www.python.org/downloads/ and then paste the same command again.'; exit 1 }
  if ((Read-Host 'Install it now? (Y/n)') -match '^[nN]') { exit 1 }
  winget install -e --id Python.Python.3.12 --scope user --accept-source-agreements --accept-package-agreements
  $py = Find-Python; if (-not $py) { Write-Host 'Close this window, open a new one, and paste the same command again.'; exit 1 }
}
& $py (Join-Path $PSScriptRoot 'setup.py')
