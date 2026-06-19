$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    Write-Host "Project Python environment was not found. Please run .\install.ps1 first."
    exit 1
}

$env:PADDLE_HOME = "models\paddleocr"
$env:PPOCR_HOME = "models\paddleocr"
$env:PADDLEOCR_HOME = "models\paddleocr"
$env:HF_HOME = ".paddle_cache\hf"
$LocalPaddleOCR = Join-Path $ProjectRoot "PaddleOCR-2.7.5\PaddleOCR-2.7.5"
if (Test-Path $LocalPaddleOCR) {
    $env:PYTHONPATH = "$ProjectRoot;$LocalPaddleOCR"
} else {
    $env:PYTHONPATH = $ProjectRoot
}

& $Python -c "import importlib.util; mods=['paddle','cv2','openpyxl','PIL','paddleocr','numpy']; [print(m, bool(importlib.util.find_spec(m))) for m in mods]"
