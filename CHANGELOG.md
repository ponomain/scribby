# Changelog

All notable changes to Scribby are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
uses [Semantic Versioning](https://semver.org/). Before 1.0, minor versions
may include breaking changes (command-line flags, the `_result.json` format).

## [0.1.0] - Unreleased

First public release. The date is filled in when the version is tagged.
Installs with a Windows installer (`ScribbySetup-0.1.0.exe`, built from
`installer\scribby.iss`) or from source with `setup.ps1`.

### Added

- Local transcription with faster-whisper (Whisper `tiny` to `large-v3`) and
  speaker diarization with pyannote.audio (`speaker-diarization-community-1`),
  on an NVIDIA GPU. Recordings with exactly one speaker skip diarization and
  need no Hugging Face token.
- Desktop GUI (PySide6) and a command-line engine (`transcribe_with_speakers.py`).
- Batch queue for several files, and Live mode (microphone transcription with
  a draft consent dialog; see Known issues). A raw Live recording kept after a
  failed or cancelled run is deleted when a retry succeeds, when it is
  discarded, or 24 hours after it was last written (checked while the app is
  open).
- `setup.ps1`: creates the `venv312` and `venv_gui` environments with Python
  3.12 and installs the pinned packages, including the CUDA build of
  llama-cpp-python and NVIDIA's cuBLAS 13 libraries (`nvidia-cublas`,
  `nvidia-cuda-nvrtc`; about 430 MB to download) for summaries, so the CUDA
  Toolkit is not needed. `-DryRun`, `-SkipEngine`, `-SkipGui`, `-Recreate`,
  `-CreateShortcut` and `-PythonExe` options. `run_transcribe.ps1` is a small
  command-line launcher for the engine.
- `uninstall.ps1` and an "Uninstall Scribby" shortcut in the Scribby folder
  (created by `setup.ps1` before the install steps, so a failed setup still
  leaves it): removes Scribby's files and environments, its data in
  `%APPDATA%\Scribby`, temporary files, its shortcuts and its models in the
  shared Hugging Face cache, after showing the list and asking for `yes`.
  Leftover Live files are moved to Documents; saved transcripts in other
  folders and the Hugging Face login are kept. A git checkout is asked about
  separately before its source and history are deleted. `-DryRun` and `-Yes`
  options; see "How to uninstall" in the README.
- Spoken language "automatic" by default in the GUI: it follows the interface
  language until you choose one. No terminology preset by default.
- Input from audio files (wav, mp3, m4a, flac, ogg, aac, wma) and video
  containers (mp4, mov, mkv, webm, avi, m4v), using the first audio track.
- Exports: TXT, SRT, VTT (engine) and DOCX, PDF (GUI), plus a JSON result file.
- Optional local summaries with a Markdown template (built-in and user
  templates), using Qwen2.5-7B-Instruct or Vikhr-Qwen-2.5-1.5B-Instruct (GGUF,
  Apache-2.0), chosen automatically by available GPU memory.
- Glossary presets: editable terminology hints passed to the recogniser and to
  summaries.
- Second-language mode (`--second-language`) for recordings that mix two
  spoken languages.
- Speaker identity profiles: optional recognition of the same speaker across
  recordings. Off by default; stores voice-embedding data locally.
- PII redaction: regex-based first pass (phone, e-mail, card-, SSN- and
  passport-shaped patterns plus user-defined patterns), written to a separate
  `.redacted.txt` file. Off by default. Not a guarantee that all personal data
  is found.
- Translate-to-English task (`--task translate`).
- Version number: `transcribe_with_speakers.py --version` prints
  `Scribby 0.1.0`, and the main window title shows the same version.
- Offline mode (Settings, General; off by default): no network use at all
  while Scribby runs, for transcription, Live mode and summaries. Only models
  that are already downloaded can be used; a missing one stops the run or the
  summary with a message that names it. No Hugging Face token is needed while
  it is on. Model hashes are checked against the values recorded on this
  computer; a model that was never verified here is used unchecked, with a
  note. On the command line, the `HF_HUB_OFFLINE=1` environment variable does
  the same.
- Update check (GUI): when the GUI starts, at most once a week (a failed check
  is tried again after a day), and from "Check for updates" (Settings,
  General), Scribby asks GitHub (`api.github.com`) for the latest release
  version and says when a newer one exists. It only notifies: Scribby does not
  download or install updates. The "Check every week" switch is on by default;
  Offline mode stops the update check.
- Nine UI languages: English, Russian, Simplified Chinese, Hindi, Spanish,
  French, Arabic (right-to-left), Brazilian Portuguese and German. The
  translations are machine-written and not reviewed by native speakers.
- Hugging Face token from the `HF_TOKEN` environment variable or the token
  file written by `hf auth login`. The setup advice (README, engine error
  message, GUI warning) does not ask you to type the token into a
  command line (`setx`, `$env:HF_TOKEN = ...`): use `hf auth login` at its
  prompt, or the Windows environment-variable dialog.
