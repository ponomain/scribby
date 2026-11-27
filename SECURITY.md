# Security policy

Scribby is a one-person, volunteer project. This policy describes what to
expect; it is not a service-level agreement.

## Supported versions

Only the latest released `0.1.x` version receives security fixes. Older
versions are not supported. Scribby is pre-1.0, and fixes may change
behaviour.

## Reporting a vulnerability

**Please do not open a public issue for a security problem.**

Report it privately by either of these:

- E-mail **ponomarev.main@gmail.com** with "Scribby security" in the subject.
- Use GitHub's private vulnerability reporting for this repository (the
  "Report a vulnerability" button under the Security tab), if enabled. If you
  do not see the button, use e-mail.

Helpful things to include: the Scribby version, what you did, what you
expected and what happened, and the impact you think it has. A minimal
reproduction helps. **Never send real recordings, transcripts, or access
tokens**; if a file is needed to reproduce, make a synthetic one, or describe it
and we will agree on a safe way to share.

### What to expect

Best effort, from one person:

- Acknowledgement: aim for within about 7 days.
- Assessment and a first answer on whether it is accepted: aim for within
  about 30 days.
- Fix timing depends on severity and complexity; there is no guaranteed date.
  You will be told what is happening if it takes longer.
- Please give a reasonable chance to fix the issue before public disclosure.
  Credit in the release notes is given if you want it.

## Scope

In scope:

- This repository's code and the way it handles **untrusted files, model
  files, and tokens**: for example, a crafted media file that makes Scribby
  read, write or delete something it should not, a way to make the app run
  commands from a file or a file name, leaking the Hugging Face token to a
  host other than Hugging Face, or bypassing the model-integrity checks.
- Deletion of files by the app (Live recordings and temporary files) outside the
  folders and file names it is meant to touch.
- The setup script and the launchers in this repository.

Out of scope:

- Vulnerabilities in upstream packages and models (PyTorch, faster-whisper,
  pyannote.audio, PySide6, llama.cpp, FFmpeg/PyAV, and so on). Report them to the
  upstream project. If Scribby's use of a package makes the problem worse, or a
  pinned version needs bumping, that part is welcome here.
- **The known, accepted FFmpeg risk.** The FFmpeg bundled in the pinned PyAV
  wheel (FFmpeg 8.1.3) has open CVEs in some decoders, and Scribby does not yet
  use a PyAV release with a patched FFmpeg. Scribby restricts decoding to real audio/video
  containers and local files, but processing media from untrusted sources is
  not safe; this is documented in the README and will be revisited when a
  patched wheel is available. A new exploit path that gets around the
  restrictions Scribby applies is in scope.
- Attacks that need an attacker who already controls your user account,
  your Python environments, or your Hugging Face cache.
- Anything that needs a modified copy of Scribby.
- Findings about the draft Live-mode consent wording or its translations; these
  are not security issues. Open an ordinary issue.

## Threat model in short

Scribby is a single-user, offline-first desktop application that runs on your
own machine. It has no server component and no accounts.

- **What it protects:** the content of your recordings and transcripts. They
  are processed locally and are not sent anywhere. There is no telemetry
  (pyannote.audio's usage metrics are forced off).
- **Network use:** limited to model downloads and Hugging Face checks, plus
  the package installs that you start yourself (`setup.ps1`). Starting the GUI
  does not go online. Offline mode (Settings, General) stops all network use
  while Scribby runs; a model that is not downloaded yet then cannot be used.
- **Untrusted inputs:**
  - *Media files.* Decoded by FFmpeg through PyAV. Only real audio/video
    container formats and local files are allowed, and there is a decoded-length
    cap (6 hours). File extensions are only a UX filter, not a control.
    The FFmpeg risk above remains.
  - *Model weights.* Downloaded from Hugging Face at pinned revisions (except
    the Whisper `base` and `large-v2` sizes, which are not pinned yet) and
    checked against the SHA256 that Hugging Face reports. Scribby never loads a
    model from an arbitrary user-supplied repository or path.
  - *Python dependencies.* Pinned to exact versions in `requirements-engine.txt`
    and `requirements-gui.txt` (the comments there say why the hardware-sensitive
    ones are pinned). Scribby no longer ships an in-app dependency or
    vulnerability check; checking the pinned versions against public
    vulnerability databases is up to you (or a separate tool).
  - *Text that ends up on a command line* (folder names, file names, glossary
    text) is passed to the engine in a form that cannot be read as an option.
- **Hugging Face token.** Read from the `HF_TOKEN` environment variable or the
  standard Hugging Face token file. It should have the Read role. It is sent
  only to Hugging Face: for the gated diarization pipeline (download and
  integrity check), and for the access check the GUI makes when you press
  Start with speaker labels on (once, while the token is unchecked and the
  model is not downloaded yet) or click "Check my setup" / "Save and check"
  in the speaker-identification dialog. It is not logged or shown, and it is
  not sent to the public Whisper and summary-model repositories. Requests go
  to Hugging Face's endpoint as configured in your environment
  (`huggingface.co` unless you set `HF_ENDPOINT` yourself).
- **Where the token is stored.** Scribby keeps no copy in its own settings.
  If you paste a token into the dialog and Hugging Face accepts it, it is
  saved through Hugging Face's own login code to the standard token file
  (`%HF_TOKEN_PATH%` if set, else `%HF_HOME%\token`, else
  `~\.cache\huggingface\token`) and Hugging Face's `stored_tokens` file next
  to it, exactly where `hf auth login` saves it. On Windows Scribby then
  restricts both files to your user account (and SYSTEM). The write is not
  atomic; if it is interrupted, the token counts as missing and you paste it
  again. Whoever can read your environment or your Hugging Face token file
  can read the token, as with any such token.
- **Revoking the token.** Delete or regenerate it at
  <https://huggingface.co/settings/tokens>; that makes every saved copy
  useless. To remove the local copy as well, run
  `venv312\Scripts\hf.exe auth logout` from the project folder, or delete the
  two files above (and unset `HF_TOKEN` if you used the variable).
- **Not in the threat model:** a malicious local administrator, other
  software running as you, physical access, or multi-user machines.

## Safe-handling advice

- **Never post recordings, transcripts, or tokens in issues, discussions or
  pull requests.** Redact or use synthetic examples. If you pasted a Hugging
  Face token anywhere public by accident, revoke it at
  <https://huggingface.co/settings/tokens> right away.
- Use a **Read**-role token and keep it to yourself; do not share it between
  people.
- Do not run Scribby on media from sources you do not trust.
- Live mode records the default microphone: see the README for the legal
  warning and what is kept on disk.
- Keep the Python environments created by `setup.ps1` as they are; do not
  upgrade the pinned packages (especially `av`, `torch` and `ctranslate2`)
  unless you know why.
