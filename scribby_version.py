"""Single source of truth for Scribby's version number.

Nothing imports this module yet. The GUI title/About text, a `--version` flag
for the engine CLI and the release tooling are meant to read `__version__` from
here instead of keeping their own copy; until that is wired in, this constant
and the git tag (`v<__version__>`) are changed together, by hand, in the same
commit as the CHANGELOG.md entry.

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
