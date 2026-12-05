@echo off
rem Chay tu dong kich ban (i): 2 worker + publisher + kiem chung log.
rem TRUOC KHI CHAY: dong tat ca cua so Worker cu (Ctrl+C roi dong cua so).
cd /d "%~dp0"
set PY=.\.venv\Scripts\python.exe
set PYTHONIOENCODING=utf-8

if not exist "%PY%" (
  echo Khong tim thay .venv\Scripts\python.exe. Hay tao moi truong ao truoc: python -m venv .venv
  pause
  exit /b 1
)

echo [1/5] Xoa log cu...
if exist logs rmdir /s /q logs

echo [2/5] Xoa message con ton trong queue...
%PY% tools\purge_queues.py

echo [3/5] Mo 2 cua so worker (Worker-1, Worker-2)...
start "Worker-1" cmd /k "chcp 65001 >nul && %PY% scenario1_queue\finance_worker.py Worker-1"
start "Worker-2" cmd /k "chcp 65001 >nul && %PY% scenario1_queue\finance_worker.py Worker-2"
timeout /t 6 /nobreak >nul

echo [4/5] Chay publisher...
%PY% scenario1_queue\publisher.py

echo.
echo Cho worker xu ly xong (20 giay)...
timeout /t 20 /nobreak >nul

echo [5/5] Kiem chung log:
%PY% tools\verify_logs.py 1
echo.
echo Xong. Hai cua so Worker-1 va Worker-2 van mo de chup anh. Dong chung bang Ctrl+C roi dong cua so.
pause
