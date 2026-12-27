@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
set "PYLAUNCHER_ALLOW_INSTALL="
set "PYLAUNCHER_ALWAYS_INSTALL="
set "NoDefaultCurrentDirectoryInExePath=1"
set "rc=1"
pushd "%~dp0" || goto :no_folder
if not exist "requirements.txt" goto :missing
if not exist "mansecalendar\__main__.py" goto :missing
if exist ".venv\Scripts\python.exe" goto :verify
if exist ".venv" goto :invalid

echo [1/3] Looking for Python 3.12 or newer with Tcl/Tk...
set "probe=import sys, tkinter, sqlite3, venv, ensurepip; sys.exit(sys.version_info[:2] < (3, 12))"
py -3 -I -c "%probe%" >nul 2>&1
if not errorlevel 1 goto :launcher
python -I -c "%probe%" >nul 2>&1
if errorlevel 1 goto :no_python
python -I -m venv ".venv"
if errorlevel 1 goto :invalid
goto :verify

:launcher
py -3 -I -m venv ".venv"
if errorlevel 1 goto :invalid

:verify
set "envpython=.venv\Scripts\python.exe"
"%envpython%" -I -c "import sys, sqlite3, tkinter, pip, pathlib; v = pathlib.Path('.venv'); sys.exit(sys.version_info[:2] < (3, 12) or sys.prefix == sys.base_prefix or v.is_symlink() or v.is_junction() or not v.samefile(sys.prefix))"
if errorlevel 1 goto :invalid
echo [2/3] Installing the pinned packages in .venv...
"%envpython%" -I -m pip --isolated --disable-pip-version-check --no-input install --require-hashes --only-binary=:all: -r "requirements.txt"
if errorlevel 1 goto :failed
echo [3/3] Checking dependencies...
"%envpython%" -I -m pip --isolated --disable-pip-version-check check
if errorlevel 1 goto :failed
echo Setup complete. Double-click run_gui.bat to open the app.
set "rc=0"
goto :done

:no_python
echo Python 3.12 or newer with Tcl/Tk is required. See https://www.python.org/downloads/windows/
goto :help
:invalid
echo Could not create or verify .venv. Use a fresh copy of the source in a writable folder.
goto :help
:missing
echo Source files are missing. Extract the entire ZIP before running setup.
goto :help
:failed
echo Package installation or verification failed. Check the messages above.
:help
echo See docs\PYTHON_SETUP.md for help. Keep your existing files.
:done
popd
goto :finish
:no_folder
echo Unable to open the source folder.
:finish
if /i not "%~1"=="--no-pause" pause
exit /b %rc%
