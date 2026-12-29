<#
installer-helper.ps1 -- the checkable logic of the Scribby .exe installer.

Inno Setup extracts this file into {tmp} (Flags: dontcopy; it never lands in
the program folder) and runs it with Windows PowerShell 5.1:

  powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File installer-helper.ps1 -Action <A> ...

with a time limit per action; on timeout Inno stops it and its children.

Output contract (the Pascal side parses it without JSON):
  * stdout carries ONLY result lines "CODE|field|field", UTF-8 without BOM;
    diagnostics go to stderr.
  * Exit code 0 when the action ran (the result is in the lines), 2 for a bad
    argument, 1 for an unexpected error (last line "ERROR|<reason>", or
    "FAIL|<reason>" for InstallPython). Preflight always ends with "END".

Actions:
  Preflight      -Root -MinDriverMajor -MinFreeGbApp -MinFreeGbProfile -NoNvidiaPolicy warn|block
                 BLOCK|no_vcruntime|<dlls>  BLOCK|disk_app|<free_gb>|<need_gb>|<drive>
                 WARN|disk_profile|<free_gb>|<drive>  BLOCK|path_long|<len>  BLOCK|running
                 BLOCK|no_nvidia (block) / WARN|no_nvidia (warn)  WARN|driver_old|<major>
                 BLOCK|no_network|<host>  WARN|no_torch_files|<host>  END
  CheckPython    -Root -Version -Sha256           OK | MISSING | MISMATCH|<marker version>
  InstallPython  -Root -Archive -Version -Sha256  OK | FAIL|<reason>  (old python\ kept on FAIL)
  PruneStale     -Root -NewManifest               REMOVED|<rel> / SKIPPED|<rel>|<reason>
  CompareVersion -Root -New                       NONE | OLDER|<installed> | SAME | NEWER | UNKNOWN|<text>
  UiLanguage     [-UiCulture <name>]              UILANG|<code>|settings|windows|fallback
                 (%APPDATA%\Scribby\settings.json first; -UiCulture defaults to Get-UICulture)

