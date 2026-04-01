@echo off
setlocal

set "ROOT=%~dp0"
set "BACKEND_DIR=%ROOT%backend"
set "FRONTEND_DIR=%ROOT%frontend"
set "BACKEND_PORT=8000"
set "FRONTEND_PORT=5173"

echo [1/4] Stopping any existing servers on ports %BACKEND_PORT% and %FRONTEND_PORT%...
for /f "tokens=5" %%a in ('netstat -aon 2^>nul ^| find "LISTENING" ^| find ":%BACKEND_PORT%"') do (
    echo Killing PID %%a on port %BACKEND_PORT%
    taskkill /f /pid %%a >nul 2>&1
)
for /f "tokens=5" %%a in ('netstat -aon 2^>nul ^| find "LISTENING" ^| find ":%FRONTEND_PORT%"') do (
    echo Killing PID %%a on port %FRONTEND_PORT%
    taskkill /f /pid %%a >nul 2>&1
)
timeout /t 2 /nobreak >nul

echo [2/4] Clearing Python bytecode cache...
for /d /r "%BACKEND_DIR%" %%d in (__pycache__) do @if exist "%%d" rd /s /q "%%d" 2>nul

echo [3/4] Verifying directories...
if not exist "%BACKEND_DIR%\api.py" (
    echo [ERROR] Backend not found at: %BACKEND_DIR%
    pause & exit /b 1
)
if not exist "%FRONTEND_DIR%\package.json" (
    echo [ERROR] Frontend not found at: %FRONTEND_DIR%
    pause & exit /b 1
)

set "PYTHON_EXE=%BACKEND_DIR%\.venv\Scripts\python.exe"
if not exist "%PYTHON_EXE%" (
    echo [WARN] .venv not found, falling back to system python
    set "PYTHON_EXE=python"
)

echo [4/4] Starting servers...
echo Python: %PYTHON_EXE%
echo Backend dir: %BACKEND_DIR%

start "CARELOOP Backend" cmd /k "echo Starting backend... && cd /d "%BACKEND_DIR%" && "%PYTHON_EXE%" -m uvicorn api:app --reload --host 127.0.0.1 --port %BACKEND_PORT% || (echo. && echo [ERROR] Backend failed to start - check above for errors && pause)"

echo Waiting 4 seconds for backend to initialize...
timeout /t 4 /nobreak >nul

start "CARELOOP Frontend" cmd /k "echo Starting frontend... && cd /d "%FRONTEND_DIR%" && npm run dev -- --host 0.0.0.0 --port %FRONTEND_PORT% || (echo. && echo [ERROR] Frontend failed to start && pause)"

echo.
echo ========================================================
echo  Backend:   http://127.0.0.1:%BACKEND_PORT%
echo  Frontend:  http://localhost:%FRONTEND_PORT%
echo ========================================================
echo Both windows opened. Check them for any startup errors.
pause
endlocal
