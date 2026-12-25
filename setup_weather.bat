@echo off
REM Weather step in one command: setup_weather.bat --push
setlocal
cd /d "%~dp0"
set UV_PYTHON=3.14
set "PATH=%USERPROFILE%\.local\bin;%PATH%"
where uv >nul 2>nul
if errorlevel 1 powershell -NoProfile -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
uv sync --locked || goto :fail
uv run python scripts\setup_weather.py %* || goto :fail
exit /b 0
:fail
echo Setup stopped. Copy the messages above and send them.
exit /b 1
