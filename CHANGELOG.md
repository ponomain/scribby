# Changelog

All notable changes to Scribby are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
uses [Semantic Versioning](https://semver.org/). Before 1.0, minor versions
may include breaking changes (command-line flags, the `_result.json` format).

## [Unreleased]

## [0.2.0] - 2027-01-01

### Added

- The Whisper model `large-v3-turbo` (about 1.6 GB), in Settings and as
  `--model large-v3-turbo`: about 3 times as fast as `large-v3` on the
  development GPU, with half the GPU memory. It cannot translate to English and
  can make more mistakes on Hindi. The default model stays the same.
- The speech models GigaAM (Russian and English) and Parakeet (25 European
  languages), in Settings, Recognition and as `--model gigaam-v4` and
  `--model parakeet-v3`: 3 to 4 times as fast as `large-v3` on the development
  GPU. On the development computer's 24-core CPU, a minute of speech takes
  GigaAM about 0.8 s and Parakeet about 1.3 s.
  They have no glossary and no translation. If the chosen one does not recognize
  the language set in Settings, the run uses Whisper, and the main window says so
  before you start. Whisper stays the default, and
  Live transcribes with Whisper. An existing installation needs `setup.ps1` run
  again for the new packages.
- The summary models Qwen3.5-9B (about 6.2 GB) and Qwen3.5-4B (about 3 GB).
- [Benchmarks](docs/benchmarks.md) of the speech models: speed on a GPU and a
  CPU, GPU memory, and error rates in 13 languages.

### Changed

- The automatic summary model is Qwen3.5-9B with about 7.8 GB of VRAM or more
  and Qwen3.5-4B with about 5.4 to 7.8 GB. If you never picked a summary model,
  the next summary downloads the new one, even when Qwen2.5-7B or Vikhr is
  already on disk. In Offline mode no summary is made until the new model is
  downloaded; to use a model that is already on disk, pick it in Settings,
  Summarization. A model you picked yourself stays selected.
- After a successful run, a "Transcript ready" card holds "Open transcript",
  "Rename speakers…", the DOCX, PDF and redacted exports, and "Open folder",
  which was called "Open result". The card also shows the summary's progress,
  and the log is collapsed under "Details". If the transcript has no text, the
  card is titled "The transcript is empty".
- Before the first run, the main window no longer shows the progress bar, the
  result buttons or the log.
- The "Stop" button shows a square. Faint grey text, and the green lines in the
  log in the light theme, have more contrast.
- The speaker is assigned word by word, and a line is split wherever the speaker
  changes, except when translating to English. Words in a pause between speakers
  go to the nearest one, so the "Unknown" label is now rare.
- Without a GPU, speaker detection is several times as fast.
- Models and precisions that don't fit in this computer's memory are greyed out
  in Settings, Recognition. A saved choice that doesn't fit is kept, and a
  lighter one is used instead.
- The recommended settings use the CPU when the GPU has less than 2.6 GB of
  memory, and the `small` model on a CPU with 13.5 GB of RAM or more (was 16).

### Fixed

- Setup and the uninstaller create and remove shortcuts even when a path has
  characters outside the Windows ANSI code page.
- Cards in Settings keep their rounded corners.

### Security

- A `_source.json` file larger than 4 KB in the output folder is ignored, so a
  huge file planted in a shared folder cannot freeze the window or make saving
  the results fail.

## [0.1.2] - 2026-12-28

### Changed

- The main window subtitle reads "Local transcription with speaker labels".

### Fixed

- Recordings with the same name, such as `meeting.mp3` and `meeting.m4a`, no
  longer overwrite each other's results: the later ones are saved as
  `meeting (2)`, `meeting (3)` and so on. A small `meeting_source.json` beside
  the results tells which recording they belong to. Results from earlier
  versions have no such file and are never overwritten, so the next run of
  their recording is saved as `meeting (2)`.
- The queue no longer starts the next file while "Rename speakers" is open. A
  second run of the same recording could overwrite the names being entered.
- When a previous result file, including the summary and the voice data, is open
  in another program or read-only, the new results are saved under the next free
  name, such as `meeting (2)`, instead of being lost or mixed with the old ones.
- A run that makes no voice data deletes the `_speakers.json` of the results it
  overwrites. "Rename speakers" could offer a voice from the earlier run for the
  wrong speaker and save it into a profile.

### Security

- `pypdf` is updated to 7.2.0 (GHSA-vxwm-8m4v-3m2w). Setup installs it, although
  the app itself does not use it.

## [0.1.1] - 2026-12-22

### Changed

- The Summary view in the Transcript and Live windows shows headings, lists and
  bold text as formatting instead of raw `##` and `**`. Links and images appear
  as text, usually with their address, and nothing in a summary is loaded or
  clickable.
- Summary files (`.summary.txt`, `_summary.txt`) are plain text without Markdown
  markers. Hidden text-direction characters are removed from the files and the
  Summary view.

### Fixed

- The Live preview transcribes 5-second pieces instead of 3-second ones, so it
  cuts fewer words and updates less often. Each piece is transcribed without the
  earlier text, and segments the model rates as unreliable are left out, to cut
  down on repeated errors and stock lines such as "Thank you for watching." The
  transcript made after you stop is not affected.
- Saving a voice profile under a name that already exists now asks before
  replacing the stored voiceprint.

### Security

- `filelock` is pinned to 4.3.0 in both environments to fix published
  advisories.

## [0.1.0] - 2026-12-21

First public release. Installs with a Windows installer
(`ScribbySetup-0.1.0.exe`, built from `installer\scribby.iss`) or from source
with `setup.ps1`.

### Added

- Local transcription (faster-whisper) with speaker identification
  (pyannote.audio) on an NVIDIA GPU, in a desktop GUI and a command-line
  engine, with a batch queue and Live mode. See
  [What it does](README.md#what-it-does).
- Live mode: if its engine fails during a recording, the recording stops and
  what was recorded is transcribed. In Offline mode, Live does not start unless
  its model (`small`) is downloaded. For consent and retention, see the
  [Live mode page](docs/live-mode.md).
- [Installer and `setup.ps1`](docs/install.md) and
  [`uninstall.ps1`](docs/uninstall.md).
- The installer runs in the nine interface languages. The language you pick
  becomes Scribby's interface language; on an update with a different saved
  language, a page asks whether to keep it or switch. See
  [Installer language](docs/install.md#installer-language).
- [Audio and video input](docs/using.md#input-formats-and-limits).
- Exports: TXT, SRT, VTT (engine), DOCX, PDF (GUI) and a JSON result file.
- Optional local summaries with built-in and user Markdown templates
  ([models](NOTICE.md#models-not-part-of-this-repository)).
- Glossary presets: editable terminology hints passed to the recogniser and to
  summaries. "Get prompt" in the preset editor copies a prompt for a chatbot
  that returns a ready list of terms; no presets are built in. In a file, unless
  the spoken language is Chinese or Auto-detect, the terms reach the recogniser
  only for the first 30 seconds of speech; the hint in Settings says so.
- Second-language mode (`--second-language`; in Settings, a switch with a
  language picker) and translation to English (`--task translate`).
- Off by default: speaker identity profiles, which store voice-embedding data
  locally, and regex-based PII redaction into a separate `.redacted.txt` file
  (phone, e-mail, card-, SSN- and passport-shaped patterns plus your own; not a
  guarantee that all personal data is found).
- [Hugging Face token setup](docs/speaker-labels.md),
  including an in-app dialog and a one-run "Transcribe without speaker labels"
  option.
- [Offline mode and an update check](docs/privacy.md) that only
  notifies.
- [Nine interface languages](README.md#what-it-does): English and eight
  machine-written translations. Log lines, the engine's own messages, model,
  precision and device names, and quoted error text from Windows or libraries
  stay in English.
- First-run model and language defaults in the
  [GUI](docs/using.md#first-launch), which differ from the
  [command line](docs/using.md#command-line) defaults.
- `--version` and the main window title show the version.
- Licence (GPL-3.0-or-later), `NOTICE.md`, `SECURITY.md`.

### Accessibility

- Tab, Space and Enter work on the Settings switches, the Live and Settings
  buttons, the day/night switch, the segmented controls (arrow keys, Home and
  End inside one) and the "?" help icons (explanation on focus, Esc closes it).
- Every button in the app windows shows a keyboard focus ring. Focus indicators
  work in both themes and in right-to-left layouts.
- The controls above, sliders, drop-down lists, text fields, list boxes, the
  log, the live transcript, scroll areas and speaker count buttons have
  accessible names.
- Not verified with Narrator, NVDA or any other screen reader (checked only
  through Qt's accessibility interfaces), so Scribby does not claim to work
  with screen readers.
- Known gaps: all "?" help icons are named just "Help"; validation errors in
  dialogs are not announced; the outline contrast of disabled controls and of
  the day/night toggle is only about 1.5:1; transcript rows have no list or row
  semantics; the speaker filter chips are not exposed as a radio group.

### Security

- Model revisions are pinned and downloads are verified by SHA256; a mismatch
  stops the run.
- Only real audio/video containers and local files are decoded, and decoding
  fails closed if that restriction cannot be applied.
- Input that decodes to more than 6 hours of audio is refused before any model
  loads (override: `SCRIBBY_MAX_INPUT_HOURS`).
- pyannote and Hugging Face usage telemetry are turned off; a
  `HF_HUB_DISABLE_TELEMETRY` value you set yourself is kept.
- The Hugging Face token is validated, never logged and sent only to Hugging
  Face; public models are fetched without it.
- Folders, file names and glossary text are passed to child processes in a form
  that cannot be taken for an option.
- Deletion of Live recordings and temporary files is limited to exact,
  app-generated names; symbolic links and junctions are never followed or
  removed.
- `setup.ps1` keeps at most five of its logs in `%TEMP%`, and
  `run_transcribe.ps1` opens the result in Notepad by its full path.
- Pinned to fix published advisories: `urllib3` 2.8.0, `Mako` 1.4.2,
  `multidict` 6.9.1, `setuptools` 84.1.0 (engine), `pypdf` 6.21.4 (GUI),
  `pillow` 13.0.0 (both), `aiohttp` 3.14.4 with `yarl` 1.25.1 (engine).
- Not updated: `filelock` 4 and `opentelemetry-*`; their advisories concern
  code Scribby does not use.
- Other exact pins: `certifi` 2026.10.18, `av` 18.1.1 (18.1.0 is yanked on PyPI
  for memory corruption) and GPU/CUDA-sensitive packages (the requirements
  files say why).

### Known issues

See also [Known limitations](docs/troubleshooting.md#known-limitations).

- The installer is not code-signed. Windows SmartScreen shows "Windows
  protected your PC" with an unknown publisher: choose "More info", then "Run
  anyway". First compare the file's SHA256 with the one in the release notes
  (`Get-FileHash .\ScribbySetup-0.1.0.exe -Algorithm SHA256`). See
  [Windows SmartScreen warning](docs/install.md#windows-smartscreen-warning).
- Windows 11 and NVIDIA GPUs only, tested on one GPU (RTX 5070 Ti Laptop,
  12 GB). CPU-only use is not supported and only partly tested.
- Do not open media from untrusted sources: the bundled FFmpeg (8.1.3, in PyAV
  18.1.1) has open CVEs. This risk is accepted, not eliminated.
- Summaries need NVIDIA's cuBLAS 13 libraries (not tested on a clean machine
  with an NVIDIA GPU; minimum driver not confirmed). The first summary after
  app start is slow, the small model (Vikhr 1.5B) can attribute names or
  decisions to the wrong person, and running out of GPU memory can abort the
  GUI.
- The Live consent text is a draft without legal review. Live transcripts and
  summaries are never deleted automatically; without a "Save to" folder they go
  to a temporary folder.
- In a copied Scribby folder, the "Uninstall Scribby" shortcut uninstalls the
  original folder (its first screen shows which). In a copy, run
  `uninstall.ps1` from PowerShell instead.
