# Scribby uninstaller.
#
# Usage (from the Scribby folder, or double-click "Uninstall Scribby"):
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\uninstall.ps1 [-DryRun] [-Yes]
#
#   -DryRun  show what would be deleted and exit without changing anything
#   -Yes     answer the first question with yes (never the question about git)
#   -KeepModels  leave Scribby's models in the Hugging Face cache
#
# The windowed uninstaller (unins000.exe, installer\scribby.iss) starts this
# script hidden with -FromUninstaller [-DryRun] [-KeepModels] [-LogName <name>]:
# no question (the window asked), no pause, no git question (the source stays),
# refused when elevated, output in UTF-8 (Inno reads it so), and machine lines
# on stdout next to the usual text:
#   -DryRun: "[PLAN] kind|path|bytes" (program, data, temp, shortcuts,
#            records, entry, models, live = destination|file count; no safe
#            destination: "live||count" plus "live-stranded|folder|count" per
#            folder) and "[KEPT] <item>";
#   a run:   "[STAGE] live|data|models|program|entries",
#            "[PROGRESS] program <percent>" (0-100, while the program files
#            go; no program size is counted in this run), "[MOVED] n|folder",
#            "[FAILED] <path>", "[STRANDED] <Live folder left in place>",
#            "[LEFT] models|<hub>|bytes", "[KEPT] <item>" (also the links
#            skipped while deleting);
#   -DryRun and a run: "[NOTE] models-not-touched" in the place of the kept
#            item "models were not touched" (the window translates it);
#   always:  "[RESULT] <exit code>" last.
# -LogName names the uninstaller's own log in %TEMP% (scribby-uninstall-*.log),
# which is kept while older uninstall logs are deleted. Inno's own files in
# the program folder (unins000.exe/.dat/.msg) are left to Inno then; a run from
# a console removes them with the files a second run needs.
# The Scribby_is1 key is never touched (the installer does not create it).
#
# Safety rules (see the uninstall design):
# - only things Scribby created are deleted; anything else is kept and listed;
# - a custom walker never follows links: a junction or symlink is unlinked,
#   never entered; a link at the top of a removed tree is skipped;
# - every path must lie strictly inside its own base folder;
# - exactly one function, Remove-OwnedEntry, deletes anything.
#
# Exit codes: 0 done; 1 cancelled; 2 Scribby is running; 3 refused
# (unsafe folder, sandbox or parameters); 4 something could not be deleted.
#
# The hidden parameters below exist for the automated tests only. They are
# accepted only with SCRIBBY_UNINSTALL_TEST=1, and then every one of them must
# lie inside the folder named by SCRIBBY_UNINSTALL_SANDBOX, which must hold the
# sandbox marker file. ShortcutDirs values may hold several folders separated
# by "|" (powershell -File cannot pass an array).
#
# There is no param() block on purpose: PowerShell rejects a malformed
# argument (for example "-DryRun:maybe") before the script runs, with exit
# code 1, which would look like "cancelled". The arguments are read from
# $args instead, and anything unexpected is refused with exit code 3.

Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'

$DryRun = $false
$Yes = $false
$FromUninstaller = $false
$KeepModels = $false
$LogName = $null
$ProgramRoot = $null
$AppDataRoot = $null
$TempRoot = $null
$HubCache = $null
$DocumentsRoot = $null
$UserProfileRoot = $null
$ShortcutDirs = $null
$RegistryValuesJson = $null
$GitAnswer = $null

$script:HiddenParameterNames = @(
    'ProgramRoot', 'AppDataRoot', 'TempRoot', 'HubCache', 'DocumentsRoot',
    'UserProfileRoot', 'ShortcutDirs', 'RegistryValuesJson', 'GitAnswer'
)
$script:BoundHidden = New-Object System.Collections.Generic.List[string]
$script:ArgumentError = ''
$script:DeletionStarted = $false
$script:LiveMoveFailed = $false

$argList = @($args)
$argIndex = 0
while ($argIndex -lt $argList.Count -and -not $script:ArgumentError) {
    $token = [string]$argList[$argIndex]
    $argIndex++
    if ($token -notmatch '^-([A-Za-z]+)$') {
        $script:ArgumentError = "unexpected argument '$token'"
        break
    }
    $given = $Matches[1]
    if ($given -eq 'DryRun') { $DryRun = $true; continue }
    if ($given -eq 'Yes') { $Yes = $true; continue }
    if ($given -eq 'FromUninstaller') { $FromUninstaller = $true; continue }
    if ($given -eq 'KeepModels') { $KeepModels = $true; continue }
    if ($given -eq 'LogName') {
        if ($null -ne $LogName) { $script:ArgumentError = '-LogName was given twice'; break }
        if ($argIndex -ge $argList.Count) { $script:ArgumentError = '-LogName needs a value'; break }
        $LogName = [string]$argList[$argIndex]
        $argIndex++
        continue
    }
    $hidden = @($script:HiddenParameterNames | Where-Object { $_ -eq $given })
    if ($hidden.Count -ne 1) {
        $script:ArgumentError = "unknown parameter '$token' (use -DryRun, -Yes or -KeepModels)"
        break
    }
    $name = $hidden[0]
    if ($script:BoundHidden.Contains($name)) { $script:ArgumentError = "-$name was given twice"; break }
    if ($argIndex -ge $argList.Count) { $script:ArgumentError = "-$name needs a value"; break }
    Set-Variable -Name $name -Value ([string]$argList[$argIndex])
    $argIndex++
    $script:BoundHidden.Add($name)
}
Remove-Variable -Name argList, argIndex, token, given, hidden, name -ErrorAction SilentlyContinue

$script:SandboxMarker = '.scribby-uninstall-sandbox'
$script:RootMarkers = @('setup.ps1', 'scribby_version.py', 'gui_pyside\main.py')
$script:CouldNotDelete = New-Object System.Collections.Generic.List[string]
$script:SkippedLinks = New-Object System.Collections.Generic.List[string]
$script:PlainBases = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
$script:ManifestName = 'uninstall-manifest.txt'

# ---------------------------------------------------------------------------
# Tables (kept in sync with the app by the automated tests)
# ---------------------------------------------------------------------------

# Hugging Face repos Scribby downloads (or downloaded in earlier versions).
# Whole models--<org>--<name> folders of these are removed from the cache.
# BEGIN MODEL REPOS
$ScribbyModelRepos = @(
    'Systran/faster-whisper-tiny'
    'Systran/faster-whisper-base'
    'Systran/faster-whisper-small'
    'Systran/faster-whisper-medium'
    'Systran/faster-whisper-large-v2'
    'Systran/faster-whisper-large-v3'
    'dropbox-dash/faster-whisper-large-v3-turbo'
    'istupakov/gigaam-v4-onnx'
    'istupakov/parakeet-tdt-0.6b-v3-onnx'
    'pyannote/speaker-diarization-community-1'
    'bartowski/Qwen_Qwen3.5-9B-GGUF'
    'ggml-org/Qwen3.5-4B-GGUF'
    'Qwen/Qwen2.5-7B-Instruct-GGUF'
    'Vikhrmodels/Vikhr-Qwen-2.5-1.5B-Instruct-GGUF'
    'Qwen/Qwen2.5-3B-Instruct-GGUF'
    'pyannote/speaker-diarization-3.1'
    'pyannote/segmentation-3.0'
)
# END MODEL REPOS

# Names Scribby writes in %APPDATA%\Scribby, relative to that folder, as -like
# patterns (fixed text only: no user input ever goes into a pattern).
# Anything else found there is kept and listed.
# BEGIN KNOWN APPDATA
$KnownAppDataFiles = @(
    'settings.json'
    '.settings-*.tmp'
    'verified_model_hashes.json'
    'verified_summary_models.json'
    'glossaries\*.json'
    'glossaries\.*-*.json.tmp'
    'pii_patterns\*.json'
    'pii_patterns\.*-*.json.tmp'
    'speaker_profiles\*.json'
    'speaker_profiles\.*-*.json.tmp'
    'speaker_profiles\.profiles.lock'
    'summary_templates\*.md'
)
$KnownAppDataDirs = @(
    'glossaries'
    'pii_patterns'
    'speaker_profiles'
    'summary_templates'
)
# END KNOWN APPDATA

# Live capture chunk folders in %TEMP% (same rule as the app's own cleanup)
# and setup logs.
$LiveChunkDirPrefix = 'scribby_live_chunks_'
$LiveChunkFilePattern = '^chunk_[0-9]+\.wav$'
$SetupLogPattern = 'scribby-setup-*.log'
# setup.ps1's temporary requirement files, left behind if setup was stopped.
$SetupRequirementPattern = '^scribby-(gui-requirements|llama-requirement)-[0-9a-f]{32}\.txt$'

# The .exe installer (installer\scribby.iss, installer\installer-helper.ps1):
# its log in %TEMP%; its private Python, <root>\python, a real folder with
# the marker InstallPython writes inside; its Installed apps entry in HKCU,
# removed only when its InstallLocation is this folder.
$InstallerLogPattern = 'scribby-installer-*.log'
$PythonDirName = 'python'
$PythonMarkerName = 'scribby-python.txt'
# Folders an interrupted InstallPython leaves directly in the root
# ('.scribby-python-new-' / '.scribby-python-old-' + 8 hex digits of a GUID).
$PythonLeftoverPattern = '^\.scribby-python-(new|old)-[0-9a-f]{8}$'
$UninstallEntryKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\Scribby'
# The windowed uninstaller: its log in %TEMP%, and Inno's own files directly
# in the program folder (installer\scribby.iss, Uninstallable=yes).
$UninstallLogPattern = 'scribby-uninstall-*.log'
$UninstallLogNamePattern = '^scribby-uninstall-[0-9]{8}-[0-9]{6}(-[0-9a-f]{8})?\.log$'
$InnoFileNames = @('unins000.exe', 'unins000.dat', 'unins000.msg')

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

function Test-IsAbsolutePath([string]$Path) {
    # Drive-absolute (C:\...) or UNC (\\server\...). "C:x" and "\x" are not.
    # Of the device forms only \\?\C:\... and \\?\UNC\... are: the others
    # (\\?\GLOBALROOT\..., \\?\Volume{...}\..., \\.\...) would be resolved
    # against the current folder once the prefix is taken off.
    if ($Path -match '^\\\\[?.]\\') {
        $rest = $Path.Substring(4)
        return ($Path[2] -eq '?' -and ($rest -match '^[A-Za-z]:\\' -or $rest -match '^UNC\\[^\\]'))
    }
    return ($Path -match '^[A-Za-z]:\\' -or $Path -match '^\\\\')
}

