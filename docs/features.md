# Features

What the desktop app does beyond your first transcript
([Getting started](getting-started.md)). The screenshots use made-up demo data.

## Summaries

A local model writes a summary of the transcript after transcription. Turn on
"Generate summary" in Settings, Summarization, then click "Open transcript" and
read it on the "Summary" tab. Model choice and download size:
[Summaries](using.md#summaries).

A summary can be wrong, so check it against the transcript
([limits](troubleshooting.md#summaries)).

<img src="images/summary.png" width="700" alt="Summary tab of the transcript window with a meeting summary">

## Live mode

Live mode shows the text while you speak, then processes the finished recording
like a file, which is when speaker labels appear. Click "Live", then "Start
recording". What is saved and when it is deleted: [Live mode](live-mode.md).

It records the default microphone only, not system sound, so people you hear
through headphones are missing. Everyone the microphone can hear is recorded,
and getting their consent is your responsibility.

<img src="images/features-live.png" width="640" alt="Live transcription window during a recording">

## Recognising a speaker across recordings

"Rename speakers…" can suggest a name you saved from an earlier recording, and
nothing changes until you click "Save". It is off by default: turn on
"Recognize speakers across recordings" in Settings, Privacy before you run the
file, then tick "Save this voice as a profile" for the voices to remember.

This stores biometric voice data: with the switch on, every run with speaker
labels writes each speaker's voice data to a
[`_speakers.json` file](using.md#result-files), whether or not you save a
profile. Turning the switch off deletes nothing, and deleting a profile leaves
the files of other recordings, so delete those yourself; getting each person's
consent is your responsibility.

<img src="images/features-voice.png" width="500" alt="Rename speakers dialog with one suggested name and checkboxes to save voices">

## Redacted export

A copy of the transcript with phone numbers, email addresses, card numbers, US
social security numbers and Russian internal passport numbers masked. Turn on
"Mask PII in redacted export" in Settings, Privacy, then click "Export redacted"
after a run; "New…" on the same card adds your own regex patterns. File name:
[Result files](using.md#result-files).

It is a first pass, not a guarantee: names and addresses are not masked, dates
and other ordinary numbers can be, and the other result files keep the full
text. Read the redacted file before you share it.

<img src="images/features-redacted.png" width="700" alt="PII masking settings with the switch on and one custom pattern">

## Terminology presets

A preset helps the model spell names and jargon, and the summary model gets it
too. Click "New…" under "Terminology presets" in Settings, Recognition; the new
preset is selected in "Terms glossary", where you can pick another.

In a file, a preset usually affects only the first 30 seconds of speech. When it
reaches further, how long it can be and what "Get prompt" does:
[Using Scribby](using.md#first-launch).

<img src="images/features-terms.png" width="560" alt="New terminology preset dialog with a list of terms">

## Recordings in two languages

Scribby picks one of two languages for each stretch of speech. In Settings,
Recognition, set "Language" to the main one (not "Auto-detect"), turn on "Second
language" and choose "Other language".

Speech shorter than about 1.5 seconds stays in the main language, and Live mode
uses only that language. A run takes about 1.4 times as long on `large-v3`, and
more on smaller models.

<img src="images/features-languages.png" width="700" alt="Recognition settings with English as the language and German as the second one">

## Several files in a queue

Drag several files onto the window, or select them with "Browse…", and press
"Start" to [process them one after another](using.md#processing-a-file). Set up
Settings first: every file after the first keeps the recognition and summary
settings it had when you added it. "✕" removes a waiting file, and "Stop"
cancels the whole queue.

All results go under one "Save to" folder, by default the first file's. Files
with the same name, such as `meeting.mp3` and `meeting.m4a`, get separate
results: the later one is saved as `meeting (2)`
([Result files](using.md#result-files)). "Rename speakers…" and the DOCX, PDF
and redacted exports work only on the file the window shows; to use them on an
earlier one, run it again on its own.

<img src="images/features-queue.png" width="700" alt="Main window with one file chosen and two more queued">
