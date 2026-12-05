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
echo === TINH HUONG LOI 1: Worker chet giua chung khi dang xu ly ===
del /q logs\Worker-*.log 2>nul
%PY% tools\purge_queues.py

echo [1] Mo Worker-A (xu ly cham 8 giay/message de kip bi tat)...
set PROCESS_SECONDS=8
start "Worker-A" cmd /k "chcp 65001 >nul && %PY% scenario1_queue\finance_worker.py Worker-A"
set PROCESS_SECONDS=1.5
timeout /t 5 /nobreak >nul

echo [2] Phat 6 su kien...
%PY% scenario1_queue\publisher.py
timeout /t 3 /nobreak >nul

echo [3] TAT dot ngot Worker-A khi no dang xu ly (chua ACK)...
taskkill /F /T /FI "WINDOWTITLE eq Worker-A*" >nul 2>&1
timeout /t 2 /nobreak >nul

echo [4] Mo Worker-B de nhan lai message bi bo do...
start "Worker-B" cmd /k "chcp 65001 >nul && %PY% scenario1_queue\finance_worker.py Worker-B"
echo Cho Worker-B xu ly xong (18 giay)...
timeout /t 18 /nobreak >nul

echo.
echo --- Log Worker-A (nhan nhung KHONG ACK) ---
type logs\Worker-A.log
echo.
echo --- Dong redelivered=True trong log Worker-B ---
findstr /C:"redelivered=True" logs\Worker-B.log
echo.
%PY% tools\verify_logs.py 1
echo Xong. Cua so Worker-B van mo de chup anh.
pause
