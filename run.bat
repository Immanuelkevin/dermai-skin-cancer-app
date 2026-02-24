@echo off
echo.
echo  ================================
echo   DermAI - Skin Cancer Detection
echo  ================================
echo.

:: Check if venv exists
if not exist "venv\Scripts\python.exe" (
    echo [INFO] Creating virtual environment...
    python -m venv venv
    echo [INFO] Installing dependencies...
    venv\Scripts\pip install pillow --pre
    venv\Scripts\pip install fastapi==0.109.0 uvicorn==0.27.0 python-multipart==0.0.9 google-generativeai==0.8.3 python-dotenv==1.0.0 httpx==0.26.0
    echo.
)

echo [INFO] Starting DermAI server...
echo [INFO] Open your browser at: http://localhost:8000
echo [INFO] Press CTRL+C to stop the server
echo.
venv\Scripts\python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
