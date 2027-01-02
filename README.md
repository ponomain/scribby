<div align="center">
  <img src="assets/icon/scribby-256.png" width="112" alt="Scribby icon">
  <h1>Scribby</h1>
  <p><b>Local transcription with speaker labels</b></p>
  <p>
    <a href="https://github.com/ponomain/scribby/releases/latest"><img src="https://img.shields.io/github/v/release/ponomain/scribby" alt="Latest release"></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--or--later-blue" alt="License: GPL-3.0-or-later"></a>
    <img src="https://img.shields.io/badge/platform-Windows%2011-0078D4" alt="Platform: Windows 11">
  </p>
  <p>
    <a href="https://github.com/ponomain/scribby/releases/latest">Download</a> ·
    <a href="docs/getting-started.md">Getting started</a> ·
    <a href="docs/features.md">Features</a> ·
    <a href="docs/benchmarks.md">Benchmarks</a> ·
    <a href="docs/install.md">Installation</a> ·
    <a href="docs/using.md">Using Scribby</a>
  </p>
</div>

![Scribby main window after a run, next to the transcript with speaker labels](docs/images/main-window.png)

The screenshots use made-up demo data.

Scribby transcribes audio and video recordings and labels who is speaking
(diarization). It runs on your own NVIDIA GPU, with a desktop GUI and a
command-line engine. Your audio and transcripts are not sent anywhere.

> [!NOTE]
> **This is an early release, v0.2.0.** The installer is not
> code-signed, so Windows SmartScreen will warn
> ([what to do](docs/install.md#windows-smartscreen-warning)). Scribby was
> tested on one GPU model only ([Requirements](docs/install.md#requirements)).
> The command-line flags and the `_result.json` format may change before 1.0.

## What it does

- Transcription with [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
  (Whisper `tiny` to `large-v3`), with optional glossary presets for names and
  jargon, or with [GigaAM or Parakeet](docs/using.md#gigaam-and-parakeet).
- Speaker labels with [pyannote.audio](https://github.com/pyannote/pyannote-audio);
  speakers can be renamed afterwards.
- A batch queue, Live mode for the default microphone, and exports to TXT, SRT,
  VTT, DOCX and PDF.
- Off by default: local summaries through llama.cpp (GUI only), recognising a
  speaker across recordings (stores biometric voice data) and regex redaction
  into a separate `.redacted.txt` file (a first pass, not a guarantee).
- A second-language mode for recordings that mix two spoken languages, and nine
  interface languages: English and eight machine-translated ones.

Scribby goes online only for installation, model downloads and Hugging Face
checks, and a weekly update check; there is no telemetry. Offline mode
(Settings, General) stops all network use. Details: [docs/privacy.md](docs/privacy.md).

![Summary tab with a meeting summary](docs/images/summary.png)

![General settings with Offline mode turned on](docs/images/offline-mode.png)

## Benchmarks

![Bar chart of recognition time per minute of audio for five models on the GPU and on the CPU](docs/images/bench-speed.svg)

These times are from one laptop with an RTX 5070 Ti Laptop GPU. GPU memory,
error rates in 13 languages, wrong speaker labels and the method are in
[docs/benchmarks.md](docs/benchmarks.md).

## Requirements

| | |
|---|---|
| OS | Windows 11, 64-bit |
| GPU | NVIDIA, driver 580 or newer. Tested only on an RTX 5070 Ti Laptop GPU. Without one, Scribby runs on the CPU: much slower, not supported |
| Visual C++ Redistributable | x64, installed before setup ([download](https://aka.ms/vs/17/release/vc_redist.x64.exe)) |
| Disk | About 13 GB free, plus the models |
| Python | The installer brings its own Python 3.12.16; from source, install Python 3.12 yourself |

Details are in [docs/install.md](docs/install.md#requirements).

## Installation

Download `ScribbySetup-<version>.exe` and its `.sha256` file from the Releases
page. In PowerShell, in the download folder, check that the two hashes match
(letter case does not matter), then double-click the `.exe` as a normal user:

```powershell
Get-FileHash .\ScribbySetup-<version>.exe -Algorithm SHA256
Get-Content .\ScribbySetup-<version>.exe.sha256
```

From source, read `setup.ps1`, then run it in the project folder:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
```

What both write and change is in [docs/install.md](docs/install.md). The
installer is unsigned: for the SmartScreen warning, see
[Windows SmartScreen warning](docs/install.md#windows-smartscreen-warning).

## Speaker labels

Speaker labels use a gated model, so each user needs their own free Hugging
Face token. A recording with exactly one speaker needs none.

1. Create an account at <https://huggingface.co>.
2. Accept the terms at <https://huggingface.co/pyannote/speaker-diarization-community-1>.
3. Create a token with the Read role at <https://huggingface.co/settings/tokens>.
4. Press Start with speaker labels on and paste the token into the "Set up
   speaker identification" dialog. Or run `venv312\Scripts\hf.exe auth login`
   in the project folder, choose "Paste an access token" and paste the token.

Never type the token into a command or post it anywhere. Other ways and how to
revoke it: [docs/speaker-labels.md](docs/speaker-labels.md).

## Running

Open "Scribby" from the Start menu, or run the GUI or the engine in the project
folder ([docs/using.md](docs/using.md)):

```powershell
venv_gui\Scripts\pythonw.exe gui_pyside\main.py
venv312\Scripts\python.exe transcribe_with_speakers.py meeting.mp3 --language en
```

## Before you use it

- Live mode records everyone your microphone can hear; getting their consent is
  your responsibility. Live transcripts are never deleted automatically
  ([docs/live-mode.md](docs/live-mode.md)).
- Do not open audio or video from sources you do not trust: the decoder has
  known open CVEs ([docs/using.md](docs/using.md#input-formats-and-limits)).
- To uninstall, double-click "Uninstall Scribby" in the Scribby folder. It
  also deletes Scribby's models from the shared Hugging Face cache, and in a
  git checkout a `yes` to its second question deletes the source code and git
  history for good. In a copied Scribby folder that shortcut uninstalls the
  original, not the copy ([docs/uninstall.md](docs/uninstall.md)).

Known limitations and fixes are in [docs/troubleshooting.md](docs/troubleshooting.md).
Model and third-party licences are in [NOTICE.md](NOTICE.md). Report
vulnerabilities privately ([SECURITY.md](SECURITY.md)); read
[CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md)
before contributing.

## Licence

Scribby is licensed under the GNU General Public License v3.0 or later
(GPL-3.0-or-later); see [LICENSE](LICENSE). The GUI uses
PySide6-Fluent-Widgets, which is GPLv3, so the project as a whole is GPL.
Third-party components keep their own licences; see [NOTICE.md](NOTICE.md).
The application icon and the translations are the author's own work and are
covered by the same licence.

Copyright (C) the Scribby authors.
