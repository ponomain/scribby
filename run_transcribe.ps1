<#
Drag-and-drop / CLI entry point for transcription.

Invoked via `-File`, so PowerShell binds $AudioPath from the process's real
argv array (CreateProcess-level) -- it never passes through cmd.exe's line
parser, so `%ENVVAR%`-shaped substrings in a dropped file's name are never
expanded. (A cmd.exe-based launcher would expand them, so a file named
e.g. `%USERPROFILE%.wav` would silently turn into a different path.)
#>
param(
    [Parameter(Position = 0)]
    [string]$AudioPath,

    [Parameter(Position = 1)]
    [string]$Speakers
)

$ErrorActionPreference = "Stop"
# The project folder is wherever this script lives (venv312 and the engine
# sit next to it), so the launcher works from any checkout location.
$ScribbyRoot = $PSScriptRoot
$PythonExe = Join-Path $ScribbyRoot "venv312\Scripts\python.exe"
$ScriptPath = Join-Path $ScribbyRoot "transcribe_with_speakers.py"

if ([string]::IsNullOrEmpty($AudioPath)) {
    Write-Host "Drag an audio or video file onto this shortcut,"
    Write-Host "or run from PowerShell:"
    Write-Host "  powershell -File run_transcribe.ps1 <path_to_file> [number_of_speakers]"
    Write-Host ""
    Read-Host "Press Enter to exit"
    exit 1
}

if ([string]::IsNullOrEmpty($Speakers)) {
    $Speakers = Read-Host "Number of speakers (press Enter for auto-detect)"
}

# Options first, then "--", then the audio path (same convention as the GUI's
# _build_args in gui_pyside\task_tab.py): a file name starting with "-" is never read as an
# engine option. "--" is an array element here, so PowerShell passes it on
# literally rather than treating it as its own end-of-parameters token.
$pythonArgs = @($ScriptPath)
if (-not [string]::IsNullOrEmpty($Speakers)) {
    $pythonArgs += @("--speakers=$Speakers")
}
$pythonArgs += @("--", $AudioPath)

& $PythonExe @pythonArgs
$exitCode = $LASTEXITCODE

if ($exitCode -ne 0) {
    Write-Host ""
    Write-Host "Something went wrong, see the error text above."
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host ""
Write-Host "Done! Opening the result..."
$dir = Split-Path -Parent $AudioPath
$baseName = [System.IO.Path]::GetFileNameWithoutExtension($AudioPath)
# The engine saves as "<name> (2)" etc. when the name is taken; the newest match is this run's.
$pattern = '^' + [regex]::Escape($baseName) + '( \(\d+\))?_transcript_speakers\.txt$'
$transcriptPath = Get-ChildItem -LiteralPath $dir -File | Where-Object { $_.Name -match $pattern } |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1 -ExpandProperty FullName
# Full path, as the installer does: a bare "notepad.exe" is looked up on PATH.
$notepad = Join-Path ([Environment]::GetFolderPath('Windows')) "notepad.exe"
Start-Process -FilePath $notepad -ArgumentList $transcriptPath

Read-Host "Press Enter to exit"
