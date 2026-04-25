@echo off
REM IGCSE Chapter Sorter - Setup Script for Windows
REM This script sets up both backend and frontend for local development

setlocal enabledelayedexpansion

echo ===================================
echo IGCSE Computer Science Chapter Sorter
echo Local Development Setup
echo ===================================
echo.

REM Check Python
echo Checking Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo Python not found. Please install Python 3.8+
    exit /b 1
)
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo Python %PYTHON_VERSION% found
echo.

REM Check Node
echo Checking Node.js...
node --version >nul 2>&1
if errorlevel 1 (
    echo Node.js not found. Please install Node.js 16+
    exit /b 1
)
for /f %%i in ('node --version') do set NODE_VERSION=%%i
echo Node.js %NODE_VERSION% found
echo.

REM Setup Backend
echo ================================
echo Setting up Backend...
echo ================================
cd backend
echo Installing Python dependencies...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo Failed to install backend dependencies
    exit /b 1
)
echo Backend dependencies installed
cd ..
echo.

REM Setup Frontend
echo ================================
echo Setting up Frontend...
echo ================================
cd frontend
echo Installing npm dependencies...
call npm install
if errorlevel 1 (
    echo Failed to install frontend dependencies
    exit /b 1
)
echo Frontend dependencies installed

if not exist .env.local (
    echo VITE_API_BASE_URL=http://127.0.0.1:8000 > .env.local
    echo Created .env.local
)
cd ..
echo.

echo ================================
echo Setup Complete!
echo ================================
echo.
echo Next steps:
echo.
echo 1. Terminal 1 - Start Backend:
echo    cd backend
echo    uvicorn app.main:app --reload
echo.
echo 2. Terminal 2 - Start Frontend:
echo    cd frontend
echo    npm run dev
echo.
echo 3. Open: http://127.0.0.1:5173
echo.
pause
