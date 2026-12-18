@echo off
setlocal
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0PPTC_Compat\restore_original.ps1"
set "RC=%ERRORLEVEL%"
echo.
if not "%RC%"=="0" (
  echo [FAILED] Restore did not complete. See messages above.
) else (
  echo [OK] Original Overhaul PPTC files restored.
)
echo.
pause
exit /b %RC%
