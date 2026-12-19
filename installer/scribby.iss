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
#define MinFreeGbProfile "9"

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
ShowLanguageDialog=no
WizardStyle=modern
WizardSizePercent=110
CloseApplications=no
RestartIfNeededByRun=no
Compression=lzma2
SolidCompression=yes

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"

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

[Messages]
; Inno's own question when unins000.exe is started directly (no /SILENT); its
; Yes/No buttons follow the Windows language. Texts: T16 UX triage, finding 33.
en.ConfirmUninstall=Start removing %1 now?%n%nThis is the last question: once removal starts, it can't be cancelled.
ru.ConfirmUninstall=Начать удаление %1?%n%nЭто последний вопрос. Начатое удаление отменить нельзя.

[CustomMessages]
; Texts: local-ai-app-ux-designer, installer plan "Тексты задачи 10".
; %n = line break, %1..%3 = FmtMessage arguments.
en.MsgBtnRetry=Retry
en.MsgBtnClose=Close
en.MsgBtnInstallAnyway=&Install anyway
en.MsgBtnOpenLog=Open log
en.MsgBtnShowDetails=Show details
en.MsgBtnHideDetails=Hide details
en.MsgLogLocation=The installation log is here:%n%1
en.MsgWelcomeTitle=Install Scribby %1
en.MsgWelcomeBody=Scribby transcribes audio on your own computer and marks who is speaking. Your audio never leaves this computer.%n%nThis installer:%n• installs Scribby for your Windows account only, in %2 — no administrator rights needed;%n• downloads Python and the program's packages: several GB, about 15–30 minutes.%n%nYou need an internet connection and about 13 GB of free space (models later take up to 9 GB more). An NVIDIA graphics card is recommended.
en.MsgUpdateTitle=Update Scribby to %2
en.MsgUpdateBody=Scribby %1 is installed on this computer. This installer will update it to version %2.%n%nYour settings, saved transcripts and downloaded models stay as they are. Only the program files and packages are updated. Close Scribby before you continue.
en.MsgRepairTitle=Repair Scribby %1
en.MsgRepairBody=Scribby %1 is already installed. Continuing will check it and restore anything that is missing or broken.%n%nYour settings, saved transcripts and downloaded models stay as they are. Close Scribby before you continue.
en.MsgLicenseNote=During installation these are downloaded from the internet: Python (python-build-standalone), Python packages from PyPI, PyTorch, and NVIDIA cuBLAS (NVIDIA license). Models are downloaded later, by Scribby itself, when you first use them.
en.MsgReadyBody=Scribby will be installed in:%n%1%n%nThe download is several GB and takes about 15–30 minutes. Keep the computer connected to the internet and awake.
en.MsgDowngradeTitle=A newer Scribby is already installed
en.MsgDowngradeBody=Scribby %1 is installed on this computer. This installer contains an older version, %2, and cannot replace a newer version with an older one.%n%nNothing has been changed. To keep using Scribby, just open it as usual.%n%nIf you really need version %2: first remove Scribby (Settings → Apps → Installed apps → Scribby → Uninstall), then run this installer again.
en.MsgPreflightTitle=Checking your computer
en.MsgPreflightRunning=Checking your computer: free space, graphics card, internet connection, and whether Scribby is open...
en.MsgPreflightOk=Everything is ready. Press Next to continue.
en.MsgPreflightBlockedTitle=Scribby can't be installed yet. Fix the problem below, then press Retry.
en.MsgPreflightWarnTitle=You can install Scribby, but please read this first:
en.MsgPreflightHelperFailed=The installer couldn't finish checking your computer. Press Retry. If it happens again, the log has the details:%n%1
en.MsgBlockNoVcruntime=Windows is missing the Microsoft Visual C++ Redistributable (x64), which Scribby needs to run. This installer can't add it, because that requires administrator rights.%n%n1. Download and run this file (or ask whoever manages this computer to do it):%nhttps://aka.ms/vs/17/release/vc_redist.x64.exe%n2. When it has finished, come back here and press Retry.%n%nMissing files: %1
en.MsgBlockDiskApp=Not enough free space on drive %3. Scribby needs about %2 GB there; %1 GB is free.%n%nFree up some space (for example, empty the Recycle Bin or delete large files you don't need), then press Retry.
en.MsgWarnDiskProfile=Drive %2 has %1 GB free. Scribby will store its speech and summary models there later (up to 9 GB), so it may run out of space when it downloads them. You can install now and free up space before the first transcription.
en.MsgBlockPathLong=The folder Scribby installs into has a path that is too long for Windows (%1 characters). This usually happens with a very long Windows user name.%n%nAsk whoever manages this computer to turn on long path support in Windows, or install Scribby under a Windows account with a shorter name. Then press Retry.
en.MsgBlockRunning=Scribby is open. Close all Scribby windows (including Live mode), then press Retry.
en.MsgWarnNoNvidia=No NVIDIA graphics card was found. Scribby is built and tested for NVIDIA graphics cards. Without one, the program will automatically transcribe on the processor instead — this is much slower and has not been fully tested yet. Summaries will also run on the processor, only slower.
en.MsgBlockNoNvidia=No NVIDIA graphics card was found. This version of Scribby needs an NVIDIA graphics card, so it can't be installed on this computer.
en.MsgWarnDriverOld=Your NVIDIA driver is version %1; Scribby is tested with version %2 or newer. Scribby may not be able to use the graphics card. Update the driver from nvidia.com (you can do it after installing).
en.MsgBlockNoNetwork=Can't connect to %1. Scribby downloads its files from there during installation.%n%nCheck that the internet is working. If you use a proxy, VPN or a company network, make sure %1 isn't blocked. Then press Retry.
en.MsgWarnNoTorchFiles=Can't connect to %1. The speech engine is downloaded from there during installation, so that download may fail if a firewall, proxy or company network blocks %1. You can still install; if it fails at that step, allow %1 and run the installer again.
en.MsgPyDownloadCaption=Downloading Python (22 MB)
en.MsgPyDownloadDesc=Scribby uses its own copy of Python, kept inside its folder. Nothing else on your computer is changed.
en.MsgPyUnpacking=Unpacking Python...
en.MsgErrPyHash=The downloaded Python file didn't pass the safety check (it is not the exact file Scribby expects). It may have been damaged on the way. Nothing was installed.%n%nPress Retry to download it again. If this keeps happening, your network may be changing downloads; try another network.%n%n%1
en.MsgErrPyNetwork=Python couldn't be downloaded: the connection failed. Nothing was installed.%n%nCheck the internet connection and press Retry.%n%n%1
en.MsgErrPyInstall=Python was downloaded but couldn't be unpacked into the Scribby folder. Your previous copy, if any, was kept.%n%nPress Retry. If it fails again, the log has the details.%n%n%1
en.MsgInstallNote=This is the longest part: it downloads several GB and may take 15–30 minutes. The installer is working even when the line below doesn't change for a while — press Show details to watch it. Cancel isn't available during this step.
en.MsgStageStarting=Starting installation...
en.MsgStageCheck=Checking this computer...
en.MsgStageShortcuts=Checking shortcuts...
en.MsgStageEngine=Installing the speech engine — the longest step...
en.MsgStageGui=Installing the program window — a few minutes...
en.MsgStageVerify=Checking the installed packages...
en.MsgStageShortcutsFinal=Creating shortcuts in Start and on the desktop...
en.MsgStageSummary=Finishing up...
en.MsgErrTitle=Scribby wasn't installed completely
en.MsgErrTitleNotStarted=The installation didn't finish
en.MsgErrExit2=Installation stopped because something this computer needs is missing:%n%2%n%nFix it, then press Retry.%n%n%1
en.MsgErrExit3=Scribby couldn't create its working environment in the program folder. Press Retry — the installer will rebuild it. If it fails again, restart the computer and try once more.%n%n%1
en.MsgErrExit4=The packages Scribby needs couldn't be downloaded. Check the internet connection (and your proxy or VPN, if you use one), then press Retry.%n%n%1
en.MsgErrExit5=Scribby's files are in place, but its final self-check failed, so Scribby may not start.%n%nPress Retry once. If this message appears again, some program files are damaged: press Reinstall cleanly. It deletes Scribby's Python packages and downloads them again (up to about 2.5 GB, roughly as long as the first installation). Your settings, transcripts and speech models are kept.%n%n%1
en.MsgErrExit5Damaged=Scribby's files are in place, but some of its Python packages are damaged, so Scribby may not start. Retry won't fix this.%n%nPress Reinstall cleanly. It deletes Scribby's Python packages and downloads them again (up to about 2.5 GB, roughly as long as the first installation). Your settings, transcripts and speech models are kept.%n%n%1
en.MsgBtnReinstallClean=Reinstall &cleanly
en.MsgErrDetails=Technical details:%n%1
en.MsgFinishFailBody=Scribby wasn't installed completely.%n%nTo try again, run this installer again — it continues from where it stopped.%n%n%1
en.MsgFinishFailBodyDamaged=Scribby wasn't installed completely: some program files failed the final check.%n%nRun this installer again. If it stops at the same check, press Reinstall cleanly in its window.%n%n%1
en.MsgPreflightHelperFailedNoLog=The installer couldn't finish checking your computer. Press Retry. If it happens again, restart the computer and run the installer again.
en.MsgErrExitOther=Something unexpected went wrong during installation (code %2). Press Retry. If it happens again, the log has the details.%n%n%1
en.MsgErrElevated=Please run the Scribby installer as a normal user, not as administrator. Close this window and double-click the installer again.
en.MsgErrCustomDir=This installer always installs Scribby into this folder:%n%1%n%nA different folder (for example from the /DIR= command-line option) is not supported. Nothing was installed. Run the installer again without that option.
en.MsgFinishTitle=Scribby is installed
en.MsgFinishUpdatedTitle=Scribby is updated to %1
en.MsgFinishLaunch=Launch Scribby
en.MsgFinishModels=The first time you transcribe, Scribby will download the speech model (up to 3 GB) — this needs the internet. The summary model (up to 4.7 GB) is downloaded the first time you ask for a summary.%n%nTo label speakers, Scribby needs a free Hugging Face token. The installer never asks for it; Scribby will explain how to get one when you need it.
en.MsgFinishUpdatedModels=Models you have already downloaded are kept and won't be downloaded again.
en.MsgFinishWarnings=Installed with warnings:%n%1%n%nThe log has the details.
; Uninstaller (windowed uninstall design, screen texts; UnErr*, UnLogLocation, UnBtnCancel
; and the size units are additions of the implementation).
en.UnTitle=Uninstall Scribby
en.UnRunningBody=Scribby is open. Close all Scribby windows (including Live mode), then press Retry. Nothing has been deleted.
en.UnConfirmHead=Scribby and everything it created will be deleted:
en.UnItemProgram=Program and its Python — %1
en.UnItemData=Your Scribby data: settings, terminology presets, custom PII patterns, summary templates, voice profiles — %1
en.UnItemTemp=Temporary files and setup logs — %1
en.UnItemShortcuts=Shortcuts in Start and on the desktop
en.UnItemRecords=Windows records about Scribby
en.UnItemEntry=The Scribby entry in Installed apps
en.UnKept=Your saved transcripts and exports are kept.
en.UnLiveMove=Live recordings will be moved to %1.
en.UnLiveStay=Live recordings can't be moved to Documents (no safe folder there), so they stay in %1 and Scribby will be only partly removed. Copy or delete that folder yourself.
en.UnModelsCheck=Also delete Scribby's speech models (%1)
en.UnModelsWarn=They are in a folder other programs can share. A program that uses them will download them again.
en.UnNoCancel=Once deletion starts, it can't be cancelled.
en.UnBtnUninstall=Uninstall
en.UnBtnCancel=Cancel
en.UnStLive=Moving Live recordings to Documents...
en.UnStData=Deleting your Scribby data and temporary files...
en.UnStModels=Deleting speech models (%1)...
en.UnStProgram=Deleting program files (%1). This may take a few minutes...
en.UnStFinish=Removing shortcuts and Windows records...
en.UnPreparing=Getting ready to uninstall Scribby...%nCounting the files to remove. This usually takes a few seconds.
en.UnStStart=Starting to uninstall...
en.UnDoneTitle=Scribby has been removed
en.UnLeftHead=Left on purpose — remove them yourself if you no longer need them:
en.UnLeftToken=If you added a Hugging Face token, revoke it on the Hugging Face website.
en.UnBtnToken=Open token page
en.UnLeftCaches=pip's download cache and the NVIDIA driver's cache — other programs use them too.
en.UnLeftMic=Microphone permission: Settings → Privacy & security → Microphone.
en.UnLeftModels=Speech models (%1) in the shared Hugging Face folder.
en.UnLeftPin=Scribby is still pinned to the taskbar: right-click its icon and choose Unpin from taskbar.
en.UnKeptHead=Not deleted — Scribby couldn't confirm these are its own files, so it left them alone:
en.UnKeptModelsNotTouched=Speech models were not touched: the Hugging Face folder setting is not a full path.
en.UnKeptMore=…and %1 more. The full list is in the log.
en.UnPartTitle=Scribby was only partly removed
en.UnPartBody=Some items couldn't be removed (for example, a file is in use). Close programs that may use them, then press Retry. You can also finish later: Settings → Apps → Installed apps → Scribby → Uninstall. Your transcripts are not affected.
en.UnFailTitle=Scribby wasn't removed
en.UnFailBody=Scribby couldn't be removed. Nothing was deleted. The log has the details.
en.UnErrElevated=Please run the Scribby uninstaller as a normal user, not as administrator. Nothing has been deleted.%n%nClose this window and uninstall Scribby from Settings → Apps → Installed apps.
en.UnErrBroken=Scribby can't be removed: files it needs for removal are missing. Nothing has been deleted.%n%nRun the Scribby installer again to repair it, then uninstall Scribby.
en.UnLogLocation=The uninstall log is here:%n%1
en.UnDecimalSep=.
en.UnSizeGB=%1 GB
en.UnSizeMB=%1 MB
en.UnSizeKB=%1 KB

ru.MsgBtnRetry=Повторить
ru.MsgBtnClose=Закрыть
ru.MsgBtnInstallAnyway=&Установить всё равно
ru.MsgBtnOpenLog=Открыть лог
ru.MsgBtnShowDetails=Показать подробности
ru.MsgBtnHideDetails=Скрыть подробности
ru.MsgLogLocation=Лог установки лежит здесь:%n%1
ru.MsgWelcomeTitle=Установка Scribby %1
ru.MsgWelcomeBody=Scribby расшифровывает аудио прямо на вашем компьютере и отмечает, кто говорит. Аудио никуда не отправляется.%n%nУстановщик:%n• установит Scribby только для вашей учётной записи Windows, в %2 — права администратора не нужны;%n• скачает Python и пакеты программы: несколько ГБ, примерно 15–30 минут.%n%nНужны интернет и около 13 ГБ свободного места (позже модели займут ещё до 9 ГБ). Рекомендуется видеокарта NVIDIA.
ru.MsgUpdateTitle=Обновление Scribby до версии %2
ru.MsgUpdateBody=На компьютере установлен Scribby %1. Установщик обновит его до версии %2.%n%nНастройки, сохранённые расшифровки и скачанные модели не меняются — обновляются только файлы программы и пакеты. Перед продолжением закройте Scribby.
ru.MsgRepairTitle=Восстановление Scribby %1
ru.MsgRepairBody=Scribby %1 уже установлен. Если продолжить, установщик проверит его и восстановит то, чего не хватает или что сломалось.%n%nНастройки, сохранённые расшифровки и скачанные модели не меняются. Перед продолжением закройте Scribby.
ru.MsgLicenseNote=Во время установки из интернета скачиваются: Python (python-build-standalone), пакеты Python с PyPI, PyTorch и NVIDIA cuBLAS (лицензия NVIDIA). Модели скачиваются позже — их загружает сам Scribby при первом использовании.
ru.MsgReadyBody=Scribby будет установлен в папку:%n%1%n%nЗагрузка — несколько ГБ, займёт примерно 15–30 минут. Не отключайте интернет и не переводите компьютер в сон.
ru.MsgDowngradeTitle=Уже установлена более новая версия Scribby
ru.MsgDowngradeBody=На компьютере установлен Scribby %1. В этом установщике более старая версия — %2, а заменять новую версию старой он не умеет.%n%nНичего не изменено. Чтобы пользоваться Scribby дальше, просто откройте его как обычно.%n%nЕсли вам действительно нужна версия %2: сначала удалите Scribby (Параметры → Приложения → Установленные приложения → Scribby → Удалить), затем запустите этот установщик снова.
ru.MsgPreflightTitle=Проверка компьютера
ru.MsgPreflightRunning=Проверяю компьютер: свободное место, видеокарту, интернет и не открыт ли Scribby...
ru.MsgPreflightOk=Всё готово. Нажмите «Далее», чтобы продолжить.
ru.MsgPreflightBlockedTitle=Пока установить Scribby нельзя. Устраните проблему ниже и нажмите «Повторить».
ru.MsgPreflightWarnTitle=Установить Scribby можно, но сначала прочитайте:
ru.MsgPreflightHelperFailed=Установщику не удалось проверить компьютер. Нажмите «Повторить». Если ошибка повторится, подробности — в логе:%n%1
ru.MsgBlockNoVcruntime=В Windows нет пакета Microsoft Visual C++ Redistributable (x64) — без него Scribby не запустится. Установщик не может поставить его сам: для этого нужны права администратора.%n%n1. Скачайте и запустите этот файл (или попросите того, кто управляет компьютером):%nhttps://aka.ms/vs/17/release/vc_redist.x64.exe%n2. Когда он закончит, вернитесь сюда и нажмите «Повторить».%n%nНе хватает файлов: %1
ru.MsgBlockDiskApp=Мало места на диске %3. Scribby нужно там около %2 ГБ, свободно %1 ГБ.%n%nОсвободите место (например, очистите корзину или удалите ненужные большие файлы) и нажмите «Повторить».
ru.MsgWarnDiskProfile=На диске %2 свободно %1 ГБ. Позже Scribby сохранит туда модели распознавания и пересказа (до 9 ГБ), и места может не хватить. Можно установить сейчас и освободить место до первой расшифровки.
ru.MsgBlockPathLong=Путь к папке, куда ставится Scribby, слишком длинный для Windows (%1 символов). Обычно так бывает при очень длинном имени учётной записи Windows.%n%nПопросите того, кто управляет компьютером, включить в Windows поддержку длинных путей, или установите Scribby под учётной записью с более коротким именем. Затем нажмите «Повторить».
ru.MsgBlockRunning=Scribby открыт. Закройте все окна Scribby (в том числе живой режим) и нажмите «Повторить».
ru.MsgWarnNoNvidia=Видеокарта NVIDIA не найдена. Scribby сделан и проверен для видеокарт NVIDIA. Без неё программа сама выберет расшифровку на процессоре — это намного медленнее и пока проверено не полностью. Пересказ тоже пойдёт на процессоре, только медленнее.
ru.MsgBlockNoNvidia=Видеокарта NVIDIA не найдена. Этой версии Scribby нужна видеокарта NVIDIA, поэтому на этот компьютер её установить нельзя.
ru.MsgWarnDriverOld=Версия драйвера NVIDIA — %1, а Scribby проверен с версией %2 и новее. Scribby может не суметь задействовать видеокарту. Обновите драйвер с сайта nvidia.com (можно и после установки).
ru.MsgBlockNoNetwork=Нет связи с %1. Оттуда скачиваются файлы Scribby во время установки.%n%nПроверьте, что интернет работает. Если вы используете прокси, VPN или рабочую сеть — убедитесь, что %1 не заблокирован. Затем нажмите «Повторить».
ru.MsgWarnNoTorchFiles=Нет связи с %1. Оттуда во время установки скачивается движок распознавания речи, поэтому скачивание может не получиться, если %1 блокирует файрвол, прокси или рабочая сеть. Установить можно; если установка остановится на этом шаге, разрешите доступ к %1 и запустите установщик снова.
ru.MsgPyDownloadCaption=Скачиваю Python (22 МБ)
ru.MsgPyDownloadDesc=Scribby использует собственную копию Python внутри своей папки. Больше ничего на компьютере не меняется.
ru.MsgPyUnpacking=Распаковываю Python...
ru.MsgErrPyHash=Скачанный файл Python не прошёл проверку безопасности (это не тот файл, который ожидает Scribby). Возможно, он повредился при загрузке. Ничего не установлено.%n%nНажмите «Повторить», чтобы скачать его заново. Если это повторяется, возможно, ваша сеть подменяет загрузки — попробуйте другую сеть.%n%n%1
ru.MsgErrPyNetwork=Не удалось скачать Python: связь прервалась. Ничего не установлено.%n%nПроверьте интернет и нажмите «Повторить».%n%n%1
ru.MsgErrPyInstall=Python скачан, но распаковать его в папку Scribby не удалось. Прежняя копия, если была, сохранена.%n%nНажмите «Повторить». Если ошибка повторится, подробности — в логе.%n%n%1
ru.MsgInstallNote=Это самая долгая часть: скачивается несколько ГБ, может уйти 15–30 минут. Установщик работает, даже если строка ниже долго не меняется, — нажмите «Показать подробности», чтобы следить. Отменить на этом шаге нельзя.
ru.MsgStageStarting=Начинаю установку...
ru.MsgStageCheck=Проверяю компьютер...
ru.MsgStageShortcuts=Проверяю ярлыки...
ru.MsgStageEngine=Устанавливаю движок распознавания — это самый долгий шаг...
ru.MsgStageGui=Устанавливаю окно программы — несколько минут...
ru.MsgStageVerify=Проверяю установленные пакеты...
ru.MsgStageShortcutsFinal=Создаю ярлыки в «Пуске» и на рабочем столе...
ru.MsgStageSummary=Завершаю...
ru.MsgErrTitle=Scribby установлен не полностью
ru.MsgErrTitleNotStarted=Установка не завершена
ru.MsgErrExit2=Установка остановлена: на компьютере не хватает нужного условия:%n%2%n%nУстраните его и нажмите «Повторить».%n%n%1
ru.MsgErrExit3=Scribby не смог создать своё рабочее окружение в папке программы. Нажмите «Повторить» — установщик пересоздаст его. Если не получится снова, перезагрузите компьютер и попробуйте ещё раз.%n%n%1
ru.MsgErrExit4=Не удалось скачать пакеты, нужные Scribby. Проверьте интернет (а также прокси или VPN, если вы их используете) и нажмите «Повторить».%n%n%1
ru.MsgErrExit5=Файлы Scribby на месте, но финальная самопроверка не прошла — Scribby может не запуститься.%n%nНажмите «Повторить» один раз. Если сообщение появится снова, часть файлов программы повреждена: нажмите «Переустановить начисто». Установщик удалит пакеты Python программы и скачает их заново (до 2,5 ГБ, примерно столько же времени, сколько первая установка). Настройки, расшифровки и модели распознавания сохранятся.%n%n%1
ru.MsgErrExit5Damaged=Файлы Scribby на месте, но часть пакетов Python повреждена — Scribby может не запуститься. «Повторить» здесь не поможет.%n%nНажмите «Переустановить начисто». Установщик удалит пакеты Python программы и скачает их заново (до 2,5 ГБ, примерно столько же времени, сколько первая установка). Настройки, расшифровки и модели распознавания сохранятся.%n%n%1
ru.MsgBtnReinstallClean=Переустановить &начисто
ru.MsgErrDetails=Технические подробности:%n%1
ru.MsgFinishFailBody=Scribby установлен не полностью.%n%nЧтобы попробовать ещё раз, снова запустите этот установщик — он продолжит с того места, где остановился.%n%n%1
ru.MsgFinishFailBodyDamaged=Scribby установлен не полностью: часть файлов программы не прошла финальную проверку.%n%nЗапустите этот установщик ещё раз. Если он снова остановится на этой проверке, нажмите в его окне «Переустановить начисто».%n%n%1
ru.MsgPreflightHelperFailedNoLog=Установщику не удалось проверить компьютер. Нажмите «Повторить». Если ошибка повторится, перезагрузите компьютер и снова запустите установщик.
ru.MsgErrExitOther=Во время установки произошла непредвиденная ошибка (код %2). Нажмите «Повторить». Если она повторится, подробности — в логе.%n%n%1
ru.MsgErrElevated=Запустите установщик Scribby как обычный пользователь, не от имени администратора. Закройте это окно и снова дважды щёлкните по установщику.
ru.MsgErrCustomDir=Этот установщик всегда ставит Scribby в папку:%n%1%n%nДругая папка (например, через параметр командной строки /DIR=) не поддерживается. Ничего не установлено. Запустите установщик снова без этого параметра.
ru.MsgFinishTitle=Scribby установлен
ru.MsgFinishUpdatedTitle=Scribby обновлён до версии %1
ru.MsgFinishLaunch=Запустить Scribby
ru.MsgFinishModels=При первой расшифровке Scribby скачает модель распознавания (до 3 ГБ) — для этого нужен интернет. Модель пересказа (до 4,7 ГБ) скачается, когда вы впервые попросите пересказ.%n%nДля подписей спикеров Scribby нужен бесплатный токен Hugging Face. Установщик его не спрашивает; Scribby сам подскажет, как его получить, когда он понадобится.
ru.MsgFinishUpdatedModels=Уже скачанные модели сохранены и заново скачиваться не будут.
ru.MsgFinishWarnings=Установлено с предупреждениями:%n%1%n%nПодробности — в логе.
ru.UnTitle=Удаление Scribby
ru.UnRunningBody=Scribby открыт. Закройте все окна Scribby (в том числе живой режим) и нажмите «Повторить». Ничего не удалено.
ru.UnConfirmHead=Будут удалены Scribby и всё, что он создал:
ru.UnItemProgram=Программа и её Python — %1
ru.UnItemData=Ваши данные Scribby: настройки, пресеты терминологии, свои PII-паттерны, шаблоны саммари, голосовые профили — %1
ru.UnItemTemp=Временные файлы и логи установки — %1
ru.UnItemShortcuts=Ярлыки в «Пуске» и на рабочем столе
ru.UnItemRecords=Записи Windows о Scribby
ru.UnItemEntry=Запись Scribby в «Установленных приложениях»
ru.UnKept=Сохранённые расшифровки и экспортированные файлы останутся.
ru.UnLiveMove=Записи живого режима будут перенесены в %1.
ru.UnLiveStay=Записи живого режима нельзя перенести в «Документы» (там нет подходящей папки). Они останутся в %1, и Scribby будет удалён не полностью. Скопируйте или удалите эту папку сами.
ru.UnModelsCheck=Удалить и модели распознавания Scribby (%1)
ru.UnModelsWarn=Они лежат в папке, общей с другими программами. Программа, которой они нужны, скачает их заново.
ru.UnNoCancel=Начатое удаление отменить нельзя.
ru.UnBtnUninstall=Удалить
ru.UnBtnCancel=Отмена
ru.UnStLive=Переношу записи живого режима в «Документы»...
ru.UnStData=Удаляю данные Scribby и временные файлы...
ru.UnStModels=Удаляю модели распознавания (%1)...
ru.UnStProgram=Удаляю файлы программы (%1). Это может занять несколько минут...
ru.UnStFinish=Удаляю ярлыки и записи Windows...
ru.UnPreparing=Готовлюсь к удалению Scribby...%nСчитаю файлы, которые нужно удалить. Обычно это занимает несколько секунд.
ru.UnStStart=Начинаю удаление...
ru.UnDoneTitle=Scribby удалён
ru.UnLeftHead=Оставлено намеренно — удалите сами, если больше не нужно:
ru.UnLeftToken=Если вы добавляли токен Hugging Face, отзовите его на сайте Hugging Face.
ru.UnBtnToken=Открыть страницу токенов
ru.UnLeftCaches=Кэш загрузок pip и кэш драйвера NVIDIA — ими пользуются и другие программы.
ru.UnLeftMic=Доступ к микрофону: Параметры → Конфиденциальность и защита → Микрофон.
ru.UnLeftModels=Модели распознавания (%1) в общей папке Hugging Face.
ru.UnLeftPin=Значок Scribby остался на панели задач: щёлкните его правой кнопкой и выберите «Открепить от панели задач».
ru.UnKeptHead=Не удалено — Scribby не смог убедиться, что это его файлы, поэтому не тронул их:
ru.UnKeptModelsNotTouched=Модели распознавания не тронуты: путь к папке Hugging Face указан не полностью.
ru.UnKeptMore=…и ещё %1. Полный список — в логе.
ru.UnPartTitle=Scribby удалён не полностью
ru.UnPartBody=Часть файлов удалить не удалось (например, файл занят). Закройте программы, которые могут их использовать, и нажмите «Повторить». Можно закончить и позже: Параметры → Приложения → Установленные приложения → Scribby → Удалить. Расшифровки не затронуты.
ru.UnFailTitle=Scribby не удалён
ru.UnFailBody=Удалить Scribby не удалось. Ничего не удалено. Подробности — в логе.
ru.UnErrElevated=Запустите удаление Scribby как обычный пользователь, не от имени администратора. Ничего не удалено.%n%nЗакройте это окно и удалите Scribby через Параметры → Приложения → Установленные приложения.
ru.UnErrBroken=Удалить Scribby нельзя: не хватает файлов, нужных для удаления. Ничего не удалено.%n%nЗапустите установщик Scribby ещё раз: он восстановит программу. Затем снова удалите Scribby.
ru.UnLogLocation=Лог удаления лежит здесь:%n%1
ru.UnDecimalSep=,
ru.UnSizeGB=%1 ГБ
ru.UnSizeMB=%1 МБ
ru.UnSizeKB=%1 КБ

[Code]
var
  AppRoot: String;              // the install folder, known before the app constant is
  LogPath: String;              { %TEMP%\scribby-installer-<stamp>.log }
  HelperPath: String;
  HelperLines: TStringList;     { result lines of the last helper run }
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

function RunHelper(const Args: String; var Rc: Integer): Boolean;
begin
  HelperLines.Clear;
  Rc := -1;
  try
    Result := ExecAndLogOutput(PowerShellExe,
      '-NoProfile -ExecutionPolicy Bypass -File ' + Q(HelperPath) + ' ' + Args,
      ExpandConstant('{tmp}'), SW_HIDE, ewWaitUntilTerminated, Rc, @OnHelperLine);
  except
    WriteLog('helper did not start: ' + GetExceptionMessage);
    Result := False;
  end;
  WriteLog('helper exit code: ' + IntToStr(Rc));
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
  Line, TempDir: String;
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
  TempDir := GetEnv('TEMP');
  if TempDir = '' then
    TempDir := ExpandConstant('{localappdata}\Temp');
  LogPath := NewLogPath(LongPathOf(TempDir));
  HelperLines := TStringList.Create;
  // Same folder as DefaultDirName; the app constant cannot be expanded this early.
  AppRoot := ExpandConstant('{userpf}\Scribby');
  WriteLog('Scribby installer {#AppVersion}; folder: ' + AppRoot);

  ExtractTemporaryFile('installer-helper.ps1');
  HelperPath := ExpandConstant('{tmp}\installer-helper.ps1');

  VersionState := 'UNKNOWN';
  InstalledVersion := '';
  Line := '';
  if RunHelper('-Action CompareVersion -Root ' + Q(AppRoot) + ' -New {#AppVersion}', Rc) and (Rc = 0) then
    Line := FirstResult('NONE,OLDER,SAME,NEWER,UNKNOWN');
  if Line = '' then
    WriteLog('version check failed; continuing as a repair')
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
  WizardForm.NextButton.Left := WizardForm.NextButton.Left - D;
  WizardForm.NextButton.Width := W;
  WizardForm.BackButton.Left := WizardForm.BackButton.Left - D;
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
    ' -MinFreeGbProfile {#MinFreeGbProfile} -NoNvidiaPolicy {#NoNvidiaPolicy}', Rc);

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
  if RunHelper('-Action CheckPython -Root ' + Q(AppRoot) + ' -Version {#PyVersion} -Sha256 {#PySha256}', Rc) and (Rc = 0) then
    State := FirstResult('OK,MISSING,MISMATCH');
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

