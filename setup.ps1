<#
.SYNOPSIS
    Sets up Scribby on a Windows machine: creates the two Python environments
    next to this script and installs the pinned dependencies into them.

.DESCRIPTION
    Creates, next to this script ($PSScriptRoot):
      venv312   the engine environment (faster-whisper, pyannote.audio, PyTorch)
      venv_gui  the GUI environment (PySide6, summarization with llama.cpp)
    The folder names are fixed on purpose: the application derives its paths
    from them.

    Runs as a normal user and NEVER needs administrator rights. It does not
    change the PowerShell execution policy, the registry, PATH or any
    system-wide setting, and it never executes downloaded text as code. It only
    creates files inside this folder (including the "Uninstall Scribby"
    shortcut), plus a log in %TEMP% and, if you pass -CreateShortcut, the
    Start menu and desktop shortcuts.

    Network access (nothing else is contacted):
      pypi.org / files.pythonhosted.org          Python packages (pip)
      download.pytorch.org                       the CUDA 13.0 build of PyTorch (index)
      download-r2.pytorch.org                    the PyTorch wheel files (the index links there)
      github.com / release-assets.githubusercontent.com  the llama-cpp-python CUDA wheel
    The downloads total several GB (the PyTorch wheel alone is about 1.9 GB) and
    the two environments occupy about 7.5 GB on disk (5.6 GB + 1.8 GB measured on
    the development machine). Part of that is for the optional summarization
    feature: NVIDIA's cuBLAS 13 libraries (the pip packages nvidia-cublas and
    nvidia-cuda-nvrtc, about 430 MB to download, about 586 MB on disk) come from
    PyPI under NVIDIA's own licence; they spare you from installing the CUDA
    Toolkit. AI models are NOT downloaded here; each is fetched
    on first use (Whisper from Hugging Face, the diarization model after you
    accept its terms).

    If "running scripts is disabled on this system" appears, run it like this
    (affects only this one run, changes no setting):
      powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
    If the folder came from a downloaded ZIP and Windows blocks the file, run
    Unblock-File .\setup.ps1 first (or Properties > Unblock on the ZIP before
    extracting it).

    Exit codes:
      0  success (warnings may have been printed)
      1  unexpected error
      2  a prerequisite is missing (Windows, Python 3.12, disk space, files)
      3  creating or removing a virtual environment failed
      4  installing packages failed
      5  the install finished but a verification step failed
      6  invalid parameters

.PARAMETER DryRun
    Print every check and every step that would run; change nothing and write no
    log file.
.PARAMETER SkipEngine
    Do not set up venv312 (transcription engine).
.PARAMETER SkipGui
    Do not set up venv_gui (the window; summarization).
.PARAMETER CreateShortcut
    Also create a "Scribby" shortcut in the Start menu and on the desktop. Off by
    default. An existing "Scribby" shortcut that belongs to something else is
    kept, not replaced. To remove Scribby with its shortcuts, double-click
    "Uninstall Scribby" in this folder.
.PARAMETER Recreate
    Delete the selected environment folder(s) and build them again from scratch.
    Without it an existing environment is kept and only brought up to the pinned
    state (pip skips what is already installed).
.PARAMETER PythonExe
    Full path of a Python 3.12 interpreter, for the case that the "py" launcher is
    not installed. Normally not needed.

.EXAMPLE
    .\setup.ps1
.EXAMPLE
    .\setup.ps1 -DryRun
.EXAMPLE
    .\setup.ps1 -CreateShortcut
#>
[CmdletBinding()]
param(
    [switch]$DryRun,
    [switch]$SkipGui,
    [switch]$SkipEngine,
    [switch]$CreateShortcut,
    [switch]$Recreate,
    [string]$PythonExe,
    # Test hook: create the environments and stop (no package installs).
    [Parameter(DontShow)]
    [switch]$VenvOnly,
    # Test hook: create only the shortcuts and stop. Needs -ShortcutDirs (the
    # folders that stand for the Start menu and the desktop; values may hold
    # several folders separated by "|"), so a test never touches the real ones.
    [Parameter(DontShow)]
    [switch]$ShortcutsOnly,
    [Parameter(DontShow)]
    [string[]]$ShortcutDirs,
    # Set by the Scribby installer: no manual hints (python.org, "run
    # .\setup.ps1 -CreateShortcut"), no pip download cache, and machine-readable
    # "[STAGE] ..." progress lines.
    [Parameter(DontShow)]
    [switch]$FromInstaller,
    # Set by the Scribby installer's "Retry": an environment folder that exists
    # but does not run (Test-VenvWorks) is deleted and built again instead of
    # stopping with exit code 3. A working environment is never touched.
    [Parameter(DontShow)]
    [switch]$RepairBroken,
    # Set by the Scribby installer on every run (also each Retry) after it
    # replaced its private Python: an environment that this base Python did not
    # create (see Get-BasePythonId) is deleted and built again; one it created
    # is kept and finished like any other. Unlike -Recreate, a retry never
    # deletes what the previous, failed run already built (installer task 15, NET-5).
    # Without it, -FromInstaller still rebuilds a venv whose record names another
    # Python (see Test-VenvStale).
    [Parameter(DontShow)]
    [switch]$RecreateStale,
    # Set by the installer's "Reinstall cleanly" button only (installer T16,
    # finding 26): delete these environments and build them again, like
    # -Recreate but per environment. A run killed midway (power loss, hang)
    # can leave package files truncated while their metadata is intact; pip
    # then reports them as "already satisfied" and only "pip check" or the
    # import check fails (exit 5), so finishing the venv (NET-5) cannot repair
    # it. Never passed automatically: a clean rebuild of venv312 downloads
    # torch (~2.5 GB) again, which an ordinary retry must not do.
    [Parameter(DontShow)]
    [ValidateSet('venv312', 'venv_gui')]
    [string[]]$RecreateVenv = @(),
    # Set by the Scribby installer: the interface language picked there, written
    # into %APPDATA%\Scribby\settings.json after a successful setup (installer\set_ui_language.py).
    [Parameter(DontShow)]
    [ValidateSet('en','ru','zh_CN','hi','es','fr','ar','pt_BR','de')]
    [string]$UiLanguage = ''
)

Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'
$global:LASTEXITCODE = 0

# --------------------------------------------------------------------------
# Constants. Keep the torch index in step with requirements-engine.txt.
# --------------------------------------------------------------------------
$Root           = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Path }
$EngineVenvName = 'venv312'
$GuiVenvName    = 'venv_gui'
# Taskbar identity of Scribby.lnk: must equal APP_USER_MODEL_ID in
# gui_pyside\main.py (the running window sets it), or the window and its
# pinned shortcut show as two taskbar icons (T16 finding 21). Pinned equal by
# tests\test_setup_shortcuts.py.
$ScribbyAppUserModelId = 'Scribby.GUI.1'
$EngineReq     = Join-Path $Root 'requirements-engine.txt'
$GuiReq         = Join-Path $Root 'requirements-gui.txt'
$PipVersion     = '26.2.1'
$TorchIndexUrl  = 'https://download.pytorch.org/whl/cu130'
# The index links every wheel file to this host (checked 2026-12-07; installer
# task 15, NET-1). installer-helper.ps1 WarnOnlyHosts probes it as well
# (a warning there too, never a block).
$TorchFilesHost = 'download-r2.pytorch.org'
$MinFreeGbEngine = 10
$MinFreeGbGui    = 3        # venv_gui is about 1.8 GB on disk (incl. the NVIDIA cuBLAS packages) plus download scratch space
$MinDriverMajor  = 580      # CUDA 13.x needs driver 580 or newer (NVIDIA CUDA release notes)
$LongestRelPath  = 200      # longest path inside venv312 relative to the project folder
$MarkerName      = 'scribby-setup-complete.txt'
# Written into a venv right after it is created: which base Python built it.
$VenvPythonRecord = 'scribby-venv-python.txt'
# installer-helper.ps1 InstallPython writes this into the private python\
# folder, fresh (with its date) on every install.
$PythonMarkerName = 'scribby-python.txt'
# Where the nvidia-cublas / nvidia-cuda-nvrtc wheels put the CUDA 13 DLLs that
# llama-cpp-python loads, relative to the venv folder.
$CuBlasDllDir    = 'Lib\site-packages\nvidia\cu13\bin\x86_64'
$CuBlasDlls      = @('cublas64_13.dll', 'cublasLt64_13.dll')

$script:Warnings = New-Object System.Collections.ArrayList
$script:ExitCode = 0
$script:LogFile  = $null
$script:Results  = New-Object System.Collections.ArrayList

# --------------------------------------------------------------------------
# Output helpers (everything printed is also appended to the log file).
# --------------------------------------------------------------------------
function Write-Log {
    param([string]$Text)
    if ($script:LogFile) {
        try { Add-Content -LiteralPath $script:LogFile -Value $Text -Encoding UTF8 } catch { }
    }
}
function Say {
    param([string]$Text, [string]$Color = 'Gray')
    Write-Host $Text -ForegroundColor $Color
    Write-Log $Text
}
function Say-Step { param([string]$Text) Say '' ; Say ('== ' + $Text) 'Cyan' }
# Machine-readable progress for the installer (only with -FromInstaller):
# check, shortcuts, engine <i>/4, gui <i>/4, shortcuts-final (-CreateShortcut
# only), summary. Each name is printed at most once per run.
function Say-Stage { param([string]$Text) if ($FromInstaller) { Say ('[STAGE] ' + $Text) } }
function Say-Ok   { param([string]$Text) Say ('[ok]   ' + $Text) 'Green' }
function Say-Info { param([string]$Text) Say ('[..]   ' + $Text) 'Gray' }
function Say-Warn {
    param([string]$Text)
    [void]$script:Warnings.Add($Text)
    Say ('[warn] ' + $Text) 'Yellow'
}
function Say-Dry  { param([string]$Text) Say ('[dry-run] ' + $Text) 'DarkCyan' }

# %TEMP% in its long form: with a space in the account name Windows sets it to
# the 8.3 form (C:\Users\SCRIBB~1\...), which users do not recognize in the
# printed log path (installer task 15, UX-4). Get-Item expands short names.
function Get-TempDir {
    try {
        $long = (Get-Item -LiteralPath $env:TEMP -Force -ErrorAction Stop).FullName
        if ($long) { return $long }
    } catch { }
    return $env:TEMP
}

# Setup logs would otherwise pile up in %TEMP%, one per run, until uninstall.
# Called before a new log is started: only the newest $Keep older logs stay.
function Remove-OldSetupLogs {
    param([int]$Keep = 4)
    try {
        $old = @(Get-ChildItem -LiteralPath (Get-TempDir) -Filter 'scribby-setup-*.log' -File -Force -ErrorAction Stop |
            Where-Object { $_.Name -match '^scribby-setup-[0-9]{8}-[0-9]{6}\.log$' -and
                           -not ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) } |
            Sort-Object Name -Descending)
        foreach ($f in @($old | Select-Object -Skip $Keep)) {
            try { Remove-Item -LiteralPath $f.FullName -Force -ErrorAction Stop } catch { }
        }
    } catch { }
}

