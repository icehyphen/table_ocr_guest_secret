$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    Write-Host "Project Python environment was not found. Please run .\install.ps1 first."
    exit 1
}

& $Python -c "import cryptography" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Installing required license component..."
    & $Python -m pip install "cryptography>=42.0.0" --default-timeout 120
    if ($LASTEXITCODE -ne 0) { throw "License component installation failed. Check your network, run .\install.ps1, then restart." }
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

& $Python -m app.batch --input (Join-Path $ProjectRoot "picture") --output (Join-Path $ProjectRoot "outputs")
