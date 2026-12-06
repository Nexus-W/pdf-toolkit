@echo off
chcp 65001 >nul
cd /d "%~dp0"

set "PY="

rem 1) python on PATH that actually runs
python --version >nul 2>nul
if not errorlevel 1 set "PY=python"

rem 2) Python bundled with WorkBuddy (newest version folder)
if not defined PY (
    for /f "delims=" %%D in ('dir /b /ad /o-n "%USERPROFILE%\.workbuddy\binaries\python\versions" 2^>nul') do (
        if not defined PY if exist "%USERPROFILE%\.workbuddy\binaries\python\versions\%%D\python.exe" (
            set "PY=%USERPROFILE%\.workbuddy\binaries\python\versions\%%D\python.exe"
        )
    )
)

rem 3) common Python install locations
if not defined PY (
    for %%P in (
        "C:\Python313\python.exe"
        "C:\Python312\python.exe"
        "C:\Python311\python.exe"
        "%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
        "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
        "%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
    ) do (
        if not defined PY if exist %%P set "PY=%%P"
    )
)

if not defined PY (
    echo.
    echo [ERROR] Python not found.
    echo Install Python first, or edit this file and set PY to the full path of python.exe
    echo.
    pause
    exit /b 1
)

echo Using: %PY%
echo.

"%PY%" pdf_unlock.py %*
echo.
pause
