@echo off
setlocal
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0PPTC_Compat\apply_compat.ps1"
set "RC=%ERRORLEVEL%"
echo.
if not "%RC%"=="0" (
  echo [FAILED] Compatibility was not applied. See messages above.
) else (
  echo [OK] HUD + Free-Transmog PPTC compatibility applied.
)
echo.
pause
exit /b %RC%
