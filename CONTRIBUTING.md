# Contributing to Scribby

Thank you for considering a contribution. Scribby is a small, volunteer-run
project, so please read this page first: it saves both of us time.

By taking part you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Before you start

- **Bug reports and feature ideas:** open an issue using the templates. Search
  the existing issues first. For anything larger than a small fix, please open
  an issue and wait for a reply before writing code, so you do not spend time on
  something that will not be merged.
- **Security problems:** do **not** open a public issue. Follow
  [SECURITY.md](SECURITY.md) and report privately.
- **Never attach recordings, transcripts or Hugging Face tokens** to an issue
  or pull request. Use a short synthetic example, or describe the file (format,
  length, number of speakers).

## Licence and sign-off (DCO)

Scribby is licensed under **GPL-3.0-or-later** (see [LICENSE](LICENSE) and
[NOTICE.md](NOTICE.md) for why). Your contribution is accepted under the same
licence. There is no CLA.

Every commit must carry a `Signed-off-by` line, which certifies that you wrote
the change or have the right to submit it under this licence, as set out in the
[Developer Certificate of Origin 1.1](https://developercertificate.org/). Add it
with `-s`:

```powershell
git commit -s -m "Describe the change"
```

This appends `Signed-off-by: Your Name <you@example.com>`, taken from your
`user.name` and `user.email` git settings; use your real name. To add the line
to a commit you already made:

```powershell
git commit --amend -s --no-edit        # the last commit
git rebase --signoff main              # every commit on your branch
```

A pull request with unsigned commits will be asked to fix them before merge.

## Hardware reality: read this before you bump anything

- Scribby supports **Windows 11 and NVIDIA GPUs only**, and has been tested on a
  single machine (RTX 5070 Ti Laptop GPU, 12 GB, Python 3.12.16). Please say in
  your pull request what you tested on. Changes that cannot be checked on that
  kind of setup are hard to review.
- **The dependency pins are deliberate.** `requirements-engine.txt` and
  `requirements-gui.txt` pin exact versions, and the packages tied to the
  GPU/CUDA stack (PyTorch `cu130`, `ctranslate2`, the NVIDIA cuBLAS wheels, the
  llama-cpp-python CUDA wheel) were verified together. `av` is pinned because
  the FFmpeg inside it changes with the wheel. Do not update dependencies
  "for tidiness" and do not unpin anything. The reason for each pin is a comment
  in those two files: keep a reason comment with every pin you add or keep.
- If you think a pin should change (for example, to fix a published advisory),
  open an issue first and say what you checked. A dependency bump is reviewed
  against the real GPU, not only against the tests.
- Python **3.12** is the only supported interpreter; `setup.ps1` refuses
  anything else.

## Setting up a development environment

You need Windows 11, an NVIDIA GPU with a recent driver, and Python 3.12 (64-bit)
available through the `py` launcher.

```powershell
git clone <your fork>
cd scribby
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

`setup.ps1` creates two environments next to itself, `venv312` (engine) and
`venv_gui` (GUI), and installs the pinned requirements into them. It needs about
13 GB of free disk space and no administrator rights. Read the script (and the
[Installation](README.md#installation) section) before running it; `-DryRun`
prints every step without changing anything. The two environments are not
interchangeable and both include `pytest`.

The code looks for exactly the folder names `venv312` and `venv_gui`. Diarization
needs a Hugging Face token for a gated model; see the README's
[Hugging Face token section](README.md#hugging-face-token-for-diarization). Most
tests do not need it.

Always call a project environment's own interpreter, as in
`venv312\Scripts\python.exe -m pytest`. Do not use a bare `python` or `pytest`:
the system Python has none of the dependencies. Prefer `python -m <module>` over
the launcher executables in `Scripts\`.

## Running the tests

The two suites use different environments and are run separately, each from its
own directory.

```powershell
# Engine suite (venv312), from the project root
venv312\Scripts\python.exe -m pytest tests

# GUI suite (venv_gui), from gui_pyside
$env:QT_QPA_PLATFORM = "offscreen"
cd gui_pyside
..\venv_gui\Scripts\python.exe -m pytest
```

- `QT_QPA_PLATFORM=offscreen` lets the GUI tests run without opening real
  windows.
- **The GUI suite takes about 6 minutes** on the development machine. Run it in
  the background or in a second terminal while you do something else.
- By default the engine suite skips tests marked `hardware` and the GUI suite
  skips tests marked `slow`. Some tests are also skipped when your machine
  cannot run them, for example tests that need symbolic links if your account
  lacks that privilege; that is expected.
- Run both suites before you open a pull request, and say in the description
  what you ran. Counts change with every commit, so compare against a fresh run
  on `main` rather than a number quoted anywhere.
- GUI tests must never open a real microphone or start the live engine. Inject a
  fake instead (see the existing `test_live_*` tests).
- Some tests guard the documentation: they check README and SECURITY.md claims
  (for example the list of network hosts) against the code, and check that
  no private file name or developer-machine path leaks into shipped code. If one
  fails, fix the file or the claim; do not loosen the test. If you add a network
  call, update the README's network table in the same change.
- The tests are not set up to run on a generic CI runner: they need the two
  environments and, for a few, a GPU.

## Code changes

- Keep a change focused: one topic per pull request.
- Add or update tests for behaviour you change. A bug fix should come with a test
  that fails without it.
- Never hard-code a personal path, user name, token or machine-specific folder.
  The project folder can be anywhere; code finds it from the file's own
  location.
- Never advise (in docs, messages or code) putting the Hugging Face token on a
  command line (`setx`, `$env:HF_TOKEN = ...`, `hf auth login --token ...`): it
  stays in shell history. A test guards this.
- Text that comes from the user (folder names, file names, glossary text) must
  reach a child process as `--option=value` or after `--`, never as a bare
  positional argument that could be read as an option.
- Do not add a network call at GUI start-up, or any telemetry. The one approved
  exception is the weekly update check (`update_check.py`). Scribby's privacy
  claims in the README are tested.
- Do not reword the Live mode consent text on your own. It is a draft awaiting
  legal review, is tracked by a test, and its translations depend on it. Open an
  issue instead.
- New models must have their licence checked first; only models whose terms
  allow this use are added to the catalog.

## Localization

The GUI has 9 interface languages: `en` (the source language, which is how every
string in the code is written), `ru`, `zh_CN`, `hi`, `es`, `fr`, `ar`, `pt_BR`
and `de`.

- Every user-visible string in `gui_pyside` must be wrapped in `tr()`
  (`self.tr(...)` in a `QObject` subclass). Put the English text in the call,
  not in a variable, so the extraction tool can find it. Use the numerus form
  (`%n`) for plurals, and `i18n.format_decimal()` for any decimal number inside
  a translated string (an f-string always prints a dot).
- Translations live in `gui_pyside\translations\scribby_<locale>.ts` (source)
  and the compiled `.qm` files next to them. Both are committed. Add a
  translator comment above a string with `#:` where the meaning is not obvious.
- Terminology decisions per language are recorded in
  [I18N-GLOSSARY.md](I18N-GLOSSARY.md). Check it before translating a term, and
  update it when you make a new decision.
- All current translations are machine-written and have **not** been reviewed
  by native speakers. Corrections from native speakers are very welcome; say in
  the pull request that you are one.
- To update the catalogs and compile them, use the real Qt tools inside the GUI
  environment, from `gui_pyside`, and **always pass the complete file list**:

  ```powershell
  cd gui_pyside
  ..\venv_gui\Lib\site-packages\PySide6\lupdate.exe main.py settings_tab.py task_tab.py params.py workers.py glossaries.py pii_patterns.py speaker_profiles.py summary_errors.py hf_access_dialog.py -ts translations\scribby_de.ts -source-language en -no-obsolete
  ..\venv_gui\Lib\site-packages\PySide6\lrelease.exe translations\scribby_de.ts -qm translations\scribby_de.qm
  ```

  Repeat for each locale. The file list in the command comes from
  `SOURCE_FILES` in `gui_pyside\tests\test_i18n.py`: keep the two in step when a
  module gains its first `tr()` call. Running `-no-obsolete` with an incomplete
  list **deletes** the messages that belong to the files you left out.
- `lupdate` marks every new message `unfinished` and may pre-fill it with a
  translation of the same text from another context. Review each new entry by
  hand and finish it. No non-English catalog is left with `unfinished`
  messages (`en` keeps its non-plural messages `unfinished` by design, because
  its text is the source), and a pre-filled `unfinished` message is still
  compiled into the `.qm`, so it would ship as it is.

## Pull request checklist

The [pull request template](.github/PULL_REQUEST_TEMPLATE.md) repeats this list:

1. Both test suites were run and pass (say which).
2. Every commit is signed off (`git commit -s`).
3. New user-visible strings are wrapped in `tr()` and the catalogs are updated.
4. The diff contains no personal paths, user names, tokens, recordings or
   transcripts.
5. No dependency was changed, or the change was agreed in an issue first.

Maintainers review in their spare time. Replies can take a while; a short,
focused pull request gets through faster.