# Stops the whole run with a message, a numbered exit code and optional hints.
function Stop-Setup {
    param([int]$Code, [string]$Message, [string[]]$Hints = @())
    Say ''
    Say ('[FAIL] ' + $Message) 'Red'
    foreach ($h in $Hints) { Say ('       ' + $h) 'Red' }
    $script:ExitCode = $Code
    throw (New-Object System.InvalidOperationException('setup-stopped'))
}

# "<Prefix><log path>" as a one-element hint list, or no hint at all when
# there is no log file (dry run, or it could not be created): never a line
# that ends in an empty path (installer T16, finding 28).
function Get-LogHint {
    param([string]$Prefix = 'The log has the details: ')
    if ($script:LogFile) { return @($Prefix + $script:LogFile) }
    return @()
}

# Exit 5 for one environment: the packages are installed, but a check on them
# failed. With -FromInstaller it first names that environment in a
# machine-readable "[BROKEN-ENV] <name>" line; the installer then offers
# "Reinstall cleanly" for it (-RecreateVenv <name>).
function Stop-EnvCheckFailed {
    param([string]$Name, [string]$Message, [string[]]$Hints = @())
    if ($FromInstaller) { Say ('[BROKEN-ENV] ' + $Name) }
    Stop-Setup 5 $Message $Hints
}

# Runs a native command without letting its stderr turn into a terminating
# error, and returns its exit code. Output goes to the console.
function Invoke-Native {
    param([string]$Exe, [string[]]$Arguments)
    $old = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        # Out-Host keeps the program's output on the console and OUT of this
        # function's return value (which must be the exit code only).
        & $Exe @Arguments | Out-Host
        return $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $old
    }
}

# Same, but captures stdout (stderr discarded). Returns @{ExitCode; Text}.
function Invoke-Capture {
    param([string]$Exe, [string[]]$Arguments)
    $old = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $out = & $Exe @Arguments 2>$null
        $code = $LASTEXITCODE
        $text = ''
        if ($null -ne $out) { $text = (@($out) -join "`n").Trim() }
        return @{ ExitCode = $code; Text = $text }
    } finally {
        $ErrorActionPreference = $old
    }
}

# Same as Invoke-Native, but every line the program prints (stdout and
# stderr) is shown on the console AND appended to the log, so a failure's
# own text is in the log, as it is on the screen.
function Invoke-NativeLogged {
    param([string]$Exe, [string[]]$Arguments)
    $old = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        & $Exe @Arguments 2>&1 | ForEach-Object {
            $line = [string]$_
            Write-Host $line
            Write-Log $line
        }
        return $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $old
    }
}

# Runs "python -m pip ..." for a given interpreter. No --log option: pip's own log
# file is always DEBUG level (one ~50 MB log per install, T16 finding 19).
# pip's normal output (what the console shows, errors included) goes to the
# setup log instead, via Invoke-NativeLogged.
function Invoke-Pip {
    param([string]$Python, [string[]]$PipArgs)
    $full = @('-m', 'pip') + $PipArgs + @('--disable-pip-version-check', '--retries', '3', '--timeout', '60')
    Write-Log ('> ' + $Python + ' ' + ($full -join ' '))
    if ($DryRun) {
        Say-Dry ('would run: python ' + ($full -join ' '))
        return 0
    }
    return (Invoke-NativeLogged $Python $full)
}

# --------------------------------------------------------------------------
# Environment hygiene for this process only (restored in the finally block).
# --------------------------------------------------------------------------
$SavedEnv = @{}
function Set-ProcessEnv {
    param([string]$Name, [string]$Value)
    if (-not $SavedEnv.ContainsKey($Name)) {
        $SavedEnv[$Name] = [Environment]::GetEnvironmentVariable($Name, 'Process')
    }
    [Environment]::SetEnvironmentVariable($Name, $Value, 'Process')
}
function Restore-ProcessEnv {
    foreach ($k in @($SavedEnv.Keys)) {
        [Environment]::SetEnvironmentVariable($k, $SavedEnv[$k], 'Process')
    }
}

# --------------------------------------------------------------------------
# Prerequisite checks
# --------------------------------------------------------------------------
function Test-Windows {
    if ([System.Environment]::OSVersion.Platform -ne 'Win32NT') {
        Stop-Setup 2 'Scribby runs on Windows only; this is not Windows.'
    }
    if (-not [Environment]::Is64BitOperatingSystem) {
        Stop-Setup 2 'A 64-bit Windows is required (the PyTorch and CUDA packages are 64-bit only).'
    }
    $v = [System.Environment]::OSVersion.Version
    if ($v.Major -lt 10) {
        Say-Warn ('Windows version ' + $v.ToString() + ' is older than Windows 10; this is untested.')
    } else {
        Say-Ok ('Windows ' + $v.ToString() + ' (64-bit)')
    }
    $isAdmin = $false
    try {
        $p = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
        $isAdmin = $p.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    } catch { }
    if ($isAdmin) {
        Say-Warn 'This window is running as administrator. That is not needed and not recommended: the environments would belong to the admin account. Re-run from a normal PowerShell window.'
    }
}

function Find-Python312 {
    $candidate = $null
    if ($PythonExe) {
        if (-not (Test-Path -LiteralPath $PythonExe -PathType Leaf)) {
            Stop-Setup 2 ('-PythonExe does not point to a file: ' + $PythonExe)
        }
        $candidate = (Resolve-Path -LiteralPath $PythonExe).Path
    } else {
        $py = Get-Command py -ErrorAction SilentlyContinue
        if ($py) {
            $r = Invoke-Capture $py.Source @('-3.12', '-c', 'import sys; print(sys.executable)')
            if ($r.ExitCode -eq 0 -and $r.Text) { $candidate = ($r.Text -split "`n")[-1].Trim() }
        }
    }

    # The installer always passes its own Python; manual install hints would only confuse.
    $installerHints = @('The Python that comes with the Scribby installer is missing or damaged. Run the Scribby installer again.')
    if (-not $candidate) {
        if ($FromInstaller) { Stop-Setup 2 'Python 3.12 was not found.' $installerHints }
        $hints = @(
            'Scribby needs Python 3.12 specifically. Its pinned packages (PyTorch, CTranslate2, pyannote.audio, ...)',
            'were verified on 3.12 only; other versions, including 3.13 and 3.14, are untested and unsupported.',
            'Install Python 3.12.10 (64-bit Windows installer) from https://www.python.org/downloads/release/python-31210/',
            'and keep the "py launcher" option ticked. It is the last 3.12 release with a Windows installer.',
            'Scribby was verified with 3.12.16 only. It installs side by side with other Python versions; then run this script again.'
        )
        if ($py) {
            $list = Invoke-Capture $py.Source @('-0p')
            if ($list.Text) {
                $hints += ''
                $hints += 'Pythons the py launcher can see:'
                foreach ($line in ($list.Text -split "`n")) { $hints += ('  ' + $line.Trim()) }
            }
        } elseif (-not $PythonExe) {
            $hints += ''
            $hints += 'The "py" launcher was not found at all. If Python 3.12 is installed without it, pass its path:'
            $hints += '  .\setup.ps1 -PythonExe "C:\path\to\python.exe"'
        }
        Stop-Setup 2 'Python 3.12 was not found.' $hints
    }

    # No double quotes inside the -c code: Windows PowerShell 5.1 mangles them
    # when passing arguments to native programs.
    $r = Invoke-Capture $candidate @('-c', 'import sys; print(sys.version_info[0], sys.version_info[1], sys.version_info[2], sys.maxsize > 2**32)')
    $parts = @()
    if ($r.ExitCode -eq 0 -and $r.Text) { $parts = @($r.Text.Split(' ')) }
    if ($parts.Count -ne 4) {
        Stop-Setup 2 ('Could not run ' + $candidate + ' to read its version.')
    }
    $ver = $parts[0] + '.' + $parts[1] + '.' + $parts[2]
    if (-not $ver.StartsWith('3.12.')) {
        if ($FromInstaller) { Stop-Setup 2 ('The interpreter ' + $candidate + ' is Python ' + $ver + ', not 3.12.') $installerHints }
        Stop-Setup 2 ('The interpreter ' + $candidate + ' is Python ' + $ver + ', not 3.12.') @(
            'Scribby needs Python 3.12 specifically: its pinned packages (PyTorch, CTranslate2, pyannote.audio, ...)',
            'were verified on 3.12 only; other versions, including 3.13 and 3.14, are untested and unsupported.',
            'Install Python 3.12.10 (64-bit Windows installer) from https://www.python.org/downloads/release/python-31210/',
            '(side by side with other versions). Scribby was verified with 3.12.16 only.'
        )
    }
    if ($parts[3] -ne 'True') {
        Stop-Setup 2 ('The interpreter ' + $candidate + ' is a 32-bit Python; a 64-bit Python 3.12 is required.')
    }
    Say-Ok ('Python ' + $ver + ' (64-bit): ' + $candidate)
    if ($ver -ne '3.12.16') {
        Say-Info 'The pinned packages were verified with Python 3.12.16; another 3.12.x patch release is expected to behave the same but was not verified.'
    }
    return $candidate
}

function Test-NvidiaDriver {
    # The driver's fixed locations first (System32, then the older NVSMI
    # folder); PATH only when neither exists, so a folder early on PATH cannot
    # substitute its own nvidia-smi.exe.
    $smiPath = $null
    $pf = $env:ProgramW6432
    if (-not $pf) { $pf = $env:ProgramFiles }
    $fixed = @((Join-Path $env:SystemRoot 'System32\nvidia-smi.exe'))
    if ($pf) { $fixed += (Join-Path $pf 'NVIDIA Corporation\NVSMI\nvidia-smi.exe') }
    foreach ($f in $fixed) {
        if (-not $smiPath -and (Test-Path -LiteralPath $f -PathType Leaf)) { $smiPath = $f }
    }
    if (-not $smiPath) {
        $cmd = Get-Command nvidia-smi -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($cmd) { $smiPath = $cmd.Source }
    }
    if (-not $smiPath) {
        Say-Warn 'nvidia-smi was not found: no NVIDIA driver detected. The setup can continue, but without a working NVIDIA driver transcription falls back to the CPU (much slower). To use an NVIDIA GPU, install the current driver from https://www.nvidia.com/Download/index.aspx and run this script again if needed.'
        return
    }
    $r = Invoke-Capture $smiPath @('--query-gpu=name,driver_version', '--format=csv,noheader')
    if ($r.ExitCode -ne 0 -or -not $r.Text) {
        Say-Warn 'nvidia-smi is present but did not answer (driver not loaded?). Check the NVIDIA driver installation.'
        return
    }
    $first = ($r.Text -split "`n")[0].Trim()
    Say-Ok ('NVIDIA GPU: ' + $first)
    $cols = $first.Split(',')
    if ($cols.Count -ge 2) {
        $dv = $cols[$cols.Count - 1].Trim()
        $major = 0
        if ([int]::TryParse(($dv -split '\.')[0], [ref]$major) -and $major -lt $MinDriverMajor) {
            Say-Warn ('NVIDIA driver ' + $dv + ' is older than ' + $MinDriverMajor + ', which the CUDA 13 build of PyTorch requires (per NVIDIA''s CUDA release notes). Update the driver or the GPU engine will not start.')
        }
    }
}

