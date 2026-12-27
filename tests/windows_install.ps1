# A real per-user installation test. Never run against a developer's profile.
param([Parameter(Mandatory)][string]$Msi)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

if ($env:GITHUB_ACTIONS -cne 'true' -or $env:RUNNER_ENVIRONMENT -cne 'github-hosted' -or
    $env:RUNNER_OS -cne 'Windows' -or [Environment]::OSVersion.Platform -ne 'Win32NT') {
    throw 'This test requires a disposable GitHub-hosted Windows runner.'
}

$package = Get-Item -LiteralPath $Msi
if ($package.PSIsContainer -or $package.Extension -ine '.msi') { throw 'Expected an MSI file.' }
$folder = Join-Path $env:LOCALAPPDATA 'Programs\MomoManseCalendar'
$exe = Join-Path $folder 'MomoManseCalendar.exe'
$data = Join-Path $folder 'local_data'
$marker = Join-Path $data 'ci-preservation-test.txt'
$token = [guid]::NewGuid().ToString()
$links = @(
    Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) '모모의 만세력.lnk'
    Join-Path ([Environment]::GetFolderPath('Programs')) '모모의 만세력.lnk'
)

function Assert-AppAbsent {
    if (Get-Process -Name MomoManseCalendar -ErrorAction SilentlyContinue) {
        throw 'The application is already running.'
    }
    foreach ($path in @($exe) + $links) {
        if (Test-Path -LiteralPath $path) { throw 'Found an existing executable or shortcut.' }
    }
}

function Invoke-Installer([ValidateSet('/i', '/x')][string]$Operation) {
    $arguments = @($Operation, ('"{0}"' -f $package.FullName), '/qn', '/norestart')
    $msiProcess = Start-Process -FilePath (Join-Path ([Environment]::SystemDirectory) 'msiexec.exe') -ArgumentList $arguments -WindowStyle Hidden -PassThru -Wait
    if ($msiProcess.ExitCode -ne 0) {
        throw "Windows Installer $Operation returned $($msiProcess.ExitCode)."
    }
}

function Assert-Marker {
    if (-not (Test-Path -LiteralPath $marker -PathType Leaf) -or
        [IO.File]::ReadAllText($marker) -cne $token) {
        throw 'Installation or removal changed the synthetic data.'
    }
    if (Test-Path -LiteralPath (Join-Path $data 'saju_records.sqlite3')) {
        throw 'The app created a database without a save request.'
    }
}

function Test-Shortcut([string]$Link) {
    if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'The app executable is missing.' }
    $shell = New-Object -ComObject WScript.Shell
    foreach ($path in $links) {
        $location = if ($path -eq $links[0]) { 'Desktop' } else { 'Start menu' }
        if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
            # Inspect only links to this test app. Do not print machine paths.
            $candidates = @(Get-ChildItem -LiteralPath (Split-Path $path) -Filter *.lnk |
                Where-Object { $shell.CreateShortcut($_.FullName).TargetPath -ieq $exe })
            foreach ($candidate in $candidates) {
                $codes = [int[]][char[]]$candidate.BaseName
                Write-Output "$location app link character codes: $codes"
            }
            throw "$location shortcut is missing. App links found: $($candidates.Count)"
        }
        $target = $shell.CreateShortcut($path).TargetPath
        if ($target -ine $exe) {
            $valid = Test-Path -LiteralPath $target -PathType Leaf
            $sameName = [IO.Path]::GetFileName($target) -ieq [IO.Path]::GetFileName($exe)
            throw "$location shortcut target differs. Target present: $valid. Name matches: $sameName."
        }
    }

    # Exercise the actual link. A startup error dialog has no version in its title.
    $app = $null
    try {
        Start-Process -FilePath $Link
        $timer = [Diagnostics.Stopwatch]::StartNew()
        do {
            Start-Sleep -Milliseconds 250
            $app = Get-Process -Name MomoManseCalendar -ErrorAction SilentlyContinue |
                Where-Object { $_.Path -ieq $exe } | Select-Object -First 1
            if ($app -and $app.MainWindowTitle -match '^모모의 만세력\s+v\d+\.\d+\.\d+$') {
                # Hold a handle so ExitCode remains available after a quick close.
                [void]$app.Handle
                if (-not $app.CloseMainWindow() -or -not $app.WaitForExit(15000) -or $app.ExitCode -ne 0) {
                    throw 'The home window failed to close cleanly.'
                }
                return
            }
        } while ($timer.Elapsed.TotalSeconds -lt 60)
        throw 'The versioned home window did not open.'
    } finally {
        if ($app -and -not $app.HasExited) {
            $app.Kill()
            [void]$app.WaitForExit(5000)
        }
    }
}

Assert-AppAbsent
if (Test-Path -LiteralPath $folder) { throw 'Test requires a clean installation directory.' }
foreach ($link in $links) {
    Invoke-Installer '/i'
    try {
        if ($link -eq $links[0]) {
            if (Test-Path -LiteralPath $data) { throw 'Installer created local_data.' }
            Test-Shortcut $link
            if (Test-Path -LiteralPath $data) { throw 'First launch created local_data.' }
            [void](New-Item -ItemType Directory -Path $data)
            [IO.File]::WriteAllText($marker, $token)
        } else {
            Assert-Marker
            Test-Shortcut $link
            Assert-Marker
        }
    } finally {
        Invoke-Installer '/x'
    }
    Assert-AppAbsent
    Assert-Marker
}

# Only remove our own marker and empty directories. Unexpected leftovers fail the test.
Remove-Item -LiteralPath $marker
[IO.Directory]::Delete($data, $false)
[IO.Directory]::Delete($folder, $false)
Write-Output 'MSI install, desktop launch, uninstall, reinstall, Start menu launch and data preservation passed.'
