@echo off
rem Chay tu dong kich ban (ii): 3 subscriber + publisher, bat them Audit, trigger su kien moi, kiem chung log.
cd /d "%~dp0"
set PY=.\.venv\Scripts\python.exe
set PYTHONIOENCODING=utf-8

if not exist "%PY%" (
  echo Khong tim thay .venv\Scripts\python.exe
  pause
  exit /b 1
)

echo [0/7] Dong cac cua so Worker-/Sub- cu...
taskkill /F /T /FI "WINDOWTITLE eq Worker-*" >nul 2>&1
taskkill /F /T /FI "WINDOWTITLE eq Sub-*" >nul 2>&1
timeout /t 3 /nobreak >nul

echo [1/7] Xoa log pub/sub cu...
del /q logs\sub-*.log 2>nul

echo [2/7] Reset cac queue pub/sub...
%PY% tools\reset_pubsub.py

echo [3/7] Mo 3 cua so subscriber (Finance, Notification, Analytics)...
start "Sub-Finance" cmd /k "chcp 65001 >nul && %PY% scenario2_pubsub\subscriber.py Finance q.pubsub.finance"
start "Sub-Notification" cmd /k "chcp 65001 >nul && %PY% scenario2_pubsub\subscriber.py Notification q.pubsub.notification"
start "Sub-Analytics" cmd /k "chcp 65001 >nul && %PY% scenario2_pubsub\subscriber.py Analytics q.pubsub.analytics"
timeout /t 6 /nobreak >nul

echo [4/7] Phat 6 su kien (publisher)...
%PY% scenario2_pubsub\publisher.py
echo Cho subscriber xu ly xong (12 giay)...
timeout /t 12 /nobreak >nul

echo [5/7] Bat them Audit subscriber (khong sua publisher)...
start "Sub-Audit" cmd /k "chcp 65001 >nul && %PY% scenario2_pubsub\subscriber.py Audit q.pubsub.audit"
timeout /t 5 /nobreak >nul

echo [6/7] Phat su kien moi SV2026007...
%PY% scenario2_pubsub\trigger_new_event.py
timeout /t 10 /nobreak >nul

echo [7/7] Kiem chung log:
%PY% tools\verify_logs.py 2
echo.
echo Xong. Cac cua so Sub-* van mo de chup anh. Dong chung bang Ctrl+C roi dong cua so.
pause
