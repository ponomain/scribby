<#
.SYNOPSIS
    Build ScribbySetup-<version>.exe from a clean git tree.

.DESCRIPTION
    1. Resolves -Ref (default HEAD) to a commit of the repository this script
       lives in (the parent of its own folder).
    2. `git archive`s that commit (zip) into a new temp folder. The working tree
       and the index are never read or written: only the committed tree is used.
    3. Stages EXACTLY the files listed in that tree's uninstall-manifest.txt
       (no .git, no venv, no private files). A file the manifest lists but the
       tree lacks is an error; files in the tree but not in the manifest are
       dropped. Development-only files ($DevOnlyPrefixes / $DevOnlyFiles:
       tests, CI, pytest config) are left out of the stage and of the staged
       manifest. Build-only files ($BuildOnlyPrefixes: installer\lang\*.isl,
       read by ISCC only) are left out of both too and extracted to
       <temp>\build\<path> instead.
    4. Reads the single sources of truth from that tree:
         - AppVersion     = __version__ of scribby_version.py
         - MinDriverMajor = $MinDriverMajor of setup.ps1
    5. Runs ISCC on that tree's installer\scribby.iss with /DAppVersion,
       /DMinDriverMajor, /DStageDir=<stage>, /DLangDir=<temp>\build\installer\lang
       (created even if empty; a comma in that path is an error, because
       MessagesFile lists are comma-separated) and /O<OutDir>, then writes
       ScribbySetup-<version>.exe.sha256 ("<lowercase sha256>  <file name>").

    Writes only to the temp folder (removed at the end, also on failure) and
    to -OutDir. No network, no registry, no elevation.

    -DryRun prints Commit=, AppVersion=, MinDriverMajor=, Files= (staged),
    DevOnly= (listed, not shipped), BuildOnly= (listed, given to ISCC only)
    and Dropped=
    and does not call ISCC (no -Iscc or -OutDir needed).

    Exit codes: 0 ok; 1 usage / ref / manifest / tree problem; 2 ISCC missing
    or failed.