function ConvertTo-EnvRoot([string]$Value) {
    # A root taken from the environment, as Windows itself would use it:
    # "C:\Users\me\Temp." or "...\Temp " name the folder without the dot or
    # space, but in the \\?\ form this script lists with they name nothing.
    # $null when the value is empty, not absolute or not a valid path.
    if (-not $Value -or -not (Test-IsAbsolutePath $Value)) { return $null }
    try {
        if ($Value.StartsWith('\\?\')) { return (Get-CanonicalPath $Value) }
        return (Get-CanonicalPath ([IO.Path]::GetFullPath($Value)))
    } catch {
        return $null
    }
}

function Test-IsNormalizedPath([string]$Path) {
    # Already a full path: drive or UNC start, no "." / ".." / empty part, no
    # "/", wildcard or stream colon. Such a path is used as it is.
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
    # Full path, no trailing separator (except a drive root), no \\?\ prefix.
    # Lexical only: links are not resolved. A path that is already full is
    # not passed through GetFullPath: that would strip trailing dots and
    # spaces from names ("notes " -> "notes"), so a listed entry could turn
    # into a different entry, maybe a junction next to it.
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

function Test-LinkOnTheWay([string]$Path, [string]$Base, [bool]$WithPath, [bool]$MissingIsLink) {
    # True when a folder strictly between $Base and $Path (and $Path itself
    # with $WithPath) is a link: a junction swapped in after the plan would
    # lead a delete, or a sandbox root, somewhere else. A part that cannot be
    # read counts as a link with $MissingIsLink, else it is skipped.
    $b = Get-CanonicalPath $Base
    $p = Get-CanonicalPath $Path
    $cut = $p.Length
    if (-not $WithPath) { $cut = $p.LastIndexOf('\') }
    while ($cut -gt $b.Length) {
        $folder = $p.Substring(0, $cut)
        $attrs = $null
        try { $attrs = [IO.File]::GetAttributes((ConvertTo-LongPath $folder)) } catch { if ($MissingIsLink) { return $true } }
        if ($null -ne $attrs -and ($attrs -band [IO.FileAttributes]::ReparsePoint) -ne 0) { return $true }
        $cut = $folder.LastIndexOf('\')
    }
    return $false
}

function Test-BaseIsLink([string]$Base) {
    # True when $Base itself is a link now, or its attributes cannot be read.
    $attrs = Get-EntryAttributes $Base
    return ($null -eq $attrs -or ($attrs -band [IO.FileAttributes]::ReparsePoint) -ne 0)
}

function Test-StrictlyInside([string]$Path, [string]$Base) {
    # True when $Path lies below $Base (case-insensitive, boundary at "\").
    # Equal paths are not inside.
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

function Test-SamePath([string]$A, [string]$B) {
    try {
        return [string]::Equals((Get-CanonicalPath $A), (Get-CanonicalPath $B),
                                [StringComparison]::OrdinalIgnoreCase)
    } catch {
        return $false
    }
}

# ---------------------------------------------------------------------------
# Walker (never follows links) and the single delete primitive
# ---------------------------------------------------------------------------

function ConvertTo-LongPath([string]$Path) {
    # \\?\ form, so paths longer than MAX_PATH work: C:\x -> \\?\C:\x,
    # \\server\share\x -> \\?\UNC\server\share\x.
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

function Test-IsReparsePoint([string]$Path) {
    $attrs = Get-EntryAttributes $Path
    if ($null -eq $attrs) { return $false }
    return (($attrs -band [IO.FileAttributes]::ReparsePoint) -ne 0)
}

$script:NativeHelpers = $null
$script:ReparseTag = $null
$script:TreeWalk = $null
$script:ShortcutFile = $null

function Test-NativeHelpers {
    # Compiles the C# helpers once: files and shortcuts. $false when
    # Add-Type is not allowed (for example constrained language mode); the
    # callers then use their own fallback.
    if ($null -eq $script:NativeHelpers) {
        try {
            # A type cannot be replaced in a PowerShell session, and an older
            # uninstall.ps1 may have run in this window: then use a new namespace.
            $ns = 'ScribbyUninstall'
            if ("$ns.TreeWalk" -as [type]) { $ns += '_' + [guid]::NewGuid().ToString('N') }
            Add-Type -ErrorAction Stop -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;
using System.Text;
namespace SCRIBBY_NAMESPACE {
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    internal struct FindData {
        public uint Attributes;
        public uint CreatedLow, CreatedHigh, AccessedLow, AccessedHigh, WrittenLow, WrittenHigh;
        public uint SizeHigh, SizeLow, Reserved0, Reserved1;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 260)] public string Name;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 14)] public string ShortName;
    }
    internal static class Native {
        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
        internal static extern IntPtr FindFirstFileW(string path, out FindData data);
        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
        internal static extern IntPtr FindFirstFileExW(string path, int infoLevel, out FindData data,
                                                       int searchOp, IntPtr filter, int flags);
        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
        internal static extern bool FindNextFileW(IntPtr handle, out FindData data);
        [DllImport("kernel32.dll")]
        internal static extern bool FindClose(IntPtr handle);
        internal static readonly IntPtr Invalid = new IntPtr(-1);
    }
    public static class ReparseTag {
        public static long Get(string path) {
            FindData data;
            IntPtr handle = Native.FindFirstFileW(path, out data);
            if (handle == Native.Invalid) { return -1; }
            Native.FindClose(handle);
            if ((data.Attributes & 0x400) == 0) { return 0; }
            return (long)data.Reserved0;
        }
    }
    public sealed class TreeEntry {
        public string Path { get; private set; }
        public bool IsDir { get; private set; }
        public bool IsReparse { get; private set; }
        public long Length { get; private set; }
        internal TreeEntry(string path, bool isDir, bool isReparse, long length) {
            Path = path; IsDir = isDir; IsReparse = isReparse; Length = length;
        }
    }
    // Get-TreeEntries in one call. The attributes and sizes come from the
    // folder listing itself (FindFirstFileExW), so no entry is opened and a
    // link is never entered: only a real folder (directory bit set, reparse
    // bit clear) is listed in turn.
    public static class TreeWalk {
        private static string LongForm(string path) {
            if (path.StartsWith(@"\\?\")) { return path; }
            if (path.StartsWith(@"\\")) { return @"\\?\UNC\" + path.Substring(2); }
            return @"\\?\" + path;
        }
        private static string Join(string folder, string name) {
            return folder.EndsWith(@"\") ? folder + name : folder + @"\" + name;
        }
        // One folder's entries; null when it cannot be listed (error in code).
        private static List<TreeEntry> ListFolder(string folder, out int code) {
            List<TreeEntry> found = new List<TreeEntry>();
            FindData data;
            // 1 = FindExInfoBasic, 0 = FindExSearchNameMatch, 2 = FIND_FIRST_EX_LARGE_FETCH
            IntPtr handle = Native.FindFirstFileExW(Join(LongForm(folder), "*"), 1, out data, 0, IntPtr.Zero, 2);
            if (handle == Native.Invalid) {
                code = Marshal.GetLastWin32Error();
                // 2 = ERROR_FILE_NOT_FOUND: nothing in it.
                if (code == 2) { code = 0; return found; }
                return null;
            }
            try {
                do {
                    if (data.Name == "." || data.Name == "..") { continue; }
                    bool isDir = (data.Attributes & 0x10) != 0;
                    bool isReparse = (data.Attributes & 0x400) != 0;
                    long length = 0;
                    if (!isDir && !isReparse) { length = ((long)data.SizeHigh << 32) | data.SizeLow; }
                    found.Add(new TreeEntry(Join(folder, data.Name), isDir, isReparse, length));
                } while (Native.FindNextFileW(handle, out data));
                code = Marshal.GetLastWin32Error();
            } finally {
                Native.FindClose(handle);
            }
            // 18 = ERROR_NO_MORE_FILES: the listing is complete.
            if (code != 18) { return null; }
            code = 0;
            return found;
        }
        // Everything below root (not root itself), children before their
        // parent. A sub-folder that vanished is left out; one that cannot be
        // listed throws, or with skipUnreadable is listed but not entered.
        // The root itself must be listable.
        public static TreeEntry[] List(string root, bool skipUnreadable) {
            List<TreeEntry> preOrder = new List<TreeEntry>();
            Stack<string> pending = new Stack<string>();
            pending.Push(root);
            bool atRoot = true;
            while (pending.Count > 0) {
                string folder = pending.Pop();
                bool isRoot = atRoot;
                atRoot = false;
                int code;
                List<TreeEntry> listing = ListFolder(folder, out code);
                if (listing == null) {
                    // 3 = ERROR_PATH_NOT_FOUND
                    if (isRoot) {
                        if (code == 3) { throw new DirectoryNotFoundException("not found: " + root); }
                        throw new IOException("cannot list " + root + " (error " + code + ")");
                    }
                    if (code == 3 || skipUnreadable) { continue; }
                    throw new IOException("cannot list " + folder + " (error " + code + ")");
                }
                foreach (TreeEntry entry in listing) {
                    preOrder.Add(entry);
                    if (entry.IsDir && !entry.IsReparse) { pending.Push(entry.Path); }
                }
            }
            preOrder.Reverse();
            return preOrder.ToArray();
        }
        // {bytes, files} below root: links count as files of 0 bytes, folders
        // that cannot be listed are not entered.
        public static long[] Measure(string root) {
            long bytes = 0, files = 0;
            foreach (TreeEntry entry in List(root, true)) {
                bytes += entry.Length;
                if (!entry.IsDir || entry.IsReparse) { files++; }
            }
            return new long[] { bytes, files };
        }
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
    }
}
'@.Replace('SCRIBBY_NAMESPACE', $ns)
            $script:ReparseTag = [type]"$ns.ReparseTag"
            $script:TreeWalk = [type]"$ns.TreeWalk"
            $script:ShortcutFile = [type]"$ns.ShortcutFile"
            $script:NativeHelpers = $true
        } catch {
            $script:NativeHelpers = $false
        }
    }
    return $script:NativeHelpers
}

function Get-ReparseTag([string]$Path) {
    # The reparse tag of the entry itself: 0 when it is not a reparse point,
    # -1 when the tag cannot be read. FindFirstFileW reports the tag without
    # opening the entry, so a OneDrive placeholder is not downloaded.
    if (-not (Test-NativeHelpers)) { return [long]-1 }
    try {
        return $script:ReparseTag::Get((ConvertTo-LongPath (Get-CanonicalPath $Path)))
    } catch {
        return [long]-1
    }
}

function Test-ReparseTagIsLink([long]$Tag) {
    # A junction, symbolic link or other "name surrogate" (the tag's bit
    # 0x20000000, IsReparseTagNameSurrogate) leads somewhere else. Cloud
    # placeholders (OneDrive) and other tags do not. Unreadable = link.
    if ($Tag -lt 0) { return $true }
    return (($Tag -band 0x20000000) -ne 0)
}

function Test-MoveDestinationUsable([string]$Path) {
    # A Live destination: every part of it that exists, from below the drive
    # or share root, is a folder (not a file) and not a junction or symbolic
    # link, which could lead into a folder this uninstaller deletes. Other
    # reparse points (OneDrive) are fine. Missing parts are created at move
    # time; a part that exists but cannot be read makes it unusable.
    try {
        $p = Get-CanonicalPath $Path
        $root = [IO.Path]::GetPathRoot($p)
    } catch {
        return $false
    }
    if (-not $root) { return $false }
    $cut = $root.TrimEnd('\').Length
    while ($cut -lt $p.Length) {
        $next = $p.IndexOf('\', [Math]::Min($cut + 1, $p.Length))
        if ($next -lt 0) { $next = $p.Length }
        $part = $p.Substring(0, $next)
        $cut = $next
        $attrs = $null
        try {
            $attrs = [IO.File]::GetAttributes((ConvertTo-LongPath $part))
        } catch [IO.FileNotFoundException], [IO.DirectoryNotFoundException] {
            return $true
        } catch {
            return $false
        }
        if (($attrs -band [IO.FileAttributes]::Directory) -eq 0) { return $false }
        if (($attrs -band [IO.FileAttributes]::ReparsePoint) -ne 0 -and
            (Test-ReparseTagIsLink (Get-ReparseTag $part))) { return $false }
    }
    return $true
}

function Get-EntryInfo([string]$Long) {
    # {Path; Name; IsDir; IsReparse; Length} of one listed entry, or $null if
    # it vanished after the listing (a busy %TEMP% or HF cache).
    try {
        $attrs = [IO.File]::GetAttributes($Long)
        $isDir = (($attrs -band [IO.FileAttributes]::Directory) -ne 0)
        $isReparse = (($attrs -band [IO.FileAttributes]::ReparsePoint) -ne 0)
        $length = [long]0
        if (-not $isDir -and -not $isReparse) { $length = (New-Object IO.FileInfo($Long)).Length }
    } catch [IO.FileNotFoundException], [IO.DirectoryNotFoundException] {
        return $null
    }
    return [pscustomobject]@{
        Path = (Get-CanonicalPath $Long); Name = [IO.Path]::GetFileName($Long)
        IsDir = $isDir; IsReparse = $isReparse; Length = $length
    }
}

function Get-TreeEntries([string]$Dir, [bool]$SkipUnreadable = $false) {
    # Everything below $Dir (not $Dir itself), children before their parent.
    # A link (junction, symlink, cloud placeholder) is listed, never entered.
    # Entries that vanish while listed are left out. A sub-folder that cannot
    # be listed stops the walk, or with $SkipUnreadable is listed but not
    # entered (for sizes and plans; the delete walk never skips).
    # TreeWalk.List does the same in C# (T16 finding 23:
    # this PowerShell loop took about a minute for a 7 GB install); the loop
    # below stays for when Add-Type is not allowed.
    $root = Get-CanonicalPath $Dir
    if (Test-NativeHelpers) {
        try {
            return $script:TreeWalk::List($root, $SkipUnreadable)
        } catch {
            # A .NET exception reaches PowerShell wrapped: rethrow the real one.
            if ($null -ne $_.Exception.InnerException) { throw $_.Exception.InnerException }
            throw
        }
    }
    $preOrder = New-Object System.Collections.Generic.List[object]
    $pending = New-Object System.Collections.Generic.Stack[string]
    $pending.Push($root)
    while ($pending.Count -gt 0) {
        $folder = $pending.Pop()
        try {
            $listing = @([IO.Directory]::EnumerateFileSystemEntries((ConvertTo-LongPath $folder)))
        } catch [IO.DirectoryNotFoundException] {
            if ($folder -eq $root) { throw }
            continue
        } catch {
            if ($folder -eq $root -or -not $SkipUnreadable) { throw }
            continue
        }
        foreach ($long in $listing) {
            $entry = Get-EntryInfo $long
            if ($null -eq $entry) { continue }
            $preOrder.Add([pscustomobject]@{ Path = $entry.Path; IsDir = $entry.IsDir; IsReparse = $entry.IsReparse; Length = $entry.Length })
            if ($entry.IsDir -and -not $entry.IsReparse) { $pending.Push($entry.Path) }
        }
    }
    # Reversed pre-order: every entry comes after everything below it.
    $preOrder.Reverse()
    return $preOrder.ToArray()
}

$script:Progress = $null

function Start-DeleteProgress([string]$Stage, [long]$Total) {
    # "[PROGRESS] <stage> <percent>" lines for the windowed uninstaller while
    # one long stage deletes (T16 finding 25: the bar stood still for minutes
    # on the program files). Percent = share of the $Total entries handed to
    # Remove-OwnedEntry so far, a line every 2 % and at 100.
    $script:Progress = $null
    if ($FromUninstaller -and $Total -gt 0) {
        $script:Progress = @{ Stage = $Stage; Total = [double]$Total; Done = 0; Shown = 0 }
        Write-Machine 'PROGRESS' "$Stage 0"
    }
}

function Step-DeleteProgress {
    $p = $script:Progress
    if ($null -eq $p) { return }
    $p.Done++
    $percent = [int][Math]::Min(100, [Math]::Floor($p.Done * 100 / $p.Total))
    if ($percent -ge $p.Shown + 2 -or ($percent -eq 100 -and $p.Shown -lt 100)) {
        $p.Shown = $percent
        Write-Machine 'PROGRESS' "$($p.Stage) $percent"
    }
}

function Stop-DeleteProgress {
    $script:Progress = $null
}

function Remove-OwnedEntry([string]$Path, [string]$Base) {
    # The ONLY place in this script that deletes. One entry at a time:
    # a link is unlinked (its target is untouched), a folder must already be
    # empty. $true = gone (or was never there); $false = kept and recorded.
    if ($DryRun) { throw 'Remove-OwnedEntry must never run in -DryRun' }
    Step-DeleteProgress
    if (-not (Test-StrictlyInside $Path $Base)) {
        $script:CouldNotDelete.Add($Path)
        return $false
    }
    $canonical = Get-CanonicalPath $Path
    $long = ConvertTo-LongPath $canonical
    $attrs = Get-EntryAttributes $canonical
    if ($null -eq $attrs) {
        if ([IO.File]::Exists($long) -or [IO.Directory]::Exists($long)) {
            $script:CouldNotDelete.Add($canonical)
            return $false
        }
        return $true
    }
    # Checked again at delete time: a folder on the way may have been
    # swapped for a junction while the question was waiting.
    if (Test-LinkOnTheWay $canonical $Base $false $true) {
        $script:CouldNotDelete.Add($canonical)
        return $false
    }
    # The base itself, when it is one of Scribby's own folders (the program
    # folder, %APPDATA%\Scribby, %TEMP%\Scribby): swapped for a junction, it
    # would lead every delete below it somewhere else.
    $baseCanonical = Get-CanonicalPath $Base
    if ($script:PlainBases.Contains($baseCanonical) -and (Test-BaseIsLink $baseCanonical)) {
        $script:CouldNotDelete.Add($baseCanonical)
        return $false
    }
    $isDir =(($attrs -band [IO.FileAttributes]::Directory) -ne 0)
    $isReparse = (($attrs -band [IO.FileAttributes]::ReparsePoint) -ne 0)
    $readOnly = (($attrs -band [IO.FileAttributes]::ReadOnly) -ne 0)
    $script:DeletionStarted = $true
    try {
        if ($isDir) {
            # Not recursive: a junction loses only itself, a real folder must be empty.
            # A read-only real folder is cleared first (only this one folder) and
            # set back if it still cannot go.
            if (-not $isReparse -and $readOnly) {
                [IO.File]::SetAttributes($long, ($attrs -band (-bnot [IO.FileAttributes]::ReadOnly)))
                try {
                    [IO.Directory]::Delete($long, $false)
                } catch {
                    try { [IO.File]::SetAttributes($long, $attrs) } catch { }
                    throw
                }
            } else {
                [IO.Directory]::Delete($long, $false)
            }
        } else {
            if (-not $isReparse -and ($attrs -band [IO.FileAttributes]::ReadOnly)) {
                [IO.File]::SetAttributes($long, ($attrs -band (-bnot [IO.FileAttributes]::ReadOnly)))
            }
            [IO.File]::Delete($long)
        }
    } catch {
        $script:CouldNotDelete.Add($canonical)
        return $false
    }
    return $true
}

function Remove-OwnedTree([string]$Dir, [string]$Base) {
    # Delete $Dir and everything below it, entry by entry, without following
    # links. A link at the top is skipped and recorded, not unlinked.
    if (-not (Test-StrictlyInside $Dir $Base)) {
        $script:CouldNotDelete.Add($Dir)
        return $false
    }
    $canonical = Get-CanonicalPath $Dir
    $attrs = Get-EntryAttributes $canonical
    if ($null -eq $attrs) { return (Remove-OwnedEntry $canonical $Base) }
    if (($attrs -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
        $script:SkippedLinks.Add($canonical)
        return $false
    }
    if (($attrs -band [IO.FileAttributes]::Directory) -eq 0) { return (Remove-OwnedEntry $canonical $Base) }
    try {
        $entries = @(Get-TreeEntries $canonical)
    } catch {
        # Nothing was deleted yet: the listing comes first.
        $script:CouldNotDelete.Add($canonical)
        return $false
    }
    $ok = $true
    foreach ($entry in $entries) {
        if (-not (Remove-OwnedEntry $entry.Path $Base)) { $ok = $false }
    }
    if (-not (Remove-OwnedEntry $canonical $Base)) { $ok = $false }
    return $ok
}

# ---------------------------------------------------------------------------
# Classifiers (decide only; nothing here deletes)
# ---------------------------------------------------------------------------

function Test-OwnChunkDir([string]$Dir) {
    # A Live chunk folder is Scribby's only if everything in it is a plain
    # file named chunk_<n>.wav. A link, a sub-folder or any other name -> no.
    try {
        $attrs = Get-EntryAttributes $Dir
        if ($null -eq $attrs) { return $false }
        if (($attrs -band [IO.FileAttributes]::ReparsePoint) -ne 0) { return $false }
        if (($attrs -band [IO.FileAttributes]::Directory) -eq 0) { return $false }
        $long = ConvertTo-LongPath (Get-CanonicalPath $Dir)
        $notPlain = [IO.FileAttributes]::Directory -bor [IO.FileAttributes]::ReparsePoint
        foreach ($entry in [IO.Directory]::EnumerateFileSystemEntries($long)) {
            if (([IO.File]::GetAttributes($entry) -band $notPlain) -ne 0) { return $false }
            if ([IO.Path]::GetFileName($entry) -cnotmatch $LiveChunkFilePattern) { return $false }
        }
        return $true
    } catch {
        return $false
    }
}

function Test-PathArgInside([string]$Text, [string]$Root) {
    # One path, maybe in double quotes; $true if it lies strictly inside $Root.
    if ($null -eq $Text) { return $false }
    $candidate = $Text.Trim()
    if ($candidate.Length -ge 2 -and $candidate.StartsWith('"') -and $candidate.EndsWith('"')) {
        $candidate = $candidate.Substring(1, $candidate.Length - 2)
    }
    if (-not (Test-IsAbsolutePath $candidate)) { return $false }
    return (Test-StrictlyInside $candidate $Root)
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
    if (Test-NativeHelpers) {
        $link = $script:ShortcutFile::Read($LnkPath)
        return [pscustomobject]@{ TargetPath = $link[0]; Arguments = $link[1] }
    }
    $lnk = Get-ShellLinkObject $LnkPath
    return [pscustomobject]@{ TargetPath = [string]$lnk.Path; Arguments = [string]$lnk.Arguments }
}

function Test-ShortcutPointsInside([string]$LnkPath, [string]$Root) {
    # Read-only look at a .lnk: its target, or its first argument, lies
    # inside $Root. The shortcut is never saved.
    if (-not [IO.File]::Exists($LnkPath) -or (Test-IsReparsePoint $LnkPath)) { return $false }
    try {
        $lnk = Read-ShortcutLink $LnkPath
        if (Test-PathArgInside $lnk.TargetPath $Root) { return $true }
        return (Test-PathArgInside (Get-FirstArgument $lnk.Arguments) $Root)
    } catch {
        return $false
    }
}

# The folder Explorer copies a taskbar pin's .lnk into. Removing that .lnk does
# not remove the taskbar button (Explorer keeps the pin in its own records, the
# undocumented HKCU ...\Explorer\Taskband blob, which Scribby never edits: it
# holds the user's other pins too). T16 finding 24, user decision 3 (option b):
# the summary tells the user to unpin it by hand.
$script:TaskbarPinTail = '\User Pinned\TaskBar'

function Test-IsTaskbarPinDir([string]$Dir) {
    try { $p = Get-CanonicalPath $Dir } catch { return $false }
    return $p.EndsWith($script:TaskbarPinTail, [StringComparison]::OrdinalIgnoreCase)
}

function Test-PinnedOtherShortcut([string]$Dir, [string]$Root) {
    # Read-only: another .lnk in the pin folder that starts something inside
    # the Scribby folder (for example a pin made from the running window
    # before the shortcuts had Scribby's taskbar identity). Only reported; the
    # file is not deleted (not one of the names Scribby creates).
    try {
        $files = @([IO.Directory]::GetFiles($Dir, '*.lnk'))
    } catch {
        return $false
    }
    foreach ($file in $files) {
        if ([IO.Path]::GetFileName($file) -ieq $script:OutsideShortcutName) { continue }
        if (Test-ShortcutPointsInside $file $Root) { return $true }
    }
    return $false
}

function Select-ScribbyRegistryValues([string[]]$Names, [string]$Root) {
    # Value names that start exactly with <root>\venv312\, <root>\venv_gui\
    # or <root>\python\ (plain prefix test, case-insensitive, no wildcards).
    $base = Get-CanonicalPath $Root
    if (-not $base.EndsWith('\')) { $base = $base + '\' }
    $prefixes = @(($base + 'venv312\'), ($base + 'venv_gui\'), ($base + $PythonDirName + '\'))
    $picked = New-Object System.Collections.Generic.List[string]
    foreach ($name in @($Names)) {
        if ([string]::IsNullOrEmpty($name)) { continue }
        foreach ($prefix in $prefixes) {
            if ($name.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) { $picked.Add($name); break }
        }
    }
    return $picked.ToArray()
}

function Test-OwnUninstallEntry($Location, [string]$Root) {
    # The installer's Installed apps entry belongs to this folder only when
    # its InstallLocation is a string holding an absolute path to exactly
    # this folder (no parameter type: a number or $null must not become one).
    if ($Location -isnot [string] -or -not $Location -or -not (Test-IsAbsolutePath $Location)) { return $false }
    return (Test-SamePath $Location $Root)
}

function Test-OwnPythonDir([string]$Dir) {
    # The installer's Python: a real folder (no link) holding the marker as
    # a real file. Anything else in its place is not Scribby's.
    return ((Test-IsPlainDir $Dir) -and (Test-IsPlainFile (Join-Path $Dir $PythonMarkerName)))
}

function Test-IsScribbyProcess($Process, [string]$Root, [string]$ScriptPattern, [string]$CopyScope) {
    $name = [string]$Process.Name
    $exe = [string]$Process.ExecutablePath
    if ($name -match '^pythonw?\.exe$' -and $exe) {
        $folder = [IO.Path]::GetDirectoryName($exe)
        foreach ($venv in @('venv312', 'venv_gui')) {
            if (Test-SamePath $folder (Join-Path (Join-Path $Root $venv) 'Scripts')) { return $true }
        }
        # The installer's private Python itself (the venvs' base interpreter).
        if (Test-SamePath $folder (Join-Path $Root $PythonDirName)) { return $true }
    }
    $commandLine = [string]$Process.CommandLine
    if ($name -match '^python.*\.exe$' -and $commandLine) {
        if ([regex]::IsMatch($commandLine, $ScriptPattern, 'IgnoreCase')) { return $true }
    }
    return (Test-IsOtherCopyProcess $Process $CopyScope)
}

function Test-IsOtherCopyProcess($Process, [string]$Scope) {
    # Scribby started from ANY folder: %APPDATA%\Scribby, %TEMP%\Scribby and
    # the models are shared by every copy. Only python(w).exe of a venv_gui
    # folder, or a python*.exe whose command line names gui_pyside\main.py.
    # With $Scope (test mode: the sandbox) only paths inside $Scope count,
    # and a relative "gui_pyside\main.py" never does.
    $name = [string]$Process.Name
    $exe = [string]$Process.ExecutablePath
    if ($name -match '^pythonw?\.exe$' -and $exe -match '\\venv_gui\\Scripts\\pythonw?\.exe$') {
        if (-not $Scope -or (Test-StrictlyInside $exe $Scope)) { return $true }
    }
    $commandLine = [string]$Process.CommandLine
    if ($name -match '^python.*\.exe$' -and $commandLine) {
        foreach ($token in [regex]::Matches($commandLine, '"[^"]*"|[^\s"]+')) {
            $path = $token.Value.Trim('"')
            if ($path -ne 'gui_pyside\main.py' -and
                -not $path.EndsWith('\gui_pyside\main.py', [StringComparison]::OrdinalIgnoreCase)) { continue }
            if (-not $Scope) { return $true }
            if ((Test-IsAbsolutePath $path) -and (Test-StrictlyInside $path $Scope)) { return $true }
        }
    }
    return $false
}

function Select-ScribbyProcesses([object[]]$Processes, [string]$Root, [int]$SelfPid, [string]$CopyScope = '') {
    # Scribby's processes: python(w).exe from the two venvs, any python*.exe
    # whose command line names a .py file under the root, Scribby started
    # from another folder (Test-IsOtherCopyProcess), and every descendant of
    # those. This script's own chain (itself and its ancestors) never
    # counts. PID cycles are cut by the visited sets.
    $rootPath = Get-CanonicalPath $Root
    $scriptPattern = [regex]::Escape($rootPath.TrimEnd('\') + '\') + '[^"]*?\.pyw?(?=$|["\s])'
    $byPid = @{}
    $children = @{}
    foreach ($p in @($Processes)) {
        if ($null -eq $p) { continue }
        $id = [int]$p.ProcessId
        $byPid[$id] = $p
        $parent = [int]$p.ParentProcessId
        if (-not $children.ContainsKey($parent)) { $children[$parent] = New-Object System.Collections.Generic.List[int] }
        $children[$parent].Add($id)
    }
    $own = @{}
    $own[$SelfPid] = $true
    $cursor = $SelfPid
    while ($byPid.ContainsKey($cursor)) {
        $cursor = [int]$byPid[$cursor].ParentProcessId
        if ($own.ContainsKey($cursor)) { break }
        $own[$cursor] = $true
    }
    $hits = @{}
    $queue = New-Object System.Collections.Generic.Queue[int]
    foreach ($id in @($byPid.Keys)) {
        if (Test-IsScribbyProcess $byPid[$id] $rootPath $scriptPattern $CopyScope) { $queue.Enqueue($id) }
    }
    while ($queue.Count -gt 0) {
        $id = $queue.Dequeue()
        if ($hits.ContainsKey($id)) { continue }
        $hits[$id] = $true
        if ($children.ContainsKey($id)) { foreach ($child in $children[$id]) { $queue.Enqueue($child) } }
    }
    $result = New-Object System.Collections.Generic.List[object]
    foreach ($id in @($hits.Keys | Sort-Object)) {
        if (-not $own.ContainsKey($id)) { $result.Add($byPid[$id]) }
    }
    return $result.ToArray()
}

function Get-ScribbyProcesses([string]$Root) {
    $all = @(Get-CimInstance -ClassName Win32_Process |
             Select-Object ProcessId, ParentProcessId, Name, ExecutablePath, CommandLine)
    # In test mode another copy counts only inside the sandbox, so a real
    # Scribby (or the GUI tests in venv_gui) on this machine never trips a run.
    $scope = ''
    if ($env:SCRIBBY_UNINSTALL_TEST -eq '1') {
        $scope = $env:SCRIBBY_UNINSTALL_SANDBOX
        if (-not $scope) { throw 'test mode needs SCRIBBY_UNINSTALL_SANDBOX' }
    }
    return (Select-ScribbyProcesses $all $Root $PID $scope)
}

function Test-PathsOverlap([string]$A, [string]$B) {
    return ((Test-SamePath $A $B) -or (Test-StrictlyInside $A $B) -or (Test-StrictlyInside $B $A))
}

function Get-LiveDestination([string]$Documents, [string]$UserProfile, [string[]]$Protected) {
    # Where Live recordings are moved: Documents\Scribby Live transcripts,
    # else %USERPROFILE%\Scribby-saved\Live transcripts. A candidate that
    # overlaps any protected folder (either way, or equal) is not used, nor
    # one with a file or a link on the way (Test-MoveDestinationUsable).
    # $null when neither works.
    $candidates = @()
    if ($Documents -and (Test-IsAbsolutePath $Documents)) {
        $candidates += (Join-Path $Documents 'Scribby Live transcripts')
    }
    if ($UserProfile -and (Test-IsAbsolutePath $UserProfile)) {
        $candidates += (Join-Path (Join-Path $UserProfile 'Scribby-saved') 'Live transcripts')
    }
    foreach ($candidate in $candidates) {
        $clash = $false
        foreach ($p in @($Protected)) {
            if ($p -and (Test-PathsOverlap $candidate $p)) { $clash = $true; break }
        }
        if (-not $clash -and (Test-MoveDestinationUsable $candidate)) { return (Get-CanonicalPath $candidate) }
    }
    return $null
}

function Get-FreeName([string]$Dir, [string]$Name) {
    # $Name if nothing of that name is in $Dir, else "name (2).ext",
    # "name (3).ext", ... Nothing is ever overwritten.
    $stem = [IO.Path]::GetFileNameWithoutExtension($Name)
    $ext = [IO.Path]::GetExtension($Name)
    $candidate = $Name
    $n = 1
    while ($true) {
        $long = ConvertTo-LongPath (Get-CanonicalPath (Join-Path $Dir $candidate))
        if (-not ([IO.File]::Exists($long) -or [IO.Directory]::Exists($long))) { return $candidate }
        $n++
        $candidate = "$stem ($n)$ext"
    }
}

# ---------------------------------------------------------------------------
# Roots and refusal checks
# ---------------------------------------------------------------------------

function Get-EnvValue([string]$Name) {
    # $null when unset, '' when set to an empty value (GetEnvironmentVariable
    # cannot tell those apart; Python can, and an empty value matters there).
    $item = Get-Item -LiteralPath "env:$Name" -ErrorAction SilentlyContinue
    if ($null -eq $item) { return $null }
    return [string]$item.Value
}

function Join-NtPath([string]$A, [string]$B) {
    # The cases of Python's ntpath.join that the cache lookup can meet.
    if ($B -match '^[A-Za-z]:') { return $B }
    if ($B -match '^[\\/]') {
        if ($A -match '^([A-Za-z]:)') { return $Matches[1] + $B }
        return $B
    }
    if ($A -eq '' -or $A -match '[\\/:]$') { return $A + $B }
    return $A + '\' + $B
}

function Expand-HfUser([string]$Value) {
    # Python's ntpath.expanduser for "~" and "~\...": USERPROFILE, else
    # HOMEDRIVE + HOMEPATH. "~name" is left as it is (then not absolute,
    # so no models are touched).
    if ($Value -ne '~' -and -not ($Value -match '^~[\\/]')) { return $Value }
    $userHome = Get-EnvValue 'USERPROFILE'
    if ($null -eq $userHome) {
        $homePath = Get-EnvValue 'HOMEPATH'
        if ($null -eq $homePath) { return $Value }
        $drive = Get-EnvValue 'HOMEDRIVE'
        if ($null -eq $drive) { $drive = '' }
        $userHome = Join-NtPath $drive $homePath
    }
    return $userHome + $Value.Substring(1)
}

function Expand-HfVars([string]$Value) {
    # Python's ntpath.expandvars: %V%, $V, ${V}; unknown variables stay as
    # written; nothing inside single quotes is expanded; $$ -> $, %% -> %.
    $varChars = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-'
    $out = New-Object System.Text.StringBuilder
    $path = $Value
    $i = 0
    while ($i -lt $path.Length) {
        $c = $path[$i]
        if ($c -eq "'") {
            $rest = $path.Substring($i + 1)
            $close = $rest.IndexOf("'")
            if ($close -lt 0) { [void]$out.Append("'" + $rest); break }
            [void]$out.Append("'" + $rest.Substring(0, $close + 1))
            $path = $rest
            $i = $close + 1
        } elseif ($c -eq '%') {
            if ($i + 1 -lt $path.Length -and $path[$i + 1] -eq '%') {
                [void]$out.Append('%')
                $i += 2
            } else {
                $rest = $path.Substring($i + 1)
                $close = $rest.IndexOf('%')
                if ($close -lt 0) { [void]$out.Append('%' + $rest); break }
                $name = $rest.Substring(0, $close)
                $found = $null
                if ($name -ne '') { $found = Get-EnvValue $name }
                if ($null -eq $found) { $found = '%' + $name + '%' }
                [void]$out.Append($found)
                $path = $rest
                $i = $close + 1
            }
        } elseif ($c -eq '$') {
            if ($i + 1 -lt $path.Length -and $path[$i + 1] -eq '$') {
                [void]$out.Append('$')
                $i += 2
            } elseif ($i + 1 -lt $path.Length -and $path[$i + 1] -eq '{') {
                $rest = $path.Substring($i + 2)
                $close = $rest.IndexOf('}')
                if ($close -lt 0) { [void]$out.Append('${' + $rest); break }
                $name = $rest.Substring(0, $close)
                $found = $null
                if ($name -ne '') { $found = Get-EnvValue $name }
                if ($null -eq $found) { $found = '${' + $name + '}' }
                [void]$out.Append($found)
                $path = $rest
                $i = $close + 1
            } else {
                $j = $i + 1
                while ($j -lt $path.Length -and $varChars.IndexOf($path[$j]) -ge 0) { $j++ }
                $name = $path.Substring($i + 1, $j - $i - 1)
                $found = $null
                if ($name -ne '') { $found = Get-EnvValue $name }
                if ($null -eq $found) { $found = '$' + $name }
                [void]$out.Append($found)
                $i = $j
            }
        } else {
            [void]$out.Append($c)
            $i++
        }
    }
    return $out.ToString()
}

function Expand-HfPath([string]$Value) {
    # Same order as huggingface_hub: expanduser first, then expandvars.
    return (Expand-HfVars (Expand-HfUser $Value))
}

function Get-HubCachePath {
    # The Hugging Face hub cache, chosen as huggingface_hub chooses it:
    # HF_HUB_CACHE, HUGGINGFACE_HUB_CACHE, HF_HOME\hub,
    # XDG_CACHE_HOME\huggingface\hub, ~\.cache\huggingface\hub.
    # $null when the result is empty or not absolute: models are then not
    # touched (a relative value would point at whatever folder is current).
    if ($env:SCRIBBY_UNINSTALL_TEST -eq '1' -and $HubCache) {
        if (-not (Test-IsAbsolutePath $HubCache)) { return $null }
        return (Get-CanonicalPath $HubCache)
    }
    $hfHome = Get-EnvValue 'HF_HOME'
    if ($null -eq $hfHome) {
        $xdg = Get-EnvValue 'XDG_CACHE_HOME'
        if ($null -eq $xdg) { $xdg = Join-NtPath (Expand-HfUser '~') '.cache' }
        $hfHome = Join-NtPath $xdg 'huggingface'
    }
    $hfHome = Expand-HfPath $hfHome
    $value = Get-EnvValue 'HF_HUB_CACHE'
    if ($null -eq $value) { $value = Get-EnvValue 'HUGGINGFACE_HUB_CACHE' }
    if ($null -eq $value) { $value = Join-NtPath $hfHome 'hub' }
    return (ConvertTo-EnvRoot (Expand-HfPath $value))
}

function Read-UninstallManifest([string]$Root) {
    # Relative paths of Scribby's own files ("\" separators). Any unsafe line
    # rejects the whole list: it decides what is deleted. No list -> none.
    $path = Join-Path $Root $script:ManifestName
    if (-not [IO.File]::Exists($path)) { return @() }
    $entries = New-Object System.Collections.Generic.List[string]
    $number = 0
    foreach ($raw in [IO.File]::ReadAllLines($path)) {
        $number++
        $line = $raw.Trim()
        if ($line -eq '' -or $line.StartsWith('#')) { continue }
        $rel = $line.Replace('/', '\')
        $unsafe = ($rel.Contains('..') -or $rel.Contains(':') -or $rel.StartsWith('\') -or
                   $rel.IndexOfAny([char[]]'*?"<>|') -ge 0)
        if (-not $unsafe) { $unsafe = -not (Test-StrictlyInside (Join-Path $Root $rel) $Root) }
        if ($unsafe) { throw "$($script:ManifestName) line $number is not a plain path inside the Scribby folder" }
        $entries.Add($rel)
    }
    return $entries.ToArray()
}

function Split-PathList($Value) {
    # A "|"-separated hidden parameter value -> its non-empty parts.
    $parts = @()
    foreach ($item in @($Value)) {
        if ($null -ne $item) { $parts += @($item -split '\|' | Where-Object { $_ -ne '' }) }
    }
    return $parts
}

function Get-TempFolders {
    # Where the app writes Live files and chunk folders: Python's
    # tempfile.gettempdir() takes the first of TMPDIR, TEMP, TMP that is a
    # usable folder. %TEMP% comes too (setup logs, and the app's choice when
    # TMPDIR is gone). Relative values are skipped: Python would resolve them
    # against the app's own working folder, which is unknown here.
    $folders = New-Object System.Collections.Generic.List[string]
    $appTemp = $null
    foreach ($name in @('TMPDIR', 'TEMP', 'TMP')) {
        $value = ConvertTo-EnvRoot ([Environment]::GetEnvironmentVariable($name))
        if ($value -and [IO.Directory]::Exists((ConvertTo-LongPath $value))) { $appTemp = $value; break }
    }
    foreach ($value in @($appTemp, (ConvertTo-EnvRoot $env:TEMP))) {
        if (-not $value) { continue }
        $canonical = Get-CanonicalPath $value
        $seen = $false
        foreach ($folder in $folders) { if (Test-SamePath $folder $canonical) { $seen = $true } }
        if (-not $seen) { $folders.Add($canonical) }
    }
    return $folders.ToArray()
}

function Get-UninstallRoots {
    if ($env:SCRIBBY_UNINSTALL_TEST -eq '1') {
        $dirs = @(Split-PathList $ShortcutDirs)
        $temps = @(Split-PathList $TempRoot)
        $temp = $null
        if ($temps.Count -gt 0) { $temp = $temps[0] }
        $appData = $null
        if ($AppDataRoot) { $appData = Join-Path $AppDataRoot 'Scribby' }
        return [pscustomobject]@{
            Program      = $ProgramRoot
            AppData      = $appData
            AppDataBase  = $AppDataRoot
            Temp         = $temp
            Temps        = $temps
            Hub          = $HubCache
            Documents    = $DocumentsRoot
            UserProfile  = $UserProfileRoot
            ShortcutDirs = $dirs
            RegistryJson = $RegistryValuesJson
            TestMode     = $true
        }
    }
    $appData = $null
    $appDataBase = ConvertTo-EnvRoot $env:APPDATA
    $shortcutDirs = @([Environment]::GetFolderPath('Programs'), [Environment]::GetFolderPath('Desktop'))
    if ($appDataBase) {
        $appData = Join-Path $appDataBase 'Scribby'
        # Pinned to the taskbar: a copy of the shortcut lands here.
        $shortcutDirs += (Join-Path $appDataBase 'Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar')
    }
    return [pscustomobject]@{
        Program      = $PSScriptRoot
        AppData      = $appData
        AppDataBase  = $appDataBase
        Temp         = ConvertTo-EnvRoot $env:TEMP
        Temps        = @(Get-TempFolders)
        Hub          = Get-HubCachePath
        Documents    = [Environment]::GetFolderPath('MyDocuments')
        UserProfile  = ConvertTo-EnvRoot $env:USERPROFILE
        ShortcutDirs = $shortcutDirs
        RegistryJson = $null
        TestMode     = $false
    }
}

function Test-UninstallSandbox($Roots) {
    # '' = fine. Outside test mode there is no sandbox to check.
    if (-not $Roots.TestMode) { return '' }
    $sandbox = $env:SCRIBBY_UNINSTALL_SANDBOX
    if (-not $sandbox -or -not (Test-IsAbsolutePath $sandbox)) {
        return 'test mode needs an absolute SCRIBBY_UNINSTALL_SANDBOX'
    }
    $marker = Join-Path $sandbox $script:SandboxMarker
    if (-not [IO.File]::Exists($marker)) { return 'the sandbox folder has no marker file' }
    # Inside on the real paths too: the sandbox is no link, and no folder
    # from it down to a root is one (a junction would lead out of it).
    if (Test-IsReparsePoint $sandbox) { return 'the sandbox folder is a link' }
    if (-not (Test-StrictlyInside $PSCommandPath $sandbox) -or (Test-LinkOnTheWay $PSCommandPath $sandbox $true $false)) {
        return 'test mode runs only a copy of the script inside the sandbox'
    }
    $named = [ordered]@{
        ProgramRoot        = $Roots.Program
        AppDataRoot        = $Roots.AppDataBase
        TempRoot           = $Roots.Temp
        HubCache           = $Roots.Hub
        DocumentsRoot      = $Roots.Documents
        UserProfileRoot    = $Roots.UserProfile
        RegistryValuesJson = $Roots.RegistryJson
    }
    foreach ($name in $named.Keys) {
        $value = $named[$name]
        if (-not $value) { return "test mode needs -$name" }
    }
    $checks = New-Object System.Collections.Generic.List[object]
    foreach ($name in $named.Keys) { if ($name -ne 'TempRoot') { $checks.Add(@($name, $named[$name])) } }
    foreach ($value in @($Roots.Temps)) { $checks.Add(@('TempRoot', $value)) }
    foreach ($pair in $checks) {
        $name = $pair[0]
        $value = $pair[1]
        if (-not (Test-IsAbsolutePath $value)) { return "-$name is not an absolute path" }
        if (-not (Test-StrictlyInside $value $sandbox) -or (Test-LinkOnTheWay $value $sandbox $true $false)) {
            return "-$name is outside the sandbox"
        }
    }
    if (@($Roots.ShortcutDirs).Count -eq 0) { return 'test mode needs -ShortcutDirs' }
    foreach ($dir in $Roots.ShortcutDirs) {
        if (-not (Test-IsAbsolutePath $dir)) { return '-ShortcutDirs holds a path that is not absolute' }
        if (-not (Test-StrictlyInside $dir $sandbox) -or (Test-LinkOnTheWay $dir $sandbox $true $false)) {
            return '-ShortcutDirs holds a path outside the sandbox'
        }
    }
    return ''
}

function Test-ProgramRoot($Roots) {
    # '' = the program folder is safe to work on.
    $root = $Roots.Program
    if (-not $root -or -not (Test-IsAbsolutePath $root)) { return 'the Scribby folder is not an absolute path' }
    $canonical = Get-CanonicalPath $root
    if ($canonical -match '^[A-Za-z]:\\?$' -or $canonical -match '^\\\\[^\\]+\\[^\\]+$') {
        return "$canonical is the root of a drive"
    }
    $forbidden = @()
    if ($Roots.UserProfile) {
        $forbidden += $Roots.UserProfile
        $forbidden += (Join-Path $Roots.UserProfile 'Downloads')
    }
    foreach ($p in @($Roots.Documents, $Roots.Temp) + @($Roots.Temps)) { if ($p) { $forbidden += $p } }
    foreach ($p in @($Roots.ShortcutDirs)) { if ($p) { $forbidden += $p } }
    foreach ($p in $forbidden) {
        if (Test-SamePath $canonical $p) { return "$canonical is a personal or system folder, not a Scribby folder" }
    }
    foreach ($marker in $script:RootMarkers) {
        if (-not [IO.File]::Exists((Join-Path $canonical $marker))) {
            return "$canonical does not look like a Scribby folder ($marker is missing)"
        }
    }
    return ''
}

# ---------------------------------------------------------------------------
# Plan (reads only; nothing here deletes)
# ---------------------------------------------------------------------------

$script:CacheDirNames = @('__pycache__', '.pytest_cache')
$script:VenvNames = @('venv312', 'venv_gui')
$script:ScriptName = 'uninstall.ps1'
$script:UninstallShortcutName = 'Uninstall Scribby.lnk'
$script:RootShortcutNames = @('Uninstall Scribby.lnk', 'Transcribe (drag audio here).lnk')
$script:OutsideShortcutName = 'Scribby.lnk'
$script:LeftoversLine = '    (and Python files left over from an interrupted install)'
$script:ModelsNotTouched ='Hugging Face cache location is not an absolute path; models were not touched.'

function New-PathSet {
    # Case-insensitive set of canonical paths. The comma keeps PowerShell
    # from unrolling the (empty) set into nothing.
    return ,(New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase))
}

function Test-IsPlainDir([string]$Path) {
    $attrs = Get-EntryAttributes $Path
    if ($null -eq $attrs) { return $false }
    return ((($attrs -band [IO.FileAttributes]::Directory) -ne 0) -and
            (($attrs -band [IO.FileAttributes]::ReparsePoint) -eq 0))
}

function Test-IsPlainFile([string]$Path) {
    $attrs = Get-EntryAttributes $Path
    if ($null -eq $attrs) { return $false }
    $notPlain = [IO.FileAttributes]::Directory -bor [IO.FileAttributes]::ReparsePoint
    return (($attrs -band $notPlain) -eq 0)
}

function Test-DirIsEmpty([string]$Dir) {
    try {
        foreach ($entry in [IO.Directory]::EnumerateFileSystemEntries((ConvertTo-LongPath (Get-CanonicalPath $Dir)))) {
            return $false
        }
        return $true
    } catch {
        return $false
    }
}

function Get-ChildEntries([string]$Dir) {
    # The entries directly in $Dir: {Path; Name; IsDir; IsReparse; Length}.
    # Entries that vanish after the listing are left out.
    $result = New-Object System.Collections.Generic.List[object]
    foreach ($long in [IO.Directory]::EnumerateFileSystemEntries((ConvertTo-LongPath (Get-CanonicalPath $Dir)))) {
        $entry = Get-EntryInfo $long
        if ($null -ne $entry) { $result.Add($entry) }
    }
    return $result.ToArray()
}

function Get-TreeSize([string]$Path) {
    # Bytes of a file, or of everything below a folder (links count 0).
    $attrs = Get-EntryAttributes $Path
    if ($null -eq $attrs -or ($attrs -band [IO.FileAttributes]::ReparsePoint) -ne 0) { return [long]0 }
    $long = ConvertTo-LongPath (Get-CanonicalPath $Path)
    if (($attrs -band [IO.FileAttributes]::Directory) -eq 0) { return [long](New-Object IO.FileInfo($long)).Length }
    if (Test-NativeHelpers) { return [long]($script:TreeWalk::Measure((Get-CanonicalPath $Path))[0]) }
    $total = [long]0
    foreach ($entry in @(Get-TreeEntries $Path $true)) { $total += $entry.Length }
    return $total
}

function Test-CountSizes {
    # The program folder's size is counted for the screens that show it: the
    # plan of a console run (before its question) and of -DryRun (the
    # uninstaller's confirm window). The uninstaller's deleting run skips it
    # (T16 finding 23: it counted 7 GB a second time, ~30 s, for nothing).
    return ($DryRun -or -not $FromUninstaller)
}

function Get-FileCount([string]$Dir) {
    if (Test-NativeHelpers) { return [int]($script:TreeWalk::Measure((Get-CanonicalPath $Dir))[1]) }
    $count = 0
    foreach ($entry in @(Get-TreeEntries $Dir $true)) { if (-not $entry.IsDir -or $entry.IsReparse) { $count++ } }
    return $count
}

function Format-Size([double]$Bytes) {
    $inv = [Globalization.CultureInfo]::InvariantCulture
    if ($Bytes -ge 1GB) { return ($Bytes / 1GB).ToString('0.0', $inv) + ' GB' }
    if ($Bytes -ge 1MB) { return ($Bytes / 1MB).ToString('0', $inv) + ' MB' }
    return ([math]::Ceiling($Bytes / 1KB)).ToString('0', $inv) + ' KB'
}

function Get-KeptScan([string]$Dir, $OwnedFiles, $OwnedDirs, $Skip, $Found, $Caches, [bool]$ListEmpty) {
    # Walk $Dir without entering links. Owned files that are reached go to
    # $Found (only what the walk reaches is ever deleted, so nothing is
    # reached through a link). Cache folders go to $Caches when it is a list.
    # Everything else is kept: a folder holding nothing owned is one line
    # "<path>\ (N files)", not one line per file.
    $kept = New-Object System.Collections.Generic.List[string]
    $owned = 0
    $files = 0
    foreach ($child in @(Get-ChildEntries $Dir)) {
        if ($Skip.Contains($child.Path)) { $owned++; continue }
        if ($child.IsReparse) { $kept.Add($child.Path); $files++; continue }
        if (-not $child.IsDir) {
            if ($OwnedFiles.Contains($child.Path)) { $owned++; $Found.Add($child.Path) } else { $kept.Add($child.Path) }
            $files++
            continue
        }
        if ($null -ne $Caches -and $script:CacheDirNames -contains $child.Name) { $Caches.Add($child.Path); continue }
        $dirOwned = $OwnedDirs.Contains($child.Path)
        try {
            $sub = Get-KeptScan $child.Path $OwnedFiles $OwnedDirs $Skip $Found $Caches $ListEmpty
        } catch {
            # A folder that cannot be listed (access denied, or gone): kept
            # and listed; nothing in it is reached, so nothing in it is deleted.
            $kept.Add($child.Path)
            $files++
            continue
        }
        $files += $sub.Files
        if ($dirOwned -or $sub.Owned -gt 0) {
            $kept.AddRange($sub.Kept)
            $owned += $sub.Owned
            if ($dirOwned) { $owned++ }
        } elseif ($sub.Files -gt 0 -or $ListEmpty) {
            $kept.Add($child.Path + '\ (' + $sub.Files + ' files)')
        }
    }
    return [pscustomobject]@{ Kept = $kept; Owned = $owned; Files = $files }
}

function New-ProgramPlan([string]$Root, $Kept) {
    # Venvs (Remove-Venv rules of setup.ps1: exact name, a real folder,
    # pyvenv.cfg inside), the installer's python\ (Test-OwnPythonDir),
    # caches, root shortcuts, manifest files. The files a second run needs
    # (the "kit": this script, its manifest, the folder markers, the
    # Uninstall shortcut) are kept apart so they go last. A python\ that is
    # not Scribby's (a link, no marker, a file) is kept and listed without
    # being walked, so nothing in it (not even __pycache__) is reached.
    # Leftovers of an interrupted install ($PythonLeftoverPattern, real
    # folders directly in the root) go whole; a link or file of that name is
    # scanned like any other entry.
    $skip = New-PathSet
    $venvs = New-Object System.Collections.Generic.List[string]
    foreach ($name in $script:VenvNames) {
        $venv = Get-CanonicalPath (Join-Path $Root $name)
        if ((Test-IsPlainDir $venv) -and (Test-IsPlainFile (Join-Path $venv 'pyvenv.cfg'))) {
            $venvs.Add($venv)
            [void]$skip.Add($venv)
        }
    }
    $python = Get-CanonicalPath (Join-Path $Root $PythonDirName)
    if (Test-OwnPythonDir $python) {
        [void]$skip.Add($python)
    } else {
        if (Test-IsPlainDir $python) {
            [void]$skip.Add($python)
            $Kept.Add($python + '\ (' + (Get-FileCount $python) + ' files)')
        } elseif ($null -ne (Get-EntryAttributes $python)) {
            [void]$skip.Add($python)
            $Kept.Add($python)
        }
        $python = $null
    }
    $leftovers = New-Object System.Collections.Generic.List[string]
    foreach ($child in @(Get-ChildEntries $Root)) {
        if ($child.IsDir -and -not $child.IsReparse -and $child.Name -cmatch $PythonLeftoverPattern) {
            $leftovers.Add($child.Path)
            [void]$skip.Add($child.Path)
        }
    }
    $git = Get-CanonicalPath (Join-Path $Root '.git')
    if ($null -ne (Get-EntryAttributes $git)) { [void]$skip.Add($git) } else { $git = $null }
    # Inno's unins000.* (plain files directly in the root): left to Inno when
    # it runs this script (they are in use then, and Inno deletes them after
    # this script); a console run removes them with the kit.
    $innoNames = @()
    foreach ($name in $InnoFileNames) {
        $inno = Get-CanonicalPath (Join-Path $Root $name)
        if (-not (Test-IsPlainFile $inno)) { continue }
        if ($FromUninstaller) { [void]$skip.Add($inno) } else { $innoNames += $name }
    }

    $ownedFiles = New-PathSet
    $ownedDirs = New-PathSet
    $names = @(Read-UninstallManifest $Root) + @($script:ScriptName, $script:ManifestName) + $script:RootShortcutNames + $innoNames
    foreach ($rel in $names) {
        $full = Get-CanonicalPath (Join-Path $Root $rel)
        [void]$ownedFiles.Add($full)
        $parent = [IO.Path]::GetDirectoryName($full)
        while ($parent -and (Test-StrictlyInside $parent $Root)) {
            [void]$ownedDirs.Add($parent)
            $parent = [IO.Path]::GetDirectoryName($parent)
        }
    }
    $found = New-Object System.Collections.Generic.List[string]
    $caches = New-Object System.Collections.Generic.List[string]
    $scan = Get-KeptScan $Root $ownedFiles $ownedDirs $skip $found $caches $false
    $Kept.AddRange($scan.Kept)

    $kitSet = New-PathSet
    foreach ($rel in @($script:ManifestName, $script:UninstallShortcutName) + $script:RootMarkers + $innoNames) {
        [void]$kitSet.Add((Get-CanonicalPath (Join-Path $Root $rel)))
    }
    $scriptPath = Get-CanonicalPath (Join-Path $Root $script:ScriptName)
    $rootShortcuts = New-PathSet
    foreach ($rel in $script:RootShortcutNames) { [void]$rootShortcuts.Add((Get-CanonicalPath (Join-Path $Root $rel))) }
    $shortcuts = New-Object System.Collections.Generic.List[string]
    $source = New-Object System.Collections.Generic.List[string]
    $kit = New-Object System.Collections.Generic.List[string]
    $haveScript = $false
    $nowSize = [long]0
    $sourceSize = [long]0
    # Sizes only where someone reads them (Test-CountSizes): the windowed
    # deleting run has shown its sizes already, from the -DryRun before it.
    $countSizes = Test-CountSizes
    if (-not $countSizes) { $nowSize = [long]-1; $sourceSize = [long]-1 }
    foreach ($file in $found) {
        $size = [long]0
        if ($countSizes) { $size = Get-TreeSize $file }
        if ([string]::Equals($file, $scriptPath, [StringComparison]::OrdinalIgnoreCase)) {
            $haveScript = $true
            $sourceSize += $size
        } elseif ($kitSet.Contains($file)) {
            $kit.Add($file)
            if ($rootShortcuts.Contains($file)) { $nowSize += $size } else { $sourceSize += $size }
        } elseif ($rootShortcuts.Contains($file)) {
            $shortcuts.Add($file)
            $nowSize += $size
        } else {
            $source.Add($file)
            $sourceSize += $size
        }
    }
    if ($countSizes) {
        foreach ($dir in @($venvs) + @($caches) + @($leftovers)) { $nowSize += (Get-TreeSize $dir) }
        if ($python) { $nowSize += (Get-TreeSize $python) }
    }
    if (-not $haveScript) { $scriptPath = $null }
    return [pscustomobject]@{
        Root = $Root; Venvs = $venvs.ToArray(); Python = $python; Leftovers = $leftovers.ToArray()
        Caches = $caches.ToArray()
        Shortcuts = $shortcuts.ToArray(); Source = $source.ToArray(); Kit = $kit.ToArray()
        Script = $scriptPath; Git = $git; Size = $nowSize; SourceSize = $sourceSize
    }
}

function Test-KnownAppDataFile([string]$Rel) {
    # $Rel (relative to %APPDATA%\Scribby) matches a known pattern: same
    # folder exactly, file name -like the pattern's file part.
    $slash = $Rel.LastIndexOf('\')
    $relDir = ''
    $leaf = $Rel
    if ($slash -ge 0) { $relDir = $Rel.Substring(0, $slash); $leaf = $Rel.Substring($slash + 1) }
    foreach ($pattern in $KnownAppDataFiles) {
        $cut = $pattern.LastIndexOf('\')
        $patternDir = ''
        $patternLeaf = $pattern
        if ($cut -ge 0) { $patternDir = $pattern.Substring(0, $cut); $patternLeaf = $pattern.Substring($cut + 1) }
        if ($relDir -eq $patternDir -and $leaf -like $patternLeaf) { return $true }
    }
    return $false
}

function New-AppDataPlan($Roots, $Kept) {
    $plan = [pscustomobject]@{ Dir = $null; Base = $null; Files = @(); Dirs = @(); Size = [long]0 }
    if (-not $Roots.AppData) { return $plan }
    $dir = Get-CanonicalPath $Roots.AppData
    $attrs = Get-EntryAttributes $dir
    if ($null -eq $attrs) { return $plan }
    if (-not (Test-IsPlainDir $dir)) { $Kept.Add($dir); return $plan }
    $ownedFiles = New-PathSet
    $ownedDirs = New-PathSet
    foreach ($name in $KnownAppDataDirs) {
        $known = Get-CanonicalPath (Join-Path $dir $name)
        if (Test-IsPlainDir $known) { [void]$ownedDirs.Add($known) }
    }
    foreach ($entry in @(Get-TreeEntries $dir $true)) {
        if ($entry.IsDir -or $entry.IsReparse) { continue }
        if (Test-KnownAppDataFile ($entry.Path.Substring($dir.Length + 1))) { [void]$ownedFiles.Add($entry.Path) }
    }
    $found = New-Object System.Collections.Generic.List[string]
    $scan = Get-KeptScan $dir $ownedFiles $ownedDirs (New-PathSet) $found $null $true
    $Kept.AddRange($scan.Kept)
    $size = [long]0
    foreach ($file in $found) { $size += (Get-TreeSize $file) }
    $plan.Dir = $dir
    $plan.Base = Get-CanonicalPath $Roots.AppDataBase
    $plan.Files = $found.ToArray()
    $plan.Dirs = @($ownedDirs)
    $plan.Size = $size
    return $plan
}

function New-TempPlan([string]$TempDir, $Kept) {
    # One temporary folder (see Get-TempFolders: there may be two).
    $temp = Get-CanonicalPath $TempDir
    $scribby = Get-CanonicalPath (Join-Path $temp 'Scribby')
    $live = Get-CanonicalPath (Join-Path $scribby 'live_recordings')
    $plan = [pscustomobject]@{
        Temp = $temp; Scribby = $null; Live = $live; LiveFiles = @()
        ChunkDirs = @(); SetupLogs = @(); Size = [long]0
    }
    if ($null -ne (Get-EntryAttributes $scribby)) {
        if (-not (Test-IsPlainDir $scribby)) {
            $Kept.Add($scribby)
        } else {
            $plan.Scribby = $scribby
            $ownedFiles = New-PathSet
            $ownedDirs = New-PathSet
            if (Test-IsPlainDir $live) {
                [void]$ownedDirs.Add($live)
                foreach ($child in @(Get-ChildEntries $live)) {
                    if (-not $child.IsDir -and -not $child.IsReparse) { [void]$ownedFiles.Add($child.Path) }
                }
            }
            $found = New-Object System.Collections.Generic.List[string]
            $scan = Get-KeptScan $scribby $ownedFiles $ownedDirs (New-PathSet) $found $null $true
            $Kept.AddRange($scan.Kept)
            $plan.LiveFiles = @($found | Sort-Object)
        }
    }
    $chunks = New-Object System.Collections.Generic.List[string]
    $logs = New-Object System.Collections.Generic.List[string]
    $size = [long]0
    foreach ($child in @(Get-ChildEntries $temp)) {
        if ($child.IsDir -and $child.Name.StartsWith($LiveChunkDirPrefix, [StringComparison]::OrdinalIgnoreCase)) {
            if ($child.IsReparse) {
                $Kept.Add($child.Path)
            } elseif (Test-OwnChunkDir $child.Path) {
                $chunks.Add($child.Path)
                $size += (Get-TreeSize $child.Path)
            } else {
                $Kept.Add($child.Path + '\ (' + (Get-FileCount $child.Path) + ' files)')
            }
        } elseif (-not $child.IsDir -and -not $child.IsReparse -and
                  ($child.Name -like $SetupLogPattern -or $child.Name -like $InstallerLogPattern -or
                   $child.Name -match $SetupRequirementPattern -or
                   ($child.Name -like $UninstallLogPattern -and $child.Name -ne $LogName))) {
            # The running uninstaller's own log (-LogName) stays: it is still
            # being written, and is kept or deleted by the uninstaller.
            $logs.Add($child.Path)
            $size += $child.Length
        }
    }
    $plan.ChunkDirs = $chunks.ToArray()
    $plan.SetupLogs = $logs.ToArray()
    $plan.Size = $size
    return $plan
}

function New-ModelPlan($Roots, $Kept) {
    # Whole models--<org>--<name> folders of the table, and their .locks
    # folders. A link at the top of either is skipped and listed.
    $plan = [pscustomobject]@{ Hub = $null; Items = @(); Size = [long]0 }
    if (-not $Roots.Hub) { $Kept.Add($script:ModelsNotTouched); return $plan }
    $hub = Get-CanonicalPath $Roots.Hub
    $attrs = Get-EntryAttributes $hub
    if ($null -eq $attrs -or ($attrs -band [IO.FileAttributes]::Directory) -eq 0) { return $plan }
    $locks = Get-CanonicalPath (Join-Path $hub '.locks')
    $locksUsable = Test-IsPlainDir $locks
    $items = New-Object System.Collections.Generic.List[object]
    $total = [long]0
    foreach ($repo in $ScribbyModelRepos) {
        $name = 'models--' + $repo.Replace('/', '--')
        $path = Get-CanonicalPath (Join-Path $hub $name)
        $modelPath = $null
        $size = [long]0
        if ($null -ne (Get-EntryAttributes $path)) {
            if (Test-IsPlainDir $path) { $modelPath = $path; $size = Get-TreeSize $path } else { $Kept.Add($path) }
        }
        $lock = $null
        if ($locksUsable) {
            $lockPath = Get-CanonicalPath (Join-Path $locks $name)
            if ($null -ne (Get-EntryAttributes $lockPath)) {
                if (Test-IsPlainDir $lockPath) { $lock = $lockPath } else { $Kept.Add($lockPath) }
            }
        }
        if ($modelPath -or $lock) {
            $items.Add([pscustomobject]@{ Repo = $repo; Path = $modelPath; Lock = $lock; Size = $size })
            $total += $size
        }
    }
    $plan.Hub = $hub
    $plan.Items = $items.ToArray()
    $plan.Size = $total
    return $plan
}

function New-UninstallPlan($Roots) {
    $kept = New-Object System.Collections.Generic.List[string]
    $root = Get-CanonicalPath $Roots.Program
    $git = Get-EntryAttributes (Join-Path $root '.git')
    $hasGit = ($null -ne $git)
    $gitIsFile = ($hasGit -and ($git -band [IO.FileAttributes]::Directory) -eq 0)
    $program = $null
    if (Test-IsReparsePoint $root) { $kept.Add($root) } else { $program = New-ProgramPlan $root $kept }
    $appData = New-AppDataPlan $Roots $kept
    $temps = @(foreach ($dir in @($Roots.Temps)) { New-TempPlan $dir $kept })
    $models = New-ModelPlan $Roots $kept
    $shortcuts = New-Object System.Collections.Generic.List[string]
    $pinned = $false
    foreach ($dir in @($Roots.ShortcutDirs)) {
        if (-not $dir) { continue }
        $lnk = Get-CanonicalPath (Join-Path $dir $script:OutsideShortcutName)
        $isPinDir = Test-IsTaskbarPinDir $dir
        if ($isPinDir -and (Test-PinnedOtherShortcut $dir $root)) { $pinned = $true }
        if (-not (Test-IsPlainFile $lnk)) { continue }
        if (Test-ShortcutPointsInside $lnk $root) {
            $shortcuts.Add($lnk)
            if ($isPinDir) { $pinned = $true }
        } else {
            $kept.Add($lnk)
        }
    }
    $registry = @(Remove-RegistryValues $null $Roots -ListOnly)
    $uninstallEntry = [bool](Remove-UninstallEntry $Roots -ListOnly)
    $protected = @($root, $appData.Dir, $Roots.AppData, $models.Hub, $Roots.Hub)
    $liveFiles = @()
    $tempSize = [long]0
    foreach ($temp in $temps) {
        $protected += (Join-Path $temp.Temp 'Scribby')
        $liveFiles += @($temp.LiveFiles)
        $tempSize += $temp.Size
    }
    $destination = Get-LiveDestination $Roots.Documents $Roots.UserProfile $protected
    # No destination: the Live files stay, and Move-LiveFiles reports their
    # folders as not moved (exit 4). Not "kept": Scribby created them.
    $programSize = [long]0
    if ($null -ne $program) {
        $programSize = $program.Size
        if ($programSize -lt 0) { $programSize = [long]-1 }  # not counted (Test-CountSizes)
        elseif (-not $hasGit) { $programSize += $program.SourceSize }
    }
    # Scribby's own folders: plain folders now, and Remove-OwnedEntry checks
    # at each delete that they still are. Not %APPDATA%, %TEMP%, the hub or
    # a shortcut folder: those may be junctions on purpose.
    $script:PlainBases.Clear()
    if ($null -ne $program) { [void]$script:PlainBases.Add($program.Root) }
    if ($appData.Dir) { [void]$script:PlainBases.Add($appData.Dir) }
    foreach ($temp in $temps) { if ($temp.Scribby) { [void]$script:PlainBases.Add($temp.Scribby) } }
    return [pscustomobject]@{
        Program         = $program
        Outside         = [pscustomobject]@{ AppData = $appData; Temps = $temps }
        Models          = $models
        Registry        = $registry
        UninstallEntry  = $uninstallEntry
        Shortcuts      = $shortcuts.ToArray()
        PinnedTaskbar   = $pinned
        LiveFiles       = $liveFiles
        LiveDestination = $destination
        Kept            = $kept
        HasGit          = $hasGit
        GitIsFile       = $gitIsFile
        Sizes           = [pscustomobject]@{
            Program = $programSize; AppData = $appData.Size; Temp = $tempSize; Models = $models.Size
        }
    }
}

function Format-PlanScreen($Plan) {
    # The first screen of the uninstall design, word for word. Lines with
    # nothing to show are left out.
    $lines = New-Object System.Collections.Generic.List[string]
    $lines.Add('Scribby uninstaller')
    $lines.Add('The following will be deleted:')
    if ($null -ne $Plan.Program) {
        $where = $Plan.Program.Root
        if ($Plan.Sizes.Program -ge 0) { $where += '  ' + (Format-Size $Plan.Sizes.Program) }
        if ($Plan.HasGit) {
            $lines.Add('  Python environments and caches'.PadRight(43) + $where)
            if (@($Plan.Program.Leftovers).Count -gt 0) { $lines.Add($script:LeftoversLine) }
            $lines.Add("  Scribby's source code and git history stay for now: you will be asked")
            $lines.Add('    about them separately after this.')
        } else {
            $lines.Add('  Scribby program files and Python environments  ' + $where)
            if (@($Plan.Program.Leftovers).Count -gt 0) { $lines.Add($script:LeftoversLine) }
            $lines.Add("    (Scribby's own files are removed even if you edited them.)")
        }
    }
    if ($Plan.Outside.AppData.Dir) {
        $lines.Add('  Your Scribby data: settings, terminology presets, redaction patterns,')
        $lines.Add('    summary templates, voice profiles'.PadRight(43) + '%APPDATA%\Scribby  ' + (Format-Size $Plan.Sizes.AppData))
    }
    $anyTemp = $false
    foreach ($temp in @($Plan.Outside.Temps)) {
        if ($temp.Scribby -or @($temp.ChunkDirs).Count -gt 0 -or @($temp.SetupLogs).Count -gt 0) { $anyTemp = $true }
    }
    if ($anyTemp) {
        $lines.Add('  Temporary files and setup logs'.PadRight(43) + '%TEMP%   ' + (Format-Size $Plan.Sizes.Temp))
    }
    if (@($Plan.Shortcuts).Count -gt 0) {
        $lines.Add('  Shortcuts'.PadRight(43) + (@($Plan.Shortcuts) -join ', '))
    }
    if (@($Plan.Registry).Count -gt 0) { $lines.Add('  Windows records that name the Scribby folder') }
    if ($Plan.UninstallEntry) { $lines.Add('  The Scribby entry in Settings > Apps > Installed apps') }
    $models = @($Plan.Models.Items | Where-Object { $_.Path })
    if ($models.Count -gt 0 -and -not $KeepModels) {
        $gb = ($Plan.Sizes.Models / 1GB).ToString('0.0', [Globalization.CultureInfo]::InvariantCulture)
        $lines.Add("These Scribby models will be deleted from the shared Hugging Face cache ($gb GB).")
        $lines.Add('If other tools on this computer used them, they will have to download them again.')
        foreach ($model in $models) { $lines.Add('  ' + $model.Repo + '  ' + (Format-Size $model.Size)) }
    }
    if (@($Plan.LiveFiles).Count -gt 0 -and $Plan.LiveDestination) {
        $lines.Add('Live recordings and transcripts in %TEMP%\Scribby will be moved to:')
        $lines.Add('  ' + $Plan.LiveDestination)
    }
    if (@($Plan.LiveFiles).Count -gt 0 -and -not $Plan.LiveDestination) {
        # No safe destination (user decision 2026-11-27): say so before the
        # question, with the folders, so the user can cancel and move them.
        $lines.Add('Live recordings and transcripts will not be moved: no safe folder was found for them. They are in:')
        foreach ($temp in @($Plan.Outside.Temps)) {
            if (@($temp.LiveFiles).Count -gt 0) { $lines.Add('  ' + $temp.Live) }
        }
        $lines.Add('To move them yourself first, cancel now.')
    }
    $lines.Add('Your transcripts and exports in other folders are not touched.')
    $lines.Add('Files Scribby did not create are kept and listed at the end.')
    return $lines.ToArray()
}

function Write-Machine([string]$Tag, [string]$Text) {
    # One machine line for the windowed uninstaller (-FromUninstaller only).
    # Line breaks in a value (never expected in a path) would split the line.
    if ($FromUninstaller) { Write-Host ("[$Tag] " + ($Text -replace '[\r\n]', ' ')) }
}

function Write-MachineKept([string]$Item) {
    # One kept item. The models-not-touched sentence is English text, not a
    # path: it goes as "[NOTE] models-not-touched" so the window shows its own
    # translation in the same place of the kept list.
    if ($Item -ceq $script:ModelsNotTouched) { Write-Machine 'NOTE' 'models-not-touched' }
    else { Write-Machine 'KEPT' $Item }
}

function Write-MachinePlan($Plan) {
    # The plan as "[PLAN] kind|path|bytes" lines and the kept items as
    # "[KEPT] <item>": what the confirm window lists. Same choices as
    # Format-PlanScreen (lines with nothing to show are left out).
    if ($null -ne $Plan.Program) { Write-Machine 'PLAN' "program|$($Plan.Program.Root)|$($Plan.Sizes.Program)" }
    if ($Plan.Outside.AppData.Dir) { Write-Machine 'PLAN' "data|$($Plan.Outside.AppData.Dir)|$($Plan.Sizes.AppData)" }
    $tempPath = $null
    foreach ($temp in @($Plan.Outside.Temps)) {
        if ($temp.Scribby -or @($temp.ChunkDirs).Count -gt 0 -or @($temp.SetupLogs).Count -gt 0) {
            if (-not $tempPath) { $tempPath = $temp.Temp }
        }
    }
    if ($tempPath) { Write-Machine 'PLAN' "temp|$tempPath|$($Plan.Sizes.Temp)" }
    foreach ($lnk in @($Plan.Shortcuts)) { Write-Machine 'PLAN' "shortcuts|$lnk|0" }
    if (@($Plan.Registry).Count -gt 0) { Write-Machine 'PLAN' 'records||0' }
    if ($Plan.UninstallEntry) { Write-Machine 'PLAN' 'entry||0' }
    if (@($Plan.Models.Items | Where-Object { $_.Path }).Count -gt 0) {
        Write-Machine 'PLAN' "models|$($Plan.Models.Hub)|$($Plan.Sizes.Models)"
    }
    $liveCount = @($Plan.LiveFiles).Count
    if ($liveCount -gt 0 -and $Plan.LiveDestination) {
        Write-Machine 'PLAN' "live|$($Plan.LiveDestination)|$liveCount"
    } elseif ($liveCount -gt 0) {
        # No safe destination: they stay where they are (a partial result).
        Write-Machine 'PLAN' "live||$liveCount"
        foreach ($temp in @($Plan.Outside.Temps)) {
            if (@($temp.LiveFiles).Count -gt 0) { Write-Machine 'PLAN' "live-stranded|$($temp.Live)|$(@($temp.LiveFiles).Count)" }
        }
    }
    $seen = New-PathSet
    foreach ($item in @($Plan.Kept)) { if ($seen.Add($item)) { Write-MachineKept $item } }
}

function Test-PlanPinned($Plan) {
    # Read without StrictMode errors: a partial plan may lack the field.
    return ($null -ne $Plan -and $Plan.PSObject.Properties['PinnedTaskbar'] -and $Plan.PinnedTaskbar)
}

function Write-MachineResult($Plan, $Live) {
    # After a run: what was moved, what could not go, what was left on purpose.
    # Live folders without a safe destination are [STRANDED], not [FAILED]:
    # a retry cannot help them (the window says what to do instead).
    $moved = @($Live.Moved)
    if ($moved.Count -gt 0) { Write-Machine 'MOVED' "$($moved.Count)|$($Plan.LiveDestination)" }
    $failed = @(Get-CollapsedPaths (@($script:CouldNotDelete) + @($Live.NotMoved)))
    foreach ($path in $failed) { Write-Machine 'FAILED' $path }
    foreach ($path in @($Live.Stranded)) { Write-Machine 'STRANDED' $path }
    # Same filter as the [PLAN] models line: lock entries alone are no models.
    if ($KeepModels -and @($Plan.Models.Items | Where-Object { $_.Path }).Count -gt 0) {
        Write-Machine 'LEFT' "models|$($Plan.Models.Hub)|$($Plan.Sizes.Models)"
    }
    # A taskbar pin outlives its .lnk (finding 24): the done window asks the
    # user to unpin it.
    if (Test-PlanPinned $Plan) { Write-Machine 'LEFT' 'pin||0' }
    # What was kept because Scribby did not create it: the same list as the
    # console summary (Format-Summary), so the done window can show it and the
    # uninstaller keeps its log (T16 finding 22).
    $seen = New-PathSet
    foreach ($item in @($Plan.Kept) + @($script:SkippedLinks)) { if ($seen.Add($item)) { Write-MachineKept $item } }
}

function Test-IsElevated {
    # An elevated token (Run as administrator): the windowed uninstaller
    # refuses it, as the installer does (it could reach another profile).
    # Fail-closed: if the token cannot be read, treat it as elevated (refuse).
    try {
        $principal = New-Object Security.Principal.WindowsPrincipal ([Security.Principal.WindowsIdentity]::GetCurrent())
        return [bool]$principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    } catch {
        return $true
    }
}

function Read-Answer([string]$Prompt) {
    # $true only for "yes" (trimmed, any case). No input at all is not yes.
    Write-Host ($Prompt + ' ') -NoNewline
    $line = [Console]::In.ReadLine()
    if ([Console]::IsInputRedirected) { Write-Host '' }
    if ($null -eq $line) { return $false }
    return ($line.Trim() -eq 'yes')
}

# ---------------------------------------------------------------------------
# Doing it (every delete goes through Remove-OwnedEntry / Remove-OwnedTree)
# ---------------------------------------------------------------------------

function Move-LiveFiles($Plan) {
    # Plain files of %TEMP%\Scribby\live_recordings go to the destination,
    # never overwriting ("name (2).ext"). The first failure stops the move;
    # %TEMP%\Scribby is then left alone in this run.
    # No safe destination: nothing is moved, and the folders that still hold
    # Live files are "Stranded" (a partial result, exit 4; not "could not
    # delete": nothing is in use, and they are named on their own line).
    $moved = New-Object System.Collections.Generic.List[string]
    $failed = New-Object System.Collections.Generic.List[string]
    $stranded = New-Object System.Collections.Generic.List[string]
    $destination = $Plan.LiveDestination
    $files = @($Plan.LiveFiles)
    if ($files.Count -gt 0 -and -not $destination) {
        foreach ($temp in @($Plan.Outside.Temps)) {
            if (@($temp.LiveFiles).Count -gt 0) { $stranded.Add($temp.Live) }
        }
        $script:LiveMoveFailed = $true
    }
    if ($files.Count -gt 0 -and $destination) {
        if ($DryRun) { throw 'Move-LiveFiles must never run in -DryRun' }
        $script:DeletionStarted = $true
        try {
            # Checked again: a junction may have been put there since the plan.
            if (-not (Test-MoveDestinationUsable $destination)) { throw 'destination not usable' }
            [void][IO.Directory]::CreateDirectory((ConvertTo-LongPath $destination))
        } catch {
            foreach ($temp in @($Plan.Outside.Temps)) {
                if (@($temp.LiveFiles).Count -gt 0) { $failed.Add($temp.Live) }
            }
        }
        if ($failed.Count -eq 0) {
            foreach ($source in $files) {
                # Checked again at move time: %TEMP%\Scribby or live_recordings
                # may have been swapped for a junction while the question waited,
                # and so may the destination.
                $owner = @($Plan.Outside.Temps | Where-Object { $_.Scribby -and (Test-StrictlyInside $source $_.Scribby) })
                if ($owner.Count -eq 0 -or (Test-LinkOnTheWay $source $owner[0].Temp $false $true) -or
                    -not (Test-MoveDestinationUsable $destination)) {
                    $failed.Add($source)
                    break
                }
                try {
                    $target =Get-CanonicalPath (Join-Path $destination (Get-FreeName $destination ([IO.Path]::GetFileName($source))))
                    [IO.File]::Move((ConvertTo-LongPath $source), (ConvertTo-LongPath $target))
                    $moved.Add($target)
                } catch {
                    $failed.Add($source)
                    break
                }
            }
        }
    }
    # A failed move is its own summary line ("could not be moved", with the
    # folders that still hold Live files), not "Could not delete": the cause
    # (in use, access denied, a link at the destination) is not known here.
    $notMoved = New-Object System.Collections.Generic.List[string]
    if ($failed.Count -gt 0) {
        $script:LiveMoveFailed = $true
        foreach ($temp in @($Plan.Outside.Temps)) {
            $left = @($temp.LiveFiles | Where-Object { [IO.File]::Exists((ConvertTo-LongPath $_)) })
            if ($left.Count -gt 0) { $notMoved.Add($temp.Live) }
        }
    }
    return [pscustomobject]@{
        Moved = $moved.ToArray(); Failed = $failed.ToArray(); Stranded = $stranded.ToArray(); NotMoved = $notMoved.ToArray()
    }
}

function Remove-OutsideItems($Plan, $Live) {
    $appData = $Plan.Outside.AppData
    if ($appData.Dir) {
        foreach ($file in @($appData.Files)) { [void](Remove-OwnedEntry $file $appData.Dir) }
        foreach ($dir in @($appData.Dirs)) {
            if ((Test-IsPlainDir $dir) -and (Test-DirIsEmpty $dir)) { [void](Remove-OwnedEntry $dir $appData.Dir) }
        }
        if ((Test-IsPlainDir $appData.Dir) -and (Test-DirIsEmpty $appData.Dir)) {
            [void](Remove-OwnedEntry $appData.Dir $appData.Base)
        }
    }
    foreach ($temp in @($Plan.Outside.Temps)) {
        if ($temp.Scribby -and @($Live.Failed).Count -eq 0 -and @($Live.Stranded).Count -eq 0) {
            if ((Test-IsPlainDir $temp.Live) -and (Test-DirIsEmpty $temp.Live)) { [void](Remove-OwnedEntry $temp.Live $temp.Scribby) }
            if ((Test-IsPlainDir $temp.Scribby) -and (Test-DirIsEmpty $temp.Scribby)) { [void](Remove-OwnedEntry $temp.Scribby $temp.Temp) }
        }
        foreach ($dir in @($temp.ChunkDirs)) {
            # Checked again: the folder may have changed since the plan.
            if (Test-OwnChunkDir $dir) { [void](Remove-OwnedTree $dir $temp.Temp) } else { $Plan.Kept.Add($dir) }
        }
        foreach ($log in @($temp.SetupLogs)) { [void](Remove-OwnedEntry $log $temp.Temp) }
    }
    foreach ($lnk in @($Plan.Shortcuts)) { [void](Remove-OwnedEntry $lnk ([IO.Path]::GetDirectoryName($lnk))) }
}

function Remove-ScribbyModels($Plan) {
    $hub = $Plan.Models.Hub
    foreach ($item in @($Plan.Models.Items)) {
        if ($item.Path) { [void](Remove-OwnedTree $item.Path $hub) }
        if ($item.Lock) { [void](Remove-OwnedTree $item.Lock $hub) }
    }
}

function Remove-RegistryValues($Plan, $Roots, [switch]$ListOnly) {
    # One of the two places that touch Windows records (the other is
    # Remove-UninstallEntry). Returns {Key; Name} of the values that name the
    # Scribby venvs or python\; deletes them unless -ListOnly.
    # Test mode works on the RegistryValuesJson file instead
    # ({"<key>": ["name", ...]}; the "UninstallKey" field belongs to
    # Remove-UninstallEntry and is passed through) and returns before the
    # registry code. A file that cannot be written counts as values that
    # could not be deleted, as DeleteValue failing does below.
    $found = New-Object System.Collections.Generic.List[object]
    if ($Roots.TestMode) {
        $path = $Roots.RegistryJson
        if (-not $path -or -not [IO.File]::Exists($path)) { return $found.ToArray() }
        $data = [IO.File]::ReadAllText($path) | ConvertFrom-Json
        $out = [ordered]@{}
        foreach ($property in @($data.PSObject.Properties)) {
            if ($property.Name -eq 'UninstallKey') { $out[$property.Name] = $property.Value; continue }
            $names = @(@($property.Value) | Where-Object { $null -ne $_ } | ForEach-Object { [string]$_ })
            $picked = @(Select-ScribbyRegistryValues $names $Roots.Program)
            foreach ($name in $picked) { $found.Add([pscustomobject]@{ Key = $property.Name; Name = $name }) }
            $out[$property.Name] = [object[]]@($names | Where-Object { $picked -notcontains $_ })
        }
        if (-not $ListOnly -and $found.Count -gt 0) {
            if ($DryRun) { throw 'Remove-RegistryValues must never change anything in -DryRun' }
            $script:DeletionStarted = $true
            try {
                [IO.File]::WriteAllText($path, (ConvertTo-Json -InputObject $out -Depth 4 -Compress))
            } catch {
                foreach ($item in $found) { $script:CouldNotDelete.Add("HKCU\$($item.Key)\$($item.Name)") }
            }
        }
        return $found.ToArray()
    }
    $subKeys = @(
        'Software\Classes\Local Settings\Software\Microsoft\Windows\Shell\MuiCache'
        'Software\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Compatibility Assistant\Store'
    )
    foreach ($subKey in $subKeys) {
        $key = $null
        try {
            $key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey($subKey, (-not $ListOnly))
            if ($null -eq $key) { continue }
            foreach ($name in @(Select-ScribbyRegistryValues @($key.GetValueNames()) $Roots.Program)) {
                $found.Add([pscustomobject]@{ Key = $subKey; Name = $name })
                if ($ListOnly) { continue }
                if ($DryRun) { throw 'Remove-RegistryValues must never change anything in -DryRun' }
                $script:DeletionStarted = $true
                # Exact value name (DeleteValue takes no wildcards).
                try { $key.DeleteValue($name, $false) } catch { $script:CouldNotDelete.Add("HKCU\$subKey\$name") }
            }
        } catch {
            if (-not $ListOnly) { $script:CouldNotDelete.Add("HKCU\$subKey") }
        } finally {
            if ($null -ne $key) { $key.Close() }
        }
    }
    return $found.ToArray()
}

function Remove-UninstallEntry($Roots, [switch]$ListOnly) {
    # The installer's Installed apps entry (HKCU\$UninstallEntryKey). $true
    # when its InstallLocation is this folder. Without -ListOnly, called last:
    # the whole key is deleted when nothing is left for a second run, or when
    # this script is gone anyway (the entry must never outlive the
    # uninstaller its UninstallString starts, e.g. when only the empty folder
    # could not be removed). InstallLocation is read again right here, just
    # before the delete. Test mode works on the "UninstallKey" field of the
    # RegistryValuesJson file and returns before the registry code.
    $drop = $false
    if (-not $ListOnly) {
        $self = Join-Path $Roots.Program $script:ScriptName
        $drop = (-not (Test-RetryNeeded)) -or -not [IO.File]::Exists($self)
    }
    if ($Roots.TestMode) {
        $path = $Roots.RegistryJson
        if (-not $path -or -not [IO.File]::Exists($path)) { return $false }
        $data = [IO.File]::ReadAllText($path) | ConvertFrom-Json
        $field = $data.PSObject.Properties['UninstallKey']
        if ($null -eq $field) { return $false }
        $location = $null
        if ($field.Value -is [Management.Automation.PSCustomObject] -and $field.Value.PSObject.Properties['InstallLocation']) {
            $location = $field.Value.InstallLocation
        }
        if (-not (Test-OwnUninstallEntry $location $Roots.Program)) { return $false }
        if ($drop) {
            if ($DryRun) { throw 'Remove-UninstallEntry must never change anything in -DryRun' }
            $script:DeletionStarted = $true
            $out = [ordered]@{}
            foreach ($property in @($data.PSObject.Properties)) {
                if ($property.Name -ne 'UninstallKey') { $out[$property.Name] = $property.Value }
            }
            try {
                [IO.File]::WriteAllText($path, (ConvertTo-Json -InputObject $out -Depth 4 -Compress))
            } catch {
                $script:CouldNotDelete.Add("HKCU\$UninstallEntryKey")
            }
        }
        return $true
    }
    $entry = $null
    $own = $false
    try {
        $entry = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey($UninstallEntryKey, $false)
        $own = ($null -ne $entry -and (Test-OwnUninstallEntry $entry.GetValue('InstallLocation') $Roots.Program))
    } catch {
        $own = $false
    } finally {
        if ($null -ne $entry) { $entry.Close() }
    }
    if ($own -and $drop) {
        if ($DryRun) { throw 'Remove-UninstallEntry must never change anything in -DryRun' }
        $script:DeletionStarted = $true
        # Exactly this key; DeleteSubKey refuses one with subkeys (the
        # installer never writes any).
        try {
            [Microsoft.Win32.Registry]::CurrentUser.DeleteSubKey($UninstallEntryKey, $false)
        } catch {
            $script:CouldNotDelete.Add("HKCU\$UninstallEntryKey")
        }
    }
    return $own
}

function Remove-MarkedTree([string]$Dir, [string]$MarkerName, [string]$Root) {
    # Like Remove-OwnedTree, but the marker file that makes $Dir Scribby's
    # (pyvenv.cfg of a venv, the installer's marker in python\) goes last: a
    # folder that could not be deleted completely is still recognised as
    # Scribby's by a second run.
    if (Test-IsReparsePoint $Dir) { $script:SkippedLinks.Add($Dir); return }
    $marker = Get-CanonicalPath (Join-Path $Dir $MarkerName)
    try {
        $entries = @(Get-TreeEntries $Dir)
    } catch {
        $script:CouldNotDelete.Add($Dir)
        return
    }
    $ok = $true
    foreach ($entry in $entries) {
        if ([string]::Equals($entry.Path, $marker, [StringComparison]::OrdinalIgnoreCase)) { continue }
        if (-not (Remove-OwnedEntry $entry.Path $Root)) { $ok = $false }
    }
    if (-not $ok) { $script:CouldNotDelete.Add($Dir); return }
    if (Remove-OwnedEntry $marker $Root) { [void](Remove-OwnedEntry $Dir $Root) }
}

function Remove-EmptyDirs([string]$Root) {
    # Empty real folders below $Root, deepest first. <root>\python is never
    # entered nor removed here: the installer's own one goes whole through
    # Remove-MarkedTree, and any other python\ is kept untouched.
    $noTouch = New-PathSet
    [void]$noTouch.Add((Get-CanonicalPath (Join-Path $Root $PythonDirName)))
    Remove-EmptyDirsBelow $Root $Root $noTouch
}

function Remove-EmptyDirsBelow([string]$Dir, [string]$Root, $NoTouch) {
    # Walks real folders only (no link is entered); a folder that cannot be
    # listed is left as it is.
    try { $children = @(Get-ChildEntries $Dir) } catch { return }
    foreach ($child in $children) {
        if (-not $child.IsDir -or $child.IsReparse -or $NoTouch.Contains($child.Path)) { continue }
        Remove-EmptyDirsBelow $child.Path $Root $NoTouch
        if ((Test-IsPlainDir $child.Path) -and (Test-DirIsEmpty $child.Path)) {
            [void](Remove-OwnedEntry $child.Path $Root)
        }
    }
}

function Get-ProgramEntryCount($Plan, [bool]$IncludeSource) {
    # How many entries Remove-ProgramFilesNow hands to Remove-OwnedEntry, near
    # enough for a progress bar: the venvs, python\, leftovers and caches
    # (everything below them, and they themselves) and the source files.
    # 0 (no progress lines) without the C# walker: the PowerShell walk would
    # take as long as a second deleting pass.
    $program = $Plan.Program
    if ($null -eq $program -or -not (Test-NativeHelpers)) { return [long]0 }
    $total = [long]0
    foreach ($dir in @($program.Venvs) + @($program.Python) + @($program.Leftovers) + @($program.Caches)) {
        if (-not $dir -or -not (Test-IsPlainDir $dir)) { continue }
        try {
            $total += $script:TreeWalk::List((Get-CanonicalPath $dir), $true).Length + 1
        } catch {
            $total += 1
        }
    }
    if (-not $Plan.HasGit -or $IncludeSource) { $total += @($program.Source).Count }
    return $total
}

function Remove-ProgramFiles($Plan, [bool]$IncludeSource) {
    # Remove-ProgramFilesNow with "[PROGRESS] program <percent>" lines.
    Start-DeleteProgress 'program' (Get-ProgramEntryCount $Plan $IncludeSource)
    try {
        Remove-ProgramFilesNow $Plan $IncludeSource
    } finally {
        Stop-DeleteProgress
    }
}

function Remove-ProgramFilesNow($Plan, [bool]$IncludeSource) {
    # Step 1: venvs, then the installer's python\ (their base interpreter),
    # caches, the drag-and-drop shortcut. Without git (or
    # with the source included): manifest files and .git, empty folders,
    # then, only if nothing failed so far, the kit a second run needs
    # (markers, manifest, the Uninstall shortcut), this script last, and the
    # folder itself if it is empty. When something failed, the kit stays so
    # "run the uninstaller again" works.
    $program = $Plan.Program
    if ($null -eq $program) { return }
    $root = $program.Root
    foreach ($venv in @($program.Venvs)) {
        if (Test-IsPlainFile (Join-Path $venv 'pyvenv.cfg')) { Remove-MarkedTree $venv 'pyvenv.cfg' $root }
    }
    # Checked again: python\ may have changed since the plan.
    if ($program.Python -and (Test-OwnPythonDir $program.Python)) {
        Remove-MarkedTree $program.Python $PythonMarkerName $root
    } elseif ($program.Python -and $null -ne (Get-EntryAttributes $program.Python)) {
        $Plan.Kept.Add($program.Python)
    }
    foreach ($dir in @($program.Leftovers)) {
        # Checked again: still a real folder (Remove-OwnedTree would delete a file).
        if (Test-IsPlainDir $dir) { [void](Remove-OwnedTree $dir $root) }
        elseif ($null -ne (Get-EntryAttributes $dir)) { $Plan.Kept.Add($dir) }
    }
    foreach ($cache in @($program.Caches)) { [void](Remove-OwnedTree $cache $root) }
    foreach ($lnk in @($program.Shortcuts)) { [void](Remove-OwnedEntry $lnk $root) }
    $uninstallLnk = @($program.Kit | Where-Object { [IO.Path]::GetFileName($_) -eq $script:UninstallShortcutName })
    if ($Plan.HasGit -and -not $IncludeSource) {
        if (-not (Test-RetryNeeded)) { foreach ($lnk in $uninstallLnk) { [void](Remove-OwnedEntry $lnk $root) } }
        return
    }
    foreach ($file in @($program.Source)) { [void](Remove-OwnedEntry $file $root) }
    if ($program.Git) {
        $attrs = Get-EntryAttributes $program.Git
        if ($null -ne $attrs) {
            if (($attrs -band [IO.FileAttributes]::Directory) -ne 0) {
                [void](Remove-OwnedTree $program.Git $root)
            } else {
                # A worktree/submodule .git file: only the file; gitdir: is never read.
                [void](Remove-OwnedEntry $program.Git $root)
            }
        }
    }
    Remove-EmptyDirs $root
    if (Test-RetryNeeded) { return }
    foreach ($file in @($program.Kit)) { [void](Remove-OwnedEntry $file $root) }
    Remove-EmptyDirs $root
    if ($program.Script) { [void](Remove-OwnedEntry $program.Script $root) }
    if ((Test-IsPlainDir $root) -and (Test-DirIsEmpty $root)) {
        [void](Remove-OwnedEntry $root ([IO.Path]::GetDirectoryName($root)))
    }
}

function Get-GitAnswer {
    # -Yes never answers this question; -GitAnswer exists in test mode only.
    if ($env:SCRIBBY_UNINSTALL_TEST -eq '1' -and $GitAnswer) { return ($GitAnswer -eq 'yes') }
    # No console to ask in (and an installed copy has no git): keep the source.
    if ($Yes -or $FromUninstaller) { return $false }
    Write-Host "This folder is a git checkout. Delete Scribby's source code and git history too?"
    Write-Host 'Uncommitted changes, unpushed commits, stashes and local branches will be lost for good.'
    Write-Host 'Files that are not part of Scribby stay either way.'
    return (Read-Answer 'Type yes to delete them, anything else to keep them [default: keep]:')
}

function Get-CollapsedPaths($Paths) {
    # Unique paths; one inside another listed path is dropped (a folder that
    # could not go because a file in it could not go is the useful line).
    $seen = New-PathSet
    $unique = New-Object System.Collections.Generic.List[string]
    foreach ($path in @($Paths)) { if ($seen.Add($path)) { $unique.Add($path) } }
    $result = New-Object System.Collections.Generic.List[string]
    foreach ($path in @($unique | Sort-Object { $_.Length })) {
        $inner = $false
        foreach ($outer in $result) {
            if ($path.StartsWith($outer.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase)) { $inner = $true; break }
        }
        if (-not $inner) { $result.Add($path) }
    }
    return $result.ToArray()
}

function Format-Summary($State) {
    # The summary of the uninstall design, word for word. Lines with nothing
    # to show are left out.
    $plan = $State.Plan
    # A partial result (exit 4, user decision 2026-11-27) never starts with
    # "has been removed"; the exit-0 lines are unchanged.
    $lines = New-Object System.Collections.Generic.List[string]
    $first = 'Scribby has been removed.'
    if (Test-RetryNeeded) { $first = 'Scribby was only partly removed.' }
    elseif ($State.SourceKept) { $first = 'Scribby has been uninstalled.' }
    if ($State.SourceKept) { $first += " Its source code and git history were kept in $($State.Root)." }
    $lines.Add($first)
    $moved = @($State.Live.Moved)
    if ($moved.Count -gt 0) {
        $lines.Add("Moved $($moved.Count) Live files to $($plan.LiveDestination)")
        if (@($State.Live.Failed).Count -gt 0) {
            foreach ($path in $moved) { $lines.Add('  ' + [IO.Path]::GetFileName($path)) }
        }
    }
    $notMoved = @($State.Live.NotMoved)
    if ($notMoved.Count -gt 0) {
        $lead = 'Live recordings and transcripts could not be moved.'
        if ($moved.Count -gt 0) { $lead = 'The other Live recordings and transcripts could not be moved.' }
        $lines.Add($lead + ' They are still in ' + ($notMoved -join ', '))
        $lines.Add('Move them yourself, then run the uninstaller again.')
    }
    $stranded = @($State.Live.Stranded)
    if ($stranded.Count -gt 0) {
        $lines.Add('Live recordings and transcripts were not moved: no safe folder was found for them. They are still in ' +
                   ($stranded -join ', '))
        $lines.Add('Move them yourself, then run the uninstaller again.')
    }
    $lines.Add('Left on purpose:')
    $lines.Add('  Your Hugging Face login (HF_TOKEN or the token file). Revoke it at https://huggingface.co/settings/tokens if you no longer need it.')
    # Read without StrictMode errors: a partial plan may lack Program.
    $program = $null
    if ($plan.PSObject.Properties['Program']) { $program = $plan.Program }
    if ($null -ne $program -and $program.PSObject.Properties['Python'] -and $program.Python) {
        # The installer's private Python was Scribby's own and is gone.
        $lines.Add("  pip's download cache and the NVIDIA driver's cache: shared with other programs.")
    } else {
        $lines.Add("  Python 3.12, pip's download cache and the NVIDIA driver's cache: shared with other programs.")
    }
    $lines.Add('  Windows microphone permission for Python (Settings > Privacy > Microphone).')
    if (Test-PlanPinned $plan) {
        $lines.Add('  The Scribby icon pinned to the taskbar: right-click it and choose Unpin from taskbar.')
    }
    $kept = New-Object System.Collections.Generic.List[string]
    $seen = New-PathSet
    foreach ($item in @($plan.Kept) + @($script:SkippedLinks)) { if ($seen.Add($item)) { $kept.Add($item) } }
    if ($kept.Count -gt 0) {
        $lines.Add("Not deleted (Scribby couldn't confirm it created them):")
        foreach ($item in $kept) { $lines.Add('  ' + $item) }
    }
    if ($State.GitFileRemoved) {
        $lines.Add('This was a git worktree: run "git worktree prune" in the main repository.')
    }
    $failed = @(Get-CollapsedPaths $script:CouldNotDelete)
    if ($failed.Count -gt 0) {
        $lines.Add('Could not delete (in use or access denied): ' + ($failed -join ', ') +
                   ' Close the program using it and run the uninstaller again.')
    }
    return $lines.ToArray()
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

function Test-RetryNeeded {
    # Something was left that a second run could finish.
    return ($script:CouldNotDelete.Count -gt 0 -or $script:LiveMoveFailed)
}

function Write-Refusal([string]$Reason) {
    # Write-Host, not Write-Output: a function's output is its return value.
    Write-Host "Refusing to uninstall: $Reason"
}

function Invoke-Uninstall {
    if ($script:ArgumentError) {
        Write-Refusal $script:ArgumentError
        return 3
    }
    # Leave the program folder first, so this process does not hold it open.
    $tempDir = ConvertTo-EnvRoot $env:TEMP
    if ($env:SCRIBBY_UNINSTALL_TEST -eq '1') { $tempDir = @(Split-PathList $TempRoot) | Select-Object -First 1 }
    if (-not $tempDir -or -not (Test-IsAbsolutePath $tempDir) -or -not [IO.Directory]::Exists($tempDir)) {
        Write-Refusal 'the temporary folder is missing'
        return 3
    }
    Set-Location -LiteralPath $tempDir
    [Environment]::CurrentDirectory = $tempDir

    if ($script:BoundHidden.Count -gt 0 -and $env:SCRIBBY_UNINSTALL_TEST -ne '1') {
        Write-Refusal 'test-only parameters were given outside test mode'
        return 3
    }
    if ($GitAnswer -and @('yes', 'no') -notcontains $GitAnswer) {
        Write-Refusal '-GitAnswer must be yes or no'
        return 3
    }
    if ($null -ne $LogName -and -not $FromUninstaller) {
        Write-Refusal '-LogName is accepted only together with -FromUninstaller'
        return 3
    }
    if ($null -ne $LogName -and $LogName -cnotmatch $UninstallLogNamePattern) {
        Write-Refusal '-LogName must be a scribby-uninstall-<date>-<time>.log file name'
        return 3
    }
    if ($FromUninstaller -and (Test-IsElevated)) {
        Write-Refusal 'the uninstaller runs as administrator; run it as a normal user'
        return 3
    }
    $roots = Get-UninstallRoots
    $reason = Test-UninstallSandbox $roots
    if ($reason) { Write-Refusal $reason; return 3 }
    foreach ($name in @('AppDataBase', 'Temp', 'UserProfile')) {
        $value = $roots.$name
        if (-not $value -or -not (Test-IsAbsolutePath $value)) {
            Write-Refusal "the $name folder is not an absolute path"
            return 3
        }
    }
    $reason = Test-ProgramRoot $roots
    if ($reason) { Write-Refusal $reason; return 3 }
    try {
        $null = @(Read-UninstallManifest $roots.Program)
    } catch {
        Write-Refusal $_.Exception.Message
        return 3
    }

    $running = @(Get-ScribbyProcesses $roots.Program)
    if ($running.Count -gt 0) {
        Write-Host "Scribby is still running (process $($running[0].Name), PID $($running[0].ProcessId))."
        Write-Host 'Close Scribby and run the uninstaller again. Nothing was deleted.'
        return 2
    }

    $plan = New-UninstallPlan $roots
    foreach ($line in @(Format-PlanScreen $plan)) { Write-Host $line }
    if ($DryRun) {
        Write-MachinePlan $plan
        return 0
    }
    # -FromUninstaller: the window has already asked.
    if (-not $Yes -and -not $FromUninstaller -and -not (Read-Answer 'Type yes to delete, anything else to cancel:')) {
        Write-Host 'Cancelled. Nothing was deleted.'
        return 1
    }

    # The order of the uninstall design: Live files first (so nothing of
    # them is lost), then everything outside the program folder, then the
    # program folder itself, the git question, and the summary. The
    # Installed apps entry goes last of all: it must stay while a second run
    # is needed and possible (Remove-UninstallEntry). The [STAGE] lines
    # drive the uninstaller's progress window.
    if (@($plan.LiveFiles).Count -gt 0) { Write-Machine 'STAGE' 'live' }
    $live = Move-LiveFiles $plan
    Write-Machine 'STAGE' 'data'
    Remove-OutsideItems $plan $live
    if (-not $KeepModels) {
        if (@($plan.Models.Items).Count -gt 0) { Write-Machine 'STAGE' 'models' }
        Remove-ScribbyModels $plan
    }
    Write-Machine 'STAGE' 'program'
    $null = @(Remove-RegistryValues $plan $roots)
    Remove-ProgramFiles $plan $false
    $sourceKept = $false
    $gitFileRemoved = $false
    if ($plan.HasGit -and $null -ne $plan.Program) {
        if (Get-GitAnswer) {
            Remove-ProgramFiles $plan $true
            $gitFileRemoved = ($plan.GitIsFile -and $null -eq (Get-EntryAttributes $plan.Program.Git))
        } else {
            $sourceKept = $true
        }
    }
    Write-Machine 'STAGE' 'entries'
    $null = Remove-UninstallEntry $roots
    Write-MachineResult $plan $live
    $state = [pscustomobject]@{
        Plan           = $plan
        Root           = (Get-CanonicalPath $roots.Program)
        Live           = $live
        SourceKept     = $sourceKept
        GitFileRemoved = $gitFileRemoved
    }
    foreach ($line in @(Format-Summary $state)) { Write-Host $line }
    if (Test-RetryNeeded) { return 4 }
    return 0
}

function Write-UnexpectedError([string]$Message) {
    # Exit 3 while nothing was deleted yet, 4 once deleting has begun:
    # an error must never look like "cancelled" (1).
    $text = ($Message -replace '\s+', ' ').Trim()
    if ($script:DeletionStarted) {
        Write-Host "Uninstall stopped by an unexpected error: $text Some items may already be deleted; run the uninstaller again."
        return 4
    }
    Write-Refusal "unexpected error: $text Nothing was deleted."
    return 3
}

function Wait-BeforeClose {
    # A window opened by double-click closes as soon as the script ends, so
    # every message (summary, cancel, refusal, error) waits for Enter. Not with
    # -Yes or redirected input (automation), and not for -DryRun (run from a
    # terminal; it never had this pause). Only waits: it changes nothing.
    try {
        if ($DryRun -or $Yes -or $FromUninstaller -or [Console]::IsInputRedirected) { return }
        Write-Host 'Press Enter to close.'
        $null = [Console]::In.ReadLine()
    } catch { }
}

function Get-UninstallExitCode {
    try {
        $out = @(Invoke-Uninstall)
    } catch {
        return (Write-UnexpectedError $_.Exception.Message)
    }
    if ($out.Count -ne 1 -or $out[0] -isnot [int]) {
        return (Write-UnexpectedError 'internal error: the uninstaller produced unexpected output.')
    }
    return $out[0]
}

function Invoke-UninstallSafely {
    # -FromUninstaller: Inno's ExecAndLogOutput decodes this process's output
    # as UTF-8, but Windows PowerShell writes redirected output in the console
    # code page (OEM, e.g. 866), so Cyrillic paths in the machine lines arrived
    # garbled (setup.ps1 ENC-1). UTF-8 without BOM for the uninstaller only; a
    # console run keeps its code page.
    $savedEncoding = $null
    if ($FromUninstaller) {
        try {
            $savedEncoding = [Console]::OutputEncoding
            [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
        } catch { $savedEncoding = $null }
    }
    try {
        $code = Get-UninstallExitCode
        Write-Machine 'RESULT' ([string]$code)
        Wait-BeforeClose
    } finally {
        if ($null -ne $savedEncoding) {
            try { [Console]::OutputEncoding = $savedEncoding } catch { }
        }
    }
    return $code
}

if ($MyInvocation.InvocationName -ne '.') { exit (Invoke-UninstallSafely) }
