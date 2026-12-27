@echo off
setlocal DisableDelayedExpansion
call "%~dp0install_python_env.bat" %*
exit /b %errorlevel%
