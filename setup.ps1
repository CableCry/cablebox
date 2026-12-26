# New Windows machine: get Python, then open the menu.
# To install without the menu, say what you want: ./setup.ps1 --with frontend pyright-lsp
$ErrorActionPreference = 'Stop'
function Find-Python {
    # The python that new PCs have only prints an error, and that must not stop this script.
    $ErrorActionPreference = 'Continue'
    foreach ($name in 'python', 'py') {
        if (Get-Command $name -ErrorAction SilentlyContinue) {
            & $name -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>$null
            if ($LASTEXITCODE -eq 0) { return $name }
        }
    }
}
$python = Find-Python
if (-not $python) {
    winget install --exact --id Python.Python.3.13 --accept-package-agreements --accept-source-agreements
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
    $python = Find-Python
}
if (-not $python) { throw 'Install Python 3.11 or later, open a new terminal, and run this again.' }
$kit = Join-Path $PSScriptRoot 'kit.py'
if ($args.Count) { & $python $kit install @args } else { & $python $kit }
exit $LASTEXITCODE
