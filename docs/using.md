# Using Scribby

This page assumes Scribby is installed ([install.md](install.md)). Speaker
labels also need a Hugging Face token, see [speaker-labels.md](speaker-labels.md).

## First launch

Start Scribby from the Start menu or desktop shortcut, or from PowerShell in
the Scribby folder:

```powershell
venv_gui\Scripts\pythonw.exe gui_pyside\main.py
```

`pythonw.exe` opens no console window; use `python.exe` instead to see error
output. From source, `setup.ps1 -CreateShortcut` creates the shortcuts.

On the first start Scribby scans the computer for about 10 seconds ("Scanning
(first run, ~10s)" in Settings, General, System) and picks the Whisper model
from your GPU's memory: `large-v3` with 7 GB or more, `medium` with 5 to 7 GB,
`small` with 3.5 to 5 GB, `base` with 2.6 to 3.5 GB. With less, or without a
working CUDA GPU, it uses the CPU and picks `small` with 13.5 GB of RAM or more
and `base` otherwise. You can change the model in Settings, Recognition. The
"Model" list shows the download size of each model and marks the ones already
downloaded.

Models and precisions that need more than all of your GPU's memory (on the CPU,
all of the RAM) are greyed out and marked "won't fit" with the amount they need.
If your saved choice is one of them, Scribby uses the nearest lighter option and
returns to your choice when it fits again, for example with another GPU.

On the CPU, `int8_float16` and `float16` in the "Precision" list are
unavailable, and Scribby uses `int8` instead of them. Your choice comes back
when you switch "Device" to the GPU.

Scribby never picks `large-v3-turbo` itself. On the development GPU it was
about 3 times as fast as `large-v3` and used half the GPU memory. It cannot
translate to English, so "Translate to English" is unavailable with it. On
Hindi it can make more mistakes than `large-v3` and skip whole sentences. The
main window warns you when the language is Hindi, but not with "Auto-detect".

### GigaAM and Parakeet

"Engine" at the top of the same tab switches from Whisper to GigaAM or
Parakeet. On the development GPU both were 3 to 4 times as fast as `large-v3`
([benchmarks](benchmarks.md)).

| Model | Languages |
|---|---|
| GigaAM | Russian and English |
| Parakeet | Bulgarian, Croatian, Czech, Danish, Dutch, English, Estonian, Finnish, French, German, Greek, Hungarian, Italian, Latvian, Lithuanian, Maltese, Polish, Portuguese, Romanian, Russian, Slovak, Slovenian, Spanish, Swedish, Ukrainian |

Both detect the language themselves. The model size, beam size, second
language, translation, glossary and VAD settings are unavailable with them and
come back when Whisper is used. "Precision" stays available, but applies only
to Whisper and Live. Speaker labels
and subtitles work as with Whisper, but uncertain words are not marked in the
transcript, because these models report no confidence.

If the chosen engine does not recognize the "Language" you set, or the second
language, the run uses Whisper with the model and other Whisper settings from
this tab. The main window says so before you start. "Engine" keeps your choice,
and "Auto-detect" never switches to Whisper.

The Live window always uses Whisper while you speak. The transcript made from
the finished recording uses the engine selected here, or Whisper if that engine
does not recognize the language.

### Terms and language

Terminology presets, lists of names and jargon that help the model spell them,
are created under "Terminology presets" on the same tab; none exist until you
add one. In a file, a preset affects only the first 30 seconds of speech,
unless the spoken language is Chinese or "Auto-detect" and no second language
is set.

To fill in a new preset, enter its name and click "Get prompt" above the Terms
field. Scribby copies a ready-made prompt that contains the name; paste it into
any chatbot, copy the comma-separated list it returns and paste it into
"Terms". Scribby sends nothing to the chatbot itself, so keep personal data out
of the list.

The prompt asks for at most 50 terms. Whisper uses only the last 224 or so
tokens of a list, about 50 English terms or 35 Russian ones, and drops the
beginning of a longer list. The hint under "Terms" shows the approximate term
count and warns when the list is too long; you can still save it.

Check two settings before the first run:

