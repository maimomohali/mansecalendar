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
$database = Join-Path $data 'saju_records.sqlite3'
$script:upgradeDbHash = ''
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

function Invoke-Installer([ValidateSet('/i', '/x')][string]$Operation, [string]$Installer = $package.FullName) {
    $arguments = @($Operation, ('"{0}"' -f $Installer), '/qn', '/norestart')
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
    if ($script:upgradeDbHash) {
        if (-not (Test-Path -LiteralPath $database -PathType Leaf) -or (Get-FileHash $database -Algorithm SHA256).Hash -cne $script:upgradeDbHash) {
            throw 'Encrypted synthetic record changed during upgrade.'
        }
    } elseif (Test-Path -LiteralPath $database) {
        throw 'The app created a database without a save request.'
    }
}

function Assert-AppVersion([string]$Expected) {
    $info = [Diagnostics.FileVersionInfo]::GetVersionInfo($exe)
    $version = '{0}.{1}.{2}.{3}' -f $info.FileMajorPart, $info.FileMinorPart, $info.FileBuildPart, $info.FilePrivatePart
    if ($version -cne "$Expected.0") { throw "Expected EXE version $Expected.0, found $version." }
}

function Test-Shortcut([string]$Link, [string]$ExpectedVersion = '') {
    if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'The app executable is missing.' }
    # WScript.Shell can lose non-ANSI shortcut names on an English runner.
    $shell = New-Object -ComObject Shell.Application
    foreach ($path in $links) {
        $location = if ($path -eq $links[0]) { 'Desktop' } else { 'Start menu' }
        if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
            throw "$location shortcut is missing."
        }
        $container = $shell.NameSpace([IO.Path]::GetDirectoryName($path))
        $item = $container.ParseName([IO.Path]::GetFileName($path))
        $target = $item.GetLink.Path
        if ($target -ine $exe) {
            $matchesProperty = $item.ExtendedProperty('System.Link.TargetParsingPath') -ieq $exe
            $sameName = [IO.Path]::GetFileName($target) -ieq [IO.Path]::GetFileName($exe)
            throw "$location shortcut target differs. Property matches: $matchesProperty. Name matches: $sameName."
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
                $wrongVersion = $ExpectedVersion -and -not $app.MainWindowTitle.EndsWith("v$ExpectedVersion")
                if (-not $app.CloseMainWindow() -or -not $app.WaitForExit(15000) -or $app.ExitCode -ne 0) {
                    throw 'The home window failed to close cleanly.'
                }
                if ($wrongVersion) { throw 'Unexpected application version in the home window.' }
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
$testUpgrade = $package.Name -ceq 'MomoManseCalendar-Setup-0.5.2.msi'
foreach ($link in $links) {
    Invoke-Installer '/i'
    try {
        if ($testUpgrade) { Assert-AppVersion '0.5.2' }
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

function Remove-TestMarker {
    # Remove only our marker and empty directories. Unexpected leftovers fail the test.
    Assert-Marker
    Remove-Item -LiteralPath $marker
    if ($script:upgradeDbHash) {
        Remove-Item -LiteralPath $database
        $script:upgradeDbHash = ''
    }
    [IO.Directory]::Delete($data, $false)
    [IO.Directory]::Delete($folder, $false)
}

Remove-TestMarker
Write-Output 'MSI install, desktop launch, uninstall, reinstall, Start menu launch and data preservation passed.'

# This pair is pinned intentionally. A future target needs its own pinned baseline source.
if ($testUpgrade) {
    $previous = Join-Path $env:GITHUB_WORKSPACE 'previous-src\dist\MomoManseCalendar-Setup-0.5.1.msi'
    if (-not (Test-Path -LiteralPath $previous -PathType Leaf)) { throw 'Missing locally built baseline.' }
    Assert-AppAbsent
    if (Test-Path -LiteralPath $folder) { throw 'Upgrade test requires a clean profile.' }
    Invoke-Installer '/i' $previous
    $active = $previous
    try {
        Assert-AppVersion '0.5.1'
        Test-Shortcut $links[0] '0.5.1'
        if (Test-Path -LiteralPath $data) { throw 'The baseline created local_data on first launch.' }
        [void](New-Item -ItemType Directory -Path $data)
        [IO.File]::WriteAllText($marker, $token)

        $previousPython = Join-Path $env:RUNNER_TEMP 'previous-venv\Scripts\python.exe'
        $upgradeScript = Join-Path $env:GITHUB_WORKSPACE 'tests\windows_upgrade_records.py'
        $previousSource = Join-Path $env:GITHUB_WORKSPACE 'previous-src'
        & $previousPython -B $upgradeScript create $previousSource $database
        if ($LASTEXITCODE) { throw 'Synthetic DPAPI baseline record creation failed.' }
        $script:upgradeDbHash = (Get-FileHash $database -Algorithm SHA256).Hash

        # Install over v0.5.1 without first removing it.
        Invoke-Installer '/i'
        $active = $package.FullName
        Assert-AppVersion '0.5.2'
        & python -B $upgradeScript verify $env:GITHUB_WORKSPACE $database
        if ($LASTEXITCODE) { throw 'Encrypted baseline record did not open with updated runtime.' }
        Assert-Marker
        foreach ($link in $links) {
            Test-Shortcut $link '0.5.2'
            Assert-Marker
        }
    } finally {
        Invoke-Installer '/x' $active
    }
    Assert-AppAbsent
    Remove-TestMarker
    Write-Output 'Verified v0.5.1 to v0.5.2 upgrade, shortcut launches, data preservation and removal.'
}
