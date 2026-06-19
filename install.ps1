$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$VenvDir = Join-Path $ProjectRoot ".venv"
$CacheDir = Join-Path $ProjectRoot ".paddle_cache"
$ModelDir = Join-Path $ProjectRoot "models"
$PaddleModelDir = Join-Path $ModelDir "paddleocr"
$LocalPaddleOCR = Join-Path $ProjectRoot "PaddleOCR-2.7.5\PaddleOCR-2.7.5"
$BundledPython = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"

New-Item -ItemType Directory -Force -Path $CacheDir, $ModelDir, $PaddleModelDir | Out-Null

if (-not (Test-Path (Join-Path $VenvDir "Scripts\python.exe"))) {
    if (Test-Path $BundledPython) {
        & $BundledPython -m venv $VenvDir
    } elseif (Get-Command py -ErrorAction SilentlyContinue) {
        py -3 -m venv $VenvDir 2>$null
    } elseif (Get-Command python -ErrorAction SilentlyContinue) {
        python -m venv $VenvDir 2>$null
    }
    if (-not (Test-Path (Join-Path $VenvDir "Scripts\python.exe"))) {
        if (Test-Path $BundledPython) {
            & $BundledPython -m venv $VenvDir
        } else {
            throw "Python was not found. Please install Python 3.10+ and run install.ps1 again."
        }
    }
}

$Python = Join-Path $VenvDir "Scripts\python.exe"

$env:PADDLE_HOME = $PaddleModelDir
$env:PPOCR_HOME = $PaddleModelDir
$env:PADDLEOCR_HOME = $PaddleModelDir
$env:HF_HOME = Join-Path $CacheDir "hf"

& $Python -m pip install --upgrade pip --default-timeout 120
& $Python -m pip install -r (Join-Path $ProjectRoot "requirements.txt") --default-timeout 120

if (Test-Path (Join-Path $LocalPaddleOCR "setup.py")) {
    Write-Host "Using local PaddleOCR source without installing it as a package."
} else {
    Write-Host "Local PaddleOCR source was not found; installing PaddleOCR from pip..."
    & $Python -m pip install "paddleocr>=2.7,<3.0" --default-timeout 120
}

Write-Host ""
Write-Host "Install completed. Dependencies, cache, and model files are kept inside this project."
Write-Host "Start GUI: .\run_gui.ps1"
Write-Host "Batch convert samples: .\run_batch.ps1"
