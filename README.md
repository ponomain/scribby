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

Audio and transcripts never leave your machine, and there is no telemetry.
Scribby goes online for model downloads and Hugging Face checks, for
installation, and for a weekly update check; Offline mode (Settings, General)
stops all network use while Scribby runs. The hosts, what each request sends
and where your data is stored are in [docs/privacy.md](docs/privacy.md).

## Requirements

| | |
|---|---|
| OS | Windows 11, 64-bit |
| GPU | NVIDIA GPU with driver 580 or newer (CUDA 13). Tested only on an RTX 5070 Ti Laptop GPU, 12 GB. Without one, Scribby runs on the CPU: much slower and not supported. |
| Visual C++ Redistributable | x64, installed before setup ([download](https://aka.ms/vs/17/release/vc_redist.x64.exe)); the installer does not install it |
| Disk | About 13 GB free for setup, plus the models |
| Python | 3.12, 64-bit. The installer brings its own Python 3.12.16; from source you install Python 3.12 yourself. |

Details, including CPU-only use, disk space per model and memory, are in
[docs/install.md](docs/install.md#requirements).

## Installation

> [!NOTE]
> Scribby is not ready for use yet (see the warning at the top). The steps
> below describe how installation is meant to work once there is a release;
> they are not an invitation to install it today.

With the installer:

1. Download `ScribbySetup-<version>.exe` and `ScribbySetup-<version>.exe.sha256`
   from the Releases page of this repository.
2. In PowerShell, in the download folder, check that the two hashes are
   identical (letter case does not matter):

   ```powershell
   Get-FileHash .\ScribbySetup-<version>.exe -Algorithm SHA256
   Get-Content .\ScribbySetup-<version>.exe.sha256
   ```

   The installer is not code-signed, so Windows SmartScreen will probably warn
   about it. A matching hash shows only that the file is the one on the
   Releases page, not who built it.
3. Double-click the `.exe` as a normal user. It installs into
   `%LOCALAPPDATA%\Programs\Scribby` and downloads several GB, which takes
   about 15 to 30 minutes.

From source, read `setup.ps1`, then run it from PowerShell in the project
folder (you need Python 3.12 and the Visual C++ Redistributable):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
```

What the installer and `setup.ps1` write and change, their options and exit
codes are in [docs/install.md](docs/install.md).

## Hugging Face token for diarization

Speaker labels use a gated model on Hugging Face, so every user needs their own
token. A recording with exactly one speaker needs none.

1. Create a free account at <https://huggingface.co>.
2. Accept the terms at
   <https://huggingface.co/pyannote/speaker-diarization-community-1>.
3. Create an access token with the Read role at
   <https://huggingface.co/settings/tokens>.
4. Give it to Scribby. When you press Start with speaker labels on and no
   token is found, Scribby opens the "Set up speaker identification" dialog:
   paste the token and click "Save and check". Or sign in from PowerShell in the project folder and paste
   the token at the prompt:

   ```powershell
   venv312\Scripts\hf.exe auth login
   ```

Never type the token itself into a command (it would stay in your shell
history) or post it anywhere. The `HF_TOKEN` variable, when the token is
needed and how to revoke it are in
[docs/speaker-labels.md](docs/speaker-labels.md).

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

- **Windows 11 only**, NVIDIA GPU only in practice; tested on a single GPU
  model.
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

Close Scribby and double-click **Uninstall Scribby** in the Scribby folder, or
use Windows Settings, Apps, Installed apps, Scribby, Uninstall. The steps,
options and the full list of what is deleted and kept are in
[docs/uninstall.md](docs/uninstall.md).

The uninstaller also deletes Scribby's models from the shared Hugging Face
cache, so other tools that used them download them again (`-KeepModels` or the
check box in the Installed apps window keeps them). In a git checkout, answering
`yes` to its second question deletes the source code and git history for good.
In a copied Scribby folder, the shortcut uninstalls the original folder, not the
copy; the first screen shows which folder it is.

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