.EXAMPLE
    powershell.exe -NoProfile -File "C:\path\to\Scribby\installer\build.ps1" `
        -Iscc "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" -OutDir "C:\out"
#>
[CmdletBinding()]
param(
    [Parameter()][string]$Ref = 'HEAD',
    [Parameter()][string]$Iscc = '',
    [Parameter()][string]$OutDir = '',
    [Parameter()][switch]$DryRun
)

Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'

$ManifestName = 'uninstall-manifest.txt'
# Development-only files: in the repository and its manifest, never in the
# installer (T16 finding 11). Neither setup.ps1 nor the program reads them.
# The staged uninstall-manifest.txt leaves them out too, so it lists exactly
# what is installed, and an update removes them (PruneStale) from an install
# that still has them.
$DevOnlyPrefixes = @('tests/', 'gui_pyside/tests/', '.github/')
$DevOnlyFiles = @('pytest.ini', 'gui_pyside/pytest.ini')
# Build-only files: in the repository and its manifest, read by ISCC (MessagesFile), not installed.
$BuildOnlyPrefixes = @('installer/lang/')
$VersionFile = 'scribby_version.py'
$SetupFile = 'setup.ps1'
$IssFile = 'installer/scribby.iss'

function Write-Info([string]$Text) { [Console]::Out.WriteLine($Text) }
function Write-Problem([string]$Text) { [Console]::Error.WriteLine("build.ps1: $Text") }

function Invoke-Native([string]$Exe, [string[]]$ArgList) {
    # Windows PowerShell 5.1 turns native stderr into errors under 'Stop'.
    $old = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $out = @(& $Exe @ArgList 2>&1 | ForEach-Object { "$_" })
        return [pscustomobject]@{ Code = $LASTEXITCODE; Output = $out }
    } finally {
        $ErrorActionPreference = $old
    }
}

function Test-IsUnder([string]$Path, [string]$Folder) {
    $p = $Path.TrimEnd('\') + '\'
    $f = $Folder.TrimEnd('\') + '\'
    return $p.StartsWith($f, [StringComparison]::OrdinalIgnoreCase)
}

function Read-EntryText($Entry) {
    $stream = $Entry.Open()
    try {
        $reader = New-Object IO.StreamReader($stream, (New-Object Text.UTF8Encoding($false)), $true)
        try { return $reader.ReadToEnd() } finally { $reader.Dispose() }
    } finally {
        $stream.Dispose()
    }
}

function Test-DevOnly([string]$Name) {
    foreach ($p in $DevOnlyPrefixes) { if ($Name.StartsWith($p, [StringComparison]::OrdinalIgnoreCase)) { return $true } }
    foreach ($f in $DevOnlyFiles) { if ([string]::Equals($Name, $f, [StringComparison]::OrdinalIgnoreCase)) { return $true } }
    return $false
}

function Test-BuildOnly([string]$Name) {
    foreach ($p in $BuildOnlyPrefixes) { if ($Name.StartsWith($p, [StringComparison]::OrdinalIgnoreCase)) { return $true } }
    return $false
}

function Test-ManifestEntry([string]$Name) {
    # A literal relative path inside the tree, "/"-separated.
    if ($Name -match '[\\:*?"<>|]') { return $false }
    if ($Name.StartsWith('/') -or $Name.EndsWith('/')) { return $false }
    foreach ($part in $Name.Split('/')) {
        if ($part -eq '' -or $part -eq '.' -or $part -eq '..') { return $false }
        # Windows drops a trailing dot/space and maps device names (also with an extension).
        if ($part.EndsWith('.') -or $part.EndsWith(' ')) { return $false }
        if ($part.Split('.')[0].TrimEnd(' ') -match '^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])$') { return $false }
    }
    return $true
}

function Remove-BuildOutput([string[]]$Paths) {
    foreach ($p in $Paths) {
        if ($p -and (Test-Path -LiteralPath $p)) { Remove-Item -LiteralPath $p -Force -ErrorAction SilentlyContinue }
    }
}

# --- arguments that need no git ----------------------------------------------------------------

if (-not $DryRun) {
    if (-not $Iscc) {
        Write-Problem 'ISCC.exe not given: pass -Iscc <path to ISCC.exe> (or -DryRun).'
        exit 2
    }
    if (-not (Test-Path -LiteralPath $Iscc -PathType Leaf)) {
        Write-Problem "ISCC.exe not found: $Iscc"
        exit 2
    }
    $Iscc = (Resolve-Path -LiteralPath $Iscc).ProviderPath
    if (-not $OutDir) {
        Write-Problem 'No output folder: pass -OutDir <folder> (or -DryRun).'
        exit 1
    }
}

$RepoRoot = Split-Path -Parent $PSScriptRoot
$OutFull = $null
if ($OutDir) {
    try {
        $OutFull = [IO.Path]::GetFullPath($OutDir).TrimEnd('\')
    } catch {
        Write-Problem "-OutDir is not a valid path: $OutDir"
        exit 1
    }
    if ($OutFull -notmatch '^[A-Za-z]:\\.+' -and $OutFull -notmatch '^\\\\[^\\]+\\[^\\]+\\.+') {
        Write-Problem "-OutDir must be an absolute folder below a drive root: $OutDir"
        exit 1
    }
    # Textual check only (a junction or subst drive pointing into the repo is not detected).
    if (Test-IsUnder $OutFull $RepoRoot) {
        Write-Problem "-OutDir must be outside the repository ($RepoRoot): $OutFull"
        exit 1
    }
}

if ($Ref -eq '' -or $Ref.StartsWith('-')) {
    Write-Problem "Not a valid git ref: '$Ref'"
    exit 1
}

$git = (Get-Command git.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1)
if (-not $git) {
    Write-Problem 'git.exe not found on PATH.'
    exit 1
}
$git = $git.Source

$top = Invoke-Native $git @('-C', $RepoRoot, 'rev-parse', '--show-toplevel')
if ($top.Code -ne 0) {
    Write-Problem "Not a git repository: $RepoRoot"
    exit 1
}
$resolved = Invoke-Native $git @('-C', $RepoRoot, 'rev-parse', '--verify', '--quiet', "$Ref^{commit}")
if ($resolved.Code -ne 0 -or $resolved.Output.Count -ne 1 -or $resolved.Output[0] -notmatch '^[0-9a-f]{40,64}$') {
    Write-Problem "Unknown git ref: '$Ref' (not a commit of $RepoRoot)"
    exit 1
}
$Commit = $resolved.Output[0]

Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

# Attributes from outside the committed tree must not change the archive: the system file is
# switched off (GIT_ATTR_NOSYSTEM, this process only), the global one is pointed at NUL, and a
# non-empty .git\info\attributes is refused.
$infoAttr = Invoke-Native $git @('-C', $RepoRoot, 'rev-parse', '--path-format=absolute', '--git-path', 'info/attributes')
if ($infoAttr.Code -ne 0 -or $infoAttr.Output.Count -ne 1) {
    Write-Problem 'Could not locate .git\info\attributes.'
    exit 1
}
$infoAttrPath = $infoAttr.Output[0]
if ((Test-Path -LiteralPath $infoAttrPath -PathType Leaf) -and
    ([IO.File]::ReadAllText($infoAttrPath) -match '(?m)^\s*[^#\s]')) {
    Write-Problem "$infoAttrPath is not empty; it would change the archive. Empty it or build from a fresh clone."
    exit 1
}
$env:GIT_ATTR_NOSYSTEM = '1'

$work = Join-Path ([IO.Path]::GetTempPath()) ('scribby-build-' + [Guid]::NewGuid().ToString('N'))
$buildDir = Join-Path $work 'build'
$langDir = Join-Path $buildDir 'installer\lang'
# scribby.iss joins {#LangDir} into comma-separated MessagesFile lists.
if ($langDir.Contains(',')) {
    Write-Problem "The temp folder path contains a comma, which ISCC's MessagesFile list cannot take: $langDir. Set TEMP/TMP to a folder without one."
    exit 1
}
$zip = $null
$exePath = $null
$hashPath = $null
$built = $false
try {
    [void][IO.Directory]::CreateDirectory($work)
    $zipPath = Join-Path $work 'tree.zip'
    $stage = Join-Path $work 'stage'

    # core.autocrlf pinned so the archive does not depend on the builder's git config:
    # text files get CRLF, as in a normal Windows checkout (.gitattributes decides the rest).
    $archive = Invoke-Native $git @('-C', $RepoRoot, '-c', 'core.autocrlf=true', '-c', 'core.attributesFile=NUL',
                                    'archive', '--format=zip', '-o', $zipPath, $Commit)
    if ($archive.Code -ne 0 -or -not (Test-Path -LiteralPath $zipPath -PathType Leaf)) {
        Write-Problem ("git archive failed: " + ($archive.Output -join ' '))
        exit 1
    }

    $zip = [IO.Compression.ZipFile]::OpenRead($zipPath)
    $entries = New-Object 'System.Collections.Generic.Dictionary[string,object]' ([StringComparer]::Ordinal)
    foreach ($e in $zip.Entries) {
        if ($e.FullName.EndsWith('/')) { continue }      # folder entry
        $entries[$e.FullName] = $e
    }

    # Content filters and export-subst make the archive depend on local config or git metadata.
    foreach ($name in @($entries.Keys)) {
        if ($name -ne '.gitattributes' -and -not $name.EndsWith('/.gitattributes')) { continue }
        $attrText = Read-EntryText $entries[$name]
        if ($attrText -match '(?m)^[^#\r\n]*(\bfilter\s*=|\bexport-subst\b)') {
            Write-Problem "${name} uses filter= or export-subst; the build would not be reproducible."
            exit 1
        }
    }

    foreach ($required in @($ManifestName, $VersionFile, $SetupFile, $IssFile)) {
        if (-not $entries.ContainsKey($required)) {
            Write-Problem "The tree of $Commit has no $required."
            exit 1
        }
    }

    # --- manifest -----------------------------------------------------------------------------
    $manifest = New-Object 'System.Collections.Generic.List[string]'
    $seen = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
    foreach ($raw in ((Read-EntryText $entries[$ManifestName]) -split "`r?`n")) {
        $line = $raw.Trim()
        if ($line -eq '' -or $line.StartsWith('#')) { continue }
        if (-not (Test-ManifestEntry $line)) {
            Write-Problem "${ManifestName}: entry is not a relative path inside the tree: '$line'"
            exit 1
        }
        if (-not $seen.Add($line)) {
            Write-Problem "${ManifestName}: duplicate entry: '$line'"
            exit 1
        }
        $manifest.Add($line)
    }
    $absent = @($manifest | Where-Object { -not $entries.ContainsKey($_) })
    if ($absent.Count -gt 0) {
        Write-Problem ("${ManifestName} lists files that are not in the tree of ${Commit}: " + ($absent -join ', '))
        exit 1
    }
    $dropped = $entries.Count - $manifest.Count
    $buildOnly = @($manifest | Where-Object { Test-BuildOnly $_ })
    $shipped = @($manifest | Where-Object { -not (Test-DevOnly $_) -and -not (Test-BuildOnly $_) })
    $devOnly = $manifest.Count - $shipped.Count - $buildOnly.Count
    foreach ($required in @($ManifestName, $IssFile, 'installer/installer-helper.ps1')) {
        if ($shipped -notcontains $required) {
            Write-Problem "${ManifestName} does not list $required."
            exit 1
        }
    }

    # --- single sources of truth --------------------------------------------------------------
    $versionText = Read-EntryText $entries[$VersionFile]
    $vm = [regex]::Matches($versionText, '(?m)^__version__\s*=\s*["'']([^"''\r\n]+)["'']\s*(#.*)?\r?$')
    if ($vm.Count -ne 1 -or $vm[0].Groups[1].Value -notmatch '^\d+(\.\d+){1,3}$') {
        Write-Problem "${VersionFile}: expected exactly one numeric __version__ = `"x.y.z`" line."
        exit 1
    }
    $AppVersion = $vm[0].Groups[1].Value

    $setupText = Read-EntryText $entries[$SetupFile]
    $dm = [regex]::Matches($setupText, '(?m)^\s*\$MinDriverMajor\s*=\s*(\d+)\b')
    if ($dm.Count -ne 1) {
        Write-Problem "${SetupFile}: expected exactly one `$MinDriverMajor = <number> line."
        exit 1
    }
    $MinDriverMajor = $dm[0].Groups[1].Value

    Write-Info "Commit=$Commit"
    Write-Info "AppVersion=$AppVersion"
    Write-Info "MinDriverMajor=$MinDriverMajor"
    Write-Info "Files=$($shipped.Count)"
    Write-Info "DevOnly=$devOnly"
    Write-Info "BuildOnly=$($buildOnly.Count)"
    Write-Info "Dropped=$dropped"

    if ($DryRun) {
        Write-Info 'Dry run: ISCC not called.'
        exit 0
    }

    # --- stage ----------------------------------------------------------------------------------
    [void][IO.Directory]::CreateDirectory($stage)
    foreach ($name in $shipped) {
        $dest = [IO.Path]::Combine($stage, $name.Replace('/', '\'))
        [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($dest))
        if ($name -eq $ManifestName) {
            # The manifest as committed, minus the development-only and build-only lines.
            $kept = @(((Read-EntryText $entries[$name]) -split "`r?`n") |
                      Where-Object { -not (Test-DevOnly $_.Trim()) -and -not (Test-BuildOnly $_.Trim()) })
            [IO.File]::WriteAllText($dest, ($kept -join "`n"), (New-Object Text.UTF8Encoding($false)))
            continue
        }
        [IO.Compression.ZipFileExtensions]::ExtractToFile($entries[$name], $dest, $false)
    }
    [void][IO.Directory]::CreateDirectory($langDir)
    foreach ($name in $buildOnly) {
        $dest = [IO.Path]::Combine($buildDir, $name.Replace('/', '\'))
        [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($dest))
        [IO.Compression.ZipFileExtensions]::ExtractToFile($entries[$name], $dest, $false)
    }
    $zip.Dispose()
    $zip = $null

    # --- ISCC -----------------------------------------------------------------------------------
    [void][IO.Directory]::CreateDirectory($OutFull)
    $exeName = "ScribbySetup-$AppVersion.exe"
    # From here on, the finally block deletes these two unless the build completes.
    $exePath = [IO.Path]::Combine($OutFull, $exeName)
    $hashPath = "$exePath.sha256"
    foreach ($old in @($exePath, $hashPath)) {
        if (Test-Path -LiteralPath $old) { Remove-Item -LiteralPath $old -Force }
    }

    $issPath = Join-Path $stage ($IssFile.Replace('/', '\'))
    $isccArgs = @("/DAppVersion=$AppVersion", "/DMinDriverMajor=$MinDriverMajor", "/DStageDir=$stage",
                  "/DLangDir=$langDir", "/O$OutFull", $issPath)
    $old = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        & $Iscc @isccArgs 2>&1 | ForEach-Object { Write-Info "  $_" }
        $isccCode = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $old
    }
    if ($isccCode -ne 0) {
        Write-Problem "ISCC failed (exit code $isccCode)."
        exit 2
    }
    if (-not (Test-Path -LiteralPath $exePath -PathType Leaf)) {
        Write-Problem "ISCC reported success but $exePath was not written."
        exit 2
    }

    $hash = (Get-FileHash -LiteralPath $exePath -Algorithm SHA256).Hash.ToLowerInvariant()
    [IO.File]::WriteAllText($hashPath, "$hash  $exeName`n", (New-Object Text.ASCIIEncoding))
    $size = (Get-Item -LiteralPath $exePath).Length
    Write-Info "Built $exePath ($size bytes)"
    Write-Info "SHA256 $hash"
    $built = $true
    exit 0
} catch {
    Write-Problem ("unexpected error: " + $_.Exception.Message)
    exit 1
} finally {
    if ($zip) { $zip.Dispose() }
    # A failed or interrupted build leaves no .exe/.sha256 of this run in -OutDir.
    if (-not $built) { Remove-BuildOutput @($exePath, $hashPath) }
    if (Test-Path -LiteralPath $work) {
        Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue
        if (Test-Path -LiteralPath $work) { Write-Problem "Could not remove the temp folder: $work" }
    }
}
