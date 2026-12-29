; Scribby installer -- Inno Setup 6 script (built with Inno Setup 6.7.4).
;
; Build ONLY through installer\build.ps1: it stages exactly the files of
; uninstall-manifest.txt and passes the defines below. Never run the built
; ScribbySetup-*.exe in the developer's own Windows account (installer plan,
; global constraints): it would redirect Scribby.lnk to the installed copy.
;
; Inno is a thin shell here: pages, the verified Python download, running the
; PowerShell scripts, one HKCU key. The checkable logic lives in
; installer\installer-helper.ps1 (extracted to {tmp}) and setup.ps1.
; Shortcuts: only "setup.ps1 -CreateShortcut". Removal: only uninstall.ps1;
; unins000.exe adds the windows around it (the windowed uninstall design).

#ifndef AppVersion
  #error AppVersion is not defined. Build with installer\build.ps1 (ISCC /DAppVersion=x.y.z from scribby_version.py).
#endif
#ifndef MinDriverMajor
  #error MinDriverMajor is not defined. Build with installer\build.ps1 (ISCC /DMinDriverMajor=<$MinDriverMajor of setup.ps1>).
#endif
#ifndef StageDir
  #error StageDir is not defined. Build with installer\build.ps1 (ISCC /DStageDir=<staged release files>).
#endif
#ifndef LangDir
  #error LangDir is not defined. Build with installer\build.ps1 (ISCC /DLangDir=<folder with the installer\lang files>).
#endif

; The private Python (installer plan, global constraints).
#define PyVersion "3.12.16"
#define PyUrl "https://github.com/astral-sh/python-build-standalone/releases/download/20261124/cpython-3.12.16%2B20261124-x86_64-pc-windows-msvc-install_only_stripped.tar.gz"
#define PySha256 "96694b50dcfde13d56e40346ddaa552a9cd650290e9b933cecf83c1d82226960"
; Size 22388338 bytes (informational; the SHA256 check covers it).

; Preflight thresholds; NoNvidiaPolicy decided by task 7 (no NVIDIA = warning).
#define NoNvidiaPolicy "warn"
#define MinFreeGbApp "13"
#define MinFreeGbProfile "11"