- A "Set up speaker identification" dialog that checks Hugging Face access when
  you press Start with speaker labels on, and can save a pasted token to the
  standard Hugging Face token file (readable only by your user account). A
  one-run "Transcribe without speaker labels" option is available if access is
  not set up. README and SECURITY.md describe the new requests and how to
  revoke the token.
- Automated tests that keep the public docs accurate (network-use, pinning and
  token claims) and guard against token-on-command-line advice.
- Licence (GPL-3.0-or-later), `NOTICE.md`, `SECURITY.md`.

### Accessibility

Keyboard operation and accessible names were added to the interface. This
covers the items below only. Screen-reader behaviour was checked through Qt's
accessibility interfaces, not with Narrator, NVDA or another real screen
reader, so Scribby does not claim to work with screen readers; see Known
issues for the gaps.

- Settings switches (Translate to English, VAD filter, Recognize speakers across
  recordings, Mask PII, Generate summary, Offline mode) can now be reached with
  Tab and flipped with Space or Enter, with a visible focus ring in both
  themes and in right-to-left layouts. Each has an accessible name (its
  label) with a description and an on/off state, in the interface language you
  chose.
- The Live and Settings buttons in the main window, the Appearance (day/night)
  switch, the segmented controls (including the Settings page tabs) and the
  "?" help icons can now be reached with Tab and used from the keyboard
  (Space or Enter; arrow keys, Home and End inside a segmented control, which
  is a single Tab stop). Each shows a visible focus ring or underline in both
  themes and in right-to-left layouts and has an accessible name, role and
  selected state. A help icon shows its explanation when it gets keyboard
  focus (Esc dismisses it).
- Every button in the app windows (Done, Browse, Start/Stop, the export
  buttons, the speaker-count stepper, dialog buttons) now shows a keyboard
  focus ring in both themes and in right-to-left layouts; it is not shown
  after a mouse click. Sliders, drop-down lists and their popup lists, text
  fields, list boxes, the log, the live transcript and the scroll areas have
  accessible names taken from the label next to them, and the speaker
  count buttons are named "Decrease" and "Increase" with the current
  value.

### Security

- Model revisions are pinned (Whisper tiny/small/medium/large-v3, the
  diarization pipeline, both summary models) and downloaded model files are
  verified by SHA256 against Hugging Face's published hashes; a mismatch stops
  the run. (`base` and `large-v2` are not pinned; README and SECURITY.md say so.)
- Input decoding is restricted to an allowlist of real audio/video container
  formats and to local files, because FFmpeg chooses the demuxer from file
  content, not the extension. Decoding fails closed if the restriction cannot
  be applied.
- Input that decodes to more than 6 hours of audio is refused before any model
  loads (override: `SCRIBBY_MAX_INPUT_HOURS`).
- pyannote.audio usage telemetry, which is on by default upstream, is forced
  off in the engine and in every process the GUI starts.
- Hugging Face's optional usage telemetry is turned off
  (`HF_HUB_DISABLE_TELEMETRY=1`) in the GUI, the engine and every process the
  GUI starts, with Offline mode on or off: `huggingface_hub` no longer
  requests `huggingface.co/api/agent-harnesses` or adds the PyTorch version to
  its requests. A value you set for the variable yourself is kept.
- The Hugging Face token is validated, never logged, and sent only to Hugging
  Face, for the gated pipeline. Public model repositories are fetched without
  it.
- Text that comes from the user (folders, file names, glossary text) is passed
  to child processes in a form that cannot be taken for an option.
- Deletion of Live recordings and temporary files is limited to exact,
  app-generated names, checked by file type immediately before deleting;
  symbolic links and junctions are never followed or removed.
- `certifi` (the CA certificate bundle) is pinned to 2026.10.18.
- `urllib3` 2.8.0, `Mako` 1.4.2, `multidict` 6.9.1,
  `setuptools` 84.1.0 (engine environment) and `pypdf` 6.21.4 (GUI
  environment) are pinned to releases that fix published advisories, and so
  are `pillow` 13.0.0 (both environments) and `aiohttp` 3.14.4 (engine
  environment, with `yarl` 1.25.1, which it requires). Larger or riskier
  updates (`filelock` 4, `opentelemetry-*`) were not made; the advisories for
  them concern code Scribby does not use.
- Packages that are sensitive to the GPU/CUDA setup, and `av` (because its
  bundled FFmpeg changes with the wheel), are pinned to exact versions in the
  requirements files, which say why.
- `av` (PyAV) is pinned to 18.1.1 instead of 18.1.0, which PyPI has yanked
  for memory corruption (a double free) when decoding audio with custom
  channel layouts. The new wheel bundles FFmpeg 8.1.3 instead of 8.1.2 and no
  longer includes the OpenCORE AMR libraries; AMR audio is still decoded by
  FFmpeg's built-in decoders.

