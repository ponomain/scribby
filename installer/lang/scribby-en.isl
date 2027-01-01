; Scribby installer texts (en). scribby.iss loads this file after Inno's own
; language file (MessagesFile in [Languages]); build.ps1 passes the folder as LangDir.
; %n = line break, %1..%3 = FmtMessage arguments.

[Messages]
; Inno's own question when unins000.exe is started directly (no /SILENT); its
; Yes/No buttons follow the Windows language. Texts: T16 UX triage, finding 33.
ConfirmUninstall=Start removing %1 now?%n%nThis is the last question: once removal starts, it can't be cancelled.

[CustomMessages]
; Texts: local-ai-app-ux-designer, installer plan "Тексты задачи 10".
MsgBtnRetry=Retry
MsgBtnClose=Close
MsgBtnInstallAnyway=&Install anyway
MsgBtnOpenLog=Open log
MsgBtnShowDetails=Show details
MsgBtnHideDetails=Hide details
MsgLogLocation=The installation log is here:%n%1
MsgWelcomeTitle=Install Scribby %1
MsgWelcomeBody=Scribby transcribes audio on your own computer and marks who is speaking. Your audio never leaves this computer.%n%nThis installer:%n• installs Scribby for your Windows account only, in %2 — no administrator rights needed;%n• downloads Python and the program's packages: several GB, about 15–30 minutes.%n%nYou need an internet connection and about 13 GB of free space (models later take up to 14 GB more). An NVIDIA graphics card is recommended.
MsgUpdateTitle=Update Scribby to %2
MsgUpdateBody=Scribby %1 is installed on this computer. This installer will update it to version %2.%n%nYour settings, saved transcripts and downloaded models stay as they are. Only the program files and packages are updated. Close Scribby before you continue.
MsgRepairTitle=Repair Scribby %1
MsgRepairBody=Scribby %1 is already installed. Continuing will check it and restore anything that is missing or broken.%n%nYour settings, saved transcripts and downloaded models stay as they are. Close Scribby before you continue.
MsgLangPageTitle=Scribby interface language
MsgLangPageDesc=The installer and Scribby use different languages. You can change this later in Scribby's settings.
MsgLangPageQuestion=Which language should Scribby use?
MsgLangKeep=Keep %1
MsgLangSwitch=Switch to %1
MsgLicenseNote=During installation these are downloaded from the internet: Python (python-build-standalone), Python packages from PyPI, PyTorch, and NVIDIA cuBLAS (NVIDIA license). Models are downloaded later, by Scribby itself, when you first use them.
MsgReadyBody=Scribby will be installed in:%n%1%n%nThe download is several GB and takes about 15–30 minutes. Keep the computer connected to the internet and awake.
MsgDowngradeTitle=A newer Scribby is already installed
MsgDowngradeBody=Scribby %1 is installed on this computer. This installer contains an older version, %2, and cannot replace a newer version with an older one.%n%nNothing has been changed. To keep using Scribby, just open it as usual.%n%nIf you really need version %2: first remove Scribby (Settings → Apps → Installed apps → Scribby → Uninstall), then run this installer again.
MsgPreflightTitle=Checking your computer
MsgPreflightRunning=Checking your computer: free space, graphics card, internet connection, and whether Scribby is open...
MsgPreflightOk=Everything is ready. Press Next to continue.
MsgPreflightBlockedTitle=Scribby can't be installed yet. Fix the problem below, then press Retry.
MsgPreflightWarnTitle=You can install Scribby, but please read this first:
MsgPreflightHelperFailed=The installer couldn't finish checking your computer. Press Retry. If it happens again, the log has the details:%n%1
MsgBlockNoVcruntime=Windows is missing the Microsoft Visual C++ Redistributable (x64), which Scribby needs to run. This installer can't add it, because that requires administrator rights.%n%n1. Download and run this file (or ask whoever manages this computer to do it):%nhttps://aka.ms/vs/17/release/vc_redist.x64.exe%n2. When it has finished, come back here and press Retry.%n%nMissing files: %1
MsgBlockDiskApp=Not enough free space on drive %3. Scribby needs about %2 GB there; %1 GB is free.%n%nFree up some space (for example, empty the Recycle Bin or delete large files you don't need), then press Retry.
MsgWarnDiskProfile=Drive %2 has %1 GB free. Scribby will store its speech and summary models there later (up to 14 GB), so it may run out of space when it downloads them. You can install now and free up space before the first transcription.
MsgBlockPathLong=The folder Scribby installs into has a path that is too long for Windows (%1 characters). This usually happens with a very long Windows user name.%n%nAsk whoever manages this computer to turn on long path support in Windows, or install Scribby under a Windows account with a shorter name. Then press Retry.
MsgBlockRunning=Scribby is open. Close all Scribby windows (including Live mode), then press Retry.
MsgWarnNoNvidia=No NVIDIA graphics card was found. Scribby is built and tested for NVIDIA graphics cards. Without one, the program will automatically transcribe on the processor instead — this is much slower and has not been fully tested yet. Summaries will also run on the processor, only slower.
MsgBlockNoNvidia=No NVIDIA graphics card was found. This version of Scribby needs an NVIDIA graphics card, so it can't be installed on this computer.
MsgWarnDriverOld=Your NVIDIA driver is version %1; Scribby is tested with version %2 or newer. Scribby may not be able to use the graphics card. Update the driver from nvidia.com (you can do it after installing).
MsgBlockNoNetwork=Can't connect to %1. Scribby downloads its files from there during installation.%n%nCheck that the internet is working. If you use a proxy, VPN or a company network, make sure %1 isn't blocked. Then press Retry.
MsgWarnNoTorchFiles=Can't connect to %1. The speech engine is downloaded from there during installation, so that download may fail if a firewall, proxy or company network blocks %1. You can still install; if it fails at that step, allow %1 and run the installer again.
MsgWarnUiLanguageNotSaved=Couldn't save the interface language. Scribby will start in its previous language.
MsgPyDownloadCaption=Downloading Python (22 MB)
MsgPyDownloadDesc=Scribby uses its own copy of Python, kept inside its folder. Nothing else on your computer is changed.
MsgPyUnpacking=Unpacking Python...
MsgErrPyHash=The downloaded Python file didn't pass the safety check (it is not the exact file Scribby expects). It may have been damaged on the way. Nothing was installed.%n%nPress Retry to download it again. If this keeps happening, your network may be changing downloads; try another network.%n%n%1
MsgErrPyNetwork=Python couldn't be downloaded: the connection failed. Nothing was installed.%n%nCheck the internet connection and press Retry.%n%n%1
MsgErrPyInstall=Python was downloaded but couldn't be unpacked into the Scribby folder. Your previous copy, if any, was kept.%n%nPress Retry. If it fails again, the log has the details.%n%n%1
MsgInstallNote=This is the longest part: it downloads several GB and may take 15–30 minutes. The installer is working even when the line below doesn't change for a while — press Show details to watch it. Cancel isn't available during this step.
MsgStageStarting=Starting installation...
MsgStageCheck=Checking this computer...
MsgStageShortcuts=Checking shortcuts...
MsgStageEngine=Installing the speech engine — the longest step...
MsgStageGui=Installing the program window — a few minutes...
MsgStageVerify=Checking the installed packages...
MsgStageShortcutsFinal=Creating shortcuts in Start and on the desktop...
MsgStageSummary=Finishing up...
MsgErrTitle=Scribby wasn't installed completely
MsgErrTitleNotStarted=The installation didn't finish
MsgErrExit2=Installation stopped because something this computer needs is missing:%n%2%n%nFix it, then press Retry.%n%n%1
MsgErrExit3=Scribby couldn't create its working environment in the program folder. Press Retry — the installer will rebuild it. If it fails again, restart the computer and try once more.%n%n%1
MsgErrExit4=The packages Scribby needs couldn't be downloaded. Check the internet connection (and your proxy or VPN, if you use one), then press Retry.%n%n%1
MsgErrExit5=Scribby's files are in place, but its final self-check failed, so Scribby may not start.%n%nPress Retry once. If this message appears again, some program files are damaged: press Reinstall cleanly. It deletes Scribby's Python packages and downloads them again (up to about 2.5 GB, roughly as long as the first installation). Your settings, transcripts and speech models are kept.%n%n%1
MsgErrExit5Damaged=Scribby's files are in place, but some of its Python packages are damaged, so Scribby may not start. Retry won't fix this.%n%nPress Reinstall cleanly. It deletes Scribby's Python packages and downloads them again (up to about 2.5 GB, roughly as long as the first installation). Your settings, transcripts and speech models are kept.%n%n%1
MsgBtnReinstallClean=Reinstall &cleanly
MsgErrDetails=Technical details:%n%1
MsgFinishFailBody=Scribby wasn't installed completely.%n%nTo try again, run this installer again — it continues from where it stopped.%n%n%1
MsgFinishFailBodyDamaged=Scribby wasn't installed completely: some program files failed the final check.%n%nRun this installer again. If it stops at the same check, press Reinstall cleanly in its window.%n%n%1
MsgPreflightHelperFailedNoLog=The installer couldn't finish checking your computer. Press Retry. If it happens again, restart the computer and run the installer again.
MsgErrExitOther=Something unexpected went wrong during installation (code %2). Press Retry. If it happens again, the log has the details.%n%n%1
MsgErrElevated=Please run the Scribby installer as a normal user, not as administrator. Close this window and double-click the installer again.
MsgErrCustomDir=This installer always installs Scribby into this folder:%n%1%n%nA different folder (for example from the /DIR= command-line option) is not supported. Nothing was installed. Run the installer again without that option.
MsgFinishTitle=Scribby is installed
MsgFinishUpdatedTitle=Scribby is updated to %1
MsgFinishLaunch=Launch Scribby
MsgFinishModels=The first time you transcribe, Scribby will download the speech model (up to 3 GB) — this needs the internet. The summary model (up to 6.2 GB) is downloaded the first time you ask for a summary.%n%nTo label speakers, Scribby needs a free Hugging Face token. The installer never asks for it; Scribby will explain how to get one when you need it.
MsgFinishUpdatedModels=Models you have already downloaded are kept and won't be downloaded again.
MsgFinishWarnings=Installed with warnings:%n%1%n%nThe log has the details.
; Uninstaller (windowed uninstall design, screen texts; UnErr*, UnLogLocation, UnBtnCancel
; and the size units are additions of the implementation).
UnTitle=Uninstall Scribby
UnRunningBody=Scribby is open. Close all Scribby windows (including Live mode), then press Retry. Nothing has been deleted.
UnConfirmHead=Scribby and everything it created will be deleted:
UnItemProgram=Program and its Python — %1
UnItemData=Your Scribby data: settings, terminology presets, custom PII patterns, summary templates, voice profiles — %1
UnItemTemp=Temporary files and setup logs — %1
UnItemShortcuts=Shortcuts in Start and on the desktop
UnItemRecords=Windows records about Scribby
UnItemEntry=The Scribby entry in Installed apps
UnKept=Your saved transcripts and exports are kept.
UnLiveMove=Live recordings will be moved to %1.
UnLiveStay=Live recordings can't be moved to Documents (no safe folder there), so they stay in %1 and Scribby will be only partly removed. Copy or delete that folder yourself.
UnModelsCheck=Also delete Scribby's speech models (%1)
UnModelsWarn=They are in a folder other programs can share. A program that uses them will download them again.
UnNoCancel=Once deletion starts, it can't be cancelled.
UnBtnUninstall=Uninstall
UnBtnCancel=Cancel
UnStLive=Moving Live recordings to Documents...
UnStData=Deleting your Scribby data and temporary files...
UnStModels=Deleting speech models (%1)...
UnStProgram=Deleting program files (%1). This may take a few minutes...
UnStFinish=Removing shortcuts and Windows records...
UnPreparing=Getting ready to uninstall Scribby...%nCounting the files to remove. This usually takes a few seconds.
UnStStart=Starting to uninstall...
UnDoneTitle=Scribby has been removed
UnLeftHead=Left on purpose — remove them yourself if you no longer need them:
UnLeftToken=If you added a Hugging Face token, revoke it on the Hugging Face website.
UnBtnToken=Open token page
UnLeftCaches=pip's download cache and the NVIDIA driver's cache — other programs use them too.
UnLeftMic=Microphone permission: Settings → Privacy & security → Microphone.
UnLeftModels=Speech models (%1) in the shared Hugging Face folder.
UnLeftPin=Scribby is still pinned to the taskbar: right-click its icon and choose Unpin from taskbar.
UnKeptHead=Not deleted — Scribby couldn't confirm these are its own files, so it left them alone:
UnKeptModelsNotTouched=Speech models were not touched: the Hugging Face folder setting is not a full path.
UnKeptMore=…and %1 more. The full list is in the log.
UnPartTitle=Scribby was only partly removed
UnPartBody=Some items couldn't be removed (for example, a file is in use). Close programs that may use them, then press Retry. You can also finish later: Settings → Apps → Installed apps → Scribby → Uninstall. Your transcripts are not affected.
UnFailTitle=Scribby wasn't removed
UnFailBody=Scribby couldn't be removed. Nothing was deleted. The log has the details.
UnErrElevated=Please run the Scribby uninstaller as a normal user, not as administrator. Nothing has been deleted.%n%nClose this window and uninstall Scribby from Settings → Apps → Installed apps.
UnErrBroken=Scribby can't be removed: files it needs for removal are missing. Nothing has been deleted.%n%nRun the Scribby installer again to repair it, then uninstall Scribby.
UnLogLocation=The uninstall log is here:%n%1
UnDecimalSep=.
UnSizeGB=%1 GB
UnSizeMB=%1 MB
UnSizeKB=%1 KB
