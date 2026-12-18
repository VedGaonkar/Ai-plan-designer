param([string]$Python = "", [switch]$WithStaad)
$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    if (Test-Path .venv) { throw "An environment already exists. Use Start JARVIS.cmd or extract into a fresh folder." }
    if ($Python) { $exe = $Python }
    else { $exe = & py -3.11 -c "import sys; print(sys.executable)" }
    if (-not $exe) { throw "Supply -Python with the full path to 64-bit Python 3.11." }
    & $exe -c "import sys,struct; assert sys.version_info[:2]==(3,11) and struct.calcsize('P')==8"
    if ($LASTEXITCODE) { throw "Use x64 Python 3.11." }
    & $exe -m venv .venv
    if ($LASTEXITCODE) { throw "Could not create the environment." }
    & .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    if ($LASTEXITCODE) { throw "Dependency installation failed. Check the network and pip log." }
    if ($WithStaad) {
        & .\.venv\Scripts\python.exe -m pip install -r requirements-staad.txt
        if ($LASTEXITCODE) { throw "Optional Bentley package installation failed." }
    }
    & .\.venv\Scripts\python.exe main.py --status
    if ($LASTEXITCODE) { throw "JARVIS status probe failed." }
} finally {
    Pop-Location
}
