@echo off
setlocal
set "PY=%~dp0python\python.exe"
if not exist "%PY%" set "PY=python.exe"
"%PY%" -X utf8 "%~dp0PPTC_Compat\regenerate_compat.py" %*
set "RC=%ERRORLEVEL%"
echo.
if not "%RC%"=="0" (
  echo [FAILED] Regeneration did not complete. See messages above.
) else (
  echo [OK] PPTC compatibility regenerated for the current Overhaul files.
)
echo.
pause
exit /b %RC%
