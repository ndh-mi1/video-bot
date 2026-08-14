# PowerShell Daily Runner for AI Short Video Factory
$ErrorActionPreference = "Continue"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

$LogsDir = Join-Path $ScriptDir "logs"
if (-not (Test-Path $LogsDir)) {
    New-Item -ItemType Directory -Path $LogsDir | Out-Null
}

$LogFile = Join-Path $LogsDir "daily_runner.log"
$Now = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

"============================================================" | Out-File -FilePath $LogFile -Append -Encoding utf8
"[$Now] [INFO] Khởi động AI Video Factory Daily Runner (PowerShell)..." | Out-File -FilePath $LogFile -Append -Encoding utf8
"============================================================" | Out-File -FilePath $LogFile -Append -Encoding utf8

# Kích hoạt venv
$VenvActivate = Join-Path $ScriptDir ".venv\Scripts\Activate.ps1"
if (Test-Path $VenvActivate) {
    & $VenvActivate
} else {
    "[$Now] [ERROR] Không tìm thấy virtualenv tại $VenvActivate" | Out-File -FilePath $LogFile -Append -Encoding utf8
    exit 1
}

# Chạy pipeline
try {
    python main.py --force-crawl *>> $LogFile
    $ExitCode = $LASTEXITCODE
    $EndTime = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    if ($ExitCode -eq 0) {
        "[$EndTime] [SUCCESS] Daily Job hoàn tất thành công! Video đã sẵn sàng trong pending_review." | Out-File -FilePath $LogFile -Append -Encoding utf8
    } else {
        "[$EndTime] [ERROR] Daily Job thất bại với mã lỗi: $ExitCode" | Out-File -FilePath $LogFile -Append -Encoding utf8
    }
    "`n" | Out-File -FilePath $LogFile -Append -Encoding utf8
    exit $ExitCode
} catch {
    $ErrTime = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    "[$ErrTime] [FATAL] Ngoại lệ khi thực thi: $_" | Out-File -FilePath $LogFile -Append -Encoding utf8
    "`n" | Out-File -FilePath $LogFile -Append -Encoding utf8
    exit 1
}
