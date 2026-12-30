@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
set "PYLAUNCHER_ALLOW_INSTALL="
set "PYLAUNCHER_ALWAYS_INSTALL="
set "NoDefaultCurrentDirectoryInExePath=1"
set "TCL_LIBRARY="
set "TK_LIBRARY="
set "TCLLIBPATH="
set "smoke="
if /i "%~1"=="--smoke" set "smoke=--smoke"
set "ps=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
set "probe=import sys,sysconfig; sys.exit(1) if sys.implementation.name!='cpython' or sys.version_info[:3]!=(3,14,11) or sysconfig.get_platform()!='win-amd64' else None; import tkinter,venv,ensurepip,sqlite3,ssl,pyexpat; sys.exit(1) if ssl.OPENSSL_VERSION.split()[1]!='3.5.10' or pyexpat.EXPAT_VERSION!='expat_2.11.0' or tkinter.TclVersion!=9.0 or tkinter.TkVersion!=9.0 else None; tkinter.Tk().destroy()"
set "checksum=3cc72b5a42e613a1927f9fcf8c595760164fb488ec86db37bda4d6c6f0e75d6e"
rem Use the Windows display language, independently of the regional date/number format.
set "messages=$lang='en'; try { if ([Globalization.CultureInfo]::CurrentUICulture.TwoLetterISOLanguageName -eq 'ko') { $lang='ko' } } catch { $lang='en' }; $msg=(Get-Content -LiteralPath scripts\build_messages.json -Raw -Encoding UTF8 | ConvertFrom-Json).$lang;"
set "rc=1"
pushd "%~dp0" || exit /b 1
if not exist "scripts\build_manager.py" goto :error
if not exist "scripts\build_messages.json" goto :error

if not defined smoke "%ps%" -NoLogo -NoProfile -NonInteractive -Command "%messages% Write-Output $msg.checking" 2>nul
set "manager_args="
set "manager_python=.venv-runtime-31411\python.exe"
if exist ".venv-runtime-31411" (
    "%ps%" -NoLogo -NoProfile -NonInteractive -Command ^
      "$ErrorActionPreference='Stop'; try {" ^
      "  foreach ($p in '.venv-runtime-31411','.venv-runtime-31411\.momo-runtime','.venv-runtime-31411\python.exe') {" ^
      "    if ((Get-Item -Force -LiteralPath $p).Attributes -band [IO.FileAttributes]::ReparsePoint) { exit 1 }" ^
      "  }; if ((Get-Content -Raw -LiteralPath '.venv-runtime-31411\.momo-runtime') -ne $env:checksum) { exit 1 }" ^
      "} catch { exit 1 }" 2>nul
    if errorlevel 1 goto :error
    "%manager_python%" -I -B -c "%probe%" >nul 2>&1
    if not errorlevel 1 if errorlevel 0 goto :launch
)
set "manager_python=py.exe"
py.exe -3.14 -I -B -c "%probe%" >nul 2>&1
if not errorlevel 1 if errorlevel 0 (
    set "manager_args=-3.14"
    goto :launch
)
rem Skip the Windows Store launcher alias and try actual Python installations on PATH.
for /f "delims=" %%P in ('%SystemRoot%\System32\where.exe $PATH:python.exe 2^>nul') do (
    if /i not "%%~fP"=="%LOCALAPPDATA%\Microsoft\WindowsApps\python.exe" (
        "%%~fP" -I -B -c "%probe%" >nul 2>&1
        if not errorlevel 1 if errorlevel 0 (
            set "manager_python=%%~fP"
            goto :launch
        )
    )
)
if defined smoke goto :error
if exist ".venv-runtime-31411" goto :error

rem A fixed command uses stock Windows PowerShell without changing execution policy.
"%ps%" -NoLogo -NoProfile -NonInteractive -Command ^
  "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue';" ^
  "try {" ^
  "  Add-Type -AssemblyName System.Windows.Forms; Add-Type -AssemblyName System.IO.Compression.FileSystem;" ^
  "  %messages%" ^
  "  if ([Windows.Forms.MessageBox]::Show($msg.download,$msg.title,'OKCancel','Question','Button2') -ne 'OK') { exit 2 }" ^
  "  Write-Output $msg.preparing;" ^
  "  $base=(Get-Location).Path; $runtime=Join-Path $base '.venv-runtime-31411';" ^
  "  $tmp=Join-Path $base ('.venv-runtime-31411-'+[guid]::NewGuid());" ^
  "  $zip=Join-Path $tmp 'python.zip'; $stage=Join-Path $tmp 'runtime';" ^
  "  [void](New-Item -ItemType Directory -Path $tmp);" ^
  "  try {" ^
  "    Invoke-WebRequest -UseBasicParsing -TimeoutSec 180 -Uri 'https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.zip' -OutFile $zip;" ^
  "    $sha=[Security.Cryptography.SHA256]::Create(); $stream=[IO.File]::OpenRead($zip);" ^
  "    try { $hash=[BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-','') } finally { $stream.Dispose(); $sha.Dispose() }" ^
  "    if ($hash -ne $env:checksum) { throw 'checksum' }" ^
  "    [IO.Compression.ZipFile]::ExtractToDirectory($zip,$stage);" ^
  "    & (Join-Path $stage 'python.exe') -I -B -c $env:probe *> $null;" ^
  "    if ($LASTEXITCODE -ne 0) { throw 'runtime' }" ^
  "    if ([IO.Path]::GetDirectoryName([IO.Path]::GetFullPath($runtime)) -ne $base) { throw 'destination' }" ^
  "    [IO.File]::WriteAllText((Join-Path $stage '.momo-runtime'),$env:checksum);" ^
  "    [IO.Directory]::Move($stage,$runtime);" ^
  "  } finally {" ^
  "    if ([IO.Path]::GetDirectoryName([IO.Path]::GetFullPath($tmp)) -eq $base) { Remove-Item -LiteralPath $tmp -Recurse -Force }" ^
  "  }" ^
  "} catch { exit 1 }"
set "rc=%errorlevel%"
if "%rc%"=="2" goto :done
if not "%rc%"=="0" goto :error
set "manager_python=.venv-runtime-31411\python.exe"

:launch
"%manager_python%" %manager_args% -I -B "scripts\build_manager.py" %smoke% 2>nul
set "rc=%errorlevel%"
if "%rc%"=="0" goto :done

:error
if defined smoke goto :done
"%ps%" -NoLogo -NoProfile -NonInteractive -Command ^
  "$ErrorActionPreference='Stop'; %messages% Write-Output $msg.error;" ^
  "Add-Type -AssemblyName System.Windows.Forms;" ^
  "[void][Windows.Forms.MessageBox]::Show($msg.error,$msg.title,'OK','Error')" 2>nul
if errorlevel 1 (
    echo [!] Windows PowerShell / scripts\build_messages.json
    pause
)
:done
popd
exit /b %rc%
