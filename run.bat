@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ==========================================
echo   SnapDouyin - Tai Video Douyin Khong Logo
echo ==========================================

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Dang tao moi truong ao Python (.venv)...
    "C:\Users\Admin\AppData\Local\Programs\Python\Python312\python.exe" -m venv .venv
    if %errorlevel% neq 0 (
        python -m venv .venv
    )
    if %errorlevel% neq 0 (
        echo [LOI] Khong tim thay Python 3.
        pause
        exit /b 1
    )
)

".venv\Scripts\python.exe" -c "import fastapi, uvicorn, httpx" >nul 2>nul
if %errorlevel% neq 0 (
    echo [2/3] Dang cai dat thu vien can thiet...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)

echo [3/3] Dang khoi dong may chu tai http://127.0.0.1:8000 ...
echo Giu cua so nay mo khi dang dung web. Nhan Ctrl+C de dung.
echo.
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
if %errorlevel% neq 0 (
    echo.
    echo [LOI] May chu gap su co khi khoi dong.
    pause
)