procedure DoPostInstallSteps;
var
  Rc, Choice: Integer;
  Ok: Boolean;
  Body, CleanEnv: String;
begin
  SetupOk := False;
  PythonReplaced := False;
  PrepareInstallingPage;

  if NeedPython then
    repeat
      SetStatus(CustomMessage('MsgPyUnpacking'));
      SetProgress(2);
      Ok := RunHelper('-Action InstallPython -Root ' + Q(AppRoot) +
        ' -Archive ' + Q(ExpandConstant('{tmp}\python.tar.gz')) +
        ' -Version {#PyVersion} -Sha256 {#PySha256}', Rc);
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
        ' -NewManifest ' + Q(ExpandConstant('{tmp}\scribby-new-manifest.txt')), Rc);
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
end;

function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo, MemoTypeInfo,
  MemoComponentsInfo, MemoGroupInfo, MemoTasksInfo: String): String;
begin
  Result := FmtMessage(CustomMessage('MsgReadyBody'), [AppRoot]);
end;

procedure ShowFinish;
var
  Heading, Body: String;
  Delta: Integer;
begin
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
    if WarnTexts <> '' then
      Body := Body + #13#10#13#10 + FmtMessage(CustomMessage('MsgFinishWarnings'), [WarnTexts]);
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

  FinishLogButton.Left := WizardForm.FinishedLabel.Left;
  FinishLogButton.Top := WizardForm.FinishedPage.Height - FinishLogButton.Height - ScaleY(8);
  { After a failure there is no Launch check box: put the button right under
    the text. At the page bottom it covered the text's last line, the log
    path (T16 finding 28: "The installation log is here:" with no path). }
  if (not SetupOk) and
     (WizardForm.FinishedLabel.Top + WizardForm.FinishedLabel.Height + ScaleY(8) + FinishLogButton.Height
       <= WizardForm.FinishedPage.Height - ScaleY(8)) then
    FinishLogButton.Top := WizardForm.FinishedLabel.Top + WizardForm.FinishedLabel.Height + ScaleY(8);
  FinishLogButton.Visible := (LogPath <> '') and ((not SetupOk) or (WarnTexts <> ''));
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
  end;
end;

{ The "Getting ready" window, shown at once while the dry run counts
  (T16 finding 23: 35-90 s without any window before). No buttons: the dry
  run deletes nothing, and Inno disables our windows while it runs. Closed
  by ShowConfirm once the confirm window is up (so the foreground passes from
  one window of ours to the next), or before any other screen. }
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

procedure ConfirmActivate(Sender: TObject);
begin
  ClosePreparing;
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
  W, Y, Inner, BtnTop: Integer;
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
    { The "Getting ready" window goes once this one is active, not before:
      closed earlier, the foreground could pass to another program's window
      and this one would open behind it (T16 finding 34). }
    Form.OnActivate := @ConfirmActivate;
    Result := Form.ShowModal = mrOk;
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
