@echo off
chcp 65001 >nul
setlocal

:: Task Scheduler hay trả 0xFF nếu gọi .bat trực tiếp — XML phải dùng cmd.exe /c
cd /d "%~dp0"
if errorlevel 1 exit /b 1

if not exist "logs" mkdir "logs"

set LOG_FILE=%~dp0logs\daily_runner.log
set PY=%~dp0.venv\Scripts\python.exe

echo ============================================================>> "%LOG_FILE%"
echo [%date% %time%] [INFO] Daily Runner cwd=%CD%>> "%LOG_FILE%"
echo ============================================================>> "%LOG_FILE%"

if not exist "%PY%" (
    echo [%date% %time%] [ERROR] Khong tim thay venv python: %PY%>> "%LOG_FILE%"
    exit /b 1
)

"%PY%" -u main.py --force-crawl >> "%LOG_FILE%" 2>&1
set EXIT_CODE=%ERRORLEVEL%

if %EXIT_CODE% EQU 0 (
    echo [%date% %time%] [SUCCESS] Daily Job xong. Xem output\pending_review.>> "%LOG_FILE%"
) else (
    echo [%date% %time%] [ERROR] Daily Job that bai, ma %EXIT_CODE%>> "%LOG_FILE%"
)

echo.>> "%LOG_FILE%"
exit /b %EXIT_CODE%
