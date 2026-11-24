"""Single source of truth for Scribby's version number.

Read by the engine CLI (`transcribe_with_speakers.py --version`) and the GUI's
main window title, both through `version_text()`; nobody keeps their own copy.
A version bump changes this constant, the newest `## [x.y.z]` heading in
CHANGELOG.md (tests/test_version.py checks the two agree) and the git tag
(`v<__version__>`), by hand, in the same commit.

Import-free on purpose: the engine imports it BEFORE torch/faster-whisper/
pyannote so that `--version` answers without loading them, and the GUI imports
it from its own venv (`venv_gui`), so keep any import out of this file.

Versioning policy: Semantic Versioning, MAJOR.MINOR.PATCH.

* 0.y.z (now): the CLI flags, the output formats and the setup steps may still
  change. Any such change bumps MINOR, never only PATCH, and is called out
  explicitly in CHANGELOG.md.
* MINOR: a changed or removed CLI flag, a changed `_result.json` / TXT / SRT /
  VTT layout, a new mandatory setup step (for example a new required token or
  model licence), a changed Python or CUDA/PyTorch baseline.
* PATCH: bug fixes and dependency pin refreshes that change no behaviour and
  need no new user action.
* 1.0.0: when the first-run setup flow is covered by a clean-machine check and
  the supported install path is settled.

This is the application's version only. A future machine-readable output
(for example a `--json` mode) will carry its own separate schema version.
"""

__version__ = "0.1.0"


def version_text() -> str:
    """The one display form, "Scribby <version>" (CLI `--version`, GUI title).

    A product name and a number, not a translatable phrase: keep it out of
    tr()."""
    return f"Scribby {__version__}"