function Test-DiskSpace {
    param([double]$NeedGb)
    try {
        $rootPath = [System.IO.Path]::GetPathRoot($Root)
        $drive = New-Object System.IO.DriveInfo($rootPath)
        $freeGb = [math]::Round($drive.AvailableFreeSpace / 1GB, 1)
        if ($freeGb -lt $NeedGb) {
            Stop-Setup 2 ('Not enough free disk space on ' + $rootPath + ': ' + $freeGb + ' GB free, about ' + $NeedGb + ' GB needed.') @(
                'Free some space or move the Scribby folder to a drive with more room, then run this script again.'
            )
        }
        Say-Ok ('Free disk space on ' + $rootPath + ': ' + $freeGb + ' GB (need about ' + $NeedGb + ' GB; models are downloaded later and need more, see the quick start)')
    } catch [System.InvalidOperationException] {
        throw
    } catch {
        Say-Warn ('Could not measure free disk space for ' + $Root + ' (network path?). About ' + $NeedGb + ' GB are needed.')
    }
    # pip keeps its download cache in the user profile, which may be another drive.
    if (-not $FromInstaller) {
        Say-Info 'pip also caches downloads under %LOCALAPPDATA%\pip\Cache (a few GB, can be deleted later with: pip cache purge).'
    }
}

