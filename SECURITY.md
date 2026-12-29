# Security policy

Scribby is a one-person, volunteer project. This policy says what to expect;
it is not a service-level agreement. Only the latest released `0.1.x` version
receives security fixes. Scribby is pre-1.0, and fixes may change behaviour.

## Reporting a vulnerability

Do not open a public issue for a security problem. E-mail
ponomarev.main@gmail.com with "Scribby security" in the subject, or use
"Report a vulnerability" under this repository's Security tab if you see it.
Include the Scribby version, what you did, what you expected and what
happened, and the impact you think it has; a minimal reproduction helps.
Never send real recordings, transcripts or access tokens: make a synthetic
file, or describe it and we will agree on a safe way to share it.

Best effort, from one person: acknowledgement within about 7 days, and an
assessment with a first answer on whether the report is accepted within about
30 days. Fix timing depends on severity and complexity, with no guaranteed
date; if it takes longer, you will be told what is happening. Please give a
reasonable chance to fix the issue before public disclosure. Credit in the
release notes is given if you want it.

## Scope

In scope:

- How this repository's code handles untrusted files, model files and tokens:
  for example, a crafted media file that makes Scribby read, write or delete
  something it should not, running commands from a file or a file name,
  leaking the Hugging Face token to another host, or bypassing the
  model-integrity checks.
- Deletion of files by the app (Live recordings and temporary files) outside
  the folders and file names it is meant to touch.
- The setup script, the installer (the `installer` folder and the
  `ScribbySetup-<version>.exe` built from it) and the launchers.

Out of scope:

- Vulnerabilities in upstream packages and models (PyTorch, faster-whisper,
  pyannote.audio, PySide6, llama.cpp, FFmpeg/PyAV and so on): report them
  upstream. If Scribby's use of a package makes the problem worse, or a pinned
  version needs bumping, that part is welcome here.
- The known, accepted FFmpeg risk: the FFmpeg 8.1.3 in the pinned PyAV wheel
  has open CVEs in some decoders. Scribby accepts only real audio and video
  containers and local files, but processing media from untrusted sources is
  not safe ([using.md](docs/using.md#input-formats-and-limits)). A new exploit
  path around these restrictions is in scope.
- Attacks that need control of your user account, your Python environments or
  your Hugging Face cache, or a modified copy of Scribby.
- The draft wording of the Live mode consent dialog and its translations:
  open an ordinary issue.

## Threat model

Scribby is a single-user desktop application with no server component and no
accounts. It protects the content of your recordings and transcripts: they are
processed locally and not sent anywhere, and there is no telemetry. The
network is used only for model downloads and Hugging Face checks, the GUI's
update check (weekly and on request), and the installs you start yourself; Offline mode stops
all network use while Scribby runs ([privacy.md](docs/privacy.md)).

Not in the threat model: a malicious local administrator, other software
running as you, physical access, or multi-user machines. The Scribby folder is
in your own profile, so any program that runs as you can change it, as with a
source install.

What Scribby checks, and where the checks stop:

- The installer is not code-signed and refuses to run as administrator. A
  SHA256 that matches the `.sha256` file from the same Releases page does not
  prove who built the file, and a hash taken from anywhere else proves nothing. [install.md](docs/install.md#installer)
  shows how to compare them and what the installer writes.
- The installer checks the private Python against a SHA256 built into it. The
  packages `setup.ps1` installs are pinned to exact versions but not
  hash-checked, except the llama-cpp-python wheel.
- Scribby does not check its dependencies for vulnerabilities. Checking the
  pinned versions in `requirements-engine.txt` and `requirements-gui.txt` is
  up to you.
- Media decoding stops at 6 hours of audio unless you raise the limit with
  `SCRIBBY_MAX_INPUT_HOURS`. File extensions only filter the file picker.
- Models are downloaded at pinned revisions and checked against the SHA256
  that Hugging Face reports. In Offline mode a model never verified on this
  computer is used unchecked. Scribby never loads a model from a
  user-supplied repository or path.
- Folder names, file names and glossary text are passed to the engine in a
  form that cannot be read as a command-line option.
- The installer log (`%TEMP%\scribby-installer-<date>-<time>-<random>.log`)
  holds steps, exit codes and the tail of the setup output. It is meant to
  hold no tokens and no audio file names, but its folder paths include your
  Windows user name.

## Hugging Face token

Scribby reads the token from the `HF_TOKEN` environment variable or the
standard Hugging Face token file ([setup](docs/speaker-labels.md)). Use your
own token with the Read role and do not share it between people. It is sent only to Hugging Face (`huggingface.co` unless
you set `HF_ENDPOINT`): for the gated diarization pipeline (download and
integrity check), and for the access check the GUI makes when you press Start
with speaker labels on (once, while the token is unchecked and the model is not
downloaded yet) or click "Check my setup" or "Save and check" in the
speaker-identification dialog. It is not logged or shown, and not sent to the
public repositories of the Whisper, GigaAM (`istupakov/gigaam-v4-onnx`),
Parakeet (`istupakov/parakeet-tdt-0.6b-v3-onnx`) and summary models.

Scribby keeps no copy in its own settings. A token pasted into the dialog is
saved by Hugging Face's own login code to the standard token file and
`stored_tokens`, where `hf auth login` saves it; on Windows Scribby then
restricts both files to your user account (and SYSTEM). The write is not
atomic: if it is interrupted, the token counts as missing and you paste it
again. Whoever can read your environment or your token file can read the
token. To revoke it, delete or regenerate it at
<https://huggingface.co/settings/tokens> (right away if it became public),
then [remove the local copy](docs/speaker-labels.md#revoking-the-token).

## Safe handling

- Never post recordings, transcripts or tokens in issues, discussions or pull
  requests. Before you post an installer or setup log, replace your user name
  and folder paths (`C:\Users\<name>\...` with `C:\Users\USER\...`) and check
  it for anything else personal.
- Live mode records the default microphone: [live-mode.md](docs/live-mode.md)
  has the legal warning and what is kept on disk.
- Do not upgrade the pinned packages in the environments `setup.ps1` creates
  (especially `av`, `torch` and `ctranslate2`) unless you know why.
