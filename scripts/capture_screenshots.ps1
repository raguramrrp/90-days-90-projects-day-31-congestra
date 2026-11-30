# Script to capture high-resolution screenshots of all CONGESTRA features
$ErrorActionPreference = "Continue"

$baseDir = "D:\90 days\90-days-90-projects-day-31-congestra"
$screenshotDir = Join-Path $baseDir "screenshots"
$edge = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
$python = Join-Path $baseDir ".venv\Scripts\python.exe"

if (-not (Test-Path $screenshotDir)) {
    New-Item -ItemType Directory -Force -Path $screenshotDir | Out-Null
}

Write-Output "[1/3] Starting CONGESTRA Streamlit server on port 8501..."
$serverProcess = Start-Process -FilePath $python -ArgumentList "-m", "streamlit", "run", "app.py", "--server.address", "127.0.0.1", "--server.port", "8501", "--server.headless", "true" -WorkingDirectory $baseDir -PassThru -NoNewWindow

$live = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 1
    try {
        $res = & $python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=2).status)" 2>$null
        if ($res -eq "200") {
            $live = $true
            break
        }
    } catch {}
}

if (-not $live) {
    Write-Output "[ERROR] Streamlit server failed to start in time."
    Stop-Process -Id $serverProcess.Id -Force -ErrorAction SilentlyContinue
    exit 1
}

Start-Sleep -Seconds 2

$routes = @(
    @{ Name = "01_overview.png"; Path = "/?page=Overview" },
    @{ Name = "02_traffic_map.png"; Path = "/?page=Traffic+Map" },
    @{ Name = "03_forecast_lab.png"; Path = "/?page=Forecast+Lab" },
    @{ Name = "04_trend_analysis.png"; Path = "/?page=Trend+Analysis" }
)

Write-Output "[2/3] Capturing high-resolution screenshots (1920x1080 @ 2x)..."
foreach ($r in $routes) {
    $outFile = Join-Path $screenshotDir $r.Name
    $url = "http://127.0.0.1:8501$($r.Path)"
    Write-Output "Capturing $($r.Name) from $url..."
    & $edge --headless --disable-gpu --no-sandbox --window-size=1920,1080 --force-device-scale-factor=2 --virtual-time-budget=12000 --screenshot=$outFile $url 2>&1 | Out-Null
    Start-Sleep -Milliseconds 800
}

Write-Output "[3/3] Shutting down background server..."
Stop-Process -Id $serverProcess.Id -Force -ErrorAction SilentlyContinue

Write-Output "`nScreenshot capture complete:"
Get-ChildItem -Path $screenshotDir -Filter "*.png" | Select-Object Name, Length, LastWriteTime
