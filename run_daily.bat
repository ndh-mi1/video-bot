@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

:: Chuyển working directory về thư mục chứa script
cd /d "%~dp0"

:: Đảm bảo thư mục logs tồn tại
if not exist "logs" mkdir "logs"

set LOG_FILE=logs\daily_runner.log

echo ============================================================ >> "%LOG_FILE%"
echo [!date! !time!] [INFO] Khởi động AI Video Factory Daily Runner... >> "%LOG_FILE%"
echo ============================================================ >> "%LOG_FILE%"

:: Kích hoạt virtualenv
if exist ".venv\Scripts\activate.bat" (
    call .venv\Scripts\activate.bat
) else (
    echo [!date! !time!] [ERROR] Không tìm thấy virtualenv tại .venv\Scripts\activate.bat >> "%LOG_FILE%"
    exit /b 1
)

:: Chạy full pipeline với tùy chọn ép cào tin mới nhất hôm nay
python main.py --force-crawl >> "%LOG_FILE%" 2>&1
set EXIT_CODE=%errorlevel%

if %EXIT_CODE% EQU 0 (
    echo [!date! !time!] [SUCCESS] Daily Job hoàn tất thành công! Video đã sẵn sàng trong pending_review. >> "%LOG_FILE%"
) else (
    echo [!date! !time!] [ERROR] Daily Job thất bại với mã lỗi: %EXIT_CODE% >> "%LOG_FILE%"
)

echo. >> "%LOG_FILE%"
exit /b %EXIT_CODE%
