<#
Mở cả hệ thống bằng một lệnh, từ thư mục gốc của repo:

  .\chay.ps1            dùng cấu hình trong .env
  .\chay.ps1 -TrenMay   nghe và nói ngay trên máy, không cần mạng. Hiểu lời kể bằng từ khóa
  .\chay.ps1 -TrenMay -MoHinh   thêm gemma3:4b chạy trên Ollama. Chậm hơn, và chưa tốt hơn từ khóa

Tắt: bấm Ctrl+C trong cửa sổ này.
#>
param([switch]$TrenMay, [switch]$MoHinh, [int]$Cong = 8000, [switch]$KhongMoChrome)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$goc = $PSScriptRoot
$backend = Join-Path $goc "backend"
$py = Join-Path $backend ".venv\Scripts\python.exe"
$thuMucGiong = Join-Path $backend "data\mo-hinh"
$giong = "vi_VN-vais1000-medium.onnx"
$thieu = @()

function Test-Goi([string]$ten) {
    $truoc = $ErrorActionPreference; $ErrorActionPreference = "Continue"
    & $py -c "import $ten" 2>$null | Out-Null
    $ok = $LASTEXITCODE -eq 0
    $ErrorActionPreference = $truoc
    return $ok
}
function Test-Cong([int]$so) {
    $c = New-Object Net.Sockets.TcpClient
    try { $c.Connect("127.0.0.1", $so); return $true } catch { return $false } finally { $c.Dispose() }
}
function Get-CauHinh([string]$ten) {
    $co = [Environment]::GetEnvironmentVariable($ten)
    if ($co) { return $co }
    $dong = Get-Content (Join-Path $goc ".env") -Encoding UTF8 -ErrorAction SilentlyContinue | Where-Object { $_ -match "^\s*$ten\s*=" } | Select-Object -First 1
    if ($dong) { return ($dong -split "=", 2)[1].Trim() }
    return ""
}

if (-not (Test-Path $py)) {
    $thieu += "Chưa có môi trường Python. Chạy: py -3.12 -m venv backend\.venv"
    $thieu += "Rồi chạy: backend\.venv\Scripts\python -m pip install -r backend\requirements.txt"
} elseif (-not (Test-Goi "fastapi, uvicorn, httpx")) {
    $thieu += "Chưa cài thư viện. Chạy: backend\.venv\Scripts\python -m pip install -r backend\requirements.txt"
}
if (-not (Test-Path (Join-Path $goc "frontend\dist\index.html"))) {
    if (Get-Command npm -ErrorAction SilentlyContinue) { $thieu += "Chưa build giao diện. Chạy: cd frontend; npm ci; npm run build; cd .." }
    else { $thieu += "Chưa build giao diện và chưa có Node. Cài Node 22.12 trở lên ở https://nodejs.org, rồi chạy: cd frontend; npm ci; npm run build; cd .." }
}
if (Test-Cong $Cong) { $thieu += "Cổng $Cong đang có chương trình khác dùng. Tắt nó, hoặc chạy: .\chay.ps1 -Cong 8001" }

if ($TrenMay) { $env:STT_PROVIDER = "local"; $env:TTS_PROVIDER = "local"; $env:LLM_PROVIDER = "mock" }
if ($MoHinh) {
    $env:LLM_PROVIDER = "openai"; $env:OPENAI_BASE_URL = "http://127.0.0.1:11434/v1"; $env:OPENAI_API_KEY = "ollama"
    $env:OPENAI_MODEL = "gemma3:4b"; $env:OPENAI_JSON_MODE = "json_schema"; $env:OPENAI_TIMEOUT_SECONDS = "4"
    if (-not (Test-Cong 11434)) { $thieu += "Ollama chưa bật. Mở ứng dụng Ollama, hoặc bỏ -MoHinh" }
    elseif (-not (((Invoke-RestMethod "http://127.0.0.1:11434/api/tags").models | ForEach-Object { $_.name }) -contains "gemma3:4b")) { $thieu += "Chưa có mô hình. Chạy: ollama pull gemma3:4b" }
}
$docTrenMay = (Get-CauHinh "TTS_PROVIDER") -eq "local"
$ngheTrenMay = (Get-CauHinh "STT_PROVIDER") -eq "local"
if (($docTrenMay -or $ngheTrenMay) -and (Test-Path $py)) {
    if (-not (Test-Goi "faster_whisper, piper_tts")) { $thieu += "Chưa cài phần nghe và nói trên máy. Chạy: backend\.venv\Scripts\python -m pip install -r backend\requirements-local.txt" }
    if (($docTrenMay -and -not (Test-Path (Join-Path $thuMucGiong $giong))) -or ($ngheTrenMay -and -not (Get-CauHinh "LOCAL_STT_MODEL") -and -not (Test-Path (Join-Path $thuMucGiong "whisper-turbo\model.bin")))) {
        $thieu += "Chưa tải giọng và mô hình nghe (khoảng 1,7 GB). Chạy: cd backend; .venv\Scripts\python -m app.tai_giong; cd .."
    }
}

if ($thieu.Count) {
    Write-Host "Chưa mở được, còn thiếu:" -ForegroundColor Red
    $thieu | ForEach-Object { Write-Host "  - $_" }
    exit 1
}

$doc = $null
$web = $null
try {
    if ($docTrenMay -and -not (Test-Cong 5001)) {
        Write-Host "Đang mở bộ đọc..."
        # Chỉ nhận kết nối từ chính máy này.
        $doc = Start-Process $py -ArgumentList "-m", "piper_tts.http_server", "-m", $giong, "--host", "127.0.0.1", "--port", "5001" -WorkingDirectory $thuMucGiong -PassThru -WindowStyle Hidden
    }
    Write-Host "Đang mở hệ thống..."
    $web = Start-Process $py -ArgumentList "-m", "uvicorn", "app.main:app", "--port", "$Cong", "--log-level", "warning" -WorkingDirectory $backend -PassThru -NoNewWindow
    for ($i = 0; $i -lt 120 -and -not (Test-Cong $Cong); $i++) {
        if ($web.HasExited) { Write-Host "Hệ thống không mở được. Đọc dòng lỗi ngay phía trên." -ForegroundColor Red; exit 1 }
        Start-Sleep -Milliseconds 500
    }
    if (-not (Test-Cong $Cong)) { Write-Host "Chờ 60 giây mà hệ thống chưa mở. Tắt bằng Ctrl+C rồi chạy lại." -ForegroundColor Red; exit 1 }
    $diaChi = "http://127.0.0.1:$Cong"
    Write-Host "Đã mở: $diaChi" -ForegroundColor Green
    Write-Host "Muốn tắt thì bấm Ctrl+C ở cửa sổ này."
    if (-not $KhongMoChrome) {
        try { Start-Process "chrome.exe" $diaChi } catch { Write-Host "Không thấy Chrome. Hãy tự mở địa chỉ trên bằng Chrome." }
    }
    Wait-Process -Id $web.Id
} finally {
    # python.exe trong .venv mở thêm một tiến trình con, nên phải tắt cả cây.
    foreach ($p in @($web, $doc)) { if ($p -and -not $p.HasExited) { & taskkill /PID $p.Id /T /F 2>$null | Out-Null } }
}
