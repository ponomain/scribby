# Privacy and network use

Audio and transcripts never leave your machine. Scribby has no cloud
transcription and no telemetry.

## What goes over the network

The network is used only for these things:

| What | Where | When |
|---|---|---|
| Model downloads (Whisper, GigaAM, Parakeet, pyannote pipeline, summary models) | `huggingface.co` | First use of each model; later runs use the local cache |
| Hugging Face token, access and model-hash checks | `huggingface.co` | Diarizing runs and model loads (a hash that was already verified is not re-checked online). In the GUI also: one access check when you press Start with speaker labels on and a token that has not been checked yet (skipped once the speaker model is downloaded), and the check (plus, for a pasted token, Hugging Face's own token validation) when you click "Check my setup" or "Save and check" in the speaker-identification dialog. If the token comes from the token file that a browser-based `hf auth login` wrote, Scribby may first renew that sign-in with a request to `huggingface.co`, because such a token expires. That request comes right before the token is sent, never in Offline mode and never for a token from the `HF_TOKEN` environment variable |
| Package installs by `pip` | `pypi.org` / `files.pythonhosted.org`, `download.pytorch.org` (the PyTorch index; its wheel files are served from `download-r2.pytorch.org`), `github.com` (the llama-cpp-python wheel; GitHub redirects the download to `release-assets.githubusercontent.com`) | Installation (`setup.ps1`, which the installer runs) only |
| Download of the private Python (installer only) | `github.com`, which redirects to `release-assets.githubusercontent.com`; before it starts, the installer also checks that `pypi.org`, `download.pytorch.org`, `github.com` and `release-assets.githubusercontent.com` answer (it does not continue until they do) and that `download-r2.pytorch.org` answers (if not, it only warns that the speech engine download may fail) | Installation (the installer `.exe`) only; the download is SHA256-checked |
| Update check (GUI only) | `api.github.com` | When the GUI starts, at most once a week (a failed check is tried again after a day), while "Check every week" is on; and when you press "Check for updates". Never in Offline mode |

Your Hugging Face token ([how to set it up](speaker-labels.md)) is sent only
to Hugging Face, for the gated pyannote pipeline and the checks in the table. The other speech models and the
summary models are public and are downloaded without a token.

The speaker-identification dialog has three link buttons (sign up, the model
page, your token settings). They open those `huggingface.co` pages in your own
web browser, only when you click them; that is your browser's traffic, not
Scribby's.

## Update check

Scribby asks GitHub whether a newer release exists, at the times the table
lists. The "Check for updates" button is in Settings, General. Each check is
one HTTPS request to `api.github.com` (a redirect on the same host, e.g. after
a repository rename, adds a request), sent through your system proxy if one is
set, with the fixed `User-Agent: Scribby-update-check`.

GitHub sees your IP address and that the request is from Scribby; no files or
settings are sent. Only the version number in the reply is used. Scribby does
not download or install updates: "Open release page" opens the releases page
on `github.com` in your own web browser.

The "Check every week" switch (on by default) turns off the check at start.

## Offline mode

**Offline mode** (Settings, General; off by default) stops all network use
while Scribby runs: the two `huggingface.co` rows of the table no longer
happen at all, for transcription, Live mode and summaries. Offline mode also
stops the update check, both at start and from the button. On the command line
the same switch is the `HF_HUB_OFFLINE=1` environment variable.

Only models that are already downloaded can be used. A model that is not
downloaded yet stops the run (or the summary) with a message that names it;
turn Offline mode off once to download it. No Hugging Face token is needed,
because a downloaded diarization pipeline loads without one.

Model hashes are still checked against the values recorded on this computer
when the model was first verified. A model that was never verified here (for
example a cache copied from another machine) is used unchecked, with a note in
the log, until the next run with Offline mode off.

## Telemetry

pyannote.audio's own usage metrics are on by default upstream; Scribby forces
them off, in the engine and in every process the GUI starts. Scribby also
turns off Hugging Face's optional usage-telemetry request
(`HF_HUB_DISABLE_TELEMETRY=1`, unless you set that variable yourself).

## Model pinning

Downloaded model files are pinned to specific revisions, and their SHA256 is
verified against what Hugging Face reports.

## Where your data is stored

- Settings, glossaries and similar data: `%APPDATA%\Scribby`.
- Models: the standard Hugging Face cache (`~\.cache\huggingface` unless you
  changed `HF_HOME`).
- Transcripts: next to the input file, unless you pick a "Save to" folder. A
  small `_source.json` file beside them holds the recording's size, modification
  time and a hash of parts of it, not its name or path.
- Voice data, only with "Recognize speakers across recordings" on: a
  `_speakers.json` file beside the transcript. A later run that overwrites the
  transcript replaces this file, or deletes it if the run makes no voice data.
  A file that can't be deleted is emptied; if that fails too, the log says so.
  If the file is read-only or locked when the results are saved, it stays with
  the earlier results and the new ones get another name. Saved voice profiles
  are not affected.