[Setup]
; Never change AppId: it ties every later install to the same unins000.dat.
AppId=Scribby
AppName=Scribby
AppVersion={#AppVersion}
AppVerName=Scribby {#AppVersion}
AppPublisher=Scribby
VersionInfoVersion={#AppVersion}
OutputBaseFilename=ScribbySetup-{#AppVersion}
SetupIconFile={#StageDir}\assets\icon\scribby.ico
LicenseFile={#StageDir}\LICENSE
PrivilegesRequired=lowest
DefaultDirName={userpf}\Scribby
DisableDirPage=yes
UsePreviousAppDir=no
DisableProgramGroupPage=yes
DisableWelcomePage=no
DisableReadyPage=no
DisableFinishedPage=no
; unins000.exe gives the uninstall its windows; uninstall.ps1 (run hidden by
; the [Code] below) still deletes everything. No Scribby_is1 key: the
; Installed apps entry is our own key in [Registry].
Uninstallable=yes
CreateUninstallRegKey=no
SetupLogging=no
ArchitecturesAllowed=x64os
ArchitecturesInstallIn64BitMode=x64os
MinVersion=10.0.22000
ShowLanguageDialog=yes
; Windows display language; no match picks the first [Languages] entry, which
; must stay "en" (user requirement: English when the language is unknown).
LanguageDetectionMethod=uilanguage
WizardStyle=modern
WizardSizePercent=110
CloseApplications=no
RestartIfNeededByRun=no
Compression=lzma2
SolidCompression=yes

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl,{#LangDir}\scribby-en.isl"
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl,{#LangDir}\scribby-ru.isl"
Name: "zh_CN"; MessagesFile: "{#LangDir}\ChineseSimplified.isl,{#LangDir}\scribby-zh_CN.isl"
Name: "hi"; MessagesFile: "{#LangDir}\Hindi.isl,{#LangDir}\scribby-hi.isl"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl,{#LangDir}\scribby-es.isl"
Name: "fr"; MessagesFile: "compiler:Languages\French.isl,{#LangDir}\scribby-fr.isl"
Name: "ar"; MessagesFile: "compiler:Languages\Arabic.isl,{#LangDir}\scribby-ar.isl"
Name: "pt_BR"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl,{#LangDir}\scribby-pt_BR.isl"
Name: "de"; MessagesFile: "compiler:Languages\German.isl,{#LangDir}\scribby-de.isl"

[Files]
; To {tmp} only (ExtractTemporaryFile); listed first so they are found first.
Source: "{#StageDir}\installer\installer-helper.ps1"; DestDir: "{tmp}"; Flags: dontcopy
Source: "{#StageDir}\uninstall-manifest.txt"; DestDir: "{tmp}"; DestName: "scribby-new-manifest.txt"; Flags: dontcopy
; The release files: exactly the staged manifest list. Inno never deletes
; them (uninsneveruninstall): uninstall.ps1 does, with its own rules.
Source: "{#StageDir}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion uninsneveruninstall

[Dirs]
; After uninstall.ps1 has emptied it and Inno has removed unins000.*.
Name: "{app}"; Flags: uninsalwaysuninstall

[Registry]
; "Installed apps" entry. Removal is uninstall.ps1, which deletes this key
; only when its InstallLocation is its own folder (Inno leaves it: no
; uninsdelete flags). No EstimatedSize here: WriteEstimatedSize measures the
; Scribby folder after setup.ps1 and writes the real size (T16 finding 31).
; UninstallString opens the windowed uninstaller (/SILENT: no Inno question;
; /SCRIBBYUI: the [Code] windows); QuietUninstallString shows nothing.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\Scribby"; ValueType: string; ValueName: "DisplayName"; ValueData: "Scribby"
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\Scribby"; ValueType: string; ValueName: "DisplayVersion"; ValueData: "{#AppVersion}"
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\Scribby"; ValueType: string; ValueName: "Publisher"; ValueData: "Scribby"
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\Scribby"; ValueType: string; ValueName: "DisplayIcon"; ValueData: "{app}\assets\icon\scribby.ico"
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\Scribby"; ValueType: string; ValueName: "InstallLocation"; ValueData: "{app}"
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\Scribby"; ValueType: dword; ValueName: "NoModify"; ValueData: 1
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\Scribby"; ValueType: dword; ValueName: "NoRepair"; ValueData: 1
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\Scribby"; ValueType: string; ValueName: "UninstallString"; ValueData: """{uninstallexe}"" /SILENT /SCRIBBYUI"
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Uninstall\Scribby"; ValueType: string; ValueName: "QuietUninstallString"; ValueData: """{uninstallexe}"" /VERYSILENT"

[Run]
; Same target as the Scribby.lnk that setup.ps1 creates. Offered only when
; setup.ps1 finished with exit code 0.
Filename: "{app}\venv_gui\Scripts\pythonw.exe"; Parameters: """{app}\gui_pyside\main.py"""; WorkingDir: "{app}"; Description: "{cm:MsgFinishLaunch}"; Flags: postinstall nowait skipifsilent; Check: SetupSucceeded

; Texts ([Messages] and [CustomMessages]) live in installer\lang\scribby-<code>.isl,
; one file per [Languages] entry. ChineseSimplified.isl and Hindi.isl there are
; Inno's unofficial base files (Inno ships neither), kept unchanged.

[Code]
var
  AppRoot: String;              // the install folder, known before the app constant is
  LogPath: String;              { %TEMP%\scribby-installer-<stamp>.log }
  HelperPath: String;
  HelperLines: TStringList;     { result lines of the last helper run }
  HelperRunNo: Integer;         { makes each run's output file names unique }
  HelperRunning: Boolean;       { a helper runs; Cancel then stops it }
  HelperCancelled: Boolean;     { the user cancelled during a helper run }
  WizardCreated: Boolean;       { InitializeWizard ran: Back/Next exist }
  CurrentAppLanguage: String;   { the app's UI language code before this install }
  AppLanguageSource: String;    { settings / windows / fallback, '' if the helper failed }
  AppLanguage: String;          { passed to setup.ps1; '' keeps settings.json as it is }
  LanguagePage: TInputOptionWizardPage;
  VersionState: String;         { NONE / SAME / NEWER / UNKNOWN }
  InstalledVersion: String;

  PreflightPage: TWizardPage;
  PreflightMemo: TNewMemo;
  PreflightRetryButton: TNewButton;
  PreflightPassed: Boolean;
  WarnTexts: String;            { WARN texts for the finish page }
  NextWidth0: Integer;          { Inno's own Next width (ShowInstallAnyway widens it) }

  DownloadPage: TDownloadWizardPage;
  NeedPython: Boolean;
  PythonReplaced: Boolean;

  InstallNote: TNewStaticText;
  DetailsButton: TNewButton;
  DetailsMemo: TNewMemo;
  ProgressPos: Integer;
  LastFail: String;             { last "[FAIL] ..." line of setup.ps1 }
  BrokenEnv: String;            { "[BROKEN-ENV] <venv>" of the last run: venv312 / venv_gui / '' }
  InCheckStage: Boolean;        { between "[STAGE] engine 4/4" or "gui 4/4" and the next marker line }
  CheckLines: String;           { up to 3 pip check problem lines of that stage, CRLF-separated }
  CheckLineCount: Integer;
  PackagesDamaged: Boolean;     { pip check: "... is not supported on this platform" (T16 finding 26) }

  SetupOk: Boolean;
  FailText: String;
  FinishLogButton: TNewButton;
  FinishMemo: TNewMemo;         { the finish text when it is too tall for the label }
  LangSaveFailed: Boolean;      { setup.ps1 could not write the chosen language to settings.json }
  ForceClose: Boolean;

  { Uninstaller (unins000.exe) only. }
  UnRoot: String;               { the app constant, no trailing backslash }
  UnScript: String;             { UnRoot\uninstall.ps1 }
  UnLines: TStringList;         { machine lines of the last uninstall.ps1 run }
  ShowUi: Boolean;              { our windows (all runs but /VERYSILENT) }
  DeleteModels: Boolean;
  ProgressFormReady: Boolean;   { InitializeUninstallProgressForm ran }
  UnUiProgress: Boolean;        { the progress window follows [STAGE] lines now }
  UnProgressPos: Integer;
  PlanProgram, PlanData, PlanTemp, PlanModels, LiveDest, LiveStayDir, ModelsLeft: String;
  PlanShortcuts, PlanRecords, PlanEntry: Boolean;
  StrandedDir: String;          { [STRANDED] of the real run: Live folder left in place }
  RunFailed: Boolean;           { the real run printed [FAILED] lines }
  PinLeft: Boolean;             { [LEFT] pin: a taskbar pin outlives its .lnk (T16 finding 24) }
  KeptItems: TStringList;       { [KEPT] of the real run: not Scribby's, left in place }
  LogBuffer: TStringList;       { the log's lines while it is parked (ParkUninstallLog) }
  ParkedLogPath: String;
  CleanupStarted: Boolean;      { StartTempCleanup ran (it runs once) }
  PrepForm: TSetupForm;         { "Getting ready" window while the dry run counts (T16 finding 23) }

{ ---------------------------------------------------------------------------
  Windows API
  --------------------------------------------------------------------------- }

function GetLongPathName(lpszShortPath, lpszLongPath: String; cchBuffer: Cardinal): Cardinal;
  external 'GetLongPathNameW@kernel32.dll stdcall';
function EnableWindow(hWnd: HWND; bEnable: Integer): Integer;
  external 'EnableWindow@user32.dll stdcall';
function GetCurrentProcessId: Cardinal;
  external 'GetCurrentProcessId@kernel32.dll stdcall';
function SetEnvironmentVariable(lpName, lpValue: String): Integer;
  external 'SetEnvironmentVariableW@kernel32.dll stdcall';
{ The same call with a NULL value (pass 0): removes the variable. Cardinal
  is pointer-sized here: Inno 6's Setup/uninstaller is 32-bit (Setup.e32). }
function RemoveEnvironmentVariable(lpName: String; lpValue: Cardinal): Integer;
  external 'SetEnvironmentVariableW@kernel32.dll stdcall';

{ Bringing the uninstaller's window to the front (T16 finding 34). FLASHWINFO:
  every field is 32 bits in this 32-bit process, cbSize = 20. }
type
  TFlashWInfo = record
    cbSize: Cardinal;
    hwnd: HWND;
    dwFlags: Cardinal;
    uCount: Cardinal;
    dwTimeout: Cardinal;
  end;

const
  FLASHW_ALL = 3;               { caption and taskbar button }
  FLASHW_TIMERNOFG = 12;        { until the window comes to the foreground }
  GA_ROOTOWNER = 3;

function SetForegroundWindow(hWnd: HWND): Integer;
  external 'SetForegroundWindow@user32.dll stdcall';
function GetForegroundWindow: HWND;
  external 'GetForegroundWindow@user32.dll stdcall';
function GetAncestor(hWnd: HWND; gaFlags: Cardinal): HWND;
  external 'GetAncestor@user32.dll stdcall';
function FlashWindowEx(var pfwi: TFlashWInfo): Integer;
  external 'FlashWindowEx@user32.dll stdcall';

{ Running installer-helper.ps1 with a time limit (VM run 2026-12-20: a hung
  helper kept the wizard waiting forever; ExecAndLogOutput cannot time out).
  Every field is 32 bits in this 32-bit process: STARTUPINFOW cb = 68. }
type
  TSecurityAttributes = record
    nLength, lpSecurityDescriptor, bInheritHandle: Cardinal;
  end;
  TStartupInfo = record
    cb, lpReserved, lpDesktop, lpTitle, dwX, dwY, dwXSize, dwYSize: Cardinal;
    dwXCountChars, dwYCountChars, dwFillAttribute, dwFlags: Cardinal;
    ShowWindowAndReserved2: Cardinal;   { two WORDs; wShowWindow is the low one }
    lpReserved2, hStdInput, hStdOutput, hStdError: Cardinal;
  end;
  TProcessInformation = record
    hProcess, hThread, dwProcessId, dwThreadId: Cardinal;
  end;
  TWinMsg = record
    hwnd, message, wParam, lParam, time, ptX, ptY: Cardinal;
  end;

const
  GENERIC_READ = $80000000;
  GENERIC_WRITE = $40000000;
  FILE_SHARE_READ = 1;
  FILE_SHARE_WRITE = 2;
  CREATE_ALWAYS = 2;
  OPEN_EXISTING = 3;
  INVALID_HANDLE = $FFFFFFFF;
  CREATE_SUSPENDED = 4;
  CREATE_NO_WINDOW = $08000000;
  STARTF_USESHOWWINDOW = 1;
  STARTF_USESTDHANDLES = $100;
  PM_REMOVE = 1;
  WM_QUIT = $12;

function CreateFile(lpFileName: String; dwDesiredAccess, dwShareMode: Cardinal;
  var lpSecurityAttributes: TSecurityAttributes; dwCreationDisposition, dwFlagsAndAttributes,
  hTemplateFile: Cardinal): Cardinal;
  external 'CreateFileW@kernel32.dll stdcall';
function CreateProcess(lpApplicationName, lpCommandLine: String; lpProcessAttributes,
  lpThreadAttributes, bInheritHandles, dwCreationFlags, lpEnvironment: Cardinal;
  lpCurrentDirectory: String; var lpStartupInfo: TStartupInfo;
  var lpProcessInformation: TProcessInformation): Integer;
  external 'CreateProcessW@kernel32.dll stdcall';
function CreateJobObject(lpJobAttributes, lpName: Cardinal): Cardinal;
  external 'CreateJobObjectW@kernel32.dll stdcall';
function AssignProcessToJobObject(hJob, hProcess: Cardinal): Integer;
  external 'AssignProcessToJobObject@kernel32.dll stdcall';
function TerminateJobObject(hJob, uExitCode: Cardinal): Integer;
  external 'TerminateJobObject@kernel32.dll stdcall';
function TerminateProcess(hProcess, uExitCode: Cardinal): Integer;
  external 'TerminateProcess@kernel32.dll stdcall';
function ResumeThread(hThread: Cardinal): Cardinal;
  external 'ResumeThread@kernel32.dll stdcall';
function WaitForSingleObject(hHandle, dwMilliseconds: Cardinal): Cardinal;
  external 'WaitForSingleObject@kernel32.dll stdcall';
function GetExitCodeProcess(hProcess: Cardinal; var lpExitCode: Cardinal): Integer;
  external 'GetExitCodeProcess@kernel32.dll stdcall';
function CloseHandle(hObject: Cardinal): Integer;
  external 'CloseHandle@kernel32.dll stdcall';
function GetTickCount: Cardinal;
  external 'GetTickCount@kernel32.dll stdcall';
function PeekMessage(var lpMsg: TWinMsg; hWnd, wMsgFilterMin, wMsgFilterMax, wRemoveMsg: Cardinal): Integer;
  external 'PeekMessageW@user32.dll stdcall';
function TranslateMessage(var lpMsg: TWinMsg): Integer;
  external 'TranslateMessage@user32.dll stdcall';
function DispatchMessage(var lpMsg: TWinMsg): Cardinal;
  external 'DispatchMessageW@user32.dll stdcall';
procedure PostQuitMessage(nExitCode: Integer);
  external 'PostQuitMessage@user32.dll stdcall';

{ The long form of an existing path. %TEMP% is the 8.3 form when the account
  name has a space (C:\Users\SCRIBB~1\...), and the log path shown to the
  user must look like their own folder (installer task 15, UX-4). The path
  itself on failure. }
function LongPathOf(const Path: String): String;
var
  Buf: String;
  N: Cardinal;
begin
  Result := Path;
  if Path = '' then
    Exit;
  Buf := StringOfChar(' ', 1024);
  N := GetLongPathName(Path, Buf, 1024);
  if (N > 0) and (N < 1024) then
    Result := Copy(Buf, 1, N);
end;

{ ---------------------------------------------------------------------------
  Log: appended, UTF-8. Holds steps, exit codes and script output only; the
  installer never handles credentials or audio paths.
  --------------------------------------------------------------------------- }

procedure WriteLog(const S: String);
var
  Lines: TArrayOfString;
begin
  Log(S);
  SetArrayLength(Lines, 1);
  Lines[0] := GetDateTimeString('hh:nn:ss', '-', ':') + ' ' + S;
  { Uninstaller: while the log is parked it lives in memory only. }
  if LogBuffer <> nil then
    LogBuffer.Add(Lines[0]);
  if LogPath = '' then
    Exit;
  SaveStringsToUTF8FileWithoutBOM(LogPath, Lines, True);
end;

{ '' when there is no log file: never "The installation log is here:" with
  no path after it (T16 finding 28). }
function LogLocation: String;
begin
  if LogPath = '' then
    Result := ''
  else
    Result := FmtMessage(CustomMessage('MsgLogLocation'), [LogPath]);
end;

procedure OpenLogClick(Sender: TObject);
var
  Rc: Integer;
begin
  if LogPath = '' then
    Exit;
  ShellExec('', ExpandConstant('{win}\notepad.exe'), '"' + LogPath + '"', '', SW_SHOWNORMAL, ewNoWait, Rc);
end;

function Q(const S: String): String;
begin
  Result := '"' + S + '"';
end;

function PowerShellExe: String;
begin
  Result := ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe');
end;

{ ---------------------------------------------------------------------------
  installer-helper.ps1: "CODE|field|field" lines on stdout.
  --------------------------------------------------------------------------- }

function FieldOf(const Line: String; Index: Integer): String;
var
  Rest: String;
  P, I: Integer;
begin
  Result := '';
  Rest := Line;
  I := 0;
  while True do
  begin
    P := Pos('|', Rest);
    if I = Index then
    begin
      if P = 0 then
        Result := Rest
      else
        Result := Copy(Rest, 1, P - 1);
      Exit;
    end;
    if P = 0 then
      Exit;
    Rest := Copy(Rest, P + 1, Length(Rest));
    I := I + 1;
  end;
end;

procedure OnHelperLine(const S: String; const Error, FirstLine: Boolean);
begin
  if Error then
    WriteLog('helper (error): ' + S)
  else
  begin
    WriteLog('helper: ' + S);
    if Trim(S) <> '' then
      HelperLines.Add(Trim(S));
  end;
end;

const
  { Time limits per helper action, far above a normal run: a timeout fails the
    step (callers fall back as on any helper failure). }
  HelperQuickSec = 60;          { UiLanguage: a cold PowerShell start plus a file read }
  HelperVersionSec = 180;       { CompareVersion: a false timeout must not skip the downgrade refusal }
  HelperCheckPythonSec = 180;   { runs python.exe; the helper's own limit there is 120 s }
  HelperPreflightSec = 300;     { 5 HTTPS checks of up to 15 s (+ DNS), nvidia-smi 30 s, process list 30 s }
  HelperPruneSec = 300;
  HelperInstallPythonSec = 900; { hash, tar (helper limit 600 s), python.exe (120 s) }

{ Keeps the wizard painting and clickable while a helper runs. }
procedure PumpMessages;
var
  Msg: TWinMsg;
begin
  while PeekMessage(Msg, 0, 0, 0, PM_REMOVE) <> 0 do
  begin
    if Msg.message = WM_QUIT then
    begin
      PostQuitMessage(Msg.wParam);
      Exit;
    end;
    TranslateMessage(Msg);
    DispatchMessage(Msg);
  end;
end;

function TicksSince(Start: Cardinal): Int64;
var
  Now: Int64;
begin
  Now := GetTickCount;
  if Now < Start then
    Now := Now + 4294967296;    { GetTickCount wrapped after 49.7 days }
  Result := Now - Start;
end;

procedure ReadHelperOutput(const Path: String; Error: Boolean);
var
  Lines: TArrayOfString;
  I: Integer;
begin
  if LoadStringsFromFile(Path, Lines) then
    for I := 0 to GetArrayLength(Lines) - 1 do
      OnHelperLine(Lines[I], Error, I = 0);
  DeleteFile(Path);
end;

{ The PowerShell ExecAndLogOutput would start. Setup is 32-bit: in 64-bit
  install mode Inno turns file system redirection off around Exec, but
  CreateProcess here runs with it on, so the System32 path would give the
  32-bit one (checked on Windows 11: a 32-bit parent gets a 32-bit child). }
function HelperPowerShellExe: String;
begin
  if Is64BitInstallMode then
    Result := ExpandConstant('{win}\Sysnative\WindowsPowerShell\v1.0\powershell.exe')
  else
    Result := PowerShellExe;
end;

{ False when the helper did not start, ran past TimeoutSec or was cancelled
  (Cancel button; HelperCancelled is then set). Output goes to files, read
  after the exit. The helper runs in a job object, so a stop ends it together
  with any tar/python/nvidia-smi it started. Back and Next are off meanwhile:
  a second click would start a nested run of the same page step. }
function RunHelper(const Args: String; TimeoutSec: Integer; var Rc: Integer): Boolean;
var
  Exe, OutPath, ErrPath, Stopped: String;
  SA: TSecurityAttributes;
  SI: TStartupInfo;
  PI: TProcessInformation;
  HIn, HOut, HErr, Job, Code, Start: Cardinal;
  BackWas, NextWas: Boolean;
begin
  HelperLines.Clear;
  Rc := -1;
  Result := False;
  Stopped := '';
  PI.hProcess := 0;
  PI.hThread := 0;
  HelperRunNo := HelperRunNo + 1;
  OutPath := ExpandConstant('{tmp}\helper-' + IntToStr(HelperRunNo) + '-stdout.txt');
  ErrPath := ExpandConstant('{tmp}\helper-' + IntToStr(HelperRunNo) + '-stderr.txt');
  Exe := HelperPowerShellExe;
  { Every field set: Pascal Script zeroing of local records is not relied on. }
  SA.nLength := 12;
  SA.lpSecurityDescriptor := 0;
  SA.bInheritHandle := 1;
  if WizardCreated then
  begin
    BackWas := WizardForm.BackButton.Enabled;
    NextWas := WizardForm.NextButton.Enabled;
    WizardForm.BackButton.Enabled := False;
    WizardForm.NextButton.Enabled := False;
  end;
  HelperRunning := True;
  HIn := INVALID_HANDLE;
  HErr := INVALID_HANDLE;
  Job := 0;
  HOut := CreateFile(OutPath, GENERIC_WRITE, FILE_SHARE_READ, SA, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, 0);
  try
    if HOut = INVALID_HANDLE then
    begin
      WriteLog('helper did not start: output file not created (error ' + IntToStr(DLLGetLastError) + ')');
      Exit;
    end;
    HErr := CreateFile(ErrPath, GENERIC_WRITE, FILE_SHARE_READ, SA, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, 0);
    if HErr = INVALID_HANDLE then
    begin
      WriteLog('helper did not start: output file not created (error ' + IntToStr(DLLGetLastError) + ')');
      Exit;
    end;
    { With STARTF_USESTDHANDLES a zero hStdInput is an invalid stdin for the child. }
    HIn := CreateFile('NUL', GENERIC_READ, FILE_SHARE_READ or FILE_SHARE_WRITE, SA, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, 0);
    if HIn = INVALID_HANDLE then
    begin
      WriteLog('helper did not start: NUL not opened (error ' + IntToStr(DLLGetLastError) + ')');
      Exit;
    end;
    Job := CreateJobObject(0, 0);
    if Job = 0 then
      WriteLog('helper: no job object (error ' + IntToStr(DLLGetLastError) + '); a stop ends PowerShell only');
    SI.cb := 68;
    SI.lpReserved := 0;
    SI.lpDesktop := 0;
    SI.lpTitle := 0;
    SI.dwX := 0;
    SI.dwY := 0;
    SI.dwXSize := 0;
    SI.dwYSize := 0;
    SI.dwXCountChars := 0;
    SI.dwYCountChars := 0;
    SI.dwFillAttribute := 0;
    SI.dwFlags := STARTF_USESHOWWINDOW or STARTF_USESTDHANDLES;
    SI.ShowWindowAndReserved2 := SW_HIDE;   { high word cbReserved2 = 0 }
    SI.lpReserved2 := 0;
    SI.hStdInput := HIn;
    SI.hStdOutput := HOut;
    SI.hStdError := HErr;
    { Suspended until it is in the job, so no child can start outside it. }
    if CreateProcess(Exe, Q(Exe) + ' -NoProfile -NonInteractive -ExecutionPolicy Bypass -File ' +
         Q(HelperPath) + ' ' + Args, 0, 0, 1, CREATE_SUSPENDED or CREATE_NO_WINDOW, 0,
         ExpandConstant('{tmp}'), SI, PI) = 0 then
    begin
      WriteLog('helper did not start: error ' + IntToStr(DLLGetLastError) + ' (' + Exe + ')');
      Exit;
    end;
    WriteLog('helper PowerShell: ' + Exe);
    if (Job <> 0) and (AssignProcessToJobObject(Job, PI.hProcess) = 0) then
    begin
      WriteLog('helper: not in the job (error ' + IntToStr(DLLGetLastError) + '); a stop ends PowerShell only');
      CloseHandle(Job);
      Job := 0;
    end;
    { Our copies closed: the files must be readable once the helper exits. }
    CloseHandle(HIn);
    CloseHandle(HOut);
    CloseHandle(HErr);
    HIn := INVALID_HANDLE;
    HOut := INVALID_HANDLE;
    HErr := INVALID_HANDLE;
    ResumeThread(PI.hThread);
    Start := GetTickCount;
    while WaitForSingleObject(PI.hProcess, 50) <> 0 do
    begin
      PumpMessages;
      if HelperCancelled then
        Stopped := 'cancelled by the user'
      else if TicksSince(Start) >= TimeoutSec * 1000 then
        Stopped := 'timed out after ' + IntToStr(TimeoutSec) + ' s';
      if Stopped <> '' then
      begin
        if (Job = 0) or (TerminateJobObject(Job, 1) = 0) then
          TerminateProcess(PI.hProcess, 1);
        WaitForSingleObject(PI.hProcess, 5000);
        Break;
      end;
    end;
    if Stopped <> '' then
      WriteLog('helper ' + Stopped + ': stopped with its child processes')
    else if GetExitCodeProcess(PI.hProcess, Code) <> 0 then
    begin
      Rc := Code;
      Result := True;
    end;
  finally
    HelperRunning := False;
    if HIn <> INVALID_HANDLE then
      CloseHandle(HIn);
    if HOut <> INVALID_HANDLE then
      CloseHandle(HOut);
    if HErr <> INVALID_HANDLE then
      CloseHandle(HErr);
    if PI.hThread <> 0 then
      CloseHandle(PI.hThread);
    if PI.hProcess <> 0 then
      CloseHandle(PI.hProcess);
    if Job <> 0 then
      CloseHandle(Job);
    ReadHelperOutput(OutPath, False);
    ReadHelperOutput(ErrPath, True);
    { Partial output of a stopped helper is in the log only, never a result. }
    if Stopped <> '' then
      HelperLines.Clear;
    WriteLog('helper exit code: ' + IntToStr(Rc));
    { Enabled only: captions and widths stay as RestoreNavButtons/ShowInstallAnyway set them.
      Not after a confirmed Cancel: Setup is closing and the form may be going away. }
    if WizardCreated and not HelperCancelled then
    begin
      WizardForm.BackButton.Enabled := BackWas;
      WizardForm.NextButton.Enabled := NextWas;
    end;
  end;
end;

{ The first result line whose code is one of Codes (comma list), or ''. }
function FirstResult(const Codes: String): String;
var
  I: Integer;
begin
  Result := '';
  for I := 0 to HelperLines.Count - 1 do
    if Pos(',' + FieldOf(HelperLines[I], 0) + ',', ',' + Codes + ',') > 0 then
    begin
      Result := HelperLines[I];
      Exit;
    end;
end;

{ ---------------------------------------------------------------------------
  App UI language (installer i18n task 6)
  --------------------------------------------------------------------------- }

const
  { Same codes, names and order as SUPPORTED_UI_LOCALES in gui_pyside\i18n.py. }
  UiLocaleList = 'en=English|ru=Русский|zh_CN=简体中文|hi=हिन्दी|es=Español|fr=Français|ar=العربية|pt_BR=Português (Brasil)|de=Deutsch';

{ The name of Code in UiLocaleList, or '' when the app has no such language. }
function LocaleName(const Code: String): String;
var
  Rest, Pair: String;
  P: Integer;
begin
  Result := '';
  if Code = '' then
    Exit;
  Rest := UiLocaleList + '|';
  while Rest <> '' do
  begin
    P := Pos('|', Rest);
    Pair := Copy(Rest, 1, P - 1);
    Rest := Copy(Rest, P + 1, Length(Rest));
    if Copy(Pair, 1, Length(Code) + 1) = Code + '=' then
    begin
      Result := Copy(Pair, Length(Code) + 2, Length(Pair));
      Exit;
    end;
  end;
end;

function ParamValue(const Prefix: String): String;
var
  I: Integer;
begin
  Result := '';
  for I := 1 to ParamCount do
    if CompareText(Copy(ParamStr(I), 1, Length(Prefix)), Prefix) = 0 then
    begin
      Result := Copy(ParamStr(I), Length(Prefix) + 1, Length(ParamStr(I)));
      Exit;
    end;
end;

{ Runs before the log exists: the helper's own lines reach only Inno's log.
  No usable helper answer: English (user requirement), source ''. }
function PreselectedLanguage: String;
var
  Rc: Integer;
  Line: String;
begin
  Result := 'en';
  AppLanguageSource := '';
  Line := '';
  if RunHelper('-Action UiLanguage', HelperQuickSec, Rc) and (Rc = 0) then
    Line := FirstResult('UILANG');
  if (Line <> '') and (LocaleName(FieldOf(Line, 1)) <> '') then
  begin
    Result := FieldOf(Line, 1);
    AppLanguageSource := FieldOf(Line, 2);
  end;
end;

function LanguagePageNeeded: Boolean;
begin
  Result := (not WizardSilent) and (AppLanguageSource = 'settings') and (CurrentAppLanguage <> ActiveLanguage);
end;

{ ---------------------------------------------------------------------------
  Error screen: Retry / Open log / Close, plus "Reinstall cleanly" when
  WithClean (setup.ps1 exit 5 that named the failed venv, T16 finding 26).
  Returns ErrChoiceClose, ErrChoiceRetry or ErrChoiceClean.
  --------------------------------------------------------------------------- }

const
  ErrChoiceClose = 0;
  ErrChoiceRetry = 1;
  ErrChoiceClean = 2;

function ErrorScreenChoice(const Title, Body: String; WithClean, CleanDefault: Boolean): Integer;
var
  Form: TSetupForm;
  Heading: TNewStaticText;
  Memo: TNewMemo;
  RetryBtn, LogBtn, CloseBtn, CleanBtn: TNewButton;
  W, WClean, Need, Mr: Integer;
begin
  WriteLog('error screen shown');
  Mr := mrCancel;
  Form := CreateCustomForm(ScaleX(520), ScaleY(330), False, True);
  try
    Form.Caption := 'Scribby';
    CleanBtn := nil;
    W := Form.CalculateButtonWidth([CustomMessage('MsgBtnRetry'), CustomMessage('MsgBtnOpenLog'), CustomMessage('MsgBtnClose')]);
    WClean := 0;
    if WithClean then
    begin
      WClean := Form.CalculateButtonWidth([CustomMessage('MsgBtnReinstallClean')]);
      { Open log | gap | Reinstall cleanly | Retry | Close: widen the form if
        the four buttons do not fit (long Russian caption). }
      Need := ScaleX(12) + W + ScaleX(12) + WClean + ScaleX(6) + W + ScaleX(6) + W + ScaleX(12);
      if Need > Form.ClientWidth then
        Form.ClientWidth := Need;
    end;

    Heading := TNewStaticText.Create(Form);
    Heading.Parent := Form;
    Heading.AutoSize := False;
    Heading.WordWrap := True;
    Heading.Left := ScaleX(12);
    Heading.Top := ScaleY(12);
    Heading.Width := Form.ClientWidth - ScaleX(24);
    Heading.Height := ScaleY(36);
    Heading.Font.Style := [fsBold];
    Heading.Caption := Title;

    Memo := TNewMemo.Create(Form);
    Memo.Parent := Form;
    Memo.Left := ScaleX(12);
    Memo.Top := ScaleY(52);
    Memo.Width := Form.ClientWidth - ScaleX(24);
    Memo.Height := Form.ClientHeight - ScaleY(52 + 23 + 24);
    Memo.ReadOnly := True;
    Memo.WordWrap := True;
    Memo.ScrollBars := ssVertical;
    Memo.Text := Body;

    RetryBtn := TNewButton.Create(Form);
    RetryBtn.Parent := Form;
    RetryBtn.Caption := CustomMessage('MsgBtnRetry');
    RetryBtn.ModalResult := mrRetry;
    RetryBtn.Default := True;

    LogBtn := TNewButton.Create(Form);
    LogBtn.Parent := Form;
    LogBtn.Caption := CustomMessage('MsgBtnOpenLog');
    LogBtn.OnClick := @OpenLogClick;
    LogBtn.Enabled := LogPath <> '';

    CloseBtn := TNewButton.Create(Form);
    CloseBtn.Parent := Form;
    CloseBtn.Caption := CustomMessage('MsgBtnClose');
    CloseBtn.ModalResult := mrCancel;
    CloseBtn.Cancel := True;

    RetryBtn.Width := W;
    LogBtn.Width := W;
    CloseBtn.Width := W;
    RetryBtn.Height := ScaleY(23);
    LogBtn.Height := ScaleY(23);
    CloseBtn.Height := ScaleY(23);
    RetryBtn.Top := Form.ClientHeight - ScaleY(23 + 12);
    LogBtn.Top := RetryBtn.Top;
    CloseBtn.Top := RetryBtn.Top;
    CloseBtn.Left := Form.ClientWidth - ScaleX(12) - W;
    RetryBtn.Left := CloseBtn.Left - ScaleX(6) - W;
    LogBtn.Left := ScaleX(12);

    if WithClean then
    begin
      CleanBtn := TNewButton.Create(Form);
      CleanBtn.Parent := Form;
      CleanBtn.Caption := CustomMessage('MsgBtnReinstallClean');
      CleanBtn.ModalResult := mrYes;
      CleanBtn.Width := WClean;
      CleanBtn.Height := ScaleY(23);
      CleanBtn.Top := RetryBtn.Top;
      CleanBtn.Left := RetryBtn.Left - ScaleX(6) - WClean;
      { Damaged package files: Retry would only repeat the same failure. }
      if CleanDefault then
      begin
        RetryBtn.Default := False;
        CleanBtn.Default := True;
      end;
    end;

    if (CleanBtn <> nil) and CleanDefault then
      Form.ActiveControl := CleanBtn
    else
      Form.ActiveControl := RetryBtn;
    Form.FlipAndCenterIfNeeded(True, WizardForm, False);
    Mr := Form.ShowModal;
  finally
    Form.Free;
  end;
  if Mr = mrRetry then
  begin
    Result := ErrChoiceRetry;
    WriteLog('user: Retry');
  end
  else if Mr = mrYes then
  begin
    Result := ErrChoiceClean;
    WriteLog('user: Reinstall cleanly');
  end
  else
  begin
    Result := ErrChoiceClose;
    WriteLog('user: Close');
  end;
end;

{ Retry / Open log / Close. True = Retry. }
function ErrorScreen(const Title, Body: String): Boolean;
begin
  Result := ErrorScreenChoice(Title, Body, False, False) = ErrChoiceRetry;
end;

{ "Close" before anything was installed: leave without the exit question. }
procedure CloseSetup;
begin
  ForceClose := True;
  WizardForm.Close;
end;

procedure CancelButtonClick(CurPageID: Integer; var Cancel, Confirm: Boolean);
begin
  { Cancel = False: the cancel does not happen. Confirm = False: no "Exit
    Setup?" question. During the install phase cancelling is refused. }
  if CurPageID = wpInstalling then
    Cancel := False
  else if HelperRunning then
  begin
    { Asked here, so a "yes" can stop the helper at once instead of after
      its time limit; RunHelper sees HelperCancelled and stops the job. }
    if ExitSetupMsgBox then
    begin
      WriteLog('user: Cancel during a helper run');
      HelperCancelled := True;
      Confirm := False;
    end
    else
      Cancel := False;
  end
  else if ForceClose then
    Confirm := False;
end;

{ ---------------------------------------------------------------------------
  Start: version check (a newer installed Scribby refuses the install).
  --------------------------------------------------------------------------- }

{ A new log file: scribby-installer-<yyyymmdd-hhnnss>-<random>.log (matches
  uninstall.ps1's scribby-installer-*.log). The name cannot be guessed in
  advance, an existing file is never reused, and the file is created fresh
  before WriteLog appends to it. '' (no log) if no free name is found. }
function NewLogPath(const TempDir: String): String;
var
  Lines: TArrayOfString;
  Attempt: Integer;
begin
  SetArrayLength(Lines, 1);
  Lines[0] := GetDateTimeString('hh:nn:ss', '-', ':') + ' log created';
  for Attempt := 1 to 10 do
  begin
    Result := AddBackslash(TempDir) + 'scribby-installer-' + GetDateTimeString('yyyymmdd-hhnnss', '-', ':') +
      '-' + Format('%.4x%.4x', [Random($10000), Random($10000)]) + '.log';
    if not FileExists(Result) and not DirExists(Result) then
      if SaveStringsToUTF8FileWithoutBOM(Result, Lines, False) then
        Exit;
  end;
  Result := '';
end;

function InitializeSetup: Boolean;
var
  Rc: Integer;
  Line, TempDir, Body: String;
begin
  { "Run as administrator" bypasses PrivilegesRequired=lowest: an elevated run
    could install into another account's profile. Refuse before anything else. }
  if IsAdmin then
  begin
    MsgBox(CustomMessage('MsgErrElevated'), mbError, MB_OK);
    Result := False;
    Exit;
  end;
  Result := True;
  HelperLines := TStringList.Create;
  ExtractTemporaryFile('installer-helper.ps1');
  HelperPath := ExpandConstant('{tmp}\installer-helper.ps1');
  CurrentAppLanguage := PreselectedLanguage;

  TempDir := GetEnv('TEMP');
  if TempDir = '' then
    TempDir := ExpandConstant('{localappdata}\Temp');
  LogPath := NewLogPath(LongPathOf(TempDir));
  // Same folder as DefaultDirName; the app constant cannot be expanded this early.
  AppRoot := ExpandConstant('{userpf}\Scribby');
  WriteLog('Scribby installer {#AppVersion}; folder: ' + AppRoot + '; language: ' + ActiveLanguage +
    ', app: ' + CurrentAppLanguage + '|' + AppLanguageSource);

  VersionState := 'UNKNOWN';
  InstalledVersion := '';
  repeat
    Line := '';
    if RunHelper('-Action CompareVersion -Root ' + Q(AppRoot) + ' -New {#AppVersion}', HelperVersionSec, Rc) and (Rc = 0) then
      Line := FirstResult('NONE,OLDER,SAME,NEWER,UNKNOWN');
    { Without an installed copy there is nothing to downgrade. With one, an
      unchecked version could hide a newer install: never go on silently. }
    if (Line <> '') or not FileExists(AppRoot + '\scribby_version.py') then
      Break;
    WriteLog('version check failed with Scribby installed');
    if LogPath = '' then
      Body := CustomMessage('MsgPreflightHelperFailedNoLog')
    else
      Body := FmtMessage(CustomMessage('MsgPreflightHelperFailed'), [LogPath]);
    if SuppressibleTaskDialogMsgBox(CustomMessage('MsgErrTitleNotStarted'), Body, mbError,
         MB_RETRYCANCEL, [CustomMessage('MsgBtnRetry'), CustomMessage('MsgBtnClose')], 0, IDCANCEL) <> IDRETRY then
    begin
      WriteLog('user: Close (version check); nothing changed');
      Result := False;
      Exit;
    end;
    WriteLog('user: Retry (version check)');
  until False;
  if Line = '' then
    WriteLog('version check failed; no installed copy, continuing')
  else
  begin
    VersionState := FieldOf(Line, 0);
    InstalledVersion := FieldOf(Line, 1);
  end;

  if VersionState = 'OLDER' then
  begin
    WriteLog('newer version installed (' + InstalledVersion + '); nothing changed');
    TaskDialogMsgBox(CustomMessage('MsgDowngradeTitle'),
      FmtMessage(CustomMessage('MsgDowngradeBody'), [InstalledVersion, '{#AppVersion}']),
      mbError, MB_OK, [CustomMessage('MsgBtnClose')], 0);
    Result := False;
  end
  else if VersionState = 'UNKNOWN' then
    WriteLog('installed version unknown (' + InstalledVersion + '); treated as a repair');
end;

{ ---------------------------------------------------------------------------
  Preflight page
  --------------------------------------------------------------------------- }

{ Next/Back back to Inno's own size and place (every page change and every
  preflight run). }
{ Relative moves only: the modern wizard is resizable and its buttons are
  anchored to the right edge, so absolute positions saved earlier go stale. }
procedure SetNextButtonWidth(W: Integer);
var
  D: Integer;
begin
  D := W - WizardForm.NextButton.Width;
  if D = 0 then
    Exit;
  { Mirrored wizard (Arabic): Back sits right of Next and the buttons hang
    from the left edge, so Next grows rightward and Back moves right. }
  if WizardForm.BackButton.Left > WizardForm.NextButton.Left then
  begin
    WizardForm.NextButton.Width := W;
    WizardForm.BackButton.Left := WizardForm.BackButton.Left + D;
  end
  else
  begin
    WizardForm.NextButton.Left := WizardForm.NextButton.Left - D;
    WizardForm.NextButton.Width := W;
    WizardForm.BackButton.Left := WizardForm.BackButton.Left - D;
  end;
end;

procedure RestoreNavButtons;
begin
  if NextWidth0 > 0 then
    SetNextButtonWidth(NextWidth0);
end;

{ "Install anyway" in place of Next (T16 findings 1+29): the standard width
  cut the caption off ("nstall anyway", "іновить всё ра"). A wider caption
  widens Next to the left and moves Back left by the same amount; the right
  edge and Cancel stay. Next gets the focus, so Enter installs; the memo
  stays in the Tab order for reading and screen readers. }
procedure ShowInstallAnyway;
var
  W: Integer;
begin
  RestoreNavButtons;
  WizardForm.NextButton.Caption := CustomMessage('MsgBtnInstallAnyway');
  W := WizardForm.CalculateButtonWidth([WizardForm.NextButton.Caption]);
  if W > NextWidth0 then
    SetNextButtonWidth(W);
  WizardForm.NextButton.Enabled := True;
  WizardForm.ActiveControl := WizardForm.NextButton;
end;

procedure RunPreflight;
var
  Rc, I: Integer;
  Ran, EndSeen, Unknown: Boolean;
  Line, Kind, Code, Blocks, Warns, Hosts, Body: String;
begin
  PreflightPassed := False;
  WarnTexts := '';
  PreflightRetryButton.Visible := False;
  WizardForm.NextButton.Enabled := False;
  RestoreNavButtons;
  WizardForm.NextButton.Caption := SetupMessage(msgButtonNext);
  PreflightMemo.Text := CustomMessage('MsgPreflightRunning');
  WriteLog('preflight');

  Ran := RunHelper('-Action Preflight -Root ' + Q(AppRoot) +
    ' -MinDriverMajor {#MinDriverMajor} -MinFreeGbApp {#MinFreeGbApp}' +
    ' -MinFreeGbProfile {#MinFreeGbProfile} -NoNvidiaPolicy {#NoNvidiaPolicy}', HelperPreflightSec, Rc);
  if HelperCancelled then
    Exit;               { the wizard is closing }

  EndSeen := False;
  Unknown := False;
  Blocks := '';
  Warns := '';
  Hosts := '';
  for I := 0 to HelperLines.Count - 1 do
  begin
    Line := HelperLines[I];
    Kind := FieldOf(Line, 0);
    Code := FieldOf(Line, 1);
    Body := '';
    if Kind = 'END' then
      EndSeen := True
    else if Kind = 'BLOCK' then
    begin
      if Code = 'no_vcruntime' then
        Body := FmtMessage(CustomMessage('MsgBlockNoVcruntime'), [FieldOf(Line, 2)])
      else if Code = 'disk_app' then
        Body := FmtMessage(CustomMessage('MsgBlockDiskApp'), [FieldOf(Line, 2), FieldOf(Line, 3), FieldOf(Line, 4)])
      else if Code = 'path_long' then
        Body := FmtMessage(CustomMessage('MsgBlockPathLong'), [FieldOf(Line, 2)])
      else if Code = 'running' then
        Body := CustomMessage('MsgBlockRunning')
      else if Code = 'no_nvidia' then
        Body := CustomMessage('MsgBlockNoNvidia')
      else if Code = 'no_network' then
      begin
        if Hosts <> '' then
          Hosts := Hosts + ', ';
        Hosts := Hosts + FieldOf(Line, 2);
      end
      else
        Unknown := True;
      if Body <> '' then
      begin
        if Blocks <> '' then
          Blocks := Blocks + #13#10#13#10;
        Blocks := Blocks + Body;
      end;
    end
    else if Kind = 'WARN' then
    begin
      if Code = 'no_nvidia' then
        Body := CustomMessage('MsgWarnNoNvidia')
      else if Code = 'driver_old' then
        Body := FmtMessage(CustomMessage('MsgWarnDriverOld'), [FieldOf(Line, 2), '{#MinDriverMajor}'])
      else if Code = 'disk_profile' then
        Body := FmtMessage(CustomMessage('MsgWarnDiskProfile'), [FieldOf(Line, 2), FieldOf(Line, 3)])
      else if Code = 'no_torch_files' then
        { A warning, not a block: if PyTorch moves its file host, released
          installers must still install (user decision 2026-12-07). }
        Body := FmtMessage(CustomMessage('MsgWarnNoTorchFiles'), [FieldOf(Line, 2)])
      else
        WriteLog('unknown warning ignored: ' + Code);
      if Body <> '' then
      begin
        if Warns <> '' then
          Warns := Warns + #13#10#13#10;
        Warns := Warns + Body;
        if WarnTexts <> '' then
          WarnTexts := WarnTexts + #13#10;
        WarnTexts := WarnTexts + Body;
      end;
    end;
  end;
  if Hosts <> '' then
  begin
    if Blocks <> '' then
      Blocks := Blocks + #13#10#13#10;
    Blocks := Blocks + FmtMessage(CustomMessage('MsgBlockNoNetwork'), [Hosts]);
  end;

  if (not Ran) or (Rc <> 0) or (not EndSeen) or Unknown then
  begin
    WriteLog('preflight result: helper failed');
    if LogPath = '' then
      PreflightMemo.Text := CustomMessage('MsgPreflightHelperFailedNoLog')
    else
      PreflightMemo.Text := FmtMessage(CustomMessage('MsgPreflightHelperFailed'), [LogPath]);
    PreflightRetryButton.Visible := True;
  end
  else if Blocks <> '' then
  begin
    WriteLog('preflight result: blocked');
    PreflightMemo.Text := CustomMessage('MsgPreflightBlockedTitle') + #13#10#13#10 + Blocks;
    PreflightRetryButton.Visible := True;
  end
  else if Warns <> '' then
  begin
    WriteLog('preflight result: warnings');
    PreflightMemo.Text := CustomMessage('MsgPreflightWarnTitle') + #13#10#13#10 + Warns;
    PreflightPassed := True;
    ShowInstallAnyway;
  end
  else
  begin
    WriteLog('preflight result: ok');
    PreflightMemo.Text := CustomMessage('MsgPreflightOk');
    PreflightPassed := True;
    WizardForm.NextButton.Enabled := True;
  end;
end;

procedure PreflightRetryClick(Sender: TObject);
begin
  WriteLog('user: Retry (preflight)');
  RunPreflight;
end;

{ ---------------------------------------------------------------------------
  Private Python: check, then download with the SHA256 checked by Inno.
  --------------------------------------------------------------------------- }

function PreparePython: Boolean;
var
  Rc: Integer;
  State, Err, Body: String;
begin
  Result := False;
  NeedPython := True;
  State := '';
  if RunHelper('-Action CheckPython -Root ' + Q(AppRoot) + ' -Version {#PyVersion} -Sha256 {#PySha256}', HelperCheckPythonSec, Rc) and (Rc = 0) then
    State := FirstResult('OK,MISSING,MISMATCH');
  if HelperCancelled then
    Exit;               { the wizard is closing: no download }
  WriteLog('private Python: ' + State);
  if State = 'OK' then
  begin
    NeedPython := False;
    Result := True;
    Exit;
  end;

  repeat
    DownloadPage.Clear;
    DownloadPage.Add('{#PyUrl}', 'python.tar.gz', '{#PySha256}');
    DownloadPage.Show;
    Err := '';
    try
      try
        DownloadPage.Download;
        Result := True;
      except
        Err := GetExceptionMessage;
        Result := False;
      end;
    finally
      DownloadPage.Hide;
    end;
    if Result then
    begin
      WriteLog('Python downloaded, SHA256 verified');
      Exit;
    end;
    if DownloadPage.AbortedByUser then
    begin
      WriteLog('Python download cancelled by the user');
      Exit;
    end;
    WriteLog('Python download failed: ' + Err);
    if (Pos(SetupMessage(msgVerificationFileHashIncorrect), Err) > 0) or (Pos('hash', Lowercase(Err)) > 0) then
      Body := FmtMessage(CustomMessage('MsgErrPyHash'), [LogLocation])
    else
      Body := FmtMessage(CustomMessage('MsgErrPyNetwork'), [LogLocation]);
    { Nothing is installed yet (the files are copied after this page), so
      the "not installed completely" title would contradict the body. }
    if not ErrorScreen(CustomMessage('MsgErrTitleNotStarted'), Body) then
    begin
      CloseSetup;
      Exit;
    end;
  until False;
end;

{ ---------------------------------------------------------------------------
  Installing page: stage line, progress, details.
  --------------------------------------------------------------------------- }

{ The ONLY writer of the status line. Callers pass fixed texts (MsgStage*,
  MsgPyUnpacking), never a raw setup.ps1 line. }
procedure SetStatus(const S: String);
begin
  WizardForm.StatusLabel.Caption := S;
  WizardForm.FilenameLabel.Caption := '';
  WriteLog('status: ' + S);
end;

procedure SetProgress(P: Integer);
begin
  { Forward only: skipped stages just jump ahead. }
  if P > ProgressPos then
  begin
    ProgressPos := P;
    WizardForm.ProgressGauge.Position := P;
  end;
end;

{ One scale for everything after the file copy (T16 finding 30): each stage
  puts the bar where it STARTS, in proportion to how long the stages before
  it usually take (the PyTorch download, "engine 2/4", is by far the
  longest; then the other engine packages and the summarization wheels,
  "gui 3/4"). setup.ps1's two "N/4" counters stay machine-readable only: the
  status line shows no part numbers, and both "4/4" steps (pip check) read
  "Checking the installed packages". SetProgress only moves forward, so a
  Retry or "Reinstall cleanly", which repeat stages, never move the bar back.
  Order: Python 2, start 3, check 4, shortcuts 6, engine 8/10/45/62,
  gui 65/67/80/90, shortcuts-final 94, summary 97, done 100. }
procedure HandleStage(const Name: String);
var
  N: Integer;
begin
  if Name = 'check' then
  begin
    SetStatus(CustomMessage('MsgStageCheck'));
    SetProgress(4);
  end
  else if Name = 'shortcuts' then
  begin
    SetStatus(CustomMessage('MsgStageShortcuts'));
    SetProgress(6);
  end
  else if (Length(Name) = 10) and (Copy(Name, 1, 7) = 'engine ') and (Copy(Name, 9, 2) = '/4') then
  begin
    N := StrToIntDef(Copy(Name, 8, 1), 0);
    case N of
      1: begin SetStatus(CustomMessage('MsgStageEngine')); SetProgress(8); end;
      2: begin SetStatus(CustomMessage('MsgStageEngine')); SetProgress(10); end;
      3: begin SetStatus(CustomMessage('MsgStageEngine')); SetProgress(45); end;
      4: begin SetStatus(CustomMessage('MsgStageVerify')); SetProgress(62); end;
    end;
  end
  else if (Length(Name) = 7) and (Copy(Name, 1, 4) = 'gui ') and (Copy(Name, 6, 2) = '/4') then
  begin
    N := StrToIntDef(Copy(Name, 5, 1), 0);
    case N of
      1: begin SetStatus(CustomMessage('MsgStageGui')); SetProgress(65); end;
      2: begin SetStatus(CustomMessage('MsgStageGui')); SetProgress(67); end;
      3: begin SetStatus(CustomMessage('MsgStageGui')); SetProgress(80); end;
      4: begin SetStatus(CustomMessage('MsgStageVerify')); SetProgress(90); end;
    end;
  end
  else if Name = 'shortcuts-final' then
  begin
    SetStatus(CustomMessage('MsgStageShortcutsFinal'));
    SetProgress(94);
  end
  else if Name = 'summary' then
  begin
    SetStatus(CustomMessage('MsgStageSummary'));
    SetProgress(97);
  end
  else
    WriteLog('unknown stage ignored: ' + Name);
end;

procedure OnSetupLine(const S: String; const Error, FirstLine: Boolean);
var
  T: String;
begin
  { Inno 6.7.4 wraps every Exec* call in a TWindowDisabler (Setup.ScriptFunc.pas:
    "Disable windows so the user can't utilize our UI during the InstExec
    call"): the wizard still repaints, but ignores clicks, so "Show details"
    did nothing (installer task 15, bug 6). Re-enable only the wizard window;
    the disabler re-enables everything when setup.ps1 ends. Safe here: Cancel
    is disabled for this phase, the wizard's Close does nothing during
    ssPostInstall, and DetailsClick only toggles visibility. Every line, not
    just the first: a no-op once the window is enabled. }
  EnableWindow(WizardForm.Handle, 1);
  WriteLog('setup.ps1: ' + S);
  DetailsMemo.Lines.Add(S);
  if DetailsMemo.Lines.Count > 2000 then
    DetailsMemo.Lines.Delete(0);
  T := Trim(S);
  if Copy(T, 1, 8) = '[STAGE] ' then
  begin
    { pip check output follows "[STAGE] engine 4/4" / "gui 4/4" (T16 finding 27). }
    InCheckStage := (T = '[STAGE] engine 4/4') or (T = '[STAGE] gui 4/4');
    if InCheckStage then
    begin
      CheckLines := '';
      CheckLineCount := 0;
      PackagesDamaged := False;
    end;
    HandleStage(Trim(Copy(T, 9, Length(T))));
  end
  else if Copy(T, 1, 7) = '[FAIL] ' then
  begin
    InCheckStage := False;
    LastFail := Trim(Copy(T, 8, Length(T)));
  end
  else if Copy(T, 1, 13) = '[BROKEN-ENV] ' then
  begin
    { Only the two known names ever reach a setup.ps1 command line. }
    T := Trim(Copy(T, 14, Length(T)));
    if (T = 'venv312') or (T = 'venv_gui') then
      BrokenEnv := T
    else
      WriteLog('unknown environment ignored: ' + T);
  end
  else if Pos('[warn] Could not save the interface language', T) = 1 then
  begin
    { Save-UiLanguage in setup.ps1: the install still succeeds (exit 0). }
    InCheckStage := False;
    LangSaveFailed := True;
  end
  else if InCheckStage then
  begin
    if Copy(T, 1, 1) = '[' then
    begin
      { "[..] Step 4/4" stays; any other marker ("[ok] ...") ends the check output. }
      if Copy(T, 1, 4) <> '[..]' then
        InCheckStage := False;
    end
    else if (T <> '') and (Pos('No broken requirements', T) <> 1) then
    begin
      CheckLineCount := CheckLineCount + 1;
      if CheckLineCount <= 3 then
      begin
        if CheckLines <> '' then
          CheckLines := CheckLines + #13#10;
        CheckLines := CheckLines + T;
      end;
      if Pos('is not supported on this platform', T) > 0 then
        PackagesDamaged := True;
    end;
  end;
end;

procedure DetailsClick(Sender: TObject);
begin
  DetailsMemo.Visible := not DetailsMemo.Visible;
  if DetailsMemo.Visible then
    DetailsButton.Caption := CustomMessage('MsgBtnHideDetails')
  else
    DetailsButton.Caption := CustomMessage('MsgBtnShowDetails');
end;

{ Up to 3 "pip check" lines under "Details:", then the log location; either
  part may be empty, and an empty part leaves no blank line behind. }
function CheckDetailsAndLog: String;
begin
  Result := '';
  if CheckLines <> '' then
    Result := FmtMessage(CustomMessage('MsgErrDetails'), [CheckLines]);
  if LogLocation <> '' then
  begin
    if Result <> '' then
      Result := Result + #13#10#13#10;
    Result := Result + LogLocation;
  end;
end;

function SetupExitText(Rc: Integer): String;
begin
  case Rc of
    2: Result := FmtMessage(CustomMessage('MsgErrExit2'), [LogLocation, LastFail]);
    3: Result := FmtMessage(CustomMessage('MsgErrExit3'), [LogLocation]);
    4: Result := FmtMessage(CustomMessage('MsgErrExit4'), [LogLocation]);
    5:
      { Damaged packages (pip check "not supported on this platform") make
        "Reinstall cleanly" the default button; Retry cannot help then. Same
        condition as the error screen's CleanDefault argument. }
      if PackagesDamaged and (BrokenEnv <> '') then
        Result := FmtMessage(CustomMessage('MsgErrExit5Damaged'), [CheckDetailsAndLog])
      else
        Result := FmtMessage(CustomMessage('MsgErrExit5'), [CheckDetailsAndLog]);
  else
    Result := FmtMessage(CustomMessage('MsgErrExitOther'), [LogLocation, IntToStr(Rc)]);
  end;
  Result := Trim(Result);
end;

{ The finish page's own text after a failure: it has no Retry button, so it
  never says "press Retry" (T16 finding 28). After exit 5 a plain re-run
  repeats the same check, so it does not promise to continue where it stopped. }
function FinishFailText(Rc: Integer): String;
begin
  if Rc = 5 then
    Result := FmtMessage(CustomMessage('MsgFinishFailBodyDamaged'), [CheckDetailsAndLog])
  else
    Result := FmtMessage(CustomMessage('MsgFinishFailBody'), [LogLocation]);
  Result := Trim(Result);
end;

{ CleanEnv: '' or the one venv the user asked to reinstall cleanly. }
function RunSetupOnce(RecreateStale: Boolean; const CleanEnv: String; var Rc: Integer): Boolean;
var
  Params: String;
begin
  Params := '-NoProfile -ExecutionPolicy Bypass -File ' + Q(AppRoot + '\setup.ps1') +
    ' -FromInstaller -RepairBroken -CreateShortcut -PythonExe ' + Q(AppRoot + '\python\python.exe');
  if LocaleName(AppLanguage) <> '' then
    Params := Params + ' -UiLanguage ' + AppLanguage;
  if RecreateStale then
  begin
    Params := Params + ' -RecreateStale';
    WriteLog('run setup.ps1 with -RecreateStale');
  end
  else
    WriteLog('run setup.ps1');
  { "Reinstall cleanly" only: a run killed midway can leave package files
    truncated that pip still counts as installed, so finishing the venv
    (NET-5) repeats the same exit 5. Never automatic: rebuilding venv312
    downloads torch (~2.5 GB) again (T16 finding 26, user decision 1 = b). }
  if (CleanEnv = 'venv312') or (CleanEnv = 'venv_gui') then
  begin
    Params := Params + ' -RecreateVenv ' + CleanEnv;
    WriteLog('run setup.ps1 with -RecreateVenv ' + CleanEnv);
  end;
  Rc := -1;
  try
    // Working folder = Setup's temp folder: no child inherits the folder Setup was started from.
    Result := ExecAndLogOutput(PowerShellExe, Params, ExpandConstant('{tmp}'), SW_HIDE, ewWaitUntilTerminated, Rc, @OnSetupLine);
  except
    WriteLog('setup.ps1 did not start: ' + GetExceptionMessage);
    Result := False;
  end;
  WriteLog('setup.ps1 exit code: ' + IntToStr(Rc));
end;

procedure PrepareInstallingPage;
begin
  WizardForm.ProgressGauge.Min := 0;
  WizardForm.ProgressGauge.Max := 100;
  WizardForm.ProgressGauge.Position := 0;
  ProgressPos := 0;
  InstallNote.Visible := True;
  DetailsButton.Visible := True;
end;

{ '' keeps settings.json as it is. Silent runs change it only with an
  explicit /LANG= (design decision В2). }
function ChosenAppLanguage: String;
begin
  if WizardSilent then
  begin
    if ParamValue('/LANG=') <> '' then
      Result := ActiveLanguage
    else if (AppLanguageSource = '') or (AppLanguageSource = 'settings') then
      { settings.json exists (the app keeps its language; an unreadable file
        means English) or the helper failed (no saved language = English):
        nothing to write. }
      Result := ''
    else
      Result := CurrentAppLanguage;
  end
  else if LanguagePageNeeded and (LanguagePage.SelectedValueIndex = 0) then
    Result := ''
  else if (AppLanguageSource = 'settings') and (CurrentAppLanguage = ActiveLanguage) then
    { Already the app's language: writing it again could only fail on an
      unreadable file and show a needless warning. }
    Result := ''
  else
    Result := ActiveLanguage;
end;

procedure DoPostInstallSteps;
var
  Rc, Choice: Integer;
  Ok: Boolean;
  Body, CleanEnv: String;
begin
  SetupOk := False;
  PythonReplaced := False;
  PrepareInstallingPage;
  AppLanguage := ChosenAppLanguage;
  if AppLanguage = '' then
    WriteLog('language: unchanged')
  else
    WriteLog('language: ' + AppLanguage);

  if NeedPython then
    repeat
      SetStatus(CustomMessage('MsgPyUnpacking'));
      SetProgress(2);
      Ok := RunHelper('-Action InstallPython -Root ' + Q(AppRoot) +
        ' -Archive ' + Q(ExpandConstant('{tmp}\python.tar.gz')) +
        ' -Version {#PyVersion} -Sha256 {#PySha256}', HelperInstallPythonSec, Rc);
      if Ok and (Rc = 0) and (FirstResult('OK,FAIL') = 'OK') then
      begin
        PythonReplaced := True;
        Break;
      end;
      Body := Trim(FmtMessage(CustomMessage('MsgErrPyInstall'), [LogLocation]));
      if not ErrorScreen(CustomMessage('MsgErrTitle'), Body) then
      begin
        { -1: not a setup.ps1 exit code; a re-run continues from here. }
        FailText := FinishFailText(-1);
        Exit;
      end;
    until False;

  { A replaced Python makes the old venvs stale. Every run, each Retry too,
    passes -RecreateStale: setup.ps1 rebuilds only a venv the new Python did
    not create (each venv records its base Python), so a retry keeps what a
    failed run already built and finishes it via -RepairBroken and the venv
    markers (task 15, NET-5: plain -Recreate on a retry deleted a venv312
    with torch already in it).
    That premise fails for a run that was killed midway (T16 finding 26):
    the venv is ours and unfinished, but some package files may be
    truncated while pip still counts them as installed, so every Retry ends
    in the same exit 5. setup.ps1 then names the venv ([BROKEN-ENV]) and the
    error screen offers "Reinstall cleanly" for that one venv. }
  CleanEnv := '';
  repeat
    LastFail := '';
    BrokenEnv := '';
    LangSaveFailed := False;
    InCheckStage := False;
    CheckLines := '';
    CheckLineCount := 0;
    PackagesDamaged := False;
    SetStatus(CustomMessage('MsgStageStarting'));
    SetProgress(3);
    Ok := RunSetupOnce(PythonReplaced, CleanEnv, Rc);
    CleanEnv := '';
    if Ok and (Rc = 0) then
    begin
      SetupOk := True;
      Break;
    end;
    Body := SetupExitText(Rc);
    Choice := ErrorScreenChoice(CustomMessage('MsgErrTitle'), Body,
      (Rc = 5) and (BrokenEnv <> ''), PackagesDamaged);
    if Choice = ErrChoiceClose then
    begin
      FailText := FinishFailText(Rc);
      Exit;
    end;
    if Choice = ErrChoiceClean then
      CleanEnv := BrokenEnv;
  until False;
  SetProgress(100);
end;

{ Bytes of the files in Dir and below. A junction or symbolic link
  (FILE_ATTRIBUTE_REPARSE_POINT) is neither entered nor counted: setup.ps1
  never makes one, and following one could count another folder or loop. }
function TreeBytes(const Dir: String): Int64;
var
  FindRec: TFindRec;
begin
  Result := 0;
  if FindFirst(Dir + '\*', FindRec) then
  try
    repeat
      if (FindRec.Name <> '.') and (FindRec.Name <> '..') and ((FindRec.Attributes and $400) = 0) then
      begin
        if (FindRec.Attributes and FILE_ATTRIBUTE_DIRECTORY) <> 0 then
          Result := Result + TreeBytes(Dir + '\' + FindRec.Name)
        else
          Result := Result + Int64(FindRec.SizeHigh) * 65536 * 65536 + Int64(FindRec.SizeLow);
      end;
    until not FindNext(FindRec);
  finally
    FindClose(FindRec);
  end;
end;

{ "Installed apps" size (T16 finding 31): the Scribby folder as it is now,
  measured after setup.ps1, whatever its result: the program files, the
  private Python, venv312, venv_gui and unins000.*. NOT included (outside the
  folder): speech and summary models (downloaded later by Scribby into the
  user's model cache), settings, transcripts, pip's cache. EstimatedSize is
  in KB. Nothing is written if the folder cannot be read. }
procedure WriteEstimatedSize;
var
  Kb: Int64;
  Value: Cardinal;
begin
  { Only into the entry [Registry] wrote: never a key of its own. }
  if (not DirExists(AppRoot)) or (not RegKeyExists(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Uninstall\Scribby')) then
    Exit;
  Kb := TreeBytes(AppRoot) div 1024;
  if Kb <= 0 then
    Exit;
  if Kb > 2147483647 then
    Kb := 2147483647;
  Value := Kb;
  if RegWriteDWordValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Uninstall\Scribby', 'EstimatedSize', Value) then
    WriteLog('EstimatedSize: ' + IntToStr(Kb) + ' KB')
  else
    WriteLog('EstimatedSize not written');
end;

{ Python + setup.ps1 cannot be cancelled midway (Inno ignores Cancel during
  Exec, task 6), so the button is off for the whole phase and says so via
  MsgInstallNote; CancelButtonClick refuses it on wpInstalling as well. }
procedure DoPostInstall;
var
  WasEnabled: Boolean;
begin
  WasEnabled := WizardForm.CancelButton.Enabled;
  WizardForm.CancelButton.Enabled := False;
  try
    DoPostInstallSteps;
    WriteEstimatedSize;
  finally
    WizardForm.CancelButton.Enabled := WasEnabled;
  end;
end;

function SetupSucceeded: Boolean;
begin
  Result := SetupOk;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  Rc: Integer;
begin
  if CurStep = ssInstall then
  begin
    { Before the copy: drop files of the old release the new one no longer has. }
    if DirExists(AppRoot) then
    begin
      ExtractTemporaryFile('scribby-new-manifest.txt');
      RunHelper('-Action PruneStale -Root ' + Q(AppRoot) +
        ' -NewManifest ' + Q(ExpandConstant('{tmp}\scribby-new-manifest.txt')), HelperPruneSec, Rc);
    end;
  end
  else if CurStep = ssPostInstall then
    DoPostInstall
  else if CurStep = ssDone then
  begin
    if SetupOk then
      WriteLog('finished: ok')
    else
      WriteLog('finished: not complete');
  end;
end;

{ ---------------------------------------------------------------------------
  Wizard
  --------------------------------------------------------------------------- }

{ The welcome text in full. WelcomeLabel2 has a fixed height down to the
  bottom of the page and cuts off what does not fit, and the Russian text
  did not (installer task 15, UX-1). If the wrapped text is taller than the
  room left, a borderless read-only memo in the page colour takes the
  label's place and scrolls. }
procedure FitWelcomeText;
var
  Lbl: TNewStaticText;
  Memo: TNewMemo;
  Room: Integer;
begin
  Lbl := WizardForm.WelcomeLabel2;
  { The room Inno gave the label: from below the title to the page bottom. }
  Room := Lbl.Height;
  WizardForm.AdjustLabelHeight(Lbl);
  if Lbl.Height <= Room then
    Exit;
  WriteLog('welcome text taller than the page; shown in a scrolling box');
  Memo := TNewMemo.Create(WizardForm);
  Memo.Parent := WizardForm.WelcomePage;
  Memo.SetBounds(Lbl.Left, Lbl.Top, Lbl.Width, Room);
  Memo.BorderStyle := bsNone;
  Memo.Color := WizardForm.WelcomePage.Color;
  Memo.Font := Lbl.Font;
  Memo.ReadOnly := True;
  Memo.WordWrap := True;
  Memo.ScrollBars := ssVertical;
  Memo.Text := Lbl.Caption;
  Lbl.Visible := False;
end;

procedure InitializeWizard;
var
  Delta, Y: Integer;
begin
  WizardCreated := True;
  { Welcome / update / repair }
  if VersionState = 'NEWER' then
  begin
    WizardForm.WelcomeLabel1.Caption := FmtMessage(CustomMessage('MsgUpdateTitle'), [InstalledVersion, '{#AppVersion}']);
    WizardForm.WelcomeLabel2.Caption := FmtMessage(CustomMessage('MsgUpdateBody'), [InstalledVersion, '{#AppVersion}']);
  end
  else if (VersionState = 'SAME') or (VersionState = 'UNKNOWN') then
  begin
    WizardForm.WelcomeLabel1.Caption := FmtMessage(CustomMessage('MsgRepairTitle'), ['{#AppVersion}']);
    WizardForm.WelcomeLabel2.Caption := FmtMessage(CustomMessage('MsgRepairBody'), ['{#AppVersion}']);
  end
  else
  begin
    WizardForm.WelcomeLabel1.Caption := FmtMessage(CustomMessage('MsgWelcomeTitle'), ['{#AppVersion}', AppRoot]);
    WizardForm.WelcomeLabel2.Caption := FmtMessage(CustomMessage('MsgWelcomeBody'), ['{#AppVersion}', AppRoot]);
  end;
  FitWelcomeText;

  { "Scribby interface language": only on an update whose settings.json language differs
    from the one picked in Inno's language dialog (ShouldSkipPage). }
  LanguagePage := CreateInputOptionPage(wpWelcome, CustomMessage('MsgLangPageTitle'),
    CustomMessage('MsgLangPageDesc'), CustomMessage('MsgLangPageQuestion'), True, False);
  LanguagePage.Add(FmtMessage(CustomMessage('MsgLangKeep'), [LocaleName(CurrentAppLanguage)]));
  LanguagePage.Add(FmtMessage(CustomMessage('MsgLangSwitch'), [LocaleName(ActiveLanguage)]));
  LanguagePage.SelectedValueIndex := 0;

  { Ready page (UpdateReadyMemo): the long lines, the install path above all
    and the Russian text, wrap instead of running past the box's right edge
    (T16 finding 2a). A path without spaces wraps at the box edge. }
  WizardForm.ReadyMemo.WordWrap := True;
  WizardForm.ReadyMemo.ScrollBars := ssVertical;

  { License page: what gets downloaded, above the GPL text. }
  WizardForm.LicenseLabel1.Caption := CustomMessage('MsgLicenseNote');
  Delta := WizardForm.AdjustLabelHeight(WizardForm.LicenseLabel1);
  WizardForm.LicenseMemo.Top := WizardForm.LicenseMemo.Top + Delta;
  WizardForm.LicenseMemo.Height := WizardForm.LicenseMemo.Height - Delta;

  { Preflight page }
  NextWidth0 := WizardForm.NextButton.Width;
  PreflightPage := CreateCustomPage(wpLicense, CustomMessage('MsgPreflightTitle'), '');
  PreflightRetryButton := TNewButton.Create(PreflightPage);
  PreflightRetryButton.Parent := PreflightPage.Surface;
  PreflightRetryButton.Caption := CustomMessage('MsgBtnRetry');
  PreflightRetryButton.Width := WizardForm.CalculateButtonWidth([PreflightRetryButton.Caption]);
  PreflightRetryButton.Height := ScaleY(23);
  PreflightRetryButton.Left := 0;
  PreflightRetryButton.Top := PreflightPage.SurfaceHeight - PreflightRetryButton.Height;
  PreflightRetryButton.Visible := False;
  PreflightRetryButton.OnClick := @PreflightRetryClick;
  PreflightMemo := TNewMemo.Create(PreflightPage);
  PreflightMemo.Parent := PreflightPage.Surface;
  PreflightMemo.Left := 0;
  PreflightMemo.Top := 0;
  PreflightMemo.Width := PreflightPage.SurfaceWidth;
  PreflightMemo.Height := PreflightRetryButton.Top - ScaleY(8);
  PreflightMemo.ReadOnly := True;
  PreflightMemo.WordWrap := True;
  PreflightMemo.ScrollBars := ssVertical;

  { Python download page }
  DownloadPage := CreateDownloadPage(CustomMessage('MsgPyDownloadCaption'), CustomMessage('MsgPyDownloadDesc'), nil);
  DownloadPage.ShowBaseNameInsteadOfUrl := True;

  { Installing page: note, details toggle, raw output (details only). }
  Y := WizardForm.ProgressGauge.Top + WizardForm.ProgressGauge.Height + ScaleY(12);
  InstallNote := TNewStaticText.Create(WizardForm);
  InstallNote.Parent := WizardForm.InstallingPage;
  InstallNote.AutoSize := False;
  InstallNote.WordWrap := True;
  InstallNote.Left := WizardForm.ProgressGauge.Left;
  InstallNote.Top := Y;
  InstallNote.Width := WizardForm.ProgressGauge.Width;
  InstallNote.Height := ScaleY(16);
  InstallNote.Caption := CustomMessage('MsgInstallNote');
  WizardForm.AdjustLabelHeight(InstallNote);
  InstallNote.Visible := False;

  DetailsButton := TNewButton.Create(WizardForm);
  DetailsButton.Parent := WizardForm.InstallingPage;
  DetailsButton.Caption := CustomMessage('MsgBtnShowDetails');
  DetailsButton.Width := WizardForm.CalculateButtonWidth([CustomMessage('MsgBtnShowDetails'), CustomMessage('MsgBtnHideDetails')]);
  DetailsButton.Height := ScaleY(23);
  DetailsButton.Left := InstallNote.Left;
  DetailsButton.Top := InstallNote.Top + InstallNote.Height + ScaleY(8);
  DetailsButton.OnClick := @DetailsClick;
  DetailsButton.Visible := False;

  DetailsMemo := TNewMemo.Create(WizardForm);
  DetailsMemo.Parent := WizardForm.InstallingPage;
  DetailsMemo.Left := InstallNote.Left;
  DetailsMemo.Top := DetailsButton.Top + DetailsButton.Height + ScaleY(6);
  DetailsMemo.Width := InstallNote.Width;
  DetailsMemo.Height := WizardForm.InstallingPage.Height - DetailsMemo.Top - ScaleY(4);
  if DetailsMemo.Height < ScaleY(60) then
    DetailsMemo.Height := ScaleY(60);
  DetailsMemo.ReadOnly := True;
  DetailsMemo.WordWrap := False;
  DetailsMemo.ScrollBars := ssBoth;
  DetailsMemo.Visible := False;

  { Finish page: "Open log" (warnings or failure). }
  FinishLogButton := TNewButton.Create(WizardForm);
  FinishLogButton.Parent := WizardForm.FinishedPage;
  FinishLogButton.Caption := CustomMessage('MsgBtnOpenLog');
  FinishLogButton.Width := WizardForm.CalculateButtonWidth([FinishLogButton.Caption]);
  FinishLogButton.Height := ScaleY(23);
  FinishLogButton.OnClick := @OpenLogClick;
  FinishLogButton.Visible := False;

  FinishMemo := TNewMemo.Create(WizardForm);
  FinishMemo.Parent := WizardForm.FinishedPage;
  FinishMemo.ReadOnly := True;
  FinishMemo.WordWrap := True;
  FinishMemo.ScrollBars := ssVertical;
  FinishMemo.Visible := False;
end;

function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := False;
  if PageID = LanguagePage.ID then
    Result := not LanguagePageNeeded;
end;

function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo, MemoTypeInfo,
  MemoComponentsInfo, MemoGroupInfo, MemoTasksInfo: String): String;
begin
  Result := FmtMessage(CustomMessage('MsgReadyBody'), [AppRoot]);
end;

{ The preflight warnings plus setup.ps1's own: one line each. }
function FinishWarnTexts: String;
begin
  Result := WarnTexts;
  if SetupOk and LangSaveFailed then
  begin
    if Result <> '' then
      Result := Result + #13#10;
    Result := Result + CustomMessage('MsgWarnUiLanguageNotSaved');
  end;
end;

{ Height of the Launch check box row, from the caption in the page font. }
function RunRowHeight: Integer;
var
  Probe: TNewStaticText;
begin
  Probe := TNewStaticText.Create(WizardForm);
  try
    Probe.Visible := False;
    Probe.Parent := WizardForm.FinishedPage;
    Probe.AutoSize := True;
    Probe.Caption := CustomMessage('MsgFinishLaunch');
    Result := Probe.Height;
  finally
    Probe.Free;
  end;
  if Result < ScaleY(13) then
    Result := ScaleY(13);
  Result := Result + ScaleY(8);
end;

procedure ShowFinish;
var
  Heading, Body, Warnings: String;
  Delta, Bottom, Below, TextBottom: Integer;
begin
  Warnings := FinishWarnTexts;
  if SetupOk then
  begin
    if VersionState = 'NEWER' then
    begin
      Heading := FmtMessage(CustomMessage('MsgFinishUpdatedTitle'), ['{#AppVersion}']);
      Body := CustomMessage('MsgFinishUpdatedModels');
    end
    else
    begin
      Heading := CustomMessage('MsgFinishTitle');
      Body := CustomMessage('MsgFinishModels');
    end;
    if Warnings <> '' then
      Body := Body + #13#10#13#10 + FmtMessage(CustomMessage('MsgFinishWarnings'), [Warnings]);
  end
  else
  begin
    Heading := CustomMessage('MsgErrTitle');
    Body := FailText;
    if Body = '' then
      Body := LogLocation;
  end;
  WizardForm.FinishedHeadingLabel.Caption := Heading;
  Delta := WizardForm.AdjustLabelHeight(WizardForm.FinishedHeadingLabel);
  WizardForm.FinishedLabel.Top := WizardForm.FinishedLabel.Top + Delta;
  WizardForm.RunList.Top := WizardForm.RunList.Top + Delta;
  WizardForm.FinishedLabel.Caption := Body;
  Delta := WizardForm.AdjustLabelHeight(WizardForm.FinishedLabel);
  WizardForm.RunList.Top := WizardForm.RunList.Top + Delta;

  FinishLogButton.Visible := (LogPath <> '') and ((not SetupOk) or (Warnings <> ''));
  if not FinishLogButton.Visible then
    Exit;
  { Top to bottom from measured heights: text, "Open log", the Launch check
    box. A fixed button at the page bottom covered the text's last line
    (T16 finding 28) or, under a long warning, the check box (VM E10/E12).
    Text too tall for the rest: the same text in a scrolling box. }
  Bottom := WizardForm.FinishedPage.Height - ScaleY(8);
  Below := ScaleY(8) + FinishLogButton.Height;
  if WizardForm.RunList.Items.Count > 0 then
    Below := Below + ScaleY(8) + RunRowHeight;
  TextBottom := WizardForm.FinishedLabel.Top + WizardForm.FinishedLabel.Height;
  if TextBottom + Below > Bottom then
  begin
    FinishMemo.Left := WizardForm.FinishedLabel.Left;
    FinishMemo.Top := WizardForm.FinishedLabel.Top;
    FinishMemo.Width := WizardForm.FinishedLabel.Width;
    FinishMemo.Height := Bottom - Below - FinishMemo.Top;
    if FinishMemo.Height < ScaleY(48) then
      FinishMemo.Height := ScaleY(48);
    FinishMemo.Text := Body;
    FinishMemo.Visible := True;
    WizardForm.FinishedLabel.Visible := False;
    TextBottom := FinishMemo.Top + FinishMemo.Height;
    WriteLog('finish text shown in a scrolling box');
  end;
  FinishLogButton.Left := WizardForm.FinishedLabel.Left;
  FinishLogButton.Top := TextBottom + ScaleY(8);
  WizardForm.RunList.Top := FinishLogButton.Top + FinishLogButton.Height + ScaleY(8);
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  { Inno sets each page's captions itself, but not the widths. }
  RestoreNavButtons;
  if CurPageID = PreflightPage.ID then
    RunPreflight
  else if CurPageID = wpFinished then
    ShowFinish;
end;

{ /DIR= (or a /LOADINF file) could point the app folder somewhere else while
  the checks, the helper and setup.ps1 all use AppRoot: refuse to install
  rather than split the installation over two folders. }
function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if CompareText(RemoveBackslashUnlessRoot(ExpandConstant('{app}')), AppRoot) <> 0 then
  begin
    WriteLog('refused: install folder differs from the fixed folder');
    Result := FmtMessage(CustomMessage('MsgErrCustomDir'), [AppRoot]);
  end;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if CurPageID = PreflightPage.ID then
    Result := PreflightPassed
  else if CurPageID = wpReady then
    Result := PreparePython;
end;

procedure DeinitializeSetup;
begin
  WriteLog('installer closed');
  if HelperLines <> nil then
    HelperLines.Free;
end;

{ ===========================================================================
  Uninstaller (unins000.exe; windowed uninstall design, option A)

  Inno only shows windows here. uninstall.ps1 -FromUninstaller, started
  hidden, decides and deletes everything; Inno deletes nothing of Scribby's
  ([Files] uninsneveruninstall) except its own unins000.* and, once empty,
  the folder ([Dirs] uninsalwaysuninstall). Started by the Installed apps
  entry as "/SILENT /SCRIBBYUI" (no Inno question, our windows) or
  "/VERYSILENT" (no windows, models deleted). The language is the one the
  install used. Log: %TEMP%\scribby-uninstall-<stamp>.log, deleted after a
  full removal with nothing kept ([KEPT] lines) and kept (and shown)
  otherwise.
  =========================================================================== }

const
  UnScreenDone = 0;
  UnScreenPart = 1;
  UnScreenFail = 2;
  UnScreenStay = 3;   { Live recordings had no safe folder: no Retry (it cannot help) }
  KeptShown = 5;      { kept paths listed on the done screen; the log has all }
  TokenPageUrl = 'https://huggingface.co/settings/tokens';

function HasParam(const Name: String): Boolean;
var
  I: Integer;
begin
  Result := False;
  for I := 1 to ParamCount do
    if CompareText(ParamStr(I), Name) = 0 then
    begin
      Result := True;
      Exit;
    end;
end;

{ Bytes -> "7.2 GB" / "7,2 ГБ" (the decimal sign and units come from the
  install language). }
function FormatBytes(const Text: String): String;
var
  B, Tenths: Int64;
begin
  B := StrToInt64Def(Text, 0);
  if B >= 1073741824 then
  begin
    Tenths := (B * 10 + 536870912) div 1073741824;
    Result := IntToStr(Tenths div 10) + CustomMessage('UnDecimalSep') + IntToStr(Tenths mod 10);
    Result := FmtMessage(CustomMessage('UnSizeGB'), [Result]);
  end
  else if B >= 1048576 then
    Result := FmtMessage(CustomMessage('UnSizeMB'), [IntToStr((B + 524288) div 1048576)])
  else
    Result := FmtMessage(CustomMessage('UnSizeKB'), [IntToStr((B + 1023) div 1024)]);
end;

{ scribby-uninstall-<yyyymmdd-hhnnss>.log in TempDir, created fresh (never
  appended to an existing file); a random suffix only if that name is taken.
  Matches uninstall.ps1's -LogName pattern. '' (no log) if no name is free. }
function NewUninstallLogPath(const TempDir: String): String;
var
  Lines: TArrayOfString;
  Attempt: Integer;
begin
  SetArrayLength(Lines, 1);
  Lines[0] := GetDateTimeString('hh:nn:ss', '-', ':') + ' log created';
  for Attempt := 1 to 10 do
  begin
    Result := AddBackslash(TempDir) + 'scribby-uninstall-' + GetDateTimeString('yyyymmdd-hhnnss', '-', ':');
    if Attempt > 1 then
      Result := Result + '-' + Lowercase(Format('%.4x%.4x', [Random($10000), Random($10000)]));
    Result := Result + '.log';
    if not FileExists(Result) and not DirExists(Result) then
      if SaveStringsToUTF8FileWithoutBOM(Result, Lines, False) then
        Exit;
  end;
  Result := '';
end;

function WithLog(const Body: String): String;
begin
  Result := Body;
  if LogPath <> '' then
    Result := Result + #13#10#13#10 + FmtMessage(CustomMessage('UnLogLocation'), [LogPath]);
end;

{ The ONLY writer of the uninstall status line; callers pass fixed texts. }
procedure SetUnStatus(const S: String);
begin
  WriteLog('status: ' + S);
  if UnUiProgress then
    UninstallProgressForm.StatusLabel.Caption := S;
end;

procedure SetUnProgress(P: Integer);
begin
  if UnUiProgress and (P > UnProgressPos) then
  begin
    UnProgressPos := P;
    UninstallProgressForm.ProgressBar.Position := P;
  end;
end;

procedure HandleUnStage(const Name: String);
begin
  if Name = 'live' then
  begin
    SetUnStatus(CustomMessage('UnStLive'));
    SetUnProgress(10);
  end
  else if Name = 'data' then
  begin
    SetUnStatus(CustomMessage('UnStData'));
    SetUnProgress(20);
  end
  else if Name = 'models' then
  begin
    SetUnStatus(FmtMessage(CustomMessage('UnStModels'), [PlanModels]));
    SetUnProgress(35);
  end
  else if Name = 'program' then
  begin
    SetUnStatus(FmtMessage(CustomMessage('UnStProgram'), [PlanProgram]));
    SetUnProgress(55);
  end
  else if Name = 'entries' then
  begin
    SetUnStatus(CustomMessage('UnStFinish'));
    SetUnProgress(90);
  end
  else
    WriteLog('unknown stage ignored: ' + Name);
end;

{ "[PROGRESS] program <percent>" while uninstall.ps1 deletes the program
  files: the bar moves from that stage's 55 to the next one's 90 (T16
  finding 25: it stood still for minutes). Anything else is ignored. }
procedure HandleUnProgress(const Rest: String);
var
  P: Integer;
begin
  if Copy(Rest, 1, 8) <> 'program ' then
    Exit;
  P := StrToIntDef(Trim(Copy(Rest, 9, Length(Rest))), -1);
  if (P >= 0) and (P <= 100) then
    SetUnProgress(55 + (P * 35) div 100);
end;

procedure OnUninstallLine(const S: String; const Error, FirstLine: Boolean);
var
  T: String;
begin
  { Same TWindowDisabler work-around as OnSetupLine: Exec* disables the
    progress window while uninstall.ps1 runs; re-enable it on every line so
    it does not look hung. Nothing on it can be clicked into a bad state
    (Inno keeps its Cancel button disabled while uninstalling). }
  if UnUiProgress then
    EnableWindow(UninstallProgressForm.Handle, 1);
  if Error then
  begin
    WriteLog('uninstall.ps1 (error): ' + S);
    Exit;
  end;
  WriteLog('uninstall.ps1: ' + S);
  T := Trim(S);
  if Copy(T, 1, 8) = '[STAGE] ' then
    HandleUnStage(Trim(Copy(T, 9, Length(T))))
  else if Copy(T, 1, 11) = '[PROGRESS] ' then
    HandleUnProgress(Trim(Copy(T, 12, Length(T))))
  else if (Copy(T, 1, 7) = '[PLAN] ') or (Copy(T, 1, 7) = '[KEPT] ') or (Copy(T, 1, 7) = '[LEFT] ') or
          (Copy(T, 1, 9) = '[FAILED] ') or (Copy(T, 1, 8) = '[MOVED] ') or (Copy(T, 1, 9) = '[RESULT] ') or
          (Copy(T, 1, 11) = '[STRANDED] ') or (Copy(T, 1, 7) = '[NOTE] ') then
    UnLines.Add(T);
end;

function UninstallScriptParams(DryRun: Boolean): String;
begin
  Result := '-NoProfile -ExecutionPolicy Bypass -File ' + Q(UnScript);
  if DryRun then
    Result := Result + ' -DryRun -FromUninstaller'
  else
  begin
    Result := Result + ' -FromUninstaller';
    if not DeleteModels then
      Result := Result + ' -KeepModels';
  end;
  if LogPath <> '' then
    Result := Result + ' -LogName ' + Q(ExtractFileName(LogPath));
end;

{ Runs uninstall.ps1 hidden; Rc = its exit code, or -1 if it did not start. }
procedure RunUninstallScript(const Params: String; var Rc: Integer);
var
  Ok: Boolean;
begin
  UnLines.Clear;
  Rc := -1;
  try
    // Working folder = the temp folder: the child never holds the app folder.
    Ok := ExecAndLogOutput(PowerShellExe, Params, ExpandConstant('{tmp}'), SW_HIDE, ewWaitUntilTerminated, Rc, @OnUninstallLine);
  except
    WriteLog('uninstall.ps1 did not start: ' + GetExceptionMessage);
    Ok := False;
  end;
  if not Ok then
  begin
    WriteLog('uninstall.ps1 did not run (code ' + IntToStr(Rc) + ')');
    Rc := -1;
  end;
  WriteLog('uninstall.ps1 exit code: ' + IntToStr(Rc));
end;

{ The exit code only when uninstall.ps1's own "[RESULT] <code>" line agrees
  with it; -1 otherwise (it crashed, was killed, or did not start), which
  the caller treats as "unknown". }
function ScriptResult(Rc: Integer): Integer;
begin
  Result := -1;
  if (Rc >= 0) and (UnLines.IndexOf('[RESULT] ' + IntToStr(Rc)) >= 0) then
    Result := Rc
  else
    WriteLog('no matching [RESULT] line: outcome unknown');
end;

procedure ParsePlan;
var
  I: Integer;
  P, Kind: String;
begin
  PlanProgram := '';
  PlanData := '';
  PlanTemp := '';
  PlanModels := '';
  LiveDest := '';
  LiveStayDir := '';
  PlanShortcuts := False;
  PlanRecords := False;
  PlanEntry := False;
  for I := 0 to UnLines.Count - 1 do
    if Copy(UnLines[I], 1, 7) = '[PLAN] ' then
    begin
      P := Copy(UnLines[I], 8, Length(UnLines[I]));
      Kind := FieldOf(P, 0);
      if Kind = 'program' then
        PlanProgram := FormatBytes(FieldOf(P, 2))
      else if Kind = 'data' then
        PlanData := FormatBytes(FieldOf(P, 2))
      else if Kind = 'temp' then
        PlanTemp := FormatBytes(FieldOf(P, 2))
      else if Kind = 'models' then
        PlanModels := FormatBytes(FieldOf(P, 2))
      else if Kind = 'shortcuts' then
        PlanShortcuts := True
      else if Kind = 'records' then
        PlanRecords := True
      else if Kind = 'entry' then
        PlanEntry := True
      else if Kind = 'live' then
        LiveDest := FieldOf(P, 1)   { '' = no safe folder: see live-stranded }
      else if Kind = 'live-stranded' then
      begin
        if LiveStayDir = '' then
          LiveStayDir := FieldOf(P, 1)
        else
          LiveStayDir := LiveStayDir + ', ' + FieldOf(P, 1);
      end
      else
        WriteLog('plan line not shown: ' + Kind);
    end;
end;

procedure ParseResult;
var
  I: Integer;
  P: String;
begin
  ModelsLeft := '';
  StrandedDir := '';
  RunFailed := False;
  PinLeft := False;
  if KeptItems = nil then
    KeptItems := TStringList.Create;
  KeptItems.Clear;
  for I := 0 to UnLines.Count - 1 do
    if Copy(UnLines[I], 1, 7) = '[KEPT] ' then
      KeptItems.Add(Copy(UnLines[I], 8, Length(UnLines[I])))
    else if UnLines[I] = '[NOTE] models-not-touched' then
      { uninstall.ps1's English sentence, sent as a marker: shown translated
        in the same place of the kept list. }
      KeptItems.Add(CustomMessage('UnKeptModelsNotTouched'))
    else if Copy(UnLines[I], 1, 7) = '[LEFT] ' then
    begin
      P := Copy(UnLines[I], 8, Length(UnLines[I]));
      if FieldOf(P, 0) = 'models' then
        ModelsLeft := FormatBytes(FieldOf(P, 2))
      else if FieldOf(P, 0) = 'pin' then
        PinLeft := True;
    end
    else if Copy(UnLines[I], 1, 9) = '[FAILED] ' then
      RunFailed := True
    else if Copy(UnLines[I], 1, 11) = '[STRANDED] ' then
    begin
      P := Copy(UnLines[I], 12, Length(UnLines[I]));
      if StrandedDir = '' then
        StrandedDir := P
      else
        StrandedDir := StrandedDir + ', ' + P;
    end;
end;

{ Exit 4 where the only thing left is Live recordings without a safe
  folder: a Retry cannot help, the user has to move them. }
function StrandedOnly: Boolean;
begin
  Result := (StrandedDir <> '') and not RunFailed;
end;

{ Centered on the progress window while it is shown; else Inno's default.
  Inno frees that window after the deleting step: a call on it then fails
  with "Could not call proc", which the try/except below does NOT catch
  (hand test 2026-12-08). Hence ProgressFormReady (cleared in
  CurUninstallStepChanged from usPostUninstall on) and the nil check. }
procedure PlaceUnForm(Form: TSetupForm);
begin
  if ProgressFormReady and (UninstallProgressForm <> nil) and not HasParam('/VERYSILENT') then
    try
      if UninstallProgressForm.Visible then
        Form.FlipAndCenterIfNeeded(True, UninstallProgressForm, False);
    except
      WriteLog('could not center a window: ' + GetExceptionMessage);
    end;
end;

function NewUnLabel(Form: TSetupForm; Left, Top, Width: Integer; const Text: String; Bold: Boolean): TNewStaticText;
begin
  Result := TNewStaticText.Create(Form);
  Result.Parent := Form;
  Result.AutoSize := False;
  Result.WordWrap := True;
  Result.ShowAccelChar := False;
  Result.Left := Left;
  Result.Top := Top;
  Result.Width := Width;
  Result.Height := ScaleY(16);
  if Bold then
    Result.Font.Style := [fsBold];
  Result.Caption := Text;
  Result.AdjustHeight;
end;

function NewUnButton(Form: TSetupForm; const Caption: String; Result_: Integer): TNewButton;
begin
  Result := TNewButton.Create(Form);
  Result.Parent := Form;
  Result.Caption := Caption;
  Result.ModalResult := Result_;
  Result.Height := ScaleY(23);
end;

{ One of our windows to the front. Windows may refuse that to a process it
  started in the background (T16 finding 34: the window opened behind a
  console, only a taskbar button showed); then the window and its taskbar
  button flash until the user brings it up. }
procedure BringUnFormForward(Form: TSetupForm);
var
  Info: TFlashWInfo;
  Owner: HWND;
begin
  try
    Form.BringToFront;
    SetForegroundWindow(Form.Handle);
    if GetForegroundWindow = Form.Handle then
      WriteLog('window in front')
    else
    begin
      WriteLog('window not in front: its taskbar button flashes');
      Info.cbSize := 20;
      Info.hwnd := Form.Handle;
      Info.dwFlags := FLASHW_ALL or FLASHW_TIMERNOFG;
      Info.uCount := 0;
      Info.dwTimeout := 0;
      FlashWindowEx(Info);
      { The taskbar button may belong to the (hidden) application window. }
      Owner := GetAncestor(Form.Handle, GA_ROOTOWNER);
      if (Owner <> 0) and (Owner <> Form.Handle) then
      begin
        Info.hwnd := Owner;
        FlashWindowEx(Info);
      end;
    end;
  except
    WriteLog('could not bring a window to the front: ' + GetExceptionMessage);
  end;
end;

procedure ClosePreparing;
begin
  if PrepForm <> nil then
  begin
    PrepForm.Free;
    PrepForm := nil;
    WriteLog('preparing window closed');
  end;
end;

{ The "Getting ready" window, shown at once while the dry run counts
  (T16 finding 23: 35-90 s without any window before). No buttons: the dry
  run deletes nothing, and Inno disables our windows while it runs. Hidden
  once the confirm window is up (so the foreground passes from one window of
  ours to the next) and freed after it, or closed before any other screen. }
procedure ShowPreparing;
var
  Lbl: TNewStaticText;
  Bar: TNewProgressBar;
begin
  if (not ShowUi) or (PrepForm <> nil) then
    Exit;
  try
    PrepForm := CreateCustomForm(ScaleX(420), ScaleY(130), False, False);
    PrepForm.Caption := CustomMessage('UnTitle');
    Lbl := NewUnLabel(PrepForm, ScaleX(12), ScaleY(16), PrepForm.ClientWidth - ScaleX(24),
      CustomMessage('UnPreparing'), False);
    Bar := TNewProgressBar.Create(PrepForm);
    Bar.Parent := PrepForm;
    Bar.Left := ScaleX(12);
    Bar.Top := Lbl.Top + Lbl.Height + ScaleY(14);
    Bar.Width := Lbl.Width;
    Bar.Height := ScaleY(16);
    Bar.Style := npbstMarquee;
    PrepForm.ClientHeight := Bar.Top + Bar.Height + ScaleY(18);
    PrepForm.Cursor := crHourGlass;
    PrepForm.Show;
    PrepForm.Update;
    BringUnFormForward(PrepForm);
    WriteLog('preparing window shown');
  except
    WriteLog('preparing window not shown: ' + GetExceptionMessage);
    ClosePreparing;
  end;
end;

{ Hide, never Free, while the confirm window is modal: a modal form may be
  owned by the window active when it opened, and freeing the owner destroys
  the confirm window's handle; it came back hidden and the modal loop waited
  forever (VM E13, 2026-12-20). ShowConfirm frees PrepForm after the form. }
procedure ConfirmActivate(Sender: TObject);
begin
  if (PrepForm <> nil) and PrepForm.Visible then
    try
      PrepForm.Hide;
      WriteLog('confirm window active; preparing window hidden');
    except
      WriteLog('could not hide the preparing window: ' + GetExceptionMessage);
    end;
end;

procedure TokenPageClick(Sender: TObject);
var
  Rc: Integer;
begin
  WriteLog('user: open token page');
  ShellExec('open', TokenPageUrl, '', '', SW_SHOWNORMAL, ewNoWait, Rc);
end;

{ Result / error screens. Done: the web page button + Close. Part: Open log,
  Retry, Close. Fail: Open log, Close. True = Retry. }
function UnScreen(const Title, Body: String; Kind: Integer): Boolean;
var
  Form: TSetupForm;
  Heading: TNewStaticText;
  Memo: TNewMemo;
  LeftBtn, RetryBtn, CloseBtn: TNewButton;
  W, X: Integer;
begin
  WriteLog('uninstall screen ' + IntToStr(Kind) + ' shown');
  Form := CreateCustomForm(ScaleX(520), ScaleY(340), False, False);
  try
    Form.Caption := CustomMessage('UnTitle');
    Heading := NewUnLabel(Form, ScaleX(12), ScaleY(12), Form.ClientWidth - ScaleX(24), Title, True);

    Memo := TNewMemo.Create(Form);
    Memo.Parent := Form;
    Memo.Left := ScaleX(12);
    Memo.Top := Heading.Top + Heading.Height + ScaleY(10);
    Memo.Width := Form.ClientWidth - ScaleX(24);
    Memo.Height := Form.ClientHeight - ScaleY(23 + 24) - Memo.Top;
    Memo.ReadOnly := True;
    Memo.WordWrap := True;
    Memo.WantReturns := False;
    Memo.ScrollBars := ssVertical;
    Memo.Text := Body;

    LeftBtn := nil;
    RetryBtn := nil;
    if Kind = UnScreenDone then
    begin
      LeftBtn := NewUnButton(Form, CustomMessage('UnBtnToken'), mrNone);
      LeftBtn.OnClick := @TokenPageClick;
    end
    else
    begin
      LeftBtn := NewUnButton(Form, CustomMessage('MsgBtnOpenLog'), mrNone);
      LeftBtn.OnClick := @OpenLogClick;
      LeftBtn.Enabled := LogPath <> '';
    end;
    if Kind = UnScreenPart then
    begin
      RetryBtn := NewUnButton(Form, CustomMessage('MsgBtnRetry'), mrRetry);
      RetryBtn.Default := True;
    end;
    CloseBtn := NewUnButton(Form, CustomMessage('MsgBtnClose'), mrCancel);
    CloseBtn.Cancel := True;
    if RetryBtn = nil then
      CloseBtn.Default := True;

    W := Form.CalculateButtonWidth([CustomMessage('MsgBtnRetry'), CustomMessage('MsgBtnClose')]);
    CloseBtn.Width := W;
    CloseBtn.Top := Form.ClientHeight - ScaleY(23 + 12);
    CloseBtn.Left := Form.ClientWidth - ScaleX(12) - W;
    X := CloseBtn.Left;
    if RetryBtn <> nil then
    begin
      RetryBtn.Width := W;
      RetryBtn.Top := CloseBtn.Top;
      RetryBtn.Left := CloseBtn.Left - ScaleX(6) - W;
      X := RetryBtn.Left;
    end;
    LeftBtn.Width := Form.CalculateButtonWidth([LeftBtn.Caption]);
    LeftBtn.Top := CloseBtn.Top;
    LeftBtn.Left := ScaleX(12);
    if LeftBtn.Left + LeftBtn.Width > X - ScaleX(6) then
      LeftBtn.Width := X - ScaleX(18);

    if RetryBtn <> nil then
      Form.ActiveControl := RetryBtn
    else
      Form.ActiveControl := CloseBtn;
    PlaceUnForm(Form);
    Result := Form.ShowModal = mrRetry;
  finally
    Form.Free;
  end;
  if Result then
    WriteLog('user: Retry')
  else
    WriteLog('user: Close');
end;

function RunningRetry: Boolean;
begin
  WriteLog('Scribby is open');
  Result := TaskDialogMsgBox(CustomMessage('UnTitle'), CustomMessage('UnRunningBody'), mbInformation,
    MB_RETRYCANCEL, [CustomMessage('MsgBtnRetry'), CustomMessage('UnBtnCancel')], 0) = IDRETRY;
  if Result then
    WriteLog('user: Retry')
  else
    WriteLog('user: Cancel');
end;

{ The confirm window: what goes (from the [PLAN] lines), what stays, the
  models check box (on by default, user decision 2 of the plan). False =
  Cancel. }
function ShowConfirm: Boolean;
var
  Form: TSetupForm;
  Head, KeptLbl, WarnLbl, NoCancelLbl: TNewStaticText;
  Memo: TNewMemo;
  Check: TNewCheckBox;
  OkBtn, CancelBtn: TNewButton;
  Items, Kept, Live: String;
  W, Y, Inner, BtnTop, Mr: Integer;
begin
  Items := '';
  if PlanProgram <> '' then
    Items := Items + '• ' + FmtMessage(CustomMessage('UnItemProgram'), [PlanProgram]) + #13#10;
  if PlanData <> '' then
    Items := Items + '• ' + FmtMessage(CustomMessage('UnItemData'), [PlanData]) + #13#10;
  if PlanTemp <> '' then
    Items := Items + '• ' + FmtMessage(CustomMessage('UnItemTemp'), [PlanTemp]) + #13#10;
  if PlanShortcuts then
    Items := Items + '• ' + CustomMessage('UnItemShortcuts') + #13#10;
  if PlanRecords then
    Items := Items + '• ' + CustomMessage('UnItemRecords') + #13#10;
  if PlanEntry then
    Items := Items + '• ' + CustomMessage('UnItemEntry') + #13#10;
  { The Live line holds a long path, often without spaces: it goes into the
    memo, which wraps anywhere (a label only wraps at spaces). }
  Live := '';
  if LiveStayDir <> '' then
    Live := FmtMessage(CustomMessage('UnLiveStay'), [LiveStayDir])
  else if LiveDest <> '' then
    Live := FmtMessage(CustomMessage('UnLiveMove'), [LiveDest]);
  if Live <> '' then
    Items := Items + #13#10 + Live;
  Kept := CustomMessage('UnKept');

  Form := CreateCustomForm(ScaleX(520), ScaleY(440), False, False);
  try
    Form.Caption := CustomMessage('UnTitle');
    Inner := Form.ClientWidth - ScaleX(24);
    Head := NewUnLabel(Form, ScaleX(12), ScaleY(12), Inner, CustomMessage('UnConfirmHead'), True);

    { Created in Tab order: memo, check box, Uninstall, Cancel. The memo's
      height is set once the rows below it are placed. }
    Memo := TNewMemo.Create(Form);
    Memo.Parent := Form;
    Memo.Left := ScaleX(12);
    Memo.Top := Head.Top + Head.Height + ScaleY(8);
    Memo.Width := Inner;
    Memo.ReadOnly := True;
    Memo.WordWrap := True;
    Memo.WantReturns := False;
    Memo.ScrollBars := ssVertical;
    Memo.Text := Items;

    { From the buttons upwards; the list takes the room that is left. }
    BtnTop := Form.ClientHeight - ScaleY(23 + 12);
    Y := BtnTop - ScaleY(12);
    NoCancelLbl := NewUnLabel(Form, ScaleX(12), 0, Inner, CustomMessage('UnNoCancel'), False);
    NoCancelLbl.Top := Y - NoCancelLbl.Height;
    Y := NoCancelLbl.Top - ScaleY(10);

    Check := nil;
    if PlanModels <> '' then
    begin
      WarnLbl := NewUnLabel(Form, ScaleX(12 + 18), 0, Inner - ScaleX(18), CustomMessage('UnModelsWarn'), False);
      WarnLbl.Top := Y - WarnLbl.Height;
      Y := WarnLbl.Top - ScaleY(2);
      Check := TNewCheckBox.Create(Form);
      Check.Parent := Form;
      Check.Left := ScaleX(12);
      Check.Width := Inner;
      Check.Height := ScaleY(17);
      Check.Top := Y - Check.Height;
      Check.Caption := FmtMessage(CustomMessage('UnModelsCheck'), [PlanModels]);
      Check.Checked := True;
      Y := Check.Top - ScaleY(10);
    end;

    KeptLbl := NewUnLabel(Form, ScaleX(12), 0, Inner, Kept, False);
    KeptLbl.Top := Y - KeptLbl.Height;
    Y := KeptLbl.Top - ScaleY(10);

    Memo.Height := Y - Memo.Top;
    if Memo.Height < ScaleY(48) then
      Memo.Height := ScaleY(48);

    OkBtn := NewUnButton(Form, CustomMessage('UnBtnUninstall'), mrOk);
    OkBtn.Default := True;
    CancelBtn := NewUnButton(Form, CustomMessage('UnBtnCancel'), mrCancel);
    CancelBtn.Cancel := True;
    W := Form.CalculateButtonWidth([OkBtn.Caption, CancelBtn.Caption]);
    OkBtn.Width := W;
    CancelBtn.Width := W;
    CancelBtn.Top := BtnTop;
    OkBtn.Top := BtnTop;
    CancelBtn.Left := Form.ClientWidth - ScaleX(12) - W;
    OkBtn.Left := CancelBtn.Left - ScaleX(6) - W;

    Form.ActiveControl := OkBtn;
    PlaceUnForm(Form);
    { The "Getting ready" window is hidden once this one is active, not
      before: closed earlier, the foreground could pass to another program's
      window and this one would open behind it (T16 finding 34). }
    Form.OnActivate := @ConfirmActivate;
    WriteLog('confirm window shown');
    Mr := Form.ShowModal;
    WriteLog('confirm window closed: ' + IntToStr(Mr));
    Result := Mr = mrOk;
    if Result and (Check <> nil) then
      DeleteModels := Check.Checked;
  finally
    Form.Free;
    ClosePreparing;
  end;
  if Result then
  begin
    if DeleteModels then
      WriteLog('user: Uninstall (models too)')
    else
      WriteLog('user: Uninstall (models kept)');
  end;
end;

{ The plan: True = go on. Scribby open: Retry / Cancel. Anything else
  (a refusal, a crash, no matching [RESULT] line): "nothing was deleted"
  with the log; a dry run deletes nothing. }
function RunUninstallDryRun: Boolean;
var
  Rc, Res: Integer;
begin
  Result := False;
  repeat
    ShowPreparing;
    WriteLog('run uninstall.ps1 -DryRun');
    RunUninstallScript(UninstallScriptParams(True), Rc);
    Res := ScriptResult(Rc);
    if Res = 0 then
    begin
      { The preparing window stays until the confirm window is up. }
      ParsePlan;
      Result := True;
      Exit;
    end;
    ClosePreparing;
    if not ShowUi then
      Exit;
    if Res = 2 then
    begin
      if not RunningRetry then
        Exit;
    end
    else
    begin
      UnScreen(CustomMessage('UnFailTitle'), WithLog(CustomMessage('UnFailBody')), UnScreenFail);
      Exit;
    end;
  until False;
end;

{ The deleting run: True = done (exit 0 with its [RESULT] 0). Otherwise the
  caller aborts, so Inno removes nothing (unins000.*, the folder and our key
  stay for another try). Only 2 (Scribby open) and 3 (refused before any
  delete) are known to have deleted nothing; every other outcome, 4 or one
  not confirmed by uninstall.ps1's [RESULT] line (a crash, a kill, -1), may
  have deleted something and shows the partial-removal screen (with Retry).
  The no-Retry "Live recordings stay" screen only for a confirmed 4 with
  StrandedOnly; a [STRANDED] line before a crash (-1) is not enough. }
function RunUninstallReal: Boolean;
var
  Rc, Res: Integer;
begin
  Result := False;
  repeat
    WriteLog('run uninstall.ps1');
    RunUninstallScript(UninstallScriptParams(False), Rc);
    Res := ScriptResult(Rc);
    ParseResult;
    if Res = 0 then
    begin
      SetUnProgress(100);
      Result := True;
      Exit;
    end;
    if not ShowUi then
      Exit;
    if Res = 2 then
    begin
      if not RunningRetry then
        Exit;
    end
    else if Res = 3 then
    begin
      UnScreen(CustomMessage('UnFailTitle'), WithLog(CustomMessage('UnFailBody')), UnScreenFail);
      Exit;
    end
    else if (Res = 4) and StrandedOnly then
    begin
      UnScreen(CustomMessage('UnPartTitle'), WithLog(FmtMessage(CustomMessage('UnLiveStay'), [StrandedDir])), UnScreenStay);
      Exit;
    end
    else if not UnScreen(CustomMessage('UnPartTitle'), WithLog(CustomMessage('UnPartBody')), UnScreenPart) then
      Exit;
  until False;
end;

{ The detached cleanup's PowerShell text. A constant: the process id and
  both paths reach it through the environment (StartTempCleanup), never
  through the command text, so no path character (a quote, U+2018-U+201B,
  "$(...)") is ever parsed as code. Waits for the uninstaller to end, then
  deletes exactly the copy, _unins-done.tmp next to it and the folder if it
  is empty then; and the uninstaller's own temp folder (SCRIBBY_UNINS_TMP,
  optional) if Inno left it behind empty. Each folder delete is retried for
  up to 30 s while the folder is still there and empty (an antivirus scan or
  the ending process can hold it a moment: T16 finding 32); a folder with
  anything in it is never touched. }
function TempCleanupCommand: String;
begin
  Result :=
    '$p=0;[void][int]::TryParse([string]$env:SCRIBBY_UNINS_PID,[ref]$p);' +
    '$f=[string]$env:SCRIBBY_UNINS_FILE;$d=[string]$env:SCRIBBY_UNINS_DIR;' +
    'if($p -le 0 -or $f -eq '''' -or $d -eq ''''){exit 1};' +
    'try{Wait-Process -Id $p -Timeout 3600 -ErrorAction Stop}catch{};' +
    'for($i=0;$i -lt 60;$i++){try{if([IO.File]::Exists($f)){[IO.File]::Delete($f)};break}catch{Start-Sleep -Seconds 1}};' +
    '$m=[IO.Path]::Combine($d,''_unins-done.tmp'');try{if([IO.File]::Exists($m)){[IO.File]::Delete($m)}}catch{};' +
    'foreach($x in @($d,[string]$env:SCRIBBY_UNINS_TMP)){if($x -eq ''''){continue};' +
    'for($i=0;$i -lt 30;$i++){try{if(-not [IO.Directory]::Exists($x)){break};' +
    'if(@([IO.Directory]::GetFileSystemEntries($x)).Count -gt 0){break};' +
    '[IO.Directory]::Delete($x,$false);break}catch{Start-Sleep -Seconds 1}}};exit 0';
end;

{ The real uninstall.ps1 run (usUninstall) comes after StartTempCleanup:
  the variables are removed (NULL value, not an empty one) right after the
  cleanup's Exec, so no later Exec inherits them. CreateProcess copied the
  environment into the cleanup already. }
procedure ClearTempCleanupEnv;
begin
  RemoveEnvironmentVariable('SCRIBBY_UNINS_PID', 0);
  RemoveEnvironmentVariable('SCRIBBY_UNINS_FILE', 0);
  RemoveEnvironmentVariable('SCRIBBY_UNINS_DIR', 0);
  RemoveEnvironmentVariable('SCRIBBY_UNINS_TMP', 0);
end;

{ True for a folder directly in %TEMP% (Temp: long form, no backslash) whose
  name is is-*.tmp: the only shape of folder the cleanup may delete. }
function IsInnoTempDir(const Dir, Temp: String): Boolean;
begin
  Result := (CompareText(ExtractFileDir(Dir), Temp) = 0) and (Lowercase(Copy(ExtractFileName(Dir), 1, 3)) = 'is-') and
            (Lowercase(ExtractFileExt(Dir)) = '.tmp');
end;

{ The uninstaller's own temp folder, the tmp constant (Inno deletes it on
  exit; T16 saw it left behind empty), or '' when it cannot be named or has
  another shape. }
function UninstallTmpDir(const Temp, Own: String): String;
begin
  Result := '';
  try
    Result := RemoveBackslashUnlessRoot(LongPathOf(ExpandConstant('{tmp}')));
  except
    Result := '';
  end;
  if (Result <> '') and ((not IsInnoTempDir(Result, Temp)) or (CompareText(Result, Own) = 0)) then
    Result := '';
end;

{ The running copy of the uninstaller (%TEMP%\is-<x>-uninstall.tmp\_unins.tmp)
  cannot delete itself. A hidden, detached PowerShell waits until this
  process has ended, then deletes it (TempCleanupCommand). Only a copy inside
  an is-*.tmp folder directly in %TEMP% is touched; otherwise (or if this
  fails) the folder stays as a known leftover. Started once, at the end of
  InitializeUninstall whatever it returned (a No to Inno's own "Are you
  sure?" may end the uninstaller without DeinitializeUninstall); the calls
  from usUninstall's Abort path and DeinitializeUninstall are then no-ops.
  It only waits for this process, so starting it early is harmless. Never
  for an elevated run. }
procedure StartTempCleanup;
var
  Self_, Dir, Temp, InnoTmp: String;
  Rc: Integer;
begin
  if CleanupStarted or IsAdmin then
    Exit;
  CleanupStarted := True;
  Self_ := LongPathOf(ParamStr(0));
  Dir := ExtractFileDir(Self_);
  Temp := RemoveBackslashUnlessRoot(LongPathOf(GetTempDir));
  if (not IsInnoTempDir(Dir, Temp)) or (Lowercase(Copy(ExtractFileName(Self_), 1, 6)) <> '_unins') then
  begin
    WriteLog('temporary uninstaller copy not cleaned: unexpected location ' + Self_);
    Exit;
  end;
  InnoTmp := UninstallTmpDir(Temp, Dir);
  { Inherited by this child only (ClearTempCleanupEnv below). }
  if (SetEnvironmentVariable('SCRIBBY_UNINS_PID', IntToStr(GetCurrentProcessId)) = 0) or
     (SetEnvironmentVariable('SCRIBBY_UNINS_FILE', Self_) = 0) or
     (SetEnvironmentVariable('SCRIBBY_UNINS_DIR', Dir) = 0) or
     ((InnoTmp <> '') and (SetEnvironmentVariable('SCRIBBY_UNINS_TMP', InnoTmp) = 0)) then
  begin
    WriteLog('temporary uninstaller copy: cleanup not started (environment)');
    ClearTempCleanupEnv;
    Exit;
  end;
  try
    // Working folder = %TEMP%, never the folder being removed.
    if Exec(PowerShellExe, '-NoProfile -NonInteractive -ExecutionPolicy Bypass -WindowStyle Hidden -Command "' + TempCleanupCommand + '"',
            GetTempDir, SW_HIDE, ewNoWait, Rc) then
      WriteLog('temporary uninstaller copy: cleanup started')
    else
      WriteLog('temporary uninstaller copy: cleanup did not start (' + IntToStr(Rc) + ')');
  except
    WriteLog('temporary uninstaller copy: cleanup did not start: ' + GetExceptionMessage);
  end;
  ClearTempCleanupEnv;
end;

function HasKeptItems: Boolean;
begin
  Result := (KeptItems <> nil) and (KeptItems.Count > 0);
end;

procedure ShowDoneScreen;
var
  Body: String;
  I: Integer;
begin
  Body := '';
  { What this run left because Scribby did not create it (T16 finding 22):
    first, it is about the user's own files. }
  if HasKeptItems then
  begin
    Body := CustomMessage('UnKeptHead');
    for I := 0 to KeptItems.Count - 1 do
      if I < KeptShown then
        Body := Body + #13#10 + '• ' + KeptItems[I];
    if KeptItems.Count > KeptShown then
      Body := Body + #13#10 + FmtMessage(CustomMessage('UnKeptMore'), [IntToStr(KeptItems.Count - KeptShown)]);
    Body := Body + #13#10#13#10;
  end;
  Body := Body + CustomMessage('UnLeftHead') + #13#10 +
    '• ' + CustomMessage('UnLeftToken') + #13#10 +
    '• ' + CustomMessage('UnLeftCaches') + #13#10 +
    '• ' + CustomMessage('UnLeftMic');
  if ModelsLeft <> '' then
    Body := Body + #13#10 + '• ' + FmtMessage(CustomMessage('UnLeftModels'), [ModelsLeft]);
  { Removing the pinned .lnk does not remove the taskbar button (T16
    finding 24, user decision 3: tell the user, never edit Taskband). }
  if PinLeft then
    Body := Body + #13#10 + '• ' + CustomMessage('UnLeftPin');
  { LogPath is set only when the log was kept (FinishUninstall). }
  UnScreen(CustomMessage('UnDoneTitle'), WithLog(Body), UnScreenDone);
end;

{ usPostUninstall: before Inno's own "successfully removed" message of a
  direct unins000.exe start (no /SILENT), so the done screen shows in every
  windowed start (T16 finding 33, user decision 2026-12-08: option b). }
procedure FinishUninstall;
begin
  if HasKeptItems then
    { Something was left in place: the log keeps the full list. }
    WriteLog('finished: removed; kept ' + IntToStr(KeptItems.Count) + ' item(s) Scribby did not create; log kept')
  else
  begin
    WriteLog('finished: removed');
    { User decision 5: no log is left behind after a full removal. }
    if LogPath <> '' then
    begin
      DeleteFile(LogPath);
      LogPath := '';
    end;
  end;
  if ShowUi then
    ShowDoneScreen;
end;

{ A start without /SILENT (unins000.exe double-clicked): Inno asks its own
  "Are you sure?" after InitializeUninstall, and a No there ends the
  uninstaller with nothing of ours left to run reliably. So from the end of
  InitializeUninstall until the deleting run the log lives in memory only
  (WriteLog fills LogBuffer): a No leaves no file behind. }
procedure ParkUninstallLog;
begin
  if LogPath = '' then
    Exit;
  ParkedLogPath := LogPath;
  DeleteFile(LogPath);
  LogPath := '';
end;

{ The deleting run starts: the log goes back to disk, under a fresh name
  (never appended to a file that appeared meanwhile), with every line so far. }
procedure UnparkUninstallLog;
var
  Lines: TArrayOfString;
  I: Integer;
begin
  if (ParkedLogPath = '') or (LogBuffer = nil) then
    Exit;
  LogPath := NewUninstallLogPath(ExtractFileDir(ParkedLogPath));
  ParkedLogPath := '';
  if LogPath <> '' then
  begin
    SetArrayLength(Lines, LogBuffer.Count);
    for I := 0 to LogBuffer.Count - 1 do
      Lines[I] := LogBuffer[I];
    SaveStringsToUTF8FileWithoutBOM(LogPath, Lines, True);
  end;
  LogBuffer.Free;
  LogBuffer := nil;
end;

function RunInitializeUninstall: Boolean;
var
  TempDir: String;
begin
  Result := False;
  { Only /VERYSILENT (QuietUninstallString) runs without any window of ours,
    with the models deleted (user decision 1); it never shows one, also not
    for an error. Fail-safe: if the parameter did not reach this process,
    the confirm window is shown rather than skipped. }
  ShowUi := not HasParam('/VERYSILENT');
  { Same rule as the installer: an elevated run could reach another
    account's profile. Before anything else. }
  if IsAdmin then
  begin
    Log('refused: elevated');
    if ShowUi then
      SuppressibleMsgBox(CustomMessage('UnErrElevated'), mbError, MB_OK, IDOK);
    Exit;
  end;
  DeleteModels := True;
  UnRoot := RemoveBackslashUnlessRoot(ExpandConstant('{app}'));
  UnScript := UnRoot + '\uninstall.ps1';
  if (not FileExists(UnScript)) or (not FileExists(UnRoot + '\uninstall-manifest.txt')) then
  begin
    Log('uninstall.ps1 or its manifest is missing in ' + UnRoot);
    if ShowUi then
      SuppressibleMsgBox(CustomMessage('UnErrBroken'), mbError, MB_OK, IDOK);
    Exit;
  end;

  TempDir := GetEnv('TEMP');
  if TempDir = '' then
    TempDir := ExpandConstant('{localappdata}\Temp');
  LogBuffer := TStringList.Create;
  LogPath := NewUninstallLogPath(LongPathOf(TempDir));
  UnLines := TStringList.Create;
  WriteLog('Scribby uninstaller; folder: ' + UnRoot);

  if not RunUninstallDryRun then
    Exit;
  if ShowUi then
    if not ShowConfirm then
    begin
      WriteLog('user: Cancel');
      { Nothing happened: no log left behind. }
      DeleteFile(LogPath);
      LogPath := '';
      Exit;
    end;
  ClosePreparing;
  ParkUninstallLog;
  Result := True;
end;

function InitializeUninstall: Boolean;
begin
  Result := RunInitializeUninstall;
  { Also after True: a No to Inno's own "Are you sure?" (no /SILENT) may end
    the uninstaller without DeinitializeUninstall; neither may follow a
    False. Single start (CleanupStarted); the variables are gone again
    before the real uninstall.ps1 run (ClearTempCleanupEnv). }
  StartTempCleanup;
end;

procedure InitializeUninstallProgressForm;
begin
  ProgressFormReady := True;
  if ShowUi then
  begin
    UninstallProgressForm.Caption := CustomMessage('UnTitle');
    UninstallProgressForm.PageNameLabel.Caption := CustomMessage('UnTitle');
    UninstallProgressForm.PageDescriptionLabel.Caption := '';
  end;
end;

procedure PrepareUnProgress;
begin
  UnUiProgress := ProgressFormReady and not HasParam('/VERYSILENT');
  UnProgressPos := 0;
  if UnUiProgress then
    try
      UninstallProgressForm.ProgressBar.Min := 0;
      UninstallProgressForm.ProgressBar.Max := 100;
      UninstallProgressForm.ProgressBar.Position := 0;
    except
      WriteLog('progress window not usable: ' + GetExceptionMessage);
      UnUiProgress := False;
    end;
  { A status at once, not an empty window until the first [STAGE] line
    (T16 finding 25). }
  SetUnStatus(CustomMessage('UnStStart'));
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  { Inno has freed UninstallProgressForm by now (see PlaceUnForm). }
  if CurUninstallStep in [usPostUninstall, usDone] then
    ProgressFormReady := False;
  if CurUninstallStep = usUninstall then
  begin
    UnparkUninstallLog;
    PrepareUnProgress;
    if not RunUninstallReal then
    begin
      UnUiProgress := False;
      WriteLog('stopped; Inno removes nothing (unins000.*, the folder and the Installed apps entry stay)');
      StartTempCleanup;
      { Abort in usUninstall: PerformUninstall does not run. }
      Abort;
    end;
    { From here Inno owns the progress bar (its own unins000.* and the folder). }
    UnUiProgress := False;
  end
  else if CurUninstallStep = usPostUninstall then
    FinishUninstall;
end;

procedure DeinitializeUninstall;
begin
  WriteLog('uninstaller closed');
  ClosePreparing;
  StartTempCleanup;
  if UnLines <> nil then
    UnLines.Free;
  if KeptItems <> nil then
    KeptItems.Free;
  if LogBuffer <> nil then
  begin
    LogBuffer.Free;
    LogBuffer := nil;
  end;
end;