function Test-PathLength {
    $longPaths = $null
    try {
        $longPaths = (Get-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem' -Name LongPathsEnabled -ErrorAction Stop).LongPathsEnabled
    } catch { }
    $worst = $Root.Length + $LongestRelPath
    if ($longPaths -ne 1 -and $worst -gt 259) {
        Say-Warn ('The folder path is long (' + $Root.Length + ' characters) and Windows long-path support is off, so a few files deep inside the environments may exceed the 260-character limit and the install can fail. Use a shorter folder (for example C:\Scribby) or enable long paths (needs an administrator; see https://learn.microsoft.com/windows/win32/fileio/maximum-file-path-limitation).')
    } else {
        Say-Ok ('Folder path length (' + $Root.Length + ' characters) is fine')
    }
    if ($Root -match 'OneDrive') {
        Say-Warn 'This folder is inside OneDrive. Syncing tens of thousands of environment files is slow and can lock files during the install; a folder outside OneDrive (for example C:\Scribby) is safer.'
    }
    if ($Root -match '^\\\\') {
        Say-Warn 'This folder is a network path (UNC). Python environments do not work reliably from network shares; use a local drive.'
    }
}

function Test-ProjectFiles {
    $need = @($EngineReq, $GuiReq)
    if (-not $SkipEngine) { $need += (Join-Path $Root 'transcribe_with_speakers.py') }
    if (-not $SkipGui)    { $need += (Join-Path $Root 'gui_pyside\main.py') }
    $missing = @($need | Where-Object { -not (Test-Path -LiteralPath $_ -PathType Leaf) })
    if ($missing.Count -eq 0) {
        Say-Ok 'Project files found next to setup.ps1'
        return
    }
    # The requirements files are always essential; the source files are only
    # reported (not fatal) when nothing is going to be installed.
    $reqMissing = @($missing | Where-Object { $_ -eq $EngineReq -or $_ -eq $GuiReq })
    $srcMissing = @($missing | Where-Object { $_ -ne $EngineReq -and $_ -ne $GuiReq })
    foreach ($m in $missing) { Say-Info ('missing: ' + $m) }
    if ($reqMissing.Count -gt 0) {
        Stop-Setup 2 'requirements-engine.txt / requirements-gui.txt are missing next to setup.ps1.' @(
            'Run setup.ps1 from the complete Scribby folder (download the full release or clone the repository).'
        )
    }
    if ($srcMissing.Count -gt 0) {
        if ($DryRun -or $VenvOnly) {
            Say-Warn 'Scribby source files are missing next to setup.ps1 (tolerated only because this is a dry run / environment-only run).'
        } else {
            Stop-Setup 2 'Scribby source files are missing next to setup.ps1.' @(
                'Run setup.ps1 from the complete Scribby folder (download the full release or clone the repository).'
            )
        }
    }
}

function Test-Connectivity {
    try {
        [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    } catch { }
    # AnyAnswer: the host has no page at "/" (it answers 404); any HTTP answer
    # proves it is reachable, only DNS/TCP/TLS failures and timeouts do not.
    $targets = @(
        @{ Name = 'PyPI';              Part = '';       AnyAnswer = $false; Url = 'https://pypi.org/simple/pip/' },
        @{ Name = 'PyTorch index';     Part = 'engine'; AnyAnswer = $false; Url = $TorchIndexUrl + '/torchaudio/' },
        @{ Name = 'PyTorch downloads'; Part = 'engine'; AnyAnswer = $true;  Url = 'https://' + $TorchFilesHost + '/' },
        @{ Name = 'GitHub releases';   Part = 'gui';    AnyAnswer = $false; Url = 'https://github.com/abetlen/llama-cpp-python/releases' }
    )
    if ($SkipEngine) { $targets = @($targets | Where-Object { $_.Part -ne 'engine' }) }
    if ($SkipGui)    { $targets = @($targets | Where-Object { $_.Part -ne 'gui' }) }
    $failed = 0
    foreach ($t in $targets) {
        try {
            try {
                $null = Invoke-WebRequest -Uri $t.Url -Method Head -UseBasicParsing -TimeoutSec 20
            } catch [System.Net.WebException] {
                if (-not ($t.AnyAnswer -and $null -ne $_.Exception.Response)) { throw }
            }
            Say-Ok ('Reachable: ' + $t.Name + ' (' + ([Uri]$t.Url).Host + ')')
        } catch {
            $failed++
            Say-Warn ('Could not reach ' + $t.Name + ' (' + ([Uri]$t.Url).Host + '): ' + $_.Exception.Message)
        }
    }
    if ($failed -gt 0) {
        Say-Info 'No internet or a proxy/firewall in the way? pip honours the HTTPS_PROXY environment variable, e.g.:'
        Say-Info '  $env:HTTPS_PROXY = "http://proxy.example:8080"; .\setup.ps1'
        Say-Info 'This check is informational: pip may still work (it has its own proxy handling). Continuing.'
    }
}

function Test-InterferingEnvironment {
    foreach ($n in @('PYTHONHOME', 'PYTHONPATH')) {
        $val = [Environment]::GetEnvironmentVariable($n, 'Process')
        if ($val) {
            Say-Warn ($n + ' is set (' + $val + '); it would break the new environments, so it is ignored for this run only.')
            Set-ProcessEnv $n $null
        }
    }
    if ($FromInstaller) {
        # Installer runs use only the verified indexes: every PIP_* setting that
        # could change what gets installed is cleared for this process and its
        # children, and pip reads no pip.ini at all (pip skips every config
        # file when PIP_CONFIG_FILE equals os.devnull, which is 'nul' on
        # Windows). Network-only settings (proxy, certificates, timeouts) stay.
        $keep = @('PIP_PROXY', 'PIP_CERT', 'PIP_CLIENT_CERT', 'PIP_TIMEOUT', 'PIP_RETRIES')
        foreach ($entry in @(Get-ChildItem Env: | Where-Object { $_.Name -like 'PIP_*' })) {
            if ($keep -notcontains $entry.Name.ToUpperInvariant()) { Set-ProcessEnv $entry.Name $null }
        }
        Set-ProcessEnv 'PIP_CONFIG_FILE' 'nul'
    } else {
        foreach ($n in @('PIP_INDEX_URL', 'PIP_EXTRA_INDEX_URL', 'PIP_FIND_LINKS', 'PIP_CONSTRAINT', 'PIP_REQUIRE_VIRTUALENV')) {
            $val = [Environment]::GetEnvironmentVariable($n, 'Process')
            if ($val) {
                Say-Warn ($n + ' is set and will be used by pip. The pinned setup was verified against pypi.org and download.pytorch.org only; an extra index can change which build of a package is installed.')
            }
        }
    }
    # Keep pip non-interactive and let it print non-ASCII text safely.
    Set-ProcessEnv 'PIP_NO_INPUT' '1'
    Set-ProcessEnv 'PYTHONUTF8' '1'
    Set-ProcessEnv 'PYTHONIOENCODING' 'utf-8'
    # Installer runs keep no pip download cache (a few GB the user never sees).
    if ($FromInstaller) {
        Set-ProcessEnv 'PIP_NO_CACHE_DIR' '1'
    }
}

# --------------------------------------------------------------------------
# Virtual environments
# --------------------------------------------------------------------------
function Get-Sha256 {
    param([string]$Path)
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Test-VenvWorks {
    param([string]$VenvPath)
    $py = Join-Path $VenvPath 'Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $py -PathType Leaf)) { return $false }
    $r = Invoke-Capture $py @('-c', 'import sys; print(sys.version_info[0], sys.version_info[1])')
    return ($r.ExitCode -eq 0 -and $r.Text -eq '3 12')
}

function Remove-TreeNoFollow {
    # Deletes a folder tree without ever entering a link: a junction/symlink
    # anywhere inside is removed as a link, its target is never touched.
    # $Path: absolute, with the \\?\ prefix (deep venv paths).
    param([string]$Path)
    $attrs = [IO.File]::GetAttributes($Path)
    if (($attrs -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
        if (($attrs -band [IO.FileAttributes]::Directory) -ne 0) { [IO.Directory]::Delete($Path, $false) } else { [IO.File]::Delete($Path) }
        return
    }
    if (($attrs -band [IO.FileAttributes]::ReadOnly) -ne 0) {
        [IO.File]::SetAttributes($Path, ($attrs -band (-bnot [IO.FileAttributes]::ReadOnly)))
    }
    if (($attrs -band [IO.FileAttributes]::Directory) -eq 0) {
        [IO.File]::Delete($Path)
        return
    }
    foreach ($entry in [IO.Directory]::GetFileSystemEntries($Path)) {
        Remove-TreeNoFollow $entry
    }
    [IO.Directory]::Delete($Path, $false)
}

function Remove-Venv {
    param([string]$VenvPath, [string]$Name, [string]$Reason = '-Recreate', [switch]$AllowNoCfg)
    # Only ever delete exactly <project>\<name>, and only if it really is a venv.
    # -AllowNoCfg (-RepairBroken only): a half-created venv without pyvenv.cfg
    # may go too, but only if its top level holds nothing but venv-layout entries.
    $expected = Join-Path $Root $Name
    if ($VenvPath -ne $expected) { Stop-Setup 3 ('Refusing to delete unexpected path ' + $VenvPath) }
    if (-not (Test-Path -LiteralPath $VenvPath)) { return }
    $item = Get-Item -LiteralPath $VenvPath -Force
    if (-not $item.PSIsContainer) { Stop-Setup 3 ($VenvPath + ' is a file, not a folder; refusing to delete it.') }
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
        Stop-Setup 3 ($VenvPath + ' is a link/junction; refusing to delete it. Remove it yourself if that is intended.')
    }
    if (-not (Test-Path -LiteralPath (Join-Path $VenvPath 'pyvenv.cfg') -PathType Leaf)) {
        $layout = @('Scripts', 'Lib', 'Include', 'pyvenv.cfg', $MarkerName, $VenvPythonRecord)
        $foreign = @(Get-ChildItem -LiteralPath $VenvPath -Force | Where-Object {
            ($layout -notcontains $_.Name) -or ($_.Attributes -band [IO.FileAttributes]::ReparsePoint)
        })
        if (-not $AllowNoCfg -or $foreign.Count -gt 0) {
            Stop-Setup 3 ($VenvPath + ' has no pyvenv.cfg, so it does not look like a Python environment; refusing to delete it.')
        }
    }
    if ($DryRun) { Say-Dry ('would delete the folder ' + $VenvPath + ' (' + $Reason + ')'); return }
    Say-Info ('Deleting ' + $VenvPath + ' (' + $Reason + ') ...')
    try {
        $long = if ($VenvPath.StartsWith('\\')) { '\\?\UNC\' + $VenvPath.Substring(2) } else { '\\?\' + $VenvPath }
        Remove-TreeNoFollow $long
    } catch {
        Stop-Setup 3 ('Could not delete ' + $VenvPath + ': ' + $_.Exception.Message) @(
            'Is Scribby (or a transcription) still running from this environment? Close it and try again.'
        )
    }
}

# Identity of a base Python, recorded in each venv it creates. The installer's
# private Python is identified by its scribby-python.txt (rewritten with a new
# date on every install, so a reinstall of the same version counts as a
# different Python); any other Python by its python.exe.
function Get-BasePythonId {
    param([string]$BasePython)
    $pyMarker = Join-Path (Split-Path -Parent $BasePython) $PythonMarkerName
    if (Test-Path -LiteralPath $pyMarker -PathType Leaf) { return ('marker-sha256=' + (Get-Sha256 $pyMarker)) }
    return ('python-sha256=' + (Get-Sha256 $BasePython))
}

# Which base Python the venv records: 'current' (the one with this id),
# 'other' (a record naming another Python) or 'none' (no record: built before
# records existed, or a creation / deletion stopped midway).
function Get-VenvBuiltBy {
    param([string]$VenvPath, [string]$PythonId)
    $rec = Join-Path $VenvPath $VenvPythonRecord
    if (-not (Test-Path -LiteralPath $rec -PathType Leaf)) { return 'none' }
    if (@(Get-Content -LiteralPath $rec) -contains ('base-python=' + $PythonId)) { return 'current' }
    return 'other'
}

# True if an existing venv must be rebuilt because another base Python built it.
# -RecreateStale (installer, it just replaced Python): any venv not recorded as
# built by this Python. -FromInstaller alone: only a venv whose record names
# another Python (the installer replaced Python, then was closed before the
# venvs were rebuilt; the next run replaces nothing and passes no
# -RecreateStale). A venv without a record is kept then, and always in a manual
# run (dev repo, installs from before the records).
function Test-VenvStale {
    param([string]$VenvPath, [string]$PythonId)
    if (-not ($RecreateStale -or $FromInstaller)) { return $false }
    if (-not (Test-Path -LiteralPath $VenvPath)) { return $false }
    $by = Get-VenvBuiltBy $VenvPath $PythonId
    if ($RecreateStale) { return ($by -ne 'current') }
    return ($by -eq 'other')
}

# True if -RecreateVenv names this environment.
function Test-VenvRecreateRequested {
    param([string]$Name)
    return (@($RecreateVenv) -contains $Name)
}

# Returns one of: 'ready' (marker matches, nothing to do), 'install'.
function Initialize-Venv {
    param([string]$Name, [string]$BasePython, [string]$ReqFile)
    $venv = Join-Path $Root $Name
    $vpy  = Join-Path $venv 'Scripts\python.exe'
    $marker = Join-Path $venv $MarkerName
    $pyId = Get-BasePythonId $BasePython

    if ($Recreate -and (Test-Path -LiteralPath $venv)) {
        Remove-Venv $venv $Name
        if ($DryRun) {
            Say-Dry ('would run: ' + $BasePython + ' -m venv ' + $venv)
            return 'install'
        }
    }

    # -RecreateVenv (installer, "Reinstall cleanly"): only the named venv(s).
    if ((Test-VenvRecreateRequested $Name) -and (Test-Path -LiteralPath $venv)) {
        Say-Info ($Name + ': reinstalling from scratch as requested; deleting it and building it again.')
        Remove-Venv $venv $Name '-RecreateVenv' -AllowNoCfg:$RepairBroken
        if ($DryRun) {
            Say-Dry ('would run: ' + $BasePython + ' -m venv ' + $venv)
            return 'install'
        }
    }

    # A venv another base Python built goes (rules: Test-VenvStale). With
    # -RepairBroken a half-deleted venv without pyvenv.cfg may go too (same
    # layout-only rule as below).
    if (Test-VenvStale $venv $pyId) {
        if ((Get-VenvBuiltBy $venv $pyId) -eq 'other') {
            Say-Info ($Name + ' was built by a different Python (the installer replaced it); building it again.')
        } else {
            Say-Info ($Name + ' has no record of the Python that built it (an older setup, or its creation stopped midway); building it again.')
        }
        $reason = if ($RecreateStale) { '-RecreateStale' } else { 'built by a different Python' }
        Remove-Venv $venv $Name $reason -AllowNoCfg:$RepairBroken
        if ($DryRun) {
            Say-Dry ('would run: ' + $BasePython + ' -m venv ' + $venv)
            return 'install'
        }
    }

    if ((Test-Path -LiteralPath $venv) -and $RepairBroken -and -not (Test-VenvWorks $venv)) {
        # -RepairBroken: rebuild only an environment that does not run.
        Say-Info ($Name + ' exists but is not a working Python 3.12 environment; rebuilding it (-RepairBroken).')
        Remove-Venv $venv $Name '-RepairBroken' -AllowNoCfg
        if ($DryRun) {
            Say-Dry ('would run: ' + $BasePython + ' -m venv ' + $venv)
            return 'install'
        }
    }

    if (Test-Path -LiteralPath $venv) {
        if (-not (Test-VenvWorks $venv)) {
            if ($DryRun) {
                Say-Dry ($Name + ' exists but is not a working Python 3.12 environment; a real run would stop and ask for -Recreate.')
                return 'install'
            }
            Stop-Setup 3 ($venv + ' exists but is not a working Python 3.12 environment (moved from another machine, or broken).') @(
                'Run again with -Recreate to delete it and build a fresh one:',
                '  .\setup.ps1 -Recreate'
            )
        }
        $want = Get-Sha256 $ReqFile
        if ((Test-Path -LiteralPath $marker -PathType Leaf) -and ((Get-Content -LiteralPath $marker -Raw) -match ('requirements-sha256=' + $want))) {
            Say-Ok ($Name + ' already set up from the current requirements file; keeping it (use -Recreate to rebuild).')
            return 'ready'
        }
        Say-Info ($Name + ' exists but its last setup did not finish or the requirements changed; bringing it to the pinned state (nothing is deleted).')
        return 'install'
    }

    if ($DryRun) {
        Say-Dry ('would run: ' + $BasePython + ' -m venv ' + $venv)
        return 'install'
    }
    Say-Info ('Creating ' + $venv + ' ...')
    $code = Invoke-Native $BasePython @('-m', 'venv', $venv)
    if ($code -ne 0 -or -not (Test-Path -LiteralPath $vpy -PathType Leaf)) {
        Stop-Setup 3 ('Creating the virtual environment ' + $venv + ' failed (exit code ' + $code + ').') @(
            'Is the folder writable (not under Program Files)? Is the "venv"/"pip" component installed with Python 3.12?',
            'If Python was installed with "pip" unticked, run its installer again and choose Modify > pip.'
        )
    }
    # Recorded before any package is installed, so a retry after a failed
    # install keeps this venv under -RecreateStale and just finishes it.
    Set-Content -LiteralPath (Join-Path $venv $VenvPythonRecord) -Value @('base-python=' + $pyId) -Encoding ASCII
    Say-Ok ('Created ' + $venv)
    return 'install'
}

function Write-Marker {
    param([string]$Name, [string]$ReqFile)
    if ($DryRun) { return }
    $marker = Join-Path (Join-Path $Root $Name) $MarkerName
    $lines = @(
        'requirements-sha256=' + (Get-Sha256 $ReqFile),
        'completed=' + (Get-Date).ToString('s')
    )
    Set-Content -LiteralPath $marker -Value $lines -Encoding ASCII
}

function Get-OnnxGpuPin {
    $pins = @(Get-Content -LiteralPath $EngineReq | Where-Object { $_ -match '^onnxruntime-gpu==[0-9.]+$' })
    if ($pins.Count -ne 1) {
        Stop-Setup 6 'No onnxruntime-gpu==... pin found in requirements-engine.txt; the file is damaged.'
    }
    return $pins[0]
}

function Install-Engine {
    param([string]$BasePython)
    Say-Step ('Engine environment (' + $EngineVenvName + ')')
    $state = Initialize-Venv $EngineVenvName $BasePython $EngineReq
    if ($VenvOnly) { Say-Info '-VenvOnly: not installing packages.'; return }
    if ($state -eq 'ready') {
        $vpy = Join-Path (Join-Path $Root $EngineVenvName) 'Scripts\python.exe'
        Repair-OnnxRuntime $vpy
        Test-EngineInstall $vpy
        [void]$script:Results.Add('engine: already set up')
        return
    }
    $vpy = Join-Path (Join-Path $Root $EngineVenvName) 'Scripts\python.exe'

    # Pins for the PyTorch CUDA builds come from the requirements file itself.
    $torchPins = @()
    foreach ($line in (Get-Content -LiteralPath $EngineReq)) {
        if ($line -match '^\s*((torch|torchaudio)==[0-9][0-9A-Za-z.]*\+cu[0-9]+)\s*(#.*)?$') { $torchPins += $Matches[1] }
    }
    if ($torchPins.Count -lt 1) {
        Stop-Setup 6 'No torch==...+cuNNN pin found in requirements-engine.txt; the file is damaged.'
    }
    $onnxGpuPin = Get-OnnxGpuPin

    Say-Stage 'engine 1/4'
    Say-Info ('Step 1/4: pin pip ' + $PipVersion)
    if ((Invoke-Pip $vpy @('install', ('pip==' + $PipVersion))) -ne 0) { Stop-PipFailed 'pip' }

    Say-Stage 'engine 2/4'
    Say-Info ('Step 2/4: PyTorch CUDA 13.0 build from ' + $TorchIndexUrl + ' (' + ($torchPins -join ', ') + '; a download of about 2 GB)')
    if ((Invoke-Pip $vpy (@('install', '--no-deps', '--index-url', $TorchIndexUrl) + $torchPins)) -ne 0) { Stop-PipFailed 'PyTorch' }

    Say-Stage 'engine 3/4'
    Say-Info 'Step 3/4: all other engine packages from PyPI (exact pins)'
    if ((Invoke-Pip $vpy @('install', '-r', $EngineReq)) -ne 0) { Stop-PipFailed 'the engine packages' }
    # onnxruntime and onnxruntime-gpu share one folder: the GPU files must land last.
    if ((Invoke-Pip $vpy @('install', '--no-deps', '--force-reinstall', $onnxGpuPin)) -ne 0) { Stop-PipFailed 'onnxruntime-gpu' }

    Say-Stage 'engine 4/4'
    Say-Info 'Step 4/4: consistency check'
    if ((Invoke-Pip $vpy @('check')) -ne 0) {
        Stop-EnvCheckFailed $EngineVenvName 'pip check reported conflicting packages in the engine environment (see above).' @(Get-LogHint)
    }
    Test-EngineInstall $vpy
    Write-Marker $EngineVenvName $EngineReq
    [void]$script:Results.Add($(if ($DryRun) { 'engine: would be installed' } else { 'engine: installed' }))
}

# True when onnxruntime imports, lists the CUDA provider and has its DLL.
# No double quotes in the -c code (Windows PowerShell 5.1).
function Test-OnnxCuda {
    param([string]$Vpy)
    $r = Invoke-Capture $Vpy @('-c', 'import os, onnxruntime as o; print(''CUDAExecutionProvider'' in o.get_available_providers() and os.path.isfile(os.path.join(os.path.dirname(o.__file__), ''capi'', ''onnxruntime_providers_cuda.dll'')))')
    return ($r.ExitCode -eq 0 -and $r.Text -eq 'True')
}

# For an engine environment that is already set up. pip sees nothing wrong when
# onnxruntime was installed over onnxruntime-gpu, so only a forced reinstall helps.
function Repair-OnnxRuntime {
    param([string]$Vpy)
    $pin = Get-OnnxGpuPin
    if ($DryRun) {
        Say-Dry ('would check ONNX Runtime and, if its CUDA support is missing, run: python -m pip install --no-deps --force-reinstall ' + $pin)
        return
    }
    if (Test-OnnxCuda $Vpy) { return }
    # Without a usable GPU the missing part changes nothing, unless onnxruntime does not import at all.
    $imports = (Invoke-Capture $Vpy @('-c', 'import onnxruntime')).ExitCode -eq 0
    $gpu = (Invoke-Capture $Vpy @('-c', 'import torch; print(torch.cuda.is_available())')).Text -eq 'True'
    if ($imports -and -not $gpu) { return }
    Say-Info ('ONNX Runtime in ' + $EngineVenvName + ' is damaged or has no CUDA support; reinstalling ' + $pin + '.')
    if ((Invoke-Pip $Vpy @('install', '--no-deps', '--force-reinstall', $pin)) -ne 0) {
        Say-Warn ('Reinstalling ' + $pin + ' failed (see the pip error above). Run .\setup.ps1 again to retry (it needs pypi.org).')
    }
}

function Test-EngineInstall {
    param([string]$Vpy)
    if ($DryRun) { Say-Dry 'would run: python -c "import torch; ..." (import and CUDA check)'; return }
    $r = Invoke-Capture $Vpy @('-c', 'import torch; print(torch.__version__, torch.cuda.is_available())')
    if ($r.ExitCode -ne 0) {
        Stop-EnvCheckFailed $EngineVenvName 'The engine environment installed, but "import torch" fails.' (@(Get-LogHint) + @(
            'Common causes: the Microsoft Visual C++ Redistributable (x64) is missing (install "vc_redist.x64.exe" from Microsoft), or antivirus quarantined a DLL.'
        ))
    }
    $tv = @($r.Text.Split(' '))
    Say-Ok ('PyTorch ' + $tv[0] + ' imports; CUDA available: ' + $tv[$tv.Count - 1])
    if ($tv[$tv.Count - 1] -eq 'False') {
        Say-Warn 'PyTorch cannot see a CUDA GPU here (no NVIDIA driver, or a driver older than 580). Installation is complete, but transcription falls back to the CPU (much slower). To use an NVIDIA GPU, install the current driver from https://www.nvidia.com/Download/index.aspx'
    }
    if (Test-OnnxCuda $Vpy) {
        Say-Ok 'ONNX Runtime has CUDA support (GigaAM, Parakeet)'
    } else {
        Say-Warn ('ONNX Runtime has no CUDA support here, so the GigaAM and Parakeet models run on the CPU (Whisper is not affected). To repair it, run: ' + $EngineVenvName + '\Scripts\python.exe -m pip install --no-deps --force-reinstall ' + (Get-OnnxGpuPin))
    }
}

# The cuBLAS 13 DLLs (from the nvidia-cublas / nvidia-cuda-nvrtc pip packages)
# that are not in this venv; an empty array means both are present.
function Get-MissingCuBlasDlls {
    param([string]$Vpy)
    $dllDir = Join-Path (Split-Path -Parent (Split-Path -Parent $Vpy)) $CuBlasDllDir
    return @($CuBlasDlls | Where-Object { -not (Test-Path -LiteralPath (Join-Path $dllDir $_) -PathType Leaf) })
}

function Install-Gui {
    param([string]$BasePython)
    Say-Step ('GUI environment (' + $GuiVenvName + ')')
    $state = Initialize-Venv $GuiVenvName $BasePython $GuiReq
    if ($VenvOnly) { Say-Info '-VenvOnly: not installing packages.'; return }
    $vpy = Join-Path (Join-Path $Root $GuiVenvName) 'Scripts\python.exe'
    if ($state -eq 'ready' -and -not $DryRun -and @(Get-MissingCuBlasDlls $vpy).Count -gt 0) {
        # Marker matches but the cuBLAS DLLs are gone (package removed or damaged): redo the install.
        Say-Info ($GuiVenvName + ' is marked as set up, but the NVIDIA cuBLAS 13 libraries are missing; reinstalling the pinned packages.')
        $state = 'install'
    }
    if ($state -eq 'ready') {
        Test-GuiInstall $vpy
        [void]$script:Results.Add('gui: already set up')
        return
    }

    # The llama-cpp-python line (direct GitHub URL) and the two NVIDIA cuBLAS
    # pins it needs are installed separately, last: they are only needed for the
    # optional summarization feature, so a failed download must not fail the rest.
    $llamaLine = $null
    $nvidiaLines = New-Object System.Collections.ArrayList
    $restLines = New-Object System.Collections.ArrayList
    foreach ($line in (Get-Content -LiteralPath $GuiReq)) {
        if ($line -match '^\s*llama[_-]cpp[_-]python\s*@\s*https://github\.com/abetlen/llama-cpp-python/releases/download/') {
            $llamaLine = $line.Trim()
        } elseif ($line -match '^\s*nvidia-(cublas|cuda-nvrtc)==[0-9][0-9.]*\s*(#.*)?$') {
            [void]$nvidiaLines.Add($line.Trim())
        } else {
            [void]$restLines.Add($line)
        }
    }
    if (-not $llamaLine) {
        Stop-Setup 6 'The llama_cpp_python line was not found in requirements-gui.txt (or it points somewhere other than the official abetlen/llama-cpp-python releases); the file is damaged.'
    }
    if ($nvidiaLines.Count -ne 2) {
        Stop-Setup 6 'The nvidia-cublas / nvidia-cuda-nvrtc pins were not both found in requirements-gui.txt; the file is damaged.'
    }
    $tmpRest  = Join-Path (Get-TempDir) ('scribby-gui-requirements-' + [Guid]::NewGuid().ToString('N') + '.txt')
    $tmpLlama = Join-Path (Get-TempDir) ('scribby-llama-requirement-' + [Guid]::NewGuid().ToString('N') + '.txt')
    try {
        if (-not $DryRun) {
            Set-Content -LiteralPath $tmpRest  -Value @($restLines) -Encoding ASCII
            Set-Content -LiteralPath $tmpLlama -Value (@($llamaLine) + @($nvidiaLines)) -Encoding ASCII
        }
        Say-Stage 'gui 1/4'
        Say-Info ('Step 1/4: pin pip ' + $PipVersion)
        if ((Invoke-Pip $vpy @('install', ('pip==' + $PipVersion))) -ne 0) { Stop-PipFailed 'pip' }

        Say-Stage 'gui 2/4'
        Say-Info 'Step 2/4: GUI packages from PyPI (exact pins)'
        if ($DryRun) {
            Say-Dry 'would run: python -m pip install -r <requirements-gui.txt without the llama_cpp_python and nvidia-* lines>'
        } elseif ((Invoke-Pip $vpy @('install', '-r', $tmpRest)) -ne 0) { Stop-PipFailed 'the GUI packages' }

        Say-Stage 'gui 3/4'
        Say-Info ('Step 3/4: summarization engine (optional feature): llama-cpp-python CUDA wheel from the official GitHub release (about 220 MB, sha256-checked by pip) and NVIDIA cuBLAS 13 libraries from PyPI (' + ($nvidiaLines -join ', ') + '; about 430 MB, NVIDIA proprietary licence)')
        if ($DryRun) {
            Say-Dry ('would run: python -m pip install -r <the llama_cpp_python line of requirements-gui.txt: ' + $llamaLine.Split('#')[0] + '#sha256=..., plus ' + ($nvidiaLines -join ' and ') + '>')
            $llamaOk = $true
        } else {
            $llamaOk = ((Invoke-Pip $vpy @('install', '-r', $tmpLlama)) -eq 0)
        }
        if (-not $llamaOk) {
            Say-Warn 'The summarization engine (llama-cpp-python and the NVIDIA cuBLAS libraries) could not be installed. Everything else works; summaries will be unavailable. Retry later by running .\setup.ps1 again (it needs github.com and pypi.org).'
        }

        Say-Stage 'gui 4/4'
        Say-Info 'Step 4/4: consistency check'
        if ((Invoke-Pip $vpy @('check')) -ne 0) {
            Stop-EnvCheckFailed $GuiVenvName 'pip check reported conflicting packages in the GUI environment (see above).' @(Get-LogHint)
        }
    } finally {
        foreach ($f in @($tmpRest, $tmpLlama)) {
            if (Test-Path -LiteralPath $f) { Remove-Item -LiteralPath $f -Force -ErrorAction SilentlyContinue }
        }
    }
    Test-GuiInstall $vpy
    # A missing llama wheel or cuBLAS DLL leaves the marker unwritten, so a re-run retries it.
    $dllsOk = ($DryRun -or (@(Get-MissingCuBlasDlls $vpy).Count -eq 0))
    if ($llamaOk -and $dllsOk) { Write-Marker $GuiVenvName $GuiReq }
    [void]$script:Results.Add($(if ($DryRun) { 'gui: would be installed' } elseif ($llamaOk -and $dllsOk) { 'gui: installed' } else { 'gui: installed WITHOUT summarization' }))
}

function Test-GuiInstall {
    param([string]$Vpy)
    if ($DryRun) { Say-Dry ('would run: python -c "import PySide6.QtWidgets, qfluentwidgets" and "import llama_cpp"; would check that ' + ($CuBlasDlls -join ' and ') + ' exist in ' + $CuBlasDllDir); return }
    $r = Invoke-Capture $Vpy @('-c', 'import PySide6.QtWidgets, qfluentwidgets')
    if ($r.ExitCode -ne 0) {
        Stop-EnvCheckFailed $GuiVenvName 'The GUI environment installed, but importing PySide6 / qfluentwidgets fails.' (@(Get-LogHint) + @(
            'A missing Microsoft Visual C++ Redistributable (x64) is the usual cause: install vc_redist.x64.exe from Microsoft.'
        ))
    }
    Say-Ok 'GUI libraries import fine (PySide6, qfluentwidgets)'
    # The CUDA build of llama-cpp-python needs NVIDIA's cuBLAS 13 DLLs. They
    # come from the two pinned nvidia-* pip packages, so check they are there.
    $dllDir = Join-Path (Split-Path -Parent (Split-Path -Parent $Vpy)) $CuBlasDllDir
    $missingDlls = @(Get-MissingCuBlasDlls $Vpy)
    if ($missingDlls.Count -eq 0) {
        Say-Ok ('NVIDIA cuBLAS 13 libraries present (' + ($CuBlasDlls -join ', ') + ')')
    } else {
        Say-Warn ('NVIDIA cuBLAS 13 libraries missing: ' + ($missingDlls -join ', ') + ' not found in ' + $dllDir + '. They come from the pip packages nvidia-cublas==13.2.2.2 and nvidia-cuda-nvrtc==13.2.86 (pinned in requirements-gui.txt); run .\setup.ps1 again to retry the download. Fallback: install the NVIDIA CUDA Toolkit 13.x from https://developer.nvidia.com/cuda-downloads (it adds the DLLs and sets CUDA_PATH), then sign out and back in. Transcription and everything else work without them; only the optional summaries are affected.')
    }
    # Load llama_cpp the way the app does (summarize.py ensure_llama_runtime):
    # preload the two DLLs by full path first, so this works with no CUDA
    # Toolkit on PATH. No double quotes in the -c code (Windows PowerShell 5.1).
    if ($missingDlls.Count -eq 0) {
        $code = (Invoke-Capture $Vpy @('-c', 'import ctypes, os, sys; [ctypes.WinDLL(os.path.join(sys.argv[1], n)) for n in (sys.argv[2], sys.argv[3])]; import llama_cpp', $dllDir, $CuBlasDlls[1], $CuBlasDlls[0])).ExitCode
    } else {
        $code = (Invoke-Capture $Vpy @('-c', 'import llama_cpp')).ExitCode
    }
    if ($code -eq 0) {
        Say-Ok 'Summarization engine (llama_cpp) loads'
    } elseif ($missingDlls.Count -eq 0) {
        Say-Warn ('The summarization engine (llama_cpp) does not load in this environment although the cuBLAS libraries are present. The usual causes are an NVIDIA driver older than ' + $MinDriverMajor + ' or a missing Microsoft Visual C++ Redistributable (x64). Transcription and everything else work without it; only the optional summaries are affected.')
    } else {
        Say-Warn 'The summarization engine (llama_cpp) does not load in this environment (see the missing cuBLAS libraries above).'
    }
}

function Stop-PipFailed {
    param([string]$What)
    $readPip = if ($script:LogFile) { 'Read the pip error above; the full log is in: ' + $script:LogFile } else { 'Read the pip error above.' }
    Stop-Setup 4 ('Installing ' + $What + ' failed.') @(
        $readPip,
        'No internet, a proxy, or a firewall? Set $env:HTTPS_PROXY (and $env:SSL_CERT_FILE for a company certificate) and run .\setup.ps1 again: it resumes where it stopped.',
        'A blocked file or antivirus interference can also cause this; the log says which file.'
    )
}

# --------------------------------------------------------------------------
# Shortcuts: "Uninstall Scribby" in this folder always; Start menu and desktop
# only with -CreateShortcut. An existing .lnk is replaced only when it is
# Scribby's own: it points inside this folder (the same read-only test as in
# uninstall.ps1, copied here because the two scripts do not import each other)
# or it has the exact shape setup.ps1 writes (a copy of this folder that was
# moved). Another program's shortcut with the same name is never overwritten.
# --------------------------------------------------------------------------
$UninstallLnkName = 'Uninstall Scribby.lnk'
# The installer's windowed uninstaller (installer\scribby.iss: UninstallString).
$InnoUninstallerName = 'unins000.exe'
$InnoUninstallerArgs = '/SILENT /SCRIBBYUI'

function Test-IsAbsolutePath([string]$Path) {
    # Drive-absolute (C:\...) or UNC (\\server\...). "C:x" and "\x" are not.
    return ($Path -match '^[A-Za-z]:\\' -or $Path -match '^\\\\')
}

function Get-CanonicalPath([string]$Path) {
    # Full path, no trailing separator (except a drive root). Lexical only.
    if ([string]::IsNullOrEmpty($Path)) { throw 'empty path' }
    $p = [IO.Path]::GetFullPath($Path)
    if ($p.Length -gt 3 -and $p.EndsWith('\')) { $p = $p.TrimEnd('\') }
    return $p
}

function Test-StrictlyInside([string]$Path, [string]$Base) {
    # True when $Path lies below $Base (case-insensitive, boundary at "\").
    try {
        $p = Get-CanonicalPath $Path
        $b = Get-CanonicalPath $Base
    } catch {
        return $false
    }
    $prefix = $b
    if (-not $prefix.EndsWith('\')) { $prefix = $prefix + '\' }
    return ($p.Length -gt $prefix.Length -and
            $p.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase))
}

function Get-Unquoted([string]$Text) {
    if ($null -eq $Text) { return '' }
    $t = $Text.Trim()
    if ($t.Length -ge 2 -and $t.StartsWith('"') -and $t.EndsWith('"')) { $t = $t.Substring(1, $t.Length - 2) }
    return $t
}

function Test-PathArgInside([string]$Text, [string]$Base) {
    # One path, maybe in double quotes; $true if it lies strictly inside $Base.
    $candidate = Get-Unquoted $Text
    if (-not (Test-IsAbsolutePath $candidate)) { return $false }
    return (Test-StrictlyInside $candidate $Base)
}

function Get-FirstArgument([string]$Arguments) {
    # The first argument of a command line: a "quoted" run, or up to a space.
    if ($null -eq $Arguments) { return '' }
    $text = $Arguments.TrimStart()
    if ($text.StartsWith('"')) {
        $close = $text.IndexOf('"', 1)
        if ($close -lt 0) { return $text }
        return $text.Substring(0, $close + 1)
    }
    $space = $text.IndexOfAny([char[]]" `t")
    if ($space -lt 0) { return $text }
    return $text.Substring(0, $space)
}

function Test-EndsWithPath([string]$Path, [string]$Tail) {
    return ((Test-IsAbsolutePath $Path) -and $Path.EndsWith($Tail, [StringComparison]::OrdinalIgnoreCase))
}

$script:ShellLinkError = ''
$script:ShortcutFile = $null
$script:ShortcutAppId = $null

function Test-ShellLinkHelpers {
    # Compiles the C# shortcut helpers once. $false when Add-Type is not allowed
    # or cannot compile (antivirus, %TEMP%); the reason is in ShellLinkError.
    # A type cannot be replaced in a PowerShell session, and an older setup.ps1
    # may have run in this window: each run compiles into its own namespace.
    if ($script:ShortcutFile) { return $true }
    if ($script:ShellLinkError) { return $false }
    try {
        $ns = 'ScribbySetup_' + [guid]::NewGuid().ToString('N')
        Add-Type -ErrorAction Stop -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
using System.Text;
namespace SCRIBBY_NAMESPACE {
    [StructLayout(LayoutKind.Sequential, Pack = 4)]
    internal struct PropertyKey { public Guid FormatId; public int PropertyId; }
    // PROPVARIANT: 24 bytes on x64; only VT_LPWSTR (31) is used here.
    [StructLayout(LayoutKind.Explicit, Size = 24)]
    internal struct PropVariant {
        [FieldOffset(0)] public ushort VarType;
        [FieldOffset(8)] public IntPtr Pointer;
    }
    [ComImport, Guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    internal interface IPropertyStore {
        [PreserveSig] int GetCount(out uint count);
        [PreserveSig] int GetAt(uint index, out PropertyKey key);
        [PreserveSig] int GetValue(ref PropertyKey key, out PropVariant value);
        [PreserveSig] int SetValue(ref PropertyKey key, ref PropVariant value);
        [PreserveSig] int Commit();
    }
    // Every method up to the last one used, in vtable order.
    [ComImport, Guid("000214F9-0000-0000-C000-000000000046"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    internal interface IShellLinkW {
        void GetPath([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder path, int size, IntPtr findData, uint flags);
        void GetIDList(out IntPtr idList);
        void SetIDList(IntPtr idList);
        void GetDescription([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder text, int size);
        void SetDescription([MarshalAs(UnmanagedType.LPWStr)] string text);
        void GetWorkingDirectory([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder path, int size);
        void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)] string path);
        void GetArguments([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder text, int size);
        void SetArguments([MarshalAs(UnmanagedType.LPWStr)] string text);
        void GetHotkey(out short key);
        void SetHotkey(short key);
        void GetShowCmd(out int command);
        void SetShowCmd(int command);
        void GetIconLocation([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder path, int size, out int index);
        void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string path, int index);
        void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)] string path, uint reserved);
        void Resolve(IntPtr window, uint flags);
        void SetPath([MarshalAs(UnmanagedType.LPWStr)] string path);
    }
    [ComImport, Guid("00021401-0000-0000-C000-000000000046")]
    internal class ShellLinkObject { }
    public static class ShortcutFile {
        // {target, arguments}
        public static string[] Read(string lnkPath) {
            object link = new ShellLinkObject();
            try {
                ((IPersistFile)link).Load(lnkPath, 0);  // STGM_READ
                StringBuilder target = new StringBuilder(4096);
                StringBuilder arguments = new StringBuilder(4096);
                ((IShellLinkW)link).GetPath(target, target.Capacity, IntPtr.Zero, 0);
                ((IShellLinkW)link).GetArguments(arguments, arguments.Capacity);
                return new string[] { target.ToString(), arguments.ToString() };
            } finally {
                Marshal.FinalReleaseComObject(link);
            }
        }
        // An existing file is loaded first: settings not passed here stay.
        public static void Write(string lnkPath, string target, string arguments, string workDir,
                                 string iconPath, string description) {
            object link = new ShellLinkObject();
            try {
                IPersistFile file = (IPersistFile)link;
                if (System.IO.File.Exists(lnkPath)) { file.Load(lnkPath, 2); }  // STGM_READWRITE
                IShellLinkW shell = (IShellLinkW)link;
                shell.SetPath(target);
                shell.SetArguments(arguments);
                shell.SetWorkingDirectory(workDir);
                if (!String.IsNullOrEmpty(iconPath)) { shell.SetIconLocation(iconPath, 0); }
                shell.SetDescription(description);
                file.Save(lnkPath, true);
            } finally {
                Marshal.FinalReleaseComObject(link);
            }
        }
    }
    public static class ShortcutAppId {
        [DllImport("ole32.dll")] private static extern int PropVariantClear(ref PropVariant value);
        // PKEY_AppUserModel_ID
        private static PropertyKey AppIdKey() {
            PropertyKey key = new PropertyKey();
            key.FormatId = new Guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3");
            key.PropertyId = 5;
            return key;
        }
        public static void Set(string lnkPath, string appId) {
            object link = new ShellLinkObject();
            try {
                IPersistFile file = (IPersistFile)link;
                file.Load(lnkPath, 2);  // STGM_READWRITE
                IPropertyStore store = (IPropertyStore)link;
                PropertyKey key = AppIdKey();
                PropVariant value = new PropVariant();
                value.VarType = 31;
                value.Pointer = Marshal.StringToCoTaskMemUni(appId);
                try {
                    Marshal.ThrowExceptionForHR(store.SetValue(ref key, ref value));
                    Marshal.ThrowExceptionForHR(store.Commit());
                } finally {
                    Marshal.FreeCoTaskMem(value.Pointer);
                }
                file.Save(lnkPath, true);
            } finally {
                Marshal.FinalReleaseComObject(link);
            }
        }
        public static string Get(string lnkPath) {
            object link = new ShellLinkObject();
            try {
                ((IPersistFile)link).Load(lnkPath, 0);  // STGM_READ
                IPropertyStore store = (IPropertyStore)link;
                PropertyKey key = AppIdKey();
                PropVariant value;
                Marshal.ThrowExceptionForHR(store.GetValue(ref key, out value));
                try {
                    return value.VarType == 31 ? Marshal.PtrToStringUni(value.Pointer) : null;
                } finally {
                    PropVariantClear(ref value);
                }
            } finally {
                Marshal.FinalReleaseComObject(link);
            }
        }
    }
}
'@.Replace('SCRIBBY_NAMESPACE', $ns)
        $script:ShortcutAppId = [type]"$ns.ShortcutAppId"
        $script:ShortcutFile = [type]"$ns.ShortcutFile"
        return $true
    } catch {
        $script:ShellLinkError = $_.Exception.Message
        return $false
    }
}

# The fallback when the C# helpers are missing. Add-Type also fails when %TEMP%
# holds characters outside the ANSI code page (csc.exe cannot write there), and
# WScript.Shell cannot hold such characters at all; this object can.
function Get-ShellLinkObject([string]$LnkPath) {
    # The .lnk must exist.
    $folder = (New-Object -ComObject Shell.Application).NameSpace([IO.Path]::GetDirectoryName($LnkPath))
    return $folder.ParseName([IO.Path]::GetFileName($LnkPath)).GetLink
}

function Read-ShortcutLink([string]$LnkPath) {
    # Read-only. Throws when the file is not a readable shortcut.
    if (Test-ShellLinkHelpers) {
        $link = $script:ShortcutFile::Read($LnkPath)
        return [pscustomobject]@{ TargetPath = $link[0]; Arguments = $link[1] }
    }
    $lnk = Get-ShellLinkObject $LnkPath
    return [pscustomobject]@{ TargetPath = [string]$lnk.Path; Arguments = [string]$lnk.Arguments }
}

function Write-ShortcutLink([string]$LnkPath, [string]$Target, [string]$Arguments, [string]$WorkDir,
                            [string]$IconPath, [string]$Description) {
    # An empty $IconPath leaves the icon alone. Throws on failure.
    if (Test-ShellLinkHelpers) {
        $script:ShortcutFile::Write($LnkPath, $Target, $Arguments, $WorkDir, $IconPath, $Description)
        return
    }
    $isNew = -not [IO.File]::Exists($LnkPath)
    try {
        if ($isNew) { [IO.File]::WriteAllBytes($LnkPath, (New-Object byte[] 0)) }
        $lnk = Get-ShellLinkObject $LnkPath
        $lnk.Path             = $Target
        $lnk.Arguments        = $Arguments
        $lnk.WorkingDirectory = $WorkDir
        if ($IconPath) { $lnk.SetIconLocation($IconPath, 0) }
        $lnk.Description      = $Description
        $lnk.Save()
    } catch {
        # An empty .lnk left behind would count as foreign on the next run.
        if ($isNew) { [IO.File]::Delete($LnkPath) }
        throw
    }
}

function Get-ShortcutState([string]$LnkPath, [string]$Kind) {
    # 'missing', 'own' (safe to rewrite) or 'foreign' (keep). Read-only: the
    # shortcut is never saved here. A folder or a link with that name is foreign.
    $attrs = $null
    try { $attrs = [IO.File]::GetAttributes($LnkPath) } catch { $attrs = $null }
    if ($null -eq $attrs) { return 'missing' }
    $bad = [IO.FileAttributes]::Directory -bor [IO.FileAttributes]::ReparsePoint
    if (($attrs -band $bad) -ne 0) { return 'foreign' }
    try {
        $lnk = Read-ShortcutLink $LnkPath
        $target = $lnk.TargetPath
        $arguments = $lnk.Arguments
    } catch {
        return 'foreign'
    }
    if ($Kind -eq 'Uninstall') {
        if ((Test-EndsWithPath $target '\WindowsPowerShell\v1.0\powershell.exe') -and
            $arguments -match '^-NoProfile -ExecutionPolicy Bypass -File "[^"]+\\uninstall\.ps1"$') { return 'own' }
        # The windowed uninstaller: only this folder's own unins000.exe.
        if ((Test-PathArgInside $target $Root) -and (Test-EndsWithPath $target ('\' + $InnoUninstallerName)) -and
            $arguments -ceq $InnoUninstallerArgs) { return 'own' }
        return 'foreign'
    }
    if ((Test-PathArgInside $target $Root) -or (Test-PathArgInside (Get-FirstArgument $arguments) $Root)) { return 'own' }
    if ((Test-EndsWithPath $target ('\' + $GuiVenvName + '\Scripts\pythonw.exe')) -and
        (Test-EndsWithPath (Get-Unquoted (Get-FirstArgument $arguments)) '\gui_pyside\main.py')) { return 'own' }
    return 'foreign'
}

function Set-ShortcutAppUserModelId([string]$LnkPath, [string]$AppId) {
    # Writes System.AppUserModel.ID into a saved .lnk through IPropertyStore;
    # everything else in it stays. Throws on failure: the caller decides.
    if (-not (Test-ShellLinkHelpers)) { throw $script:ShellLinkError }
    $script:ShortcutAppId::Set($LnkPath, $AppId)
}

# Creates or refreshes one shortcut; keeps (and warns about) a foreign one.
# -AppUserModelId: the taskbar identity (only Scribby.lnk carries one).
function Set-OwnShortcut {
    param([string]$Path, [string]$Kind, [string]$Target, [string]$Arguments, [string]$WorkDir, [string]$Description,
          [string]$AppUserModelId = '')
    if ((Get-ShortcutState $Path $Kind) -eq 'foreign') {
        Say-Warn ('Not replaced: ' + $Path + ' already exists and is not a Scribby shortcut. Move it away and run setup.ps1 again to create it.')
        return
    }
    if ($DryRun) {
        Say-Dry ('would create shortcut ' + $Path + ' -> ' + $Target + ' ' + $Arguments + ' (start in ' + $WorkDir + ')')
        return
    }
    $icon = Join-Path $Root 'assets\icon\scribby.ico'
    if (-not [IO.File]::Exists($icon)) { $icon = '' }
    Write-ShortcutLink $Path $Target $Arguments $WorkDir $icon $Description
    if ($AppUserModelId) {
        # Without it the shortcut still works; only the running window shows
        # as a second taskbar icon next to a pinned Scribby (finding 21).
        # Add-Type can be blocked (constrained language mode): not fatal.
        try {
            Set-ShortcutAppUserModelId $Path $AppUserModelId
        } catch {
            Say-Warn ('Shortcut ' + $Path + ' was created and works, but one of its settings could not be written (' + $_.Exception.Message + '). If you pin Scribby to the taskbar, the open window may show as a second icon. Scribby itself is not affected.')
        }
    }
    Say-Ok ('Created ' + $Path)
}

# Start menu and desktop, or the -ShortcutDirs folders of the test hook.
function Get-ShortcutFolders {
    $dirs = @(foreach ($v in @($ShortcutDirs)) { foreach ($d in ([string]$v).Split('|')) { if ($d) { $d } } })
    if ($dirs.Count -gt 0) { return $dirs }
    return @([Environment]::GetFolderPath('Programs'), [Environment]::GetFolderPath('Desktop'))
}

function Test-ShortcutHook {
    # -ShortcutsOnly and -ShortcutDirs come together, or not at all.
    $dirs = @(foreach ($v in @($ShortcutDirs)) { foreach ($d in ([string]$v).Split('|')) { if ($d) { $d } } })
    if ($dirs.Count -gt 0 -and -not $ShortcutsOnly) { Stop-Setup 6 '-ShortcutDirs is accepted only together with -ShortcutsOnly.' }
    if ($ShortcutsOnly -and $dirs.Count -eq 0) { Stop-Setup 6 '-ShortcutsOnly needs -ShortcutDirs.' }
    foreach ($d in $dirs) {
        if (-not (Test-IsAbsolutePath $d) -or -not [IO.Directory]::Exists($d)) {
            Stop-Setup 6 ('-ShortcutDirs holds a folder that is not an existing absolute path: ' + $d)
        }
    }
}

function New-UninstallShortcut {
    $uninstaller = Join-Path $Root 'uninstall.ps1'
    if (-not $DryRun -and -not [IO.File]::Exists($uninstaller)) {
        Say-Warn ('No uninstall shortcut created: ' + $uninstaller + ' does not exist.')
        return
    }
    # Installed by the .exe installer: its windowed uninstaller (unins000.exe,
    # which runs uninstall.ps1 hidden). A copy from git: the console script.
    $inno = Join-Path $Root $InnoUninstallerName
    $target = Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe'
    $arguments = '-NoProfile -ExecutionPolicy Bypass -File "' + $uninstaller + '"'
    if ([IO.File]::Exists($inno)) {
        $target = $inno
        $arguments = $InnoUninstallerArgs
    }
    try {
        Set-OwnShortcut (Join-Path $Root $UninstallLnkName) 'Uninstall' $target $arguments $env:USERPROFILE 'Uninstall Scribby'
    } catch {
        Say-Warn ('Could not create the uninstall shortcut: ' + $_.Exception.Message + ' (you can run uninstall.ps1 in this folder instead).')
    }
}

function New-ScribbyShortcuts {
    $target = Join-Path (Join-Path $Root $GuiVenvName) 'Scripts\pythonw.exe'
    $main   = Join-Path $Root 'gui_pyside\main.py'
    $places = @(foreach ($dir in @(Get-ShortcutFolders)) { Join-Path $dir 'Scribby.lnk' })
    if (-not $DryRun) {
        foreach ($f in @($target, $main)) {
            if (-not (Test-Path -LiteralPath $f -PathType Leaf)) {
                Say-Warn ('No shortcut created: ' + $f + ' does not exist.')
                return
            }
        }
    }
    try {
        foreach ($p in $places) {
            Set-OwnShortcut $p 'Scribby' $target ('"' + $main + '"') $Root 'Scribby - local transcription with speaker labels' $ScribbyAppUserModelId
        }
        Say-Info 'To remove Scribby and these shortcuts, double-click "Uninstall Scribby" in this folder.'
    } catch {
        Say-Warn ('Could not create the shortcuts: ' + $_.Exception.Message + ' (not important: launch Scribby with the command shown below).')
    }
}

function Install-Shortcuts {
    # The Start menu / desktop shortcuts, after the GUI is installed (the
    # uninstall shortcut is made earlier, before the install steps).
    Say-Step 'Shortcuts'
    Say-Stage 'shortcuts-final'
    New-ScribbyShortcuts
}

# --------------------------------------------------------------------------
# Hugging Face token guidance (presence only; the token is never read)
# --------------------------------------------------------------------------
function Test-TokenConfigured {
    if ([Environment]::GetEnvironmentVariable('HF_TOKEN', 'Process') -or
        [Environment]::GetEnvironmentVariable('HF_TOKEN', 'User')) { return $true }
    $hfHome = [Environment]::GetEnvironmentVariable('HF_HOME', 'Process')
    if (-not $hfHome) { $hfHome = Join-Path (Join-Path $env:USERPROFILE '.cache') 'huggingface' }
    return (Test-Path -LiteralPath (Join-Path $hfHome 'token') -PathType Leaf)
}

function Show-NextSteps {
    $guiPyw = '.\' + $GuiVenvName + '\Scripts\pythonw.exe'
    $guiPy  = '.\' + $GuiVenvName + '\Scripts\python.exe'
    $engPy  = '.\' + $EngineVenvName + '\Scripts\python.exe'
    Say-Step 'Next steps'
    if (-not $SkipGui) {
        Say 'Start the app (from this folder; the window opens with no console):'
        Say ('    ' + $guiPyw + ' .\gui_pyside\main.py') 'White'
        Say ('  To see error messages while debugging, use ' + $guiPy + ' instead of pythonw.exe.')
        if (-not $CreateShortcut -and -not $FromInstaller) {
            Say '  Want a Start menu / desktop icon? Run  .\setup.ps1 -CreateShortcut  (safe to re-run).'
        }
        Say ''
    }
    if (-not $SkipEngine) {
        Say 'Command line (the engine alone, no window):'
        Say ('    ' + $engPy + ' .\transcribe_with_speakers.py --help') 'White'
        Say ''
    }
    Say 'Speaker labels need a free Hugging Face token (transcription without speakers, and'
    Say 'single-speaker mode, work without one):'
    Say '  1. Create a free account at https://huggingface.co/join'
    Say '  2. Open https://huggingface.co/pyannote/speaker-diarization-community-1 and accept the terms.'
    Say '  3. Create an access token with the "Read" role at https://huggingface.co/settings/tokens'
    Say '  4. Give it to Scribby, either way (paste the token at a prompt or in a settings window,'
    Say '     never into a command line, where it would stay in your shell history):'
    Say '       a) run this and paste the token when it asks for it:'
    Say ('          .\' + $EngineVenvName + '\Scripts\hf.exe auth login') 'White'
    Say '       b) or in Windows: Start, "Edit environment variables for your account", New under'
    Say '          User variables, name HF_TOKEN, value = your token; then restart Scribby.'
    Say '     Never post the token in an issue.'
    if (Test-TokenConfigured) {
        Say-Info 'A Hugging Face token already seems to be configured on this machine (not checked for validity).'
    }
    Say ''
    Say 'The first run downloads the speech models from Hugging Face (several GB); keep the'
    Say 'internet connection on. Audio and transcripts never leave the machine.'
}

# Writes -UiLanguage into settings.json. A failure is only a warning: the
# install itself succeeded, so the exit code stays as it is.
function Save-UiLanguage {
    $vpy = Join-Path $Root ($GuiVenvName + '\Scripts\python.exe')
    $helper = Join-Path $Root 'installer\set_ui_language.py'
    try { $r = Invoke-Capture $vpy @('-I', $helper, '--locale', $UiLanguage) }
    catch { $r = @{ ExitCode = -1; Text = $_.Exception.Message } }
    if ($r.ExitCode -eq 0) {
        Say-Ok ('Interface language set to ' + $UiLanguage)
    } else {
        $why = if ($r.Text) { $r.Text } else { 'exit code ' + $r.ExitCode }
        Say-Warn ('Could not save the interface language (' + $UiLanguage + '): ' + $why)
    }
}

# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
$exitCode = 0
# Installer runs: Inno's ExecAndLogOutput decodes this process's output as
# UTF-8, but Windows PowerShell writes redirected output in the console code
# page (OEM, e.g. 866), so localized Windows error texts arrived garbled
# (installer task 15, ENC-1). UTF-8 without BOM for the installer only; a
# console run keeps its code page. pip's output, piped through Out-Host, is
# read in the same encoding (PYTHONIOENCODING=utf-8 below), so it stays intact.
$SavedOutputEncoding = $null
if ($FromInstaller) {
    try {
        $SavedOutputEncoding = [Console]::OutputEncoding
        [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
    } catch { $SavedOutputEncoding = $null }
}
try {
    if ($SkipEngine -and $SkipGui) {
        Stop-Setup 6 'Nothing to do: both -SkipEngine and -SkipGui were given.'
    }
    Test-ShortcutHook

    if (-not $DryRun -and -not $ShortcutsOnly) {
        Remove-OldSetupLogs
        $script:LogFile = Join-Path (Get-TempDir) ('scribby-setup-' + (Get-Date).ToString('yyyyMMdd-HHmmss') + '.log')
        try { Set-Content -LiteralPath $script:LogFile -Value ('Scribby setup log, started ' + (Get-Date).ToString('s')) -Encoding UTF8 }
        catch { $script:LogFile = $null }
    }

    Say 'Scribby setup' 'White'
    Say ('Folder: ' + $Root)
    if ($DryRun) { Say 'DRY RUN: nothing will be created, installed or deleted.' 'DarkCyan' }
    if ($script:LogFile) { Say ('Log: ' + $script:LogFile) }

    if (-not $ShortcutsOnly) {
        Say-Step 'Checking this computer'
        Say-Stage 'check'
        Test-Windows
        Test-InterferingEnvironment
        $python = Find-Python312
        Test-NvidiaDriver
        $need = 0
        $engVenv = Join-Path $Root $EngineVenvName
        $guiVenv = Join-Path $Root $GuiVenvName
        # A venv that -RepairBroken or Test-VenvStale will rebuild needs the space of a new one.
        $pyId = if ($RecreateStale -or $FromInstaller) { Get-BasePythonId $python } else { '' }
        if (-not $SkipEngine -and ($Recreate -or (Test-VenvRecreateRequested $EngineVenvName) -or -not (Test-Path -LiteralPath $engVenv) -or (Test-VenvStale $engVenv $pyId) -or ($RepairBroken -and -not (Test-VenvWorks $engVenv)))) { $need += $MinFreeGbEngine }
        if (-not $SkipGui    -and ($Recreate -or (Test-VenvRecreateRequested $GuiVenvName) -or -not (Test-Path -LiteralPath $guiVenv) -or (Test-VenvStale $guiVenv $pyId) -or ($RepairBroken -and -not (Test-VenvWorks $guiVenv)))) { $need += $MinFreeGbGui }
        if ($need -gt 0) { Test-DiskSpace $need } else { Say-Ok 'Environments already exist; no extra disk space check needed' }
        if (-not $SkipGui) {
            Say-Info 'The GUI environment includes NVIDIA''s cuBLAS 13 libraries for summaries (pip packages nvidia-cublas and nvidia-cuda-nvrtc from PyPI, NVIDIA proprietary licence): an extra download of about 430 MB, about 586 MB on disk. No CUDA Toolkit is needed.'
        }
        Test-PathLength
        Test-ProjectFiles
        Test-Connectivity
    }

    # The uninstall shortcut is always created (also without -CreateShortcut),
    # and before the install steps, so a setup that fails later leaves it.
    if (-not $VenvOnly) {
        Say-Step 'Shortcuts'
        Say-Stage 'shortcuts'
        New-UninstallShortcut
    }

    if (-not $ShortcutsOnly) {
        if (-not $SkipEngine) { Install-Engine $python }
        if (-not $SkipGui)    { Install-Gui $python }
    }

    if (-not $VenvOnly -and $CreateShortcut -and -not $SkipGui) {
        # -ShortcutsOnly installs nothing: no second step header.
        if ($ShortcutsOnly) { New-ScribbyShortcuts } else { Install-Shortcuts }
    }
    if ($CreateShortcut -and $SkipGui) { Say-Warn '-CreateShortcut needs the GUI environment; no shortcut created because of -SkipGui.' }
    if ($UiLanguage -and -not $DryRun -and -not $ShortcutsOnly -and -not $SkipGui) { Save-UiLanguage }

    Say-Step 'Summary'
    Say-Stage 'summary'
    foreach ($r in $script:Results) { Say-Ok $r }
    if ($script:Warnings.Count -gt 0) {
        Say ($script:Warnings.Count.ToString() + ' warning(s) above need a look; none of them stopped the setup.') 'Yellow'
    }
    if ($DryRun) {
        Say 'Dry run finished. Nothing was changed. Run .\setup.ps1 (without -DryRun) to install.' 'DarkCyan'
    } elseif ($ShortcutsOnly) {
        Say 'Shortcut-only run finished.' 'Gray'
    } elseif ($VenvOnly) {
        Say 'Environment-only run finished (no packages installed).' 'Gray'
    } else {
        Show-NextSteps
        Say ''
        Say-Ok 'Setup finished.'
        if ($script:LogFile) { Say ('Log: ' + $script:LogFile) }
    }
} catch {
    if ($script:ExitCode -eq 0) {
        $script:ExitCode = 1
        Say ''
        Say ('[FAIL] Unexpected error: ' + $_.Exception.Message) 'Red'
        if ($_.InvocationInfo) { Say ('       at ' + $_.InvocationInfo.PositionMessage.Replace("`n", ' ')) 'Red' }
        if ($script:LogFile) { Say ('       Log: ' + $script:LogFile) 'Red' }
    }
} finally {
    Restore-ProcessEnv
    if ($null -ne $SavedOutputEncoding) {
        try { [Console]::OutputEncoding = $SavedOutputEncoding } catch { }
    }
}
exit $script:ExitCode
