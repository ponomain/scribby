# Installing Scribby

Most people want the [installer](#installer). You can also install
[from source](#from-source) with `setup.ps1`. The installer is not code-signed,
so Windows warns before it runs ([what to do](#windows-smartscreen-warning)).

Neither way downloads a model: each model is downloaded the first time you use
it. Speaker labels also need a Hugging Face token, see
[speaker-labels.md](speaker-labels.md).

## Requirements

- Windows 11, 64-bit.
- An NVIDIA GPU with a driver that supports CUDA 13 (the PyTorch build is
  `cu130`): version 580 or newer. Run `nvidia-smi` in PowerShell to see your
  driver version. Scribby was tested only on an RTX 5070 Ti Laptop GPU with
  12 GB (Blackwell, sm_120); other GPUs have not been tested.
- The Microsoft Visual C++ Redistributable (x64),
  <https://aka.ms/vs/17/release/vc_redist.x64.exe>. PyTorch and CTranslate2
  do not load without it, and a clean Windows 11 may lack it.
- About 13 GB of free space on the drive of the Scribby folder, plus the models.
- Python 3.12, 64-bit; the installer brings its own (see [Python](#python)).
- Internet access for installation and for the first download of each model.
  The hosts are listed in [privacy.md](privacy.md).

No administrator rights are needed. The installer refuses to run as
administrator, and `setup.ps1` warns, because the environments would then
belong to the administrator account.

Without an NVIDIA GPU the installer warns and lets you continue, and Scribby
runs on the processor (the engine has `--device cpu`). This is not a supported
scenario: it is much slower and only partly tested. Setup finishes, the GUI
starts with CPU settings and transcription was measured on one fast processor
([benchmarks](benchmarks.md)), but summaries on the CPU have not been tested.

### Python

The installer always sets up its own private Python 3.12.16 (a standalone
build, a download of about 22 MB) in the `python` folder inside the Scribby
folder. It checks the download against a SHA256 value built into the
installer, and it never uses or changes a Python you already have.

From source you install Python 3.12 (64-bit) yourself. `setup.ps1` stops on any
other version, 3.13 and 3.14 included, because the pinned packages were
verified on 3.12 only. The last 3.12 release with a Windows installer on
python.org is [3.12.10](https://www.python.org/downloads/release/python-31210/);
later 3.12 releases are source-only. Pick the 64-bit Windows installer and keep
the "py launcher" option ticked. It installs side by side with other Python
versions. Scribby was verified with 3.12.16 only; another 3.12 release,
3.12.10 included, is expected to work but has not been verified.

### Disk space and memory

`setup.ps1` and the installer check for about 13 GB of free space, which
includes download scratch space. Afterwards the two environments use about
7.5 GB (measured on the development machine: 5.6 GB engine, 1.8 GB GUI, of
which about 586 MB are NVIDIA cuBLAS libraries for summaries). When you run
`setup.ps1` yourself, pip also keeps a download cache of a few GB in
`%LOCALAPPDATA%\pip\Cache`. `venv312\Scripts\python.exe -m pip cache purge`
empties it for all your Python projects.

Models go to the Hugging Face cache (normally `~\.cache\huggingface\hub`), not
to the Scribby folder:

| Model | Download |
|---|---|
| Whisper `large-v3` | about 2.9 GB |
| Whisper `large-v3-turbo` | about 1.6 GB |
| Whisper `medium` | about 1.5 GB |
| Whisper `small` | about 0.5 GB |
| GigaAM (optional) | about 0.95 GB for the GPU, 0.25 GB for the CPU |
| Parakeet (optional) | about 1.5 GB |
| Speaker identification (pyannote) | tens of MB |
| Summary model Qwen3.5-9B (optional) | about 6.2 GB |
| Summary model Qwen3.5-4B (optional) | about 3 GB |
| Summary model Qwen2.5-7B (optional) | about 4.7 GB |
| Summary model Vikhr 1.5B (optional) | about 1 GB |

The whole recording is decoded into memory: plan for about 3.5 GB of RAM per
hour of audio. The length limit is in
[using.md](using.md#input-formats-and-limits).

### Why two environments

The engine runs in its own process with `venv312`, and the GUI runs in
`venv_gui`. The code looks for exactly these folder names next to the source.
`venv_gui` contains no PyTorch: transcription and diarization run only in
`venv312`, and only summaries run in `venv_gui`. A copy set up by the
installer has a third folder, `python`, with the private Python both
environments are built on.

## Installer

1. Download `ScribbySetup-<version>.exe` and `ScribbySetup-<version>.exe.sha256`
   from the Releases page of this repository.
2. In PowerShell, in the download folder, compare the file with its checksum:

   ```powershell
   Get-FileHash .\ScribbySetup-<version>.exe -Algorithm SHA256
   Get-Content .\ScribbySetup-<version>.exe.sha256
   ```

   The two hashes must be identical (letter case does not matter). This
   catches a damaged or swapped download only if the `.sha256` came from the
   same trusted Releases page, and it does not prove who built the file.
3. Double-click the `.exe` as a normal user. If SmartScreen warns, see
   [Windows SmartScreen warning](#windows-smartscreen-warning).
4. The installer checks the computer first. A missing Visual C++
   Redistributable or too little free space stops it and says what to do: for
   the Redistributable, run `vc_redist.x64.exe`, then press Retry. No NVIDIA
   GPU is only a warning.
5. Wait. The installer estimates 15 to 30 minutes for the private Python and
   several GB of packages (PyTorch alone is about 2 GB). If a step fails, press
   Retry.
6. Open "Scribby" from the Start menu or the desktop.

What the installer writes and changes:

- It installs for your Windows account only, always into
  `%LOCALAPPDATA%\Programs\Scribby`. A different folder (for example with the
  `/DIR=` option) is refused.
- It unpacks the private Python into the `python` folder, then runs `setup.ps1`
  with it to build `venv312` and `venv_gui` (see
  [What setup.ps1 changes](#what-setupps1-changes)). Its runs keep no pip
  download cache.
- It creates a `Scribby` shortcut in the Start menu and on the desktop and an
  **Uninstall Scribby** shortcut in the Scribby folder. If a `Scribby.lnk`
  already points at a copy you set up from source, the installer redirects it
  to the installed copy without asking (see
  [uninstall.md](uninstall.md#what-is-deleted)).
- It writes exactly one registry key, so that Scribby appears in Windows
  Settings, Apps, Installed apps:
  `HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\Scribby`. Nothing
  else in the registry, `PATH` or the PowerShell execution policy changes.
  Removing Scribby there runs the [uninstaller](uninstall.md).
- It saves the interface language as `ui_language` in
  `%APPDATA%\Scribby\settings.json` and keeps the other settings in that file
  (see [Installer language](#installer-language)).
- It writes a log to `%TEMP%\scribby-installer-<date>-<time>-<random>.log`.
  **Before you post a log in an issue, remove your Windows user name and
  folder paths from it.**

A newer installer run over an existing installation updates it; an older one
is refused.

### Windows SmartScreen warning

The installer is not code-signed, so SmartScreen will probably show "Windows
protected your PC" with an unknown publisher. That means Windows has no
signature to check; it does not mean the file is bad, and it does not prove the
file is good.

1. Compare the file's SHA256 with the one published on the Releases page, as in
   step 2 of the installer steps:

   ```powershell
   Get-FileHash .\ScribbySetup-<version>.exe -Algorithm SHA256
   ```

2. If the hashes match, choose "More info", then "Run anyway".

If you would rather not run an unsigned program, install
[from source](#from-source) and read the scripts first.

### Installer language

The installer runs in one of nine languages: English, Russian, Chinese
(Simplified), Hindi, Spanish, French, Arabic, Brazilian Portuguese and German.
It preselects your Windows display language, or English if that is not one of
the nine. The language you pick also becomes Scribby's interface language. To
choose it on the command line, pass `/LANG=<code>`, with `en`, `ru`, `zh_CN`,
`hi`, `es`, `fr`, `ar`, `pt_BR` or `de`.

When an update finds a different language already saved in `settings.json`, the
page "Scribby interface language" asks "Keep" the saved language or "Switch" to
the installer's. "Keep" is preselected and leaves `settings.json` untouched. You
can change the language later in Scribby's settings.

A silent install shows no page. It leaves an existing `settings.json` alone
unless you pass `/LANG=`. If the file cannot be written, the installation still
finishes, with a warning, and Scribby starts in its previous language.

## From source

1. Put the Scribby folder somewhere short and local, for example `C:\Scribby`.
   `setup.ps1` warns about OneDrive folders, network paths and paths too long
   for Windows, and these can make the install fail. Do not move the folder
   after setup: the environments inside it are not portable. If you move it,
   run `setup.ps1` again in the new place with `-Recreate`.
2. If the folder came from a downloaded ZIP and Windows blocks the script, run
   `Unblock-File .\setup.ps1` first (or choose Properties, Unblock on the ZIP
   before you extract it).
3. Read `setup.ps1`, then run it from PowerShell in the Scribby folder:

   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
   ```

   `-ExecutionPolicy Bypass` applies to this one run and changes no Windows
   setting. Add `-CreateShortcut` for Start menu and desktop shortcuts.
4. At the end you see "Setup finished." Yellow warnings do not mean that setup
   failed, but read them. Running it again continues where it stopped.

### What setup.ps1 changes

- It creates files only inside the Scribby folder, plus a log,
  `%TEMP%\scribby-setup-<date>-<time>.log` (each run deletes all but the newest
  four older ones), and the shortcuts if you pass `-CreateShortcut`. It needs
  no administrator rights and, run by hand, writes
  no registry key and does not change `PATH` or the execution policy.
- It always creates an **Uninstall Scribby** shortcut in the Scribby folder,
  before the install steps, so it is there even if a step fails.
- It finds Python 3.12 through the `py` launcher (or `-PythonExe`), creates
  `venv312` and `venv_gui` and installs the exact pins from
  `requirements-engine.txt` and `requirements-gui.txt`. PyTorch (CUDA 13.0
  build, about 2 GB) comes from `download.pytorch.org` (the files from
  `download-r2.pytorch.org`); other packages come from PyPI.
- The summaries step is separate: the llama-cpp-python CUDA wheel (about
  220 MB, from its GitHub release, SHA256-checked by pip) and NVIDIA's cuBLAS 13
  libraries (`nvidia-cublas==13.2.2.2` and `nvidia-cuda-nvrtc==13.2.86` from
  PyPI, about 430 MB to download and 586 MB on disk, under NVIDIA's proprietary
  licence, see [NOTICE.md](../NOTICE.md)). The CUDA Toolkit is not needed. If
  this step fails, setup continues with a warning and only summaries are
  unavailable; run `setup.ps1` again to retry.
- It checks Windows, Python, the NVIDIA driver, free space and connectivity
  first. Afterwards it runs `pip check`, imports PyTorch, PySide6,
  `llama_cpp` and the two cuBLAS DLLs, and warns if ONNX Runtime, which runs
  GigaAM and Parakeet, has no CUDA support. If that support was lost after the
  installation and the GPU works, running `setup.ps1` again reinstalls
  `onnxruntime-gpu` from PyPI.

| Option | Effect |
|---|---|
| `-DryRun` | Print every check and step, change nothing, write no log |
| `-CreateShortcut` | Also create the Start menu and desktop shortcuts |
| `-Recreate` | Delete the selected environments and build them again |
| `-SkipEngine` | Do not set up `venv312` |
| `-SkipGui` | Do not set up `venv_gui` |
| `-PythonExe <path>` | Full path of a Python 3.12 `python.exe`, if the `py` launcher is not installed |

If setup stops, its message says why, and the exit code gives the category:

| Code | Meaning |
|---|---|
| 1 | Unexpected error |
| 2 | Something required is missing (Windows, Python 3.12, disk space, files) |
| 3 | Creating or removing an environment failed |
| 4 | Installing packages failed (internet, proxy, antivirus) |
| 5 | Installed, but a check failed |
| 6 | Invalid options |
