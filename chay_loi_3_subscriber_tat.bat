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
echo === TINH HUONG LOI 3: Subscriber tat roi bat lai (queue ben vung giu message) ===
del /q logs\sub-*.log 2>nul
%PY% tools\reset_pubsub.py

echo [1] Mo 3 subscriber...
start "Sub-Finance" cmd /k "chcp 65001 >nul && %PY% scenario2_pubsub\subscriber.py Finance q.pubsub.finance"
start "Sub-Notification" cmd /k "chcp 65001 >nul && %PY% scenario2_pubsub\subscriber.py Notification q.pubsub.notification"
start "Sub-Analytics" cmd /k "chcp 65001 >nul && %PY% scenario2_pubsub\subscriber.py Analytics q.pubsub.analytics"
timeout /t 6 /nobreak >nul

echo [2] TAT Notification Subscriber (gia lap dich vu sap)...
taskkill /F /T /FI "WINDOWTITLE eq Sub-Notification*" >nul 2>&1
timeout /t 2 /nobreak >nul

echo [3] Phat 6 su kien khi Notification dang tat...
%PY% scenario2_pubsub\publisher.py
timeout /t 10 /nobreak >nul

echo [4] BAT LAI Notification Subscriber (se nhan 6 message da cho san trong queue)...
start "Sub-Notification" cmd /k "chcp 65001 >nul && %PY% scenario2_pubsub\subscriber.py Notification q.pubsub.notification"
timeout /t 12 /nobreak >nul

echo.
%PY% tools\verify_logs.py 2
echo Xong. Cac cua so Sub-* van mo de chup anh.
pause