### Fixed

- Live mode: when the live transcription engine ended with an error during a
  recording (for example a model not downloaded in Offline mode, a crash, or
  out of GPU memory), the microphone kept recording with nothing on screen.
  The recording now stops as if you had pressed Stop (what was recorded is
  transcribed as usual) and a "Live transcription stopped" message quotes the
  engine's last message. With Offline mode on and the live model (`small`)
  not downloaded, Live does not start recording at all and says how to get
  the model.
- The transcript window (title, search field, speaker filter, line counter,
  summary messages, screen-reader names) and the progress timer ("Elapsed",
  "Remaining") now follow the interface language, also when it is switched
  while the window is open. Before, they stayed in English. The line counter
  uses the language's plural forms.
- The last English-only texts in the interface can now be translated and
  follow a language switch: the "no VAD", "beam" and "Translate → EN" chips on
  the main window, the audio details under the file name ("48 kHz · stereo"),
  the error messages of the terminology preset, custom PII pattern and voice
  profile dialogs, and a few failure messages (system scan, summary,
  redacted export). Log lines, the
  engine's own messages, and model, precision and device names stay in
  English.
- Summary error messages can now be translated too: a summary template that
  can't be added, read or exported, a summary model that can't be downloaded,
  verified or loaded, Offline mode without the model, missing CUDA libraries,
  and a transcript that doesn't fit the model's context. In the transcript and
  Live windows they follow a language switch. Error text from Windows or a
  library quoted inside them (for example "Permission denied") stays in
  English, and so do the Log lines.
- Summary template names and file names shown in error messages (the Add and
  Export template warnings, "Summary failed", the Log line) and the Export
  dialog's suggested file name no longer carry Unicode bidirectional control
  characters, so a crafted file name can't make itself look like a different
  name (for example a different extension). The template list already did this.

### Known issues

- Windows 11 and NVIDIA GPUs only. Tested on a single GPU model (RTX 5070 Ti
  Laptop, 12 GB, Blackwell). Other GPUs are untested.
- CPU-only use is not supported and only partly tested. On a clean Windows 11
  virtual machine without an NVIDIA GPU, setup finished and the GUI started with
  CPU settings; transcription and summaries on the CPU were not tested.
- The "Uninstall Scribby" shortcut in a copied Scribby folder uninstalls the
  original folder (its first screen shows which); in a copy, run
  `uninstall.ps1` from PowerShell instead.
- Only Python 3.12.16 has been verified; `setup.ps1` accepts any 3.12.x, and a
  different 3.12 patch release is expected to work but was not tested.
- Accessibility gaps. Screen-reader use has not been verified with Narrator,
  NVDA or any other screen reader, and these are known: all "?" help icons are
  named just "Help" (not by topic); validation errors in dialogs are not
  announced; the outline contrast of disabled controls and of the day/night
  toggle is only about 1.5:1; transcript rows are plain labels without
  list or row semantics; the speaker filter chips are not exposed as a radio
  group.
- Media from untrusted sources is an accepted risk: the bundled FFmpeg
  (8.1.3, in PyAV 18.1.1) still has open CVEs, and Scribby does not yet use a
  PyAV release with a patched FFmpeg.
- The Live-mode consent text is a draft awaiting legal review, and its
  translations are machine-written. Live transcripts and summaries are never
  deleted automatically, and without a "Save to" folder they are written to a
  temporary folder.
- Recordings are decoded into memory: input is capped at 6 hours, and feature
  extraction needs roughly 3.35 GB of RAM per hour of audio.
- The small summary model (Vikhr 1.5B) is clearly less faithful than
  Qwen2.5-7B and can attribute names or decisions to the wrong person.
- The first summary after each app start takes about 20 to 30 s on a Blackwell
  GPU while the driver compiles GPU kernels.
- Summaries need NVIDIA's cuBLAS 13 libraries, which `setup.ps1` installs into
  the GUI environment from PyPI (NVIDIA proprietary licence). Not tested on a
  real clean machine; the minimum NVIDIA driver for cuBLAS 13.2 is not
  confirmed (`setup.ps1` warns below driver 580). If they fail to install or
  load, only summaries are unavailable.
- Running out of GPU memory in the summary runtime can abort the GUI process.
- You create the Hugging Face account and token and accept the model's terms
  yourself on the Hugging Face website; the in-app dialog links to those pages,
  checks the token and saves it.
- On the first run the GUI picks the Whisper model from the first hardware
  scan (`large-v3` with 7 GB of GPU memory or more, `medium` with 5 to 7 GB,
  `small` with 3.5 to 5 GB, `base` below that; without a working CUDA GPU,
  `small` with 16 GB of RAM or more, otherwise `base`), and the spoken language
  follows the interface language; check the language in Settings
  before transcribing. The command-line engine still defaults to `--language ru`
  and `--model large-v3`.