Read-only except InstallPython (writes <Root>\python) and PruneStale
(deletes plain files listed in the old manifest, inside <Root> only). No
process is ever stopped except a child this script started and that timed out.
#>
[CmdletBinding()]
param(
    [string]$Action,
    [string]$Root,
    [string]$MinDriverMajor,
    [string]$MinFreeGbApp = '13',
    [string]$MinFreeGbProfile = '11',
    [string]$NoNvidiaPolicy = 'warn',
    [string]$Version,
    [string]$Sha256,
    [string]$Archive,
    [string]$NewManifest,
    [string]$New,
    [string]$UiCulture,
    # Test-only inputs: they replace the system query they are named after.
    [Parameter(DontShow)][string]$NvidiaSmiOutput,
    [Parameter(DontShow)][string]$FreeGbJson,
    [Parameter(DontShow)][string]$ProcessesJson,
    [Parameter(DontShow)][switch]$SkipNetwork,
    # Test-only: comma list of hosts to treat as unreachable; when given, no
    # host is contacted (every other host counts as reachable).
    [Parameter(DontShow)][string]$UnreachableHosts,
    [Parameter(DontShow)][string]$LongPathsEnabled,
    [Parameter(DontShow)][string]$System32Dir,
    # Test-only: comma list of InstallPython folder moves to fail (park,place,restore).
    [Parameter(DontShow)][string]$FailMove,
    [Parameter(ValueFromRemainingArguments = $true, DontShow)][string[]]$Rest
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
# Inside a function $PSBoundParameters is that function's own: keep the script's.
$script:SmiGiven = $PSBoundParameters.ContainsKey('NvidiaSmiOutput')
$script:FakeNetwork = $PSBoundParameters.ContainsKey('UnreachableHosts')
$script:FakeUnreachable = @(([string]$UnreachableHosts).Split(',') | ForEach-Object { $_.Trim() } | Where-Object { $_ })
$script:FailMoveSteps = @(([string]$FailMove).Split(',') | ForEach-Object { $_.Trim() } | Where-Object { $_ })
$script:ManifestName = 'uninstall-manifest.txt'
$script:VcRuntimeDlls = @('msvcp140.dll', 'vcruntime140.dll', 'vcruntime140_1.dll')
# Download hosts that BLOCK when unreachable: pip, the PyTorch index, GitHub,
# and the host GitHub release downloads redirect to (installer plan, task 6
# results).
$script:NetworkHosts = @('pypi.org', 'download.pytorch.org', 'github.com', 'release-assets.githubusercontent.com')
# Hosts that only WARN when unreachable: the host the PyTorch index links its
# wheel files to (download-r2; installer task 15, NET-1: an allow-list without
# it passed the old preflight and failed on the torch download). A warning,
# not a block (user decision 2026-12-07): if PyTorch moves its file CDN,
# already-released installers must still install. Release checklist: re-check
# the PyTorch file host before each release; if the index links elsewhere,
# update this name (and $TorchFilesHost in setup.ps1).
$script:WarnOnlyHosts = @('download-r2.pytorch.org')
$script:Inv = [Globalization.CultureInfo]::InvariantCulture

# One writer for all result lines: UTF-8 without BOM straight to the stdout
# handle, independent of the console code page (paths may hold Cyrillic).
$script:Out = New-Object IO.StreamWriter([Console]::OpenStandardOutput(), (New-Object Text.UTF8Encoding($false)))
$script:Out.AutoFlush = $true
$script:Out.NewLine = "`r`n"
# Diagnostics the same way: the installer reads both streams as UTF-8 (setup
# and uninstall scripts through ExecAndLogOutput, this helper through files),
# and Windows error texts are localized (installer task 15, ENC-1).
$script:Err = $null
try {
    $script:Err = New-Object IO.StreamWriter([Console]::OpenStandardError(), (New-Object Text.UTF8Encoding($false)))
    $script:Err.AutoFlush = $true
    $script:Err.NewLine = "`r`n"
} catch { $script:Err = $null }

function Emit([string]$Line) { $script:Out.WriteLine($Line) }
function Diag([string]$Text) {
    try {
        if ($script:Err) { $script:Err.WriteLine('installer-helper: ' + $Text) }
        else { [Console]::Error.WriteLine('installer-helper: ' + $Text) }
    } catch { }
}

function Get-SafeField([string]$Text, [int]$Max = 0) {
    # One output field: no "|", no line breaks or other control characters.
    if ($null -eq $Text) { return '' }
    $t = [regex]::Replace($Text, '[\x00-\x1f\x7f|]', '_')
    if ($Max -gt 0 -and $t.Length -gt $Max) { $t = $t.Substring(0, $Max) }
    return $t
}

$script:BadArgument = $null
function Stop-BadArgument([string]$Name) {
    $script:BadArgument = $Name
    throw "bad argument: -$Name"
}

# ---------------------------------------------------------------------------
# Path rules: copied from uninstall.ps1 (the helper runs alone from {tmp} and
# cannot dot-source it). tests\test_installer_helper.py checks that PruneStale
# refuses the same manifest lines as Read-UninstallManifest.
# ---------------------------------------------------------------------------

function Test-IsAbsolutePath([string]$Path) {
    if ($Path -match '^\\\\[?.]\\') {
        $rest = $Path.Substring(4)
        return ($Path[2] -eq '?' -and ($rest -match '^[A-Za-z]:\\' -or $rest -match '^UNC\\[^\\]'))
    }
    return ($Path -match '^[A-Za-z]:\\' -or $Path -match '^\\\\')
}

function Test-IsNormalizedPath([string]$Path) {
    if ($Path.IndexOfAny([char[]]'/*?"<>|') -ge 0) { return $false }
    if ($Path -match '^[A-Za-z]:\\') {
        $rest = $Path.Substring(3)
    } elseif ($Path -match '^\\\\[^\\.][^\\]*\\[^\\]+') {
        $rest = $Path.Substring($Matches[0].Length)
        if ($rest.StartsWith('\')) { $rest = $rest.Substring(1) }
    } else {
        return $false
    }
    if ($rest.IndexOf(':') -ge 0) { return $false }
    if ($rest.EndsWith('\')) { $rest = $rest.Substring(0, $rest.Length - 1) }
    if ($rest -eq '') { return $true }
    foreach ($part in $rest.Split('\')) {
        if ($part -eq '' -or $part -eq '.' -or $part -eq '..') { return $false }
    }
    return $true
}

function Get-CanonicalPath([string]$Path) {
    # Lexical only: links are not resolved; a full path is not passed through
    # GetFullPath (that would strip trailing dots/spaces from names).
    if ([string]::IsNullOrEmpty($Path)) { throw 'empty path' }
    $p = $Path
    if ($p.StartsWith('\\?\UNC\', [StringComparison]::OrdinalIgnoreCase)) {
        $p = '\\' + $p.Substring(8)
    } elseif ($p.StartsWith('\\?\')) {
        $p = $p.Substring(4)
    }
    if (-not (Test-IsNormalizedPath $p)) { $p = [IO.Path]::GetFullPath($p) }
    if ($p.Length -gt 3 -and $p.EndsWith('\')) { $p = $p.TrimEnd('\') }
    return $p
}

function Test-StrictlyInside([string]$Path, [string]$Base) {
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

function ConvertTo-LongPath([string]$Path) {
    if ($Path.StartsWith('\\?\')) { return $Path }
    if ($Path.StartsWith('\\')) { return '\\?\UNC\' + $Path.Substring(2) }
    return '\\?\' + $Path
}

function Get-EntryAttributes([string]$Path) {
    # Attributes of the entry itself (a link is not followed); $null if missing.
    try {
        return [IO.File]::GetAttributes((ConvertTo-LongPath (Get-CanonicalPath $Path)))
    } catch {
        return $null
    }
}

function Test-IsLink($Attrs) {
    return ($null -ne $Attrs -and ($Attrs -band [IO.FileAttributes]::ReparsePoint) -ne 0)
}

function Test-LinkOnTheWay([string]$Path, [string]$Base) {
    # True when $Base itself or a folder between $Base and $Path is a link.
    $b = Get-CanonicalPath $Base
    $p = Get-CanonicalPath $Path
    if (Test-IsLink (Get-EntryAttributes $b)) { return $true }
    $cut = $p.LastIndexOf('\')
    while ($cut -gt $b.Length) {
        $folder = $p.Substring(0, $cut)
        if (Test-IsLink (Get-EntryAttributes $folder)) { return $true }
        $cut = $folder.LastIndexOf('\')
    }
    return $false
}

function Test-UnsafeManifestLine([string]$Rel, [string]$Base) {
    # Exactly the refusals of Read-UninstallManifest in uninstall.ps1.
    $unsafe = ($Rel.Contains('..') -or $Rel.Contains(':') -or $Rel.StartsWith('\') -or
               $Rel.IndexOfAny([char[]]'*?"<>|') -ge 0)
    if (-not $unsafe) { $unsafe = -not (Test-StrictlyInside (Join-Path $Base $Rel) $Base) }
    return $unsafe
}

function Read-ManifestLines([string]$Path) {
    # Non-empty, non-comment lines, "/" turned into "\".
    $lines = New-Object System.Collections.Generic.List[string]
    foreach ($raw in [IO.File]::ReadAllLines($Path, [Text.Encoding]::UTF8)) {
        $line = $raw.Trim()
        if ($line -eq '' -or $line.StartsWith('#')) { continue }
        $lines.Add($line.Replace('/', '\'))
    }
    return , $lines.ToArray()
}

# ---------------------------------------------------------------------------
# Arguments and small helpers
# ---------------------------------------------------------------------------

function Get-RootArg {
    if (-not $Root -or -not (Test-IsAbsolutePath $Root)) { Stop-BadArgument 'Root' }
    try { return (Get-CanonicalPath $Root) } catch { Stop-BadArgument 'Root' }
}

function Get-NumberArg([string]$Name, [string]$Value) {
    $n = 0.0
    if (-not [double]::TryParse($Value, [Globalization.NumberStyles]::Float, $script:Inv, [ref]$n) -or $n -lt 0) {
        Stop-BadArgument $Name
    }
    return $n
}

function Get-VersionArg([string]$Name, [string]$Value) {
    if ($Value -notmatch '^\d{1,9}\.\d{1,9}\.\d{1,9}$') { Stop-BadArgument $Name }
    return $Value
}

function Get-Sha256Arg {
    if ($Sha256 -notmatch '^[0-9A-Fa-f]{64}$') { Stop-BadArgument 'Sha256' }
    return $Sha256.ToLowerInvariant()
}

function Format-Gb([double]$Value) {
    return ([math]::Round($Value, 1)).ToString($script:Inv)
}

function Get-NativeSystem32 {
    # A 32-bit PowerShell sees SysWOW64 under System32; the x64 runtime DLLs
    # live in the real System32, reachable there as Sysnative.
    $sys = Join-Path $env:SystemRoot 'System32'
    if ([Environment]::Is64BitOperatingSystem -and -not [Environment]::Is64BitProcess) {
        $sys = Join-Path $env:SystemRoot 'Sysnative'
    }
    return $sys
}

function Invoke-Tool([string]$Exe, [string]$Arguments, [string]$WorkDir, [IO.Stream]$StdinStream, [int]$TimeoutSec) {
    # Runs a child without a window; stdout/stderr captured. A child that does
    # not finish in time is stopped (only this script's own child). The child
    # never inherits the caller's working folder: without -WorkDir it runs in
    # the temp folder. $StdinStream (the caller owns and disposes it) is copied
    # to the child's stdin from its current position.
    $psi = New-Object Diagnostics.ProcessStartInfo
    $psi.FileName = $Exe
    $psi.Arguments = $Arguments
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.RedirectStandardInput = ($null -ne $StdinStream)
    if (-not $WorkDir) { $WorkDir = [IO.Path]::GetTempPath() }
    $psi.WorkingDirectory = $WorkDir
    # .NET Framework writes Console.InputEncoding's preamble to the child's stdin
    # at Start: under code page 65001 tar got EF BB BF ahead of the archive.
    $savedEnc = $null
    if ($psi.RedirectStandardInput -and [Console]::InputEncoding.GetPreamble().Length -gt 0) {
        $savedEnc = [Console]::InputEncoding
        [Console]::InputEncoding = New-Object Text.UTF8Encoding($false)
    }
    try { $p = [Diagnostics.Process]::Start($psi) }
    finally { if ($savedEnc) { [Console]::InputEncoding = $savedEnc } }
    try {
        $out = $p.StandardOutput.ReadToEndAsync()
        $err = $p.StandardError.ReadToEndAsync()
        if ($null -ne $StdinStream) {
            try { $StdinStream.CopyTo($p.StandardInput.BaseStream) } catch { Diag ('stdin: ' + $_.Exception.Message) }
            finally {
                try { $p.StandardInput.Close() } catch { }
            }
        }
        if (-not $p.WaitForExit($TimeoutSec * 1000)) {
            try { $p.Kill() } catch { }
            return @{ ExitCode = -1; Out = ''; Err = 'timed out' }
        }
        $p.WaitForExit()
        return @{ ExitCode = $p.ExitCode; Out = $out.Result; Err = $err.Result }
    } finally {
        $p.Dispose()
    }
}

function Get-PythonIdentity([string]$PythonExe) {
    # "3.12.16 64" from the interpreter itself, or $null.
    if (-not [IO.File]::Exists($PythonExe)) { return $null }
    try {
        $code = 'import sys;print(*sys.version_info[:3],sep=\".\",end=\" \");print(64 if sys.maxsize > 2**32 else 32)'
        $r = Invoke-Tool $PythonExe ('-I -c "' + $code + '"') $null $null 120
        if ($r.ExitCode -ne 0) { Diag ('python exit ' + $r.ExitCode); return $null }
        return $r.Out.Trim()
    } catch {
        Diag ('python did not start: ' + $_.Exception.Message)
        return $null
    }
}

function Read-Marker([string]$PythonDir) {
    $path = Join-Path $PythonDir 'scribby-python.txt'
    if (-not [IO.File]::Exists($path)) { return $null }
    $marker = @{}
    foreach ($line in [IO.File]::ReadAllLines($path)) {
        $i = $line.IndexOf('=')
        if ($i -gt 0) { $marker[$line.Substring(0, $i).Trim()] = $line.Substring($i + 1).Trim() }
    }
    return $marker
}

# ---------------------------------------------------------------------------
# Preflight
# ---------------------------------------------------------------------------

function Get-FreeGb([string]$Drive) {
    # Free GB on a drive ("C:"), $null if unknown.
    if ($null -ne $script:FreeTable) {
        $prop = $script:FreeTable.PSObject.Properties | Where-Object { $_.Name -ieq $Drive } | Select-Object -First 1
        if ($null -eq $prop) { return $null }
        return [double]$prop.Value
    }
    try {
        $info = New-Object IO.DriveInfo($Drive + '\')
        return ($info.AvailableFreeSpace / 1GB)
    } catch {
        Diag ('free space of ' + $Drive + ' unknown: ' + $_.Exception.Message)
        return $null
    }
}

function Get-DriveOf([string]$Path) {
    if ($Path -match '^([A-Za-z]:)') { return $Matches[1].ToUpperInvariant() }
    return $null
}

function Get-ProfileCacheDir {
    # Where huggingface_hub will put the models (first absolute one wins).
    foreach ($name in @('HF_HUB_CACHE', 'HF_HOME', 'USERPROFILE')) {
        $v = [Environment]::GetEnvironmentVariable($name)
        if ($v -and (Test-IsAbsolutePath $v)) { return $v }
    }
    return $null
}

function Get-NvidiaSmiText {
    # Output of "nvidia-smi --query-gpu=name,driver_version --format=csv,noheader",
    # '' when there is no NVIDIA driver (or it does not answer).
    # The driver's fixed locations first (System32, then the older NVSMI
    # folder); PATH only when neither exists, so a folder early on PATH cannot
    # substitute its own nvidia-smi.exe.
    $candidates = @((Join-Path (Get-NativeSystem32) 'nvidia-smi.exe'))
    $pf = $env:ProgramW6432
    if (-not $pf) { $pf = $env:ProgramFiles }
    if ($pf) { $candidates += (Join-Path $pf 'NVIDIA Corporation\NVSMI\nvidia-smi.exe') }
    if (-not @($candidates | Where-Object { [IO.File]::Exists($_) })) {
        $cmd = Get-Command nvidia-smi -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($cmd) { $candidates += $cmd.Source }
    }
    foreach ($exe in $candidates) {
        if (-not [IO.File]::Exists($exe)) { continue }
        try {
            $r = Invoke-Tool $exe '--query-gpu=name,driver_version --format=csv,noheader' $null $null 30
            if ($r.ExitCode -eq 0) { return [string]$r.Out }
            Diag ('nvidia-smi exit ' + $r.ExitCode)
        } catch {
            Diag ('nvidia-smi did not start: ' + $_.Exception.Message)
        }
        return ''
    }
    return ''
}

function Get-ExecutablePaths {
    if ($script:ProcessesGiven) {
        $paths = @()
        # PS 5.1 emits a JSON array as ONE Object[] item: unroll it first.
        foreach ($item in @(ConvertFrom-Json $ProcessesJson | ForEach-Object { $_ })) {
            if ($null -eq $item) { continue }
            if ($item -is [string]) { $paths += $item } elseif ($item.ExecutablePath) { $paths += [string]$item.ExecutablePath }
        }
        return $paths
    }
    # Read-only query; other users' processes come back without a path.
    # A stuck WMI service fails this check (Diag) instead of the whole preflight.
    return @(Get-CimInstance -ClassName Win32_Process -Property ExecutablePath -OperationTimeoutSec 30 -ErrorAction Stop |
             Where-Object { $_.ExecutablePath } | ForEach-Object { [string]$_.ExecutablePath })
}

function Test-HostReachable([string]$HostName) {
    # Any HTTP answer counts (even 4xx/5xx): only DNS/TCP/TLS failure or a
    # timeout means "no network". Uses the system proxy like pip would not
    # necessarily; setup.ps1 repeats a softer check later.
    $req = [Net.HttpWebRequest]::Create('https://' + $HostName + '/')
    $req.Method = 'HEAD'
    $req.Timeout = 15000
    $req.AllowAutoRedirect = $false
    try {
        $resp = $req.GetResponse()
        $resp.Close()
        return $true
    } catch [Net.WebException] {
        if ($null -ne $_.Exception.Response) { $_.Exception.Response.Close(); return $true }
        Diag ('no answer from ' + $HostName + ': ' + $_.Exception.Status)
        return $false
    }
}

function Invoke-Preflight {
    $rootPath = Get-RootArg
    if ($MinDriverMajor -notmatch '^\d{1,5}$') { Stop-BadArgument 'MinDriverMajor' }
    $minDriver = [int]$MinDriverMajor
    $needApp = Get-NumberArg 'MinFreeGbApp' $MinFreeGbApp
    $needProfile = Get-NumberArg 'MinFreeGbProfile' $MinFreeGbProfile
    if ($NoNvidiaPolicy -ne 'warn' -and $NoNvidiaPolicy -ne 'block') { Stop-BadArgument 'NoNvidiaPolicy' }
    $script:ProcessesGiven = [bool]$ProcessesJson
    $script:FreeTable = $null
    if ($FreeGbJson) {
        try { $script:FreeTable = ConvertFrom-Json $FreeGbJson } catch { Stop-BadArgument 'FreeGbJson' }
    }
    if ($ProcessesJson) {
        try { $null = ConvertFrom-Json $ProcessesJson } catch { Stop-BadArgument 'ProcessesJson' }
    }
    if ($LongPathsEnabled -and $LongPathsEnabled -notmatch '^[01]$') { Stop-BadArgument 'LongPathsEnabled' }

    # Visual C++ runtime (x64): without it torch and ctranslate2 fail to load.
    try {
        $sys = $System32Dir
        if (-not $sys) { $sys = Get-NativeSystem32 }
        $missing = @($script:VcRuntimeDlls | Where-Object { -not [IO.File]::Exists((Join-Path $sys $_)) })
        if ($missing.Count -gt 0) { Emit ('BLOCK|no_vcruntime|' + ($missing -join ',')) }
    } catch { Diag ('runtime check: ' + $_.Exception.Message) }

    # Free space: the program drive blocks, the model cache drive warns. On
    # one shared drive the warning asks for room for both.
    try {
        $appDrive = Get-DriveOf $rootPath
        if ($appDrive) {
            $free = Get-FreeGb -Drive $appDrive
            if ($null -ne $free -and $free -lt $needApp) {
                Emit ('BLOCK|disk_app|' + (Format-Gb $free) + '|' + (Format-Gb $needApp) + '|' + $appDrive)
            }
        }
        $profileDrive = Get-DriveOf (Get-ProfileCacheDir)
        if ($profileDrive) {
            $need = $needProfile
            if ($profileDrive -eq $appDrive) { $need = $needApp + $needProfile }
            $free = Get-FreeGb -Drive $profileDrive
            if ($null -ne $free -and $free -lt $need) {
                Emit ('WARN|disk_profile|' + (Format-Gb $free) + '|' + $profileDrive)
            }
        }
    } catch { Diag ('disk check: ' + $_.Exception.Message) }

    # Path length: folder + 200 characters must stay within MAX_PATH - 1.
    try {
        $long = $LongPathsEnabled
        if (-not $long) {
            $long = '0'
            try {
                $v = (Get-ItemProperty -Path 'HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem' -Name LongPathsEnabled -ErrorAction Stop).LongPathsEnabled
                if ($v -eq 1) { $long = '1' }
            } catch { }
        }
        if ($long -ne '1' -and ($rootPath.Length + 200) -gt 259) {
            Emit ('BLOCK|path_long|' + $rootPath.Length)
        }
    } catch { Diag ('path check: ' + $_.Exception.Message) }

    # A Scribby of THIS folder is running (its venvs or its private Python).
    try {
        $dirs = @('venv_gui', 'venv312', 'python') | ForEach-Object { Join-Path $rootPath $_ }
        $running = $false
        foreach ($exe in @(Get-ExecutablePaths)) {
            foreach ($d in $dirs) { if (Test-StrictlyInside $exe $d) { $running = $true } }
        }
        if ($running) { Emit 'BLOCK|running' }
    } catch { Diag ('process check: ' + $_.Exception.Message) }

    # NVIDIA driver.
    try {
        $smi = ''
        if ($script:SmiGiven) { $smi = [string]$NvidiaSmiOutput } else { $smi = Get-NvidiaSmiText }
        $first = (($smi -split "`n") | Where-Object { $_.Trim() } | Select-Object -First 1)
        if (-not $first) {
            if ($NoNvidiaPolicy -eq 'block') { Emit 'BLOCK|no_nvidia' } else { Emit 'WARN|no_nvidia' }
        } else {
            $cols = $first.Split(',')
            $major = 0
            if ($cols.Count -ge 2 -and
                [int]::TryParse(($cols[$cols.Count - 1].Trim() -split '\.')[0], [ref]$major)) {
                if ($major -lt $minDriver) { Emit ('WARN|driver_old|' + $major) }
            } else {
                Diag 'nvidia-smi answer not understood; driver version not checked'
            }
        }
    } catch { Diag ('driver check: ' + $_.Exception.Message) }

    # Network: never touched with -SkipNetwork or -UnreachableHosts.
    if (-not $SkipNetwork) {
        if (-not $script:FakeNetwork) {
            try {
                [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
            } catch { }
        }
        foreach ($h in @($script:NetworkHosts + $script:WarnOnlyHosts)) {
            $ok = $false
            if ($script:FakeNetwork) {
                $ok = -not ($script:FakeUnreachable -contains $h)
            } else {
                try { $ok = Test-HostReachable $h } catch { Diag ('network ' + $h + ': ' + $_.Exception.Message) }
            }
            if (-not $ok) {
                if ($script:WarnOnlyHosts -contains $h) {
                    Diag ('network ' + $h + ': unreachable (warning only)')
                    Emit ('WARN|no_torch_files|' + $h)
                } else {
                    Emit ('BLOCK|no_network|' + $h)
                }
            }
        }
    }
}

# ---------------------------------------------------------------------------
# CheckPython / InstallPython
# ---------------------------------------------------------------------------

function Invoke-CheckPython {
    $rootPath = Get-RootArg
    $want = Get-VersionArg 'Version' $Version
    $sha = Get-Sha256Arg
    $pyDir = Join-Path $rootPath 'python'
    if (-not [IO.Directory]::Exists($pyDir)) { Emit 'MISSING'; return }
    $marker = Read-Marker $pyDir
    if ($null -eq $marker) { Emit 'MISSING'; return }
    $have = Get-SafeField ([string]$marker['version']) 40
    if ($marker['version'] -ne $want -or ([string]$marker['sha256']).ToLowerInvariant() -ne $sha) {
        Emit ('MISMATCH|' + $have); return
    }
    if ((Get-PythonIdentity (Join-Path $pyDir 'python.exe')) -ne ($want + ' 64')) {
        Emit ('MISMATCH|' + $have); return
    }
    Emit 'OK'
}

function Remove-TreeNoFollow([string]$Path) {
    # Deletes a folder tree; a link inside is removed as a link, never entered.
    $attrs = Get-EntryAttributes $Path
    if ($null -eq $attrs) { return }
    $long = ConvertTo-LongPath (Get-CanonicalPath $Path)
    if (Test-IsLink $attrs) {
        if (($attrs -band [IO.FileAttributes]::Directory) -ne 0) { [IO.Directory]::Delete($long, $false) } else { [IO.File]::Delete($long) }
        return
    }
    if (($attrs -band [IO.FileAttributes]::Directory) -eq 0) {
        if (($attrs -band [IO.FileAttributes]::ReadOnly) -ne 0) { [IO.File]::SetAttributes($long, [IO.FileAttributes]::Normal) }
        [IO.File]::Delete($long)
        return
    }
    foreach ($entry in [IO.Directory]::GetFileSystemEntries($long)) {
        Remove-TreeNoFollow $entry
    }
    [IO.Directory]::Delete($long, $false)
}

function Move-Folder([string]$From, [string]$To, [string]$Step) {
    # One rename of a whole folder; -FailMove makes a named step fail in tests.
    if ($script:FailMoveSteps -contains $Step) { throw ('simulated failure: ' + $Step) }
    [IO.Directory]::Move($From, $To)
}

function Invoke-InstallPython {
    $rootPath = Get-RootArg
    if (-not $Archive -or -not (Test-IsAbsolutePath $Archive)) { Stop-BadArgument 'Archive' }
    $want = Get-VersionArg 'Version' $Version
    $sha = Get-Sha256Arg
    if (-not [IO.File]::Exists($Archive)) { Emit 'FAIL|archive_missing'; return }

    # 1. Hash first: nothing is extracted from a file that is not the pinned
    # one. The archive is opened ONCE (others may read, nobody may write) and
    # the hashed stream itself goes to tar, so the bytes checked are exactly
    # the bytes unpacked; the path is never reopened in between.
    $archiveStream = New-Object IO.FileStream($Archive, [IO.FileMode]::Open, [IO.FileAccess]::Read, [IO.FileShare]::Read)
    try {
        $hasher = [Security.Cryptography.SHA256]::Create()
        try { $digest = $hasher.ComputeHash($archiveStream) } finally { $hasher.Dispose() }
        $actual = ([BitConverter]::ToString($digest) -replace '-', '').ToLowerInvariant()
        if ($actual -ne $sha) { Emit 'FAIL|hash_mismatch'; return }
        $archiveStream.Position = 0
        Install-PythonFromStream $rootPath $want $sha $archiveStream
    } finally {
        $archiveStream.Dispose()
    }
}

function Install-PythonFromStream([string]$rootPath, [string]$want, [string]$sha, [IO.Stream]$ArchiveStream) {
    if (-not [IO.Directory]::Exists($rootPath)) { $null = [IO.Directory]::CreateDirectory($rootPath) }
    if (Test-LinkOnTheWay (Join-Path $rootPath 'python') $rootPath) { Emit 'FAIL|root_is_link'; return }
    # Leftovers of an interrupted earlier run (names only this script uses).
    foreach ($old in [IO.Directory]::GetDirectories($rootPath, '.scribby-python-*')) {
        try { Remove-TreeNoFollow $old } catch { Diag ('leftover not removed: ' + $_.Exception.Message) }
    }

    $id = [Guid]::NewGuid().ToString('N').Substring(0, 8)
    $temp = Join-Path $rootPath ('.scribby-python-new-' + $id)
    $parked = Join-Path $rootPath ('.scribby-python-old-' + $id)
    $pyDir = Join-Path $rootPath 'python'
    $swapped = $false
    $parkedDisposable = $false
    try {
        $null = [IO.Directory]::CreateDirectory($temp)
        # 2. Extract with the system tar (full path). The archive goes in on
        # stdin and the folder is the working directory, so no non-ASCII path
        # ever reaches tar's ANSI command line.
        $tar = Join-Path (Get-NativeSystem32) 'tar.exe'
        if (-not [IO.File]::Exists($tar)) { $tar = Join-Path $env:SystemRoot 'System32\tar.exe' }
        $r = Invoke-Tool $tar '-x -f -' $temp $ArchiveStream 600
        if ($r.ExitCode -ne 0) { Diag ('tar: ' + $r.Err.Trim()); Emit 'FAIL|extract_failed'; return }
        $newPy = Join-Path $temp 'python'
        if (-not [IO.File]::Exists((Join-Path $newPy 'python.exe'))) { Emit 'FAIL|bad_archive'; return }

        # 3. The new interpreter must say exactly "<version> 64".
        $identity = Get-PythonIdentity (Join-Path $newPy 'python.exe')
        if ($identity -ne ($want + ' 64')) {
            Diag ('version check got: ' + (Get-SafeField $identity 40))
            Emit 'FAIL|version_check'; return
        }

        # 4. Marker inside the new folder, so it moves in together with it.
        $stamp = [DateTime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ssZ', $script:Inv)
        [IO.File]::WriteAllText((Join-Path $newPy 'scribby-python.txt'),
            "version=$want`r`nsha256=$sha`r`ndate=$stamp`r`n", [Text.Encoding]::ASCII)

        # 5. Swap whole folders by rename (same drive); undo on failure.
        $hadOld = [IO.Directory]::Exists($pyDir)
        try {
            if ($hadOld) { Move-Folder $pyDir $parked 'park' }
            Move-Folder $newPy $pyDir 'place'
            $swapped = $true
        } catch {
            Diag ('swap: ' + $_.Exception.Message)
            if ($hadOld -and -not [IO.Directory]::Exists($pyDir) -and [IO.Directory]::Exists($parked)) {
                try { Move-Folder $parked $pyDir 'restore' } catch { Diag ('undo swap: ' + $_.Exception.Message) }
            }
            Emit 'FAIL|swap_failed'; return
        }
        # The old folder may go only once the new one is really in place.
        $marker = Join-Path $pyDir 'scribby-python.txt'
        if ([IO.File]::Exists((Join-Path $pyDir 'python.exe')) -and [IO.File]::Exists($marker) -and
            [IO.File]::ReadAllText($marker).Contains("sha256=$sha")) {
            $parkedDisposable = $true
        }
        Emit 'OK'
    } finally {
        try { Remove-TreeNoFollow $temp } catch { Diag ('cleanup: ' + $_.Exception.Message) }
        # Deleted only after a verified swap. When both the swap and its undo
        # failed, the parked folder holds the only copy of the old python\:
        # it stays on disk (orphaned but recoverable) instead of being lost.
        if ($parkedDisposable) {
            try { Remove-TreeNoFollow $parked } catch { Diag ('cleanup: ' + $_.Exception.Message) }
        } elseif ([IO.Directory]::Exists($parked)) {
            Diag ('old python folder kept as ' + (Split-Path $parked -Leaf))
        }
    }
}

# ---------------------------------------------------------------------------
# PruneStale
# ---------------------------------------------------------------------------

function Invoke-PruneStale {
    $rootPath = Get-RootArg
    if (-not [IO.Directory]::Exists($rootPath)) { Stop-BadArgument 'Root' }
    if (-not $NewManifest -or -not [IO.File]::Exists($NewManifest)) { Stop-BadArgument 'NewManifest' }
    $keep = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
    foreach ($rel in (Read-ManifestLines $NewManifest)) { $null = $keep.Add($rel) }
    if ($keep.Count -eq 0) {
        # An empty new list would mean "everything is stale": refuse.
        Emit 'ERROR|new_manifest_empty'
        $script:ExitCode = 1
        return
    }
    $oldPath = Join-Path $rootPath $script:ManifestName
    if (-not [IO.File]::Exists($oldPath)) { return }
    foreach ($rel in (Read-ManifestLines $oldPath)) {
        if ($keep.Contains($rel)) { continue }
        $field = Get-SafeField $rel
        if (Test-UnsafeManifestLine $rel $rootPath) { Emit ('SKIPPED|' + $field + '|unsafe_path'); continue }
        $full = Get-CanonicalPath (Join-Path $rootPath $rel)
        if (Test-LinkOnTheWay $full $rootPath) { Emit ('SKIPPED|' + $field + '|link'); continue }
        $attrs = Get-EntryAttributes $full
        if ($null -eq $attrs) { Emit ('SKIPPED|' + $field + '|missing'); continue }
        if (Test-IsLink $attrs) { Emit ('SKIPPED|' + $field + '|link'); continue }
        if (($attrs -band [IO.FileAttributes]::Directory) -ne 0) { Emit ('SKIPPED|' + $field + '|directory'); continue }
        try {
            $long = ConvertTo-LongPath $full
            if (($attrs -band [IO.FileAttributes]::ReadOnly) -ne 0) { [IO.File]::SetAttributes($long, [IO.FileAttributes]::Normal) }
            [IO.File]::Delete($long)
            Emit ('REMOVED|' + $field)
        } catch {
            Diag ('delete failed: ' + $_.Exception.Message)
            Emit ('SKIPPED|' + $field + '|delete_failed')
        }
    }
}

# ---------------------------------------------------------------------------
# CompareVersion
# ---------------------------------------------------------------------------

function Invoke-CompareVersion {
    $rootPath = Get-RootArg
    $newVersion = Get-VersionArg 'New' $New
    $file = Join-Path $rootPath 'scribby_version.py'
    if (-not [IO.File]::Exists($file)) { Emit 'NONE'; return }
    $text = [IO.File]::ReadAllText($file, [Text.Encoding]::UTF8)
    $m = [regex]::Match($text, '(?m)^__version__\s*=\s*["'']([^"''\r\n]*)["'']')
    if (-not $m.Success) { Emit 'UNKNOWN|no_version'; return }
    $installed = $m.Groups[1].Value
    if ($installed -notmatch '^\d{1,9}\.\d{1,9}\.\d{1,9}$') {
        Emit ('UNKNOWN|' + (Get-SafeField $installed 40)); return
    }
    $a = @($installed.Split('.') | ForEach-Object { [int]$_ })
    $b = @($newVersion.Split('.') | ForEach-Object { [int]$_ })
    $cmp = 0
    for ($i = 0; $i -lt 3 -and $cmp -eq 0; $i++) { $cmp = $b[$i].CompareTo($a[$i]) }
    if ($cmp -lt 0) { Emit ('OLDER|' + $installed) } elseif ($cmp -eq 0) { Emit 'SAME' } else { Emit 'NEWER' }
}

# ---------------------------------------------------------------------------
# UiLanguage
# ---------------------------------------------------------------------------

# Same codes as gui_pyside\i18n.py SUPPORTED_UI_LOCALES.
$script:UiLocales = @('en', 'ru', 'zh_CN', 'hi', 'es', 'fr', 'ar', 'pt_BR', 'de')

# $null when there is no settings.json; else @{ Value = <parsed JSON> }, with
# Value $null when the file cannot be read or parsed: the app then starts with
# its defaults (English), so that is what the caller reports. A BOM, invalid
# UTF-8 or an empty file count as unreadable, as in the app's json.load.
function Read-SettingsJson {
    if ([string]::IsNullOrEmpty($env:APPDATA)) { return $null }
    $file = Join-Path $env:APPDATA 'Scribby\settings.json'
    try {
        if (-not [IO.File]::Exists($file)) { return $null }
        $bytes = [IO.File]::ReadAllBytes($file)
        if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) { return @{ Value = $null } }
        $text = (New-Object Text.UTF8Encoding($false, $true)).GetString($bytes)
        if ([string]::IsNullOrWhiteSpace($text)) { return @{ Value = $null } }
        # -InputObject, not the pipeline: keeps a JSON array or null as one value.
        return @{ Value = (ConvertFrom-Json -InputObject $text) }
    } catch {
        Diag ('settings.json unreadable: ' + $_.Exception.GetType().Name)
        return @{ Value = $null }
    }
}

function Invoke-UiLanguage {
    $parsed = Read-SettingsJson
    if ($null -ne $parsed) {
        $code = 'en'
        $obj = $parsed.Value
        if ($obj -is [Management.Automation.PSCustomObject]) {
            # Case-sensitive key and value, as Python reads them.
            $prop = @($obj.PSObject.Properties | Where-Object { $_.Name -ceq 'ui_language' })
            if ($prop.Count -eq 1 -and $prop[0].Value -is [string] -and $script:UiLocales -ccontains $prop[0].Value) {
                $code = $prop[0].Value
            }
        }
        Emit ('UILANG|' + $code + '|settings'); return
    }
    $culture = $UiCulture
    if ([string]::IsNullOrEmpty($culture)) { $culture = (Get-UICulture).Name }
    $code = $null
    if ($culture -eq 'zh-CN' -or $culture -eq 'zh-SG' -or $culture -like 'zh-Hans*') { $code = 'zh_CN' }
    elseif ($culture -like 'pt-*') { $code = 'pt_BR' }
    else {
        $primary = $culture.Split('-')[0].ToLowerInvariant()
        if (@('en', 'ru', 'hi', 'es', 'fr', 'ar', 'de') -ccontains $primary) { $code = $primary }
    }
    if ($code) { Emit ('UILANG|' + $code + '|windows') } else { Emit 'UILANG|en|fallback' }
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

$script:ExitCode = 0
$failCode = 'ERROR'
if ($Action -eq 'InstallPython') { $failCode = 'FAIL' }
try {
    if ($Rest) { Stop-BadArgument ('(unknown) ' + (Get-SafeField ($Rest -join ' ') 40)) }
    switch ($Action) {
        'Preflight'      { Invoke-Preflight; Emit 'END' }
        'CheckPython'    { Invoke-CheckPython }
        'InstallPython'  { Invoke-InstallPython }
        'PruneStale'     { Invoke-PruneStale }
        'CompareVersion' { Invoke-CompareVersion }
        'UiLanguage'     { Invoke-UiLanguage }
        default          { Stop-BadArgument 'Action' }
    }
} catch {
    if ($script:BadArgument) {
        Emit ($failCode + '|bad argument: -' + (Get-SafeField $script:BadArgument 60))
        $script:ExitCode = 2
    } else {
        Diag ('unexpected: ' + $_.Exception.ToString())
        Emit ($failCode + '|' + (Get-SafeField $_.Exception.Message 120))
        $script:ExitCode = 1
    }
    if ($Action -eq 'Preflight') { Emit 'END' }  # always the last Preflight line
}
try { $script:Out.Flush() } catch { }
exit $script:ExitCode
