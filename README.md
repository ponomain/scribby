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

Open "Scribby" from the Start menu or the desktop, or run this in the project
folder:

```powershell
venv_gui\Scripts\pythonw.exe gui_pyside\main.py
```

First-run defaults, processing a file and the result files are in
[docs/using.md](docs/using.md).

## Command line

```powershell
venv312\Scripts\python.exe transcribe_with_speakers.py meeting.mp3 --language en
```

The defaults differ from the GUI's (`--language ru`). Options, examples and
`run_transcribe.ps1` are in [docs/using.md](docs/using.md#command-line).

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

Which summary model Scribby picks is described in
[docs/using.md](docs/using.md#summaries).

Third-party software licences are listed in [NOTICE.md](NOTICE.md).

## Live mode warning

Live mode records everyone your microphone can hear; getting their consent is
your responsibility, and Live transcripts are never deleted automatically.
Read [docs/live-mode.md](docs/live-mode.md) before using it.

## Known limitations

- Windows 11 and NVIDIA GPUs only; tested on one GPU model.
- Recordings longer than 6 hours are refused
  ([details](docs/using.md#input-formats-and-limits)).
- Do not open audio or video from sources you do not trust: the decoder has
  known open CVEs ([details](docs/using.md#input-formats-and-limits)).
- The small summary model can attribute a name or a decision to the wrong
  person, and the first summary after start is slow
  ([details](docs/troubleshooting.md#summaries)).
- Translations are machine-written.

More, and what to do when something goes wrong, is in
[docs/troubleshooting.md](docs/troubleshooting.md).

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
