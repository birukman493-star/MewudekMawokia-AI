@echo off
cd /d "%~dp0"
echo Starting SafeMotion AI server...
.\.venv\Scripts\uvicorn.exe app.main:app --reload
pause