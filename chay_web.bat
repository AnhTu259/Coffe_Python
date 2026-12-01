@echo off
chcp 65001 >nul
cd /d %~dp0
title DazzyCoffee
if not exist .venv\Scripts\python.exe (
  echo [1/2] Tao moi truong ao .venv ...
  py -3 -m venv .venv || python -m venv .venv
  echo [2/2] Cai thu vien ...
  .venv\Scripts\python.exe -m pip install -r requirements.txt
)
if not exist backend\.env copy backend\.env.example backend\.env >nul
if not exist frontend\.env copy frontend\.env.example frontend\.env >nul
if not exist admin\.env copy admin\.env.example admin\.env >nul

echo Dang khoi dong DazzyCoffee (3 cua so)...
start "BACKEND API - cong 5000" cmd /k "cd /d %~dp0backend && ..\.venv\Scripts\python.exe run.py"
timeout /t 5 /nobreak >nul
start "FRONTEND khach hang - cong 3000" cmd /k "cd /d %~dp0frontend && ..\.venv\Scripts\python.exe run.py"
start "ADMIN - cong 4173" cmd /k "cd /d %~dp0admin && ..\.venv\Scripts\python.exe run.py"
timeout /t 4 /nobreak >nul
start "" http://127.0.0.1:3000
start "" http://127.0.0.1:4173
echo Da mo trinh duyet. Dong 3 cua so den de tat web.
