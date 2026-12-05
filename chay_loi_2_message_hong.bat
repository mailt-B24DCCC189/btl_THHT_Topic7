@echo off
cd /d "%~dp0"
set PY=.\.venv\Scripts\python.exe
set PYTHONIOENCODING=utf-8
if not exist "%PY%" (
  echo Khong tim thay .venv\Scripts\python.exe
  pause
  exit /b 1
)
echo [0] Dong cac cua so Worker-/Sub- cu...
taskkill /F /T /FI "WINDOWTITLE eq Worker-*" >nul 2>&1
taskkill /F /T /FI "WINDOWTITLE eq Sub-*" >nul 2>&1
timeout /t 3 /nobreak >nul
echo === TINH HUONG LOI 2: Message hong vao Dead Letter Queue ===
del /q logs\Worker-*.log 2>nul
%PY% tools\purge_queues.py

echo [1] Mo Worker-C...
start "Worker-C" cmd /k "chcp 65001 >nul && %PY% scenario1_queue\finance_worker.py Worker-C"
timeout /t 5 /nobreak >nul

echo [2] Gui 2 message hong...
%PY% tools\publish_bad_message.py
timeout /t 4 /nobreak >nul

echo [3] Kiem tra hang doi:
%PY% tools\check_dlq.py
echo.
echo --- Log Worker-C ---
type logs\Worker-C.log
echo.
echo Xong. DLQ phai co 2 message, work queue phai la 0.
pause