- "Language", the spoken one. It starts as automatic: it follows the interface language
  (Settings, General; the installer sets it, see
  [Installer language](install.md#installer-language)), and an interface
  language with no matching Whisper language means English. It keeps
  following the interface language until you pick a spoken language in
  Settings, Recognition.
- Speakers. "Auto" finds who speaks when and needs the token. For a recording
  with one speaker, choose "Exact" and 1: no token is needed and the transcript
  has no speaker labels.

## Processing a file

1. Drag audio or video files onto the window, or click "Browse…". Several
   files are processed one after another.
2. Set Speakers ("Auto", "Exact" or "Range") and, if you want, a "Save to"
   folder.
3. Press "Start". A model that is not downloaded yet is downloaded first (the
   window says which one and how big it is), so the first run takes a while.
4. After a successful run, a "Transcript ready" card appears. With several
   files it appears after the last one and, with summaries on, also while a
   finished file is being summarized. Use "Open transcript" (the text, with
   search and a speaker filter), "Rename speakers…", the export buttons or "Open
   folder". "Details" on the card opens the log.

## Result files

When you pick a file, "Save to" is filled in with that file's folder. With a
"Save to" folder, results go into a subfolder named after the recording;
without one, they go next to the recording. For `meeting.mp3`:

| File | Content |
|---|---|
| `meeting_transcript_speakers.txt` | Plain text |
| `meeting_transcript_speakers.srt`, `.vtt` | Subtitles |
| `meeting_result.json` | Everything, for other programs |
| `meeting_transcript_speakers.docx`, `.pdf` | "Export as DOCX", "Export as PDF" |
| `meeting_transcript_speakers.redacted.txt` | "Export redacted", shown when "Mask PII in redacted export" is on (Settings, Privacy) |
| `meeting.summary.txt` | The summary, when summaries are on |
| `meeting_speakers.json` | Voice data, only with "Recognize speakers across recordings" on (Settings, Privacy) |
| `meeting_source.json` | The recording's size, modification time and a hash of parts of it, no name or path |

A new run on the same recording with the same "Save to" folder overwrites the
earlier results, even if you moved the recording. Exported DOCX, PDF and
redacted files stay until you export again. When another recording's results
already use the name, the new ones are called `meeting (2)`, `meeting (3)` and so on,
both the subfolder and the files; the log says so. The same happens when the
earlier transcript, subtitles, `meeting_result.json`, summary or voice data is
open in another program that blocks changes, or is read-only: the earlier
results stay as they are. A run that makes no voice data deletes the
`meeting_speakers.json` of the results it overwrites, or empties it if another
program prevents deleting it.

While "Rename speakers" is open, the queue waits. It continues when you close
the window.

Scribby tells recordings apart by `meeting_source.json`. Results without it,
such as those made by Scribby 0.1.1 or earlier, are never overwritten: the next
run of that recording is saved as `meeting (2)`. A recording edited since its
last run, including its tags, or given a new modification time counts as another
one.

With "Translate to English" on, the names get `_en` after the recording's name.
If the transcript has fewer than two speakers, its lines have no speaker label.

## Summaries

Summaries are off by default. Switch on "Generate summary" in Settings,
Summarization; the summary is made after the transcription finishes and shown
on the "Summary" tab of the transcript window. The summary model is downloaded the first time you make
one, and the window shows its size. Scribby picks it by the GPU's memory:

| VRAM | Summary model | Download |
|---|---|---|
| about 7.8 GB or more | Qwen3.5-9B | about 6.2 GB |
| about 5.4 to 7.8 GB | Qwen3.5-4B | about 3 GB |
| less, or unknown | Vikhr 1.5B | about 1 GB |

"Summary model" in the same tab picks one yourself. It also offers Qwen2.5-7B
(about 4.7 GB), which made fewer errors in Russian than Qwen3.5-9B in our
tests. Summaries are made only in the GUI. Their limits are in
[troubleshooting.md](troubleshooting.md#summaries).

## Command line

`transcribe_with_speakers.py` is the engine. Run it with the engine
environment; `--help` lists every option:

```powershell
venv312\Scripts\python.exe transcribe_with_speakers.py --help

# Two or more speakers, detected automatically, English speech
venv312\Scripts\python.exe transcribe_with_speakers.py meeting.mp3 --language en

# Exactly 3 speakers, a chosen model, results under C:\transcripts\interview
venv312\Scripts\python.exe transcribe_with_speakers.py interview.wav --speakers 3 --language en --model large-v3 --output-dir C:\transcripts

# One speaker: no speaker identification, no token
venv312\Scripts\python.exe transcribe_with_speakers.py lecture.mp4 --speakers 1 --language en
```

The defaults are `--model large-v3` and `--language ru`, unlike the GUI's. Pass
`--language en`, another code or `auto` for other speech. `--prompt` passes
names and jargon to the model, for example `--prompt "Kubernetes, gRPC"`, with
the same 30-second limit as a terminology preset; presets exist only in the
GUI. `--task translate` translates to English and stops with an error if the
model is `large-v3-turbo`.

`--model gigaam-v4` and `--model parakeet-v3` select
[GigaAM and Parakeet](#gigaam-and-parakeet). They stop with an error if you add
`--task translate`, `--prompt`, `--second-language`, `--no-vad` or a
`--language` they do not support, and ignore `--compute-type` and
`--beam-size`.

The engine names and writes TXT, SRT, VTT and JSON as in
[Result files](#result-files); DOCX, PDF and summaries come only from the GUI.
`--version` prints the version (the main window title shows it too), and
`--detect-hardware` prints the GPU, VRAM and RAM as JSON without transcribing.
`--live-session` is for the GUI's Live window; do not call it yourself.

`run_transcribe.ps1` passes only a file and, optionally, the number of
speakers; it asks for the number if you leave it out (Enter means automatic).
The language and model are the engine defaults, `ru` and `large-v3`. On success
it opens the `.txt` transcript in Notepad. For other options, call the engine.

```powershell
powershell -File .\run_transcribe.ps1 C:\path\to\recording.mp3 2
```

## Input formats and limits

Audio: `.wav`, `.mp3`, `.m4a`, `.flac`, `.ogg`, `.aac`, `.wma`. Video: `.mp4`,
`.mov`, `.mkv`, `.webm`, `.avi`, `.m4v`. The extension only filters the GUI's
file picker; the engine checks the content and accepts only real audio and
video containers. No system FFmpeg is needed. Of several audio tracks, the
first is used. A file with no audio stops with an error.

Do not open media from sources you do not trust. It is decoded by the FFmpeg
8.1.3 inside the pinned PyAV wheel, which has open CVEs in some decoders.
Scribby restricts decoding to audio and video containers and local files; the
risk is reduced, not removed.

Recordings longer than 6 hours are refused before any model loads, because the
whole recording is decoded into memory ([how much](install.md#disk-space-and-memory)). To raise
the limit at your own risk of running out of memory, set the
`SCRIBBY_MAX_INPUT_HOURS` environment variable (in hours) before you start
Scribby.
