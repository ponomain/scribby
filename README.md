# Scribby

Scribby is a local transcriber for audio and video recordings, with speaker
identification (diarization). It runs speech recognition and speaker detection
on your own NVIDIA GPU, with a desktop GUI and a command-line engine. Your
audio and transcripts are not sent anywhere.

> [!WARNING]
> **Scribby is not ready for use yet. Please do not download or install it.**
> There is no release: the Releases page is empty, the installer is still
> being finished and has not been verified on a clean machine, and the
> command-line flags and the `_result.json` format will change. The code is
> public only because it is developed in the open. Nothing here is supported
> yet. It is developed and tested on one machine (see
> [Requirements](#requirements)). Check back when a release is published.

## What it does

- **Transcription** with [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
  (Whisper models `tiny` to `large-v3`), with an optional terminology hint
  ("glossary preset") to help with names and jargon.
- **Speaker identification** with [pyannote.audio](https://github.com/pyannote/pyannote-audio)
  (`speaker-diarization-community-1`). Speakers can be renamed afterwards.
  Recordings with exactly one speaker skip this step entirely.
- **Batch queue** in the GUI: drop several files in, get one set of results per file.
- **Live mode**: transcribes the default microphone as you speak, then
  processes the finished recording. Read the [Live mode warning](#live-mode-warning) first.
- **Optional local summaries** (GUI only, off by default) with a small LLM run
  through llama.cpp. Summary structure comes from an editable Markdown template.
- **Exports:** TXT, SRT, VTT, DOCX and PDF.
- **Second-language mode:** for recordings that mix two spoken languages
  (for example Russian with English terms).
- **Optional extras, off by default:** recognising the same speaker across
  recordings (stores voice-embedding data locally; this is biometric data, so it
  is opt-in) and regex-based redaction of phone numbers, e-mails and similar
  patterns into a separate `.redacted.txt` file (a first pass, not a guarantee).
- **9 interface languages:** English, Russian (Русский), Simplified Chinese
  (简体中文), Hindi (हिन्दी), Spanish (Español), French (Français), Arabic
  (العربية, right-to-left), Brazilian Portuguese (Português (Brasil)) and
  German (Deutsch). All translations are machine-written and have not been
  reviewed by native speakers. The spoken language you transcribe is a separate setting.

## Privacy model

- **Audio and transcripts never leave your machine.** There is no cloud
  transcription and no telemetry. pyannote.audio's own usage metrics are on by
  default upstream; Scribby forces them off, in the engine and in every process
  the GUI starts. Scribby also turns off Hugging Face's optional usage-telemetry
  request (`HF_HUB_DISABLE_TELEMETRY=1`, unless you set that variable
  yourself).
- The network is used only for these things:

| What | Where | When |
|---|---|---|
| Model downloads (Whisper, pyannote pipeline, summary models) | `huggingface.co` | First use of each model; later runs use the local cache |
| Hugging Face token, access and model-hash checks | `huggingface.co` | Diarizing runs and model loads (a hash that was already verified is not re-checked online). In the GUI also: one access check when you press Start with speaker labels on and a token that has not been checked yet (skipped once the speaker model is downloaded), and the check (plus, for a pasted token, Hugging Face's own token validation) when you click "Check my setup" or "Save and check" in the speaker-identification dialog |
| Package installs by `pip` | `pypi.org` / `files.pythonhosted.org`, `download.pytorch.org` (the PyTorch index; its wheel files are served from `download-r2.pytorch.org`), `github.com` (the llama-cpp-python wheel; GitHub redirects the download to `release-assets.githubusercontent.com`) | Installation (`setup.ps1`, which the installer runs) only |
| Download of the private Python (installer only) | `github.com`, which redirects to `release-assets.githubusercontent.com`; before it starts, the installer also checks that `pypi.org`, `download.pytorch.org`, `github.com` and `release-assets.githubusercontent.com` answer (it does not continue until they do) and that `download-r2.pytorch.org` answers (if not, it only warns that the speech engine download may fail) | Installation (the installer `.exe`) only; the download is SHA256-checked |
| Update check (GUI only) | `api.github.com` | When the GUI starts, at most once a week (a failed check is tried again after a day), while "Check every week" is on; and when you press "Check for updates". Never in Offline mode |

- **Update check.** Scribby asks GitHub whether a newer release exists: when
  the GUI starts, at most once a week (a failed check is tried again after a
  day), and when you press "Check for updates" (Settings, General). Each check
  is one HTTPS request to `api.github.com` (a redirect on the same host, e.g.
  after a repository rename, adds a request), sent through your system proxy
  if one is set, with the fixed `User-Agent: Scribby-update-check`. GitHub sees your IP address and that the
  request is from Scribby; no files or settings are sent. Only the version
  number in the reply is used. Scribby does not download or install updates:
  "Open release page" opens the releases page on `github.com` in your own web
  browser. The "Check every week" switch (on by default) turns off the check
  at start.
- **Offline mode** (Settings, General; off by default) stops all network use
  while Scribby runs: the two `huggingface.co` rows above no longer happen at
  all, for transcription, Live mode and summaries. Offline mode also stops the
  update check, both at start and from the button. Only models that are
  already downloaded can be used. A model that is not downloaded yet stops
  the run (or the summary) with a message that names it; turn Offline mode
  off once to download it. No Hugging Face token is needed in Offline mode,
  because a downloaded diarization pipeline loads without one. Model hashes
  are still checked against the values recorded on this computer when the
  model was first verified; a model that was never verified here (for
  example a cache copied from another machine) is used unchecked, with a
  note in the log, until the next run with Offline mode off. On the command
  line the same switch is the `HF_HUB_OFFLINE=1` environment variable.

- Your Hugging Face token is sent only to Hugging Face, for the gated
  pyannote pipeline and the access check above. The Whisper and summary
  models are public and are downloaded without a token.
- The speaker-identification dialog has three link buttons (sign up, the
  model page, your token settings). They open those `huggingface.co` pages in
  your own web browser, only when you click them; that is your browser's
  traffic, not Scribby's.
- Downloaded model files are pinned to specific revisions and their SHA256
  is verified against what Hugging Face reports. Exception: the Whisper
  `base` and `large-v2` sizes are not pinned yet (they follow the repository's
  latest revision).
- Settings, glossaries and similar data live in `%APPDATA%\Scribby`. Models
  are cached in the standard Hugging Face cache (`~\.cache\huggingface` unless
  you changed `HF_HOME`). Transcripts are written next to the input file
  unless you pick a "Save to" folder.

## Requirements

| | |
|---|---|
| OS | Windows 11. Other systems are not supported yet: Linux and macOS versions are planned (no date yet). |
| GPU | NVIDIA GPU with a driver that supports CUDA 13 (the PyTorch build is `cu130`); `setup.ps1` warns if the driver is older than 580. **Tested only on an RTX 5070 Ti Laptop GPU, 12 GB (Blackwell, sm_120).** Other GPUs are untested **[unverified]**. |
| CPU-only | Without an NVIDIA GPU the installer warns and lets you continue, and Scribby then runs on the processor (the GUI picks CPU settings). **This is not a supported scenario**: it is much slower and only partly tested. On a clean Windows 11 virtual machine without an NVIDIA GPU, setup finished and the GUI started with CPU settings; transcription and summaries on the CPU were **not** tested. The engine has `--device cpu`. |
| Visual C++ Redistributable | The Microsoft Visual C++ Redistributable (x64) must already be installed (PyTorch and CTranslate2 need it; the clean Windows 11 test machine lacked it). The installer does not install it, because that needs administrator rights: it stops and shows the download link (<https://aka.ms/vs/17/release/vc_redist.x64.exe>). With `setup.ps1` from source, install it yourself first. |
| Python | **3.12 (64-bit) only.** The installer always sets up its own private Python 3.12.16 (a standalone build) inside the Scribby folder, SHA256-checked; it never touches a Python you already have, and Scribby was verified with 3.12.16. From source, `setup.ps1` stops on any Python that is not 3.12, because the pinned packages were verified on 3.12 only; a different 3.12.x patch release is expected to work but was not verified. The last 3.12 release with a Windows installer on python.org is [3.12.10](https://www.python.org/downloads/release/python-31210/) (later 3.12 security releases are source-only), and it has not been verified with Scribby either. |
| Disk | About 7.5 GB for the Python environments (measured on the development machine: about 5.6 GB engine + 1.8 GB GUI, the GUI figure including about 586 MB of NVIDIA cuBLAS libraries for summaries), plus the installer's private Python (a download of about 22 MB), plus models. `setup.ps1` and the installer check for about 13 GB of free space on the drive of the Scribby folder (includes download scratch space). Models are separate downloads, made when you first need each one: Whisper `large-v3` about 2.9 GB, `medium` about 1.5 GB, `small` about 0.5 GB; the speaker pipeline (pyannote) is small (tens of MB) and gated; each summary model is optional and listed below. All of them go to the Hugging Face cache, not to the Scribby folder. |
| Network | Needed for installation and for the first download of each model (see [Privacy model](#privacy-model)). When the GUI starts it may run the weekly [update check](#privacy-model). With Offline mode on, Scribby makes no network requests at all. |

Why two environments: the engine runs in its own process using `venv312`, and
the GUI runs in `venv_gui`. The code looks for exactly these folder names next
to the source, so the setup script creates both there. The GUI environment
contains no PyTorch; transcription and diarization run only in `venv312`, and
only summaries run in `venv_gui`. A copy set up by the installer has a third
folder, `python`, with its own private Python that both environments are built
on.

## Installation

> [!NOTE]
> Scribby is not ready for use yet (see the warning at the top). The steps
> below describe how installation is meant to work once there is a release;
> they are not an invitation to install it today.

There are two ways to install. Most people want the installer.

### Option 1: the installer (`ScribbySetup-<version>.exe`)

Download `ScribbySetup-<version>.exe` and its checksum file
`ScribbySetup-<version>.exe.sha256` from the Releases page of this
repository, then double-click the `.exe`.

**The installer is not code-signed, so Windows SmartScreen will probably warn
you** ("Windows protected your PC", with the publisher shown as unknown). That
warning means Windows has no signature to check and does not know the file
yet. It does not mean the file is bad, and it does not prove the file is good.
Before you run it, compare the file with its checksum: in PowerShell, in the
download folder,

```powershell
Get-FileHash .\ScribbySetup-<version>.exe -Algorithm SHA256
Get-Content .\ScribbySetup-<version>.exe.sha256
```

The two hashes must be identical (letter case does not matter). This catches a
damaged or swapped download only if you got the `.sha256` from the same trusted
Releases page; it does not prove who built the file. If you would rather not run an
unsigned program, use the source install below and read the scripts first.

What the installer does (its first screen gives a short summary):

- It installs for your Windows account only, needs no administrator rights,
  and refuses to run elevated ("Run as administrator"). It always installs
  into one fixed folder, `Scribby` in your per-user Programs folder (normally
  `%LOCALAPPDATA%\Programs\Scribby`); a different folder (for example the
  `/DIR=` option) is refused.
- It checks the computer first. Missing Visual C++ Redistributable (x64) or too
  little free disk space stops it and tells you what to do; no NVIDIA GPU is
  only a warning (see [Requirements](#requirements): CPU-only).
- It downloads a private Python 3.12.16 (a standalone build, about 22 MB) from
  GitHub, checks its SHA256 against the value built into the installer, and
  unpacks it into the `python` folder inside the Scribby folder. A Python you
  already have is not used or changed.
- It then runs `setup.ps1` with that Python, which builds `venv312` and
  `venv_gui` and downloads several GB of packages (PyTorch alone is about
  2 GB). The installer estimates 15 to 30 minutes. If a step fails, it shows a
  Retry button.
- It creates a `Scribby` shortcut in the Start menu and on the desktop and an
  **Uninstall Scribby** shortcut in the Scribby folder. If a shortcut named
  `Scribby.lnk` already points at a Scribby copy you set up from source, it is
  silently redirected to the installed one (see
  [How to uninstall](#how-to-uninstall)).
- It writes exactly one registry key, so that Scribby appears in Windows
  Settings, Apps, Installed apps:
  `HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\Scribby`. Nothing
  else in the registry and nothing in `PATH` or the PowerShell execution
  policy is changed. Removing Scribby from Installed apps runs the
  uninstaller described below.
- It does **not** download any model. The speech model is downloaded the first
  time you transcribe, the speaker and summary models when you first use them.
- It writes a log to `%TEMP%\scribby-installer-<date>-<time>-<random>.log`.
  **Before you post a log in an issue, remove your Windows user name and
  folder paths from it.**

Running a newer installer over an existing installation updates it; an older
installer is refused over a newer version.

### Option 2: from source

From PowerShell, in the folder you cloned or unpacked (you need Python 3.12
and the Visual C++ Redistributable; see [Requirements](#requirements)):

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

What `setup.ps1` does (its header comment is the reference; read the script
before running it):

- It runs as a normal user, needs no administrator rights, and does not change
  the PowerShell execution policy or `PATH`. Run by hand it writes no registry
  key (the one key described above belongs to the installer). It only creates
  files inside the project folder, plus a log in `%TEMP%` (and the shortcuts
  if you pass `-CreateShortcut`).
- It puts an **Uninstall Scribby** shortcut in the project folder, with or
  without `-CreateShortcut` (see [How to uninstall](#how-to-uninstall)). The
  shortcut is created before the install steps, so it is there even if one of
  them fails.
- It finds Python 3.12 through the `py` launcher (or the interpreter given with
  `-PythonExe`), creates `venv312` and `venv_gui` next to the script, and
  installs the exact pins from `requirements-engine.txt` and
  `requirements-gui.txt`. PyTorch (CUDA 13.0 build, a download of about 2 GB)
  comes from `download.pytorch.org` (the files themselves from
  `download-r2.pytorch.org`); other packages come from PyPI.
- The summarization step is separate and optional: the llama-cpp-python CUDA
  wheel (about 220 MB, from the official GitHub release, SHA256-checked by pip)
  and NVIDIA's cuBLAS 13 libraries (the PyPI packages `nvidia-cublas==13.2.2.2`
  and `nvidia-cuda-nvrtc==13.2.86`, about 430 MB to download and about 586 MB
  on disk, under NVIDIA's proprietary licence; see [NOTICE.md](NOTICE.md)). With
  these packages the CUDA Toolkit is not needed for summaries. If that step
  fails, setup continues with a warning and only summaries are unavailable;
  run `setup.ps1` again to retry.
- It checks Windows, Python, the NVIDIA driver, free disk space and
  connectivity first, and verifies the installs afterwards (`pip check`,
  importing PyTorch, PySide6, `llama_cpp`, and the two cuBLAS DLLs).
- Options: `-DryRun` (print the steps, change nothing), `-SkipEngine`,
  `-SkipGui`, `-Recreate` (delete and rebuild the selected environments),
  `-CreateShortcut` (Start menu and desktop shortcuts, off by default),
  `-PythonExe`. Re-running it resumes where it stopped.
- It does **not** download any model; each model is fetched the first time you
  use it.

Then do the [Hugging Face token setup](#hugging-face-token-for-diarization)
if you want speaker labels.

## Hugging Face token for diarization

The speaker-detection model, `pyannote/speaker-diarization-community-1`, is
**gated** on Hugging Face: you must accept its terms before it can be
downloaded. Scribby never ships a token; every user supplies their own.

1. Create a free account at <https://huggingface.co>.
2. Open <https://huggingface.co/pyannote/speaker-diarization-community-1> and
   accept the terms. The form asks for some details about you and your use
   case; read it before submitting.
3. Create an access token with the **Read** role at
   <https://huggingface.co/settings/tokens>.
4. Make the token available. Scribby reads the `HF_TOKEN`
   environment variable first and, if it is not set, the standard Hugging Face
   token file (`%HF_TOKEN_PATH%` if set, else `%HF_HOME%\token`, else
   `~\.cache\huggingface\token`).

Option A, in the app (easiest): when you press Start with speaker labels on and no
working token is found, Scribby opens a "Set up speaker identification"
dialog (you can also open it from the banner on the Task tab). It walks
through steps 1-3 with link buttons and has a masked field: paste the token
there and click "Save and check". Scribby first asks Hugging Face whether
the token works; only if Hugging Face accepts it is it saved, through
Hugging Face's own login code, to the same standard token file
`hf auth login` uses (plus Hugging Face's list of saved tokens in the same
folder). On Windows Scribby then limits both files to your user account. If
`HF_TOKEN` is set, it still takes priority over the saved file.

Option B, from PowerShell:

```powershell
# Sign in once from the project folder. It asks for
# the token at a prompt; paste it there. It is saved to the standard Hugging
# Face token file and picked up on the next run, no restart needed.
venv312\Scripts\hf.exe auth login
```

Option C: set the `HF_TOKEN` environment variable in Windows instead of in a
command. Press Start, type "Edit environment variables for your account",
open it, click New under "User variables", enter `HF_TOKEN` as the name and
paste your token as the value, then restart the GUI (and any open terminals).

Do not paste the token into a command line (for example `setx` or
`hf auth login --token ...`): it would stay in your shell history. Never post
it in an issue or anywhere else. A value that does not
look like a token (for example a file with spaces or binary content) is
treated as "no token". You do not need a token
for recordings with **exactly one speaker** (Speakers set to "Exact = 1" in the
GUI, or `--speakers 1` on the command line): speaker identification is skipped
and the transcript has no speaker labels.

## Starting the GUI

From the project folder:

```powershell
venv_gui\Scripts\pythonw.exe gui_pyside\main.py
```

(`pythonw.exe` starts it without a console window; use `python.exe` instead if
you want to see error output.) A copy set up by the installer already has
Start menu and desktop shortcuts. From source, for those shortcuts, run
`setup.ps1 -CreateShortcut` (safe to re-run; delete the two `Scribby.lnk`
files to undo it; [uninstalling](#how-to-uninstall) removes them too). To make
one by hand: right-click the desktop, New,
Shortcut, and set the target to the full path of `venv_gui\Scripts\pythonw.exe`
followed by the full path of `gui_pyside\main.py`; set "Start in" to the project
folder. The icon is `assets\icon\scribby.ico`. The uninstaller looks only for
shortcuts named `Scribby.lnk` in the Start menu, on the Desktop and among the
taskbar pins, so delete one you named differently yourself.

Things worth knowing about the GUI defaults on a first run: after the first
hardware scan, the Whisper model is chosen from your GPU's memory (`large-v3`
with 7 GB or more, `medium` with 5 to 7 GB, `small` with 3.5 to 5 GB, `base`
below that; without a working CUDA GPU, `small` with 16 GB of RAM or more and
`base` otherwise), and no terminology preset is selected. You can change the
model in Settings, Recognition. The spoken language is
"automatic": it follows the interface language (for example a German
interface starts with German speech; an interface language with no matching
Whisper language falls back to English) and keeps following it if you change
the interface language, until you pick a spoken language yourself in Settings,
Recognition. Check it before your first run if your recordings are in another
language. A `settings.json` saved by an earlier version keeps the values it
already has (previously Russian and the `android` preset).

## Command line

`transcribe_with_speakers.py` is the engine and has its own CLI. Run it with
the engine environment. `--help` is the reference for every flag:

```powershell
venv312\Scripts\python.exe transcribe_with_speakers.py --help
```

Examples:

```powershell
# Two or more speakers, speakers detected automatically, English speech
venv312\Scripts\python.exe transcribe_with_speakers.py meeting.mp3 --language en

# Exactly 3 speakers, a specific model, results into a chosen folder
venv312\Scripts\python.exe transcribe_with_speakers.py interview.wav --speakers 3 --language en --model large-v3 --output-dir C:\transcripts

# One speaker: no diarization, no Hugging Face token needed
venv312\Scripts\python.exe transcribe_with_speakers.py lecture.mp4 --speakers 1 --language en
```

Notes:

- The CLI defaults are `--model large-v3` and `--language ru`; these differ
  from the GUI's first-run defaults. Pass `--language en` (or another code, or
  `auto`) for non-Russian speech. No terminology preset is used unless you pass
  `--prompt-preset`.
- Results are written next to the input file unless `--output-dir` is given:
  `<name>_transcript_speakers.txt`, `.srt`, `.vtt` and `<name>_result.json`.
  DOCX and PDF export are GUI features.
- `--detect-hardware` prints the detected GPU, VRAM and RAM as JSON without
  transcribing anything.
- `--live-session` is an internal mode used by the GUI's Live window; do not
  call it directly.
- Summaries are produced only from the GUI.

### Launcher script

`run_transcribe.ps1` is a small wrapper around the engine for quick runs and
drag and drop. It passes only the file and, optionally, the number of speakers
(it asks for it if you do not give one; Enter means automatic), so the language
and model are the engine's defaults (`ru`, `large-v3`). When the run succeeds
it opens `<name>_transcript_speakers.txt` in Notepad.

```powershell
powershell -File .\run_transcribe.ps1 C:\path\to\recording.mp3 2
```

No shortcut for it is shipped; if you create one whose target runs
`powershell.exe -ExecutionPolicy Bypass -File <path>\run_transcribe.ps1`, a file
dropped on it is passed as the first argument (per the script's own usage
text; not re-tested for this README **[unverified]**). For `--language` and the other
flags, call `transcribe_with_speakers.py` directly.

## Supported input

Audio: `.wav`, `.mp3`, `.m4a`, `.flac`, `.ogg`, `.aac`, `.wma`.
Video containers: `.mp4`, `.mov`, `.mkv`, `.webm`, `.avi`, `.m4v`.

Audio is decoded directly from the file; no separate extraction step and no
system FFmpeg are needed. If a file has several audio tracks, Scribby always
uses the **first** one (there is no track selection). A video without an audio
track, or a file that decodes to no audio at all, stops with an explicit error.
The file's extension is only a convenience filter in the GUI; the engine
decides by the actual content and only accepts real audio/video containers.

## Models and licences

Scribby does not include any model. Each is downloaded from Hugging Face on
first use. Licences below are as published on each model's Hugging Face page
when this was written; check the model pages for the current terms.

| Model | Used for | Licence | Notes |
|---|---|---|---|
| Whisper via faster-whisper (`Systran/faster-whisper-*`) | Speech recognition | MIT | Public, no token |
| [`pyannote/speaker-diarization-community-1`](https://huggingface.co/pyannote/speaker-diarization-community-1) | Speaker identification | CC-BY-4.0 | **Gated**: each user accepts the terms on Hugging Face and uses their own token |
| `Qwen2.5-7B-Instruct` (GGUF, Q4_K_M) | Summaries, best quality | Apache-2.0 | About 4.7 GB download |
| `Vikhr-Qwen-2.5-1.5B-Instruct` (GGUF, Q4_K_M) | Summaries, small and fast | Apache-2.0 | About 1 GB download |

Which summary model is used is chosen automatically from your GPU's memory:
Qwen2.5-7B when the GPU has roughly 7.65 GB or more of VRAM, otherwise the
Vikhr 1.5B model (also used when VRAM is unknown). You can pick one explicitly
in Settings. The summary model downloads the first time you generate a summary.

Third-party software licences are listed in [NOTICE.md](NOTICE.md).

## Live mode warning

**Live mode records your computer's default microphone.** That captures
everyone who can be heard, not just you. Recording other people without their
knowledge or consent may be restricted or illegal where you live, and the
rules differ by country, state and situation. Getting consent from everyone
who is recorded is your responsibility; Scribby does not check it.

What happens to the data (as implemented in this version):

- The raw recording is saved as a WAV in `%TEMP%\Scribby\live_recordings`.
  It is deleted after it has been transcribed successfully.
- If the transcription fails or is cancelled, the recording is kept so you can
  retry. It is deleted when a retry succeeds, when you discard it (the
  "Discard live recording" button), or 24 hours after it was last written.
  This check only runs while Scribby is open (at start and every 10 minutes),
  so a file can stay longer if the app is not running.
- If you close Scribby while a Live recording is running, it asks first; if you
  confirm, what was recorded so far is not transcribed and is kept in the same
  temp folder under the same 24-hour limit.
- **Transcripts and summaries are never deleted automatically.** If you do not
  set a "Save to" folder, Live transcripts are written next to the recording
  in the temp folder, so set a folder you will find again.
- The first time you start Live mode, the app shows a consent dialog. **Its
  wording is a draft that has not had legal review yet**, and its translations
  are machine-written. Treat it as a reminder, not as legal advice.

## Known limitations

- **Windows 11 only** for now (Linux and macOS versions are planned), NVIDIA
  GPU only in practice; tested on a single GPU model.
- **Input length cap: 6 hours.** The whole recording is decoded into memory
  before transcription, and feature extraction was measured at roughly
  3.35 GB of RAM per hour of audio on the development machine. Longer input is
  refused before any model loads. The cap can be raised by setting the
  environment variable `SCRIBBY_MAX_INPUT_HOURS`, at your own risk of running
  out of memory.
- **Do not feed it audio or video from sources you do not trust.** Media is
  decoded by FFmpeg inside the PyAV wheel (FFmpeg 8.1.3), which has open CVEs
  in some decoders, and Scribby does not yet use a PyAV release with a patched
  FFmpeg. The
  engine restricts decoding to real audio/video containers and local files, but
  this is a risk that is accepted, not eliminated.
- **Summary quality.** The small default-for-small-GPUs model (Vikhr 1.5B) was
  measured to be clearly less faithful than Qwen2.5-7B: it can attribute a
  name or a decision to the wrong person. Check a summary before relying on it.
- **First summary after the app starts is slow** (about 20 to 30 s was
  observed on the development GPU, up to about 36 s with a cold driver cache).
  The summary runtime ships no native kernels for Blackwell (sm_120), so the
  driver compiles them on the first call. Later summaries are fast.
- **Summaries need NVIDIA's cuBLAS 13 libraries**, which `setup.ps1` installs
  into `venv_gui` from the PyPI packages `nvidia-cublas==13.2.2.2` and
  `nvidia-cuda-nvrtc==13.2.86` (no CUDA Toolkit needed). `setup.ps1` checks
  that the DLLs are present and that `llama_cpp` loads. The requirements file
  records a check on a simulated machine without the Toolkit; a real
  clean-machine install has not been tested **[unverified]**. The minimum NVIDIA driver for cuBLAS 13.2 is not
  confirmed **[unverified]** (`setup.ps1` warns below driver 580). If the
  libraries are missing or do not load, only summaries are affected;
  transcription and diarization use the libraries in `venv312`. Fallback: the
  NVIDIA CUDA Toolkit 13.x.
- Running out of GPU memory inside the summary runtime can abort the whole
  GUI process in some cases. A pre-load VRAM estimate reduces the risk but does
  not remove it.
- **Translations are machine-written**, not reviewed by native speakers.
- The diarization/Exact = 1 paths, Live mode and summaries have been exercised
  on the development machine only. On a clean machine (a Windows 11 virtual
  machine without an NVIDIA GPU), only setup and the GUI start have been
  checked.
- The Hugging Face account, the model's terms and the token itself are
  still done by you on the Hugging Face website; the in-app dialog only
  links to those pages, checks the token and saves it.

## How to uninstall

Double-click **Uninstall Scribby** in the Scribby folder (`setup.ps1` puts that
shortcut there). For a copy set up by the installer you can instead use
Windows Settings, Apps, Installed apps, Scribby, Uninstall: that entry runs the
same `uninstall.ps1` of the installed folder. A copied Scribby folder keeps that shortcut, and it uninstalls the original folder; the first screen shows which folder it is. In a copy, use the command below. Or, from PowerShell in the Scribby folder:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\uninstall.ps1
```

Close Scribby first. While it is running (also a command-line run from this
folder, or the Scribby window started from another copy of Scribby), the
uninstaller stops and deletes nothing. It needs no administrator rights. It first shows what it found, with sizes, and asks you to type `yes`;
any other answer cancels. Add `-DryRun` to see that list and change nothing.
`-Yes` skips the first question (never the git question below). If you start it
by double-click, the window waits for Enter before it closes.

**What is deleted**

- Scribby's own files, even if you edited them (in a git checkout only if you
  say so, see below), the two environments `venv312` and `venv_gui` (about
  7.5 GB) and, for a copy set up by the installer, its private `python`
  folder. The environments, the `python` folder and the `__pycache__` and
  `.pytest_cache` folders are removed whole, so do not keep files of your own
  in them. The Scribby folder itself goes only if nothing is left in it.
- Your Scribby data in `%APPDATA%\Scribby`: settings, terminology presets,
  redaction patterns, summary templates, saved voice profiles (voice data) and
  model check records.
- Temporary files: setup logs (`scribby-setup-*.log`), installer logs
  (`scribby-installer-*.log`), requirement lists that
  an interrupted setup left behind (`scribby-gui-requirements-*.txt`,
  `scribby-llama-requirement-*.txt`), Live preview chunk folders
  (`scribby_live_chunks_*`) and, once it is empty, the `Scribby` temporary
  folder. They are looked for in `%TEMP%` and in the temporary folder Scribby
  itself would use (the first of `TMPDIR`, `TEMP`, `TMP` that is an existing
  folder); usually these are the same place.
- Shortcuts: `Uninstall Scribby` and `Transcribe (drag audio here)` in the
  Scribby folder, and `Scribby.lnk` in your Start menu, on your Desktop and
  pinned to your taskbar if it points into this folder. If an icon stays on the
  taskbar, unpin it yourself. A shortcut you made under another name stays.
  If you also keep a copy of Scribby you set up from source, note that the
  installer redirects a `Scribby.lnk` that points at that copy (its
  `venv_gui\Scripts\pythonw.exe` and `gui_pyside\main.py`) to the installed
  copy, without asking. The source copy keeps working, but without that
  shortcut, and its own uninstaller leaves a shortcut that points elsewhere
  alone. A shortcut with another name or a different form is kept, with a
  warning in the setup log.
- Scribby's models in the shared Hugging Face cache (normally
  `~\.cache\huggingface\hub`, or where `HF_HOME` / `HF_HUB_CACHE` point), as
  whole model folders, including models only earlier versions used:
  `Systran/faster-whisper-` in the sizes `tiny`, `base`, `small`, `medium`,
  `large-v2` and `large-v3`;
  `pyannote/speaker-diarization-community-1`,
  `pyannote/speaker-diarization-3.1`, `pyannote/segmentation-3.0`;
  `Qwen/Qwen2.5-7B-Instruct-GGUF`, `Qwen/Qwen2.5-3B-Instruct-GGUF` and
  `Vikhrmodels/Vikhr-Qwen-2.5-1.5B-Instruct-GGUF`.
  **If other tools on this computer used any of these, they will have to
  download them again.** The first screen lists the ones found. You cannot
  uninstall and keep them; if you need them, cancel.
- Windows records. The installer writes exactly one registry key, the
  Installed apps entry `HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\Scribby`;
  the uninstaller deletes it when it points at this folder. `setup.ps1` itself
  writes no registry key. Windows keeps a
  few records about programs you run; the uninstaller removes those, in two of
  these per-user lists, that name a program inside Scribby's environments or
  its private `python` folder.

**What is moved, not deleted**

The files directly in `%TEMP%\Scribby\live_recordings` (raw Live recordings,
and the Live transcripts and summaries written there when "Save to" was empty;
also in the other temporary folder named above, if it differs) are moved to `Documents\Scribby Live transcripts`. If that place overlaps the
Scribby folder, Scribby's data or temporary folders or the model cache, or
cannot be used (a file is in the way, or it or a folder above it is a junction
or symbolic link), they go to `%USERPROFILE%\Scribby-saved\Live transcripts`;
if that cannot be used either, they stay where they are, and the summary says Scribby was only partly removed and
names their folder. The first screen warns about this before you type `yes`:
cancel, move the files yourself and run the uninstaller again (or move them
afterwards and run it again to finish). If moving fails, the summary says
which folder still holds them; move them yourself and run the uninstaller
again. Nothing is overwritten (a taken name gets ` (2)`). If your
Documents folder is synced to a cloud service such as OneDrive, the moved
recordings are synced with it.

**Left on purpose**

- Your transcripts and exports in other folders.
- Files Scribby did not create (apart from the cases above). The summary at the
  end lists the ones found in the places the uninstaller cleans.
- Your Hugging Face login: `HF_TOKEN`, or the token file
  `~\.cache\huggingface\token` and its neighbour `stored_tokens`, also when
  the token was saved from Scribby's dialog. Revoke it at
  <https://huggingface.co/settings/tokens> if you no longer need it.
- Everything else in the Hugging Face cache, including other models and its
  `xet` folder.
- Python 3.12, pip's download cache and the NVIDIA driver's cache: they are
  shared with other programs. (`pip cache purge` empties pip's cache for all
  your Python projects.) A copy set up by the Scribby installer has its own
  Python in its `python` folder; that one is removed with the rest.
- Windows microphone permission for Python (Settings > Privacy > Microphone).

**A git checkout** (the folder has `.git`) gets a second question after the
rest is done: delete Scribby's source code and git history too? The default is
to keep them. Deleting them loses uncommitted changes, unpushed commits,
stashes and local branches for good; files that are not part of Scribby stay
either way. If `.git` is a file (a linked worktree), only that file is removed;
run `git worktree prune` in the main repository afterwards.

If something cannot be deleted (in use, or access denied), the summary names
it. Close the program that uses it and run the uninstaller again with the
command above.

## Security

Please report vulnerabilities privately; see [SECURITY.md](SECURITY.md). Do not
attach recordings or tokens to public issues.

## Contributing

Bug reports, fixes and translation corrections are welcome. Read
[CONTRIBUTING.md](CONTRIBUTING.md) first (commits are signed off under the
Developer Certificate of Origin, and the dependency pins are deliberate), and
note the [Code of Conduct](CODE_OF_CONDUCT.md). Please use the issue templates.

## Running the tests

The two test suites need different environments and are run separately, each
from its own directory. Do not use a bare `python` or `pytest`: that resolves
to the system Python, which has none of the dependencies. The test tools
(`pytest`) must be present in the respective environment.

```powershell
# GUI suite (venv_gui); takes about 6 minutes, and the offscreen setting
# lets it run without opening real windows
$env:QT_QPA_PLATFORM = "offscreen"
cd gui_pyside
..\venv_gui\Scripts\python.exe -m pytest

# Engine suite (venv312), from the project root
venv312\Scripts\python.exe -m pytest tests
```

The tests need a Windows machine with the environments installed. They do not
open a real microphone and (by default) skip tests marked `hardware` and
`slow`; they are not set up to run on a generic CI runner.

## Licence

Scribby is licensed under the **GNU General Public License v3.0 or later**
(GPL-3.0-or-later); see [LICENSE](LICENSE). The GUI uses
PySide6-Fluent-Widgets, which is GPLv3, which is why the project as a whole is
GPL. Third-party components keep their own licences; see [NOTICE.md](NOTICE.md).
The application icon and the translations are the author's own work and are
covered by the same licence.

Copyright (C) the Scribby authors.
