@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
if not exist ".venv\Scripts\python.exe" goto :setup
if not exist "mansecalendar\__main__.py" goto :setup
".venv\Scripts\python.exe" -E -s -B -m mansecalendar --gui
set "rc=%errorlevel%"
if not "%rc%"=="0" goto :setup
popd
exit /b 0

:setup
echo Unable to start the app. Run install_python_env.bat and see docs\PYTHON_SETUP.md.
popd
pause
exit /b 1
