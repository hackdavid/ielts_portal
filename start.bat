@echo off
setlocal
title IELTS Portal
cd /d "%~dp0"
set "URL=http://127.0.0.1:8000/accounts/login/"
rem OneDrive folders do not support uv's default hard links.
set "UV_LINK_MODE=copy"

set "UV=uv"
where uv >nul 2>nul
if not errorlevel 1 goto have_uv
set "UV=%USERPROFILE%\.local\bin\uv.exe"
if exist "%UV%" goto have_uv
echo.
echo uv was not found. Install it once by pasting this line into PowerShell:
echo   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
echo Then close this window and open start.bat again.
echo.
pause
exit /b 1

:have_uv
echo Checking packages. The first run can take a few minutes...
"%UV%" sync --frozen
if errorlevel 1 goto failed
"%UV%" run --no-sync python scripts/setup_demo_data.py
if errorlevel 1 goto failed

echo.
echo   Open:     %URL%
echo   Student:  student / student12345
echo   PTE:      learner / learner12345
echo   History:  anjali  / anjali12345
echo   Client:   teacher / teacher12345
echo   Admin:    admin   / admin12345
echo.
echo   Keep this window open while you test. Press Ctrl+C to stop.
echo.
start "" /min powershell -NoProfile -Command "for ($i=0; $i -lt 60; $i++) { try { $c = New-Object Net.Sockets.TcpClient('127.0.0.1', 8000); $c.Close(); Start-Process '%URL%'; break } catch { Start-Sleep 1 } }"
"%UV%" run --no-sync python manage.py runserver 127.0.0.1:8000
if errorlevel 1 goto failed
exit /b 0

:failed
echo.
echo Something went wrong. Copy the text above and send it to Claude.
pause
exit /b 1
