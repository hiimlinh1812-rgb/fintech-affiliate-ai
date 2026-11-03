@echo off
chcp 65001 >nul
title Fintech Affiliate AI
echo ===================================================
echo     KHỞI ĐỘNG FINTECH AFFILIATE MARKETING AI
echo ===================================================
cd /d "%~dp0"

echo [1/2] Đang khởi động Mock API Server (Port 8001)...
start "Fintech Mock API (Port 8001)" cmd /k ".\venv\Scripts\python.exe -m uvicorn api.mock_api:app --reload --port 8001"

timeout /t 3 /nobreak >nul

echo [2/2] Đang khởi động Web Dashboard Streamlit (Port 8501)...
start "Fintech Web Dashboard (Port 8501)" cmd /k ".\venv\Scripts\python.exe -m streamlit run app.py"

echo ===================================================
echo Hệ thống đang mở trên trình duyệt: http://localhost:8501
echo Mock API Docs (Swagger): http://127.0.0.1:8001/docs
echo ===================================================
pause
