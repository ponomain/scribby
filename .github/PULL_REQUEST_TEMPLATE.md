## What and why

<!-- What does this change, and why? Link the issue it relates to, if any. -->

## What I tested on

<!-- Windows version, GPU model, driver, Python version. "Not run on a GPU" is an acceptable answer; say so. -->

## Checklist

- [ ] I ran the engine suite (`venv312\Scripts\python.exe -m pytest tests`) and it passes.
- [ ] I ran the GUI suite (from `gui_pyside`, with `QT_QPA_PLATFORM=offscreen`: `..\venv_gui\Scripts\python.exe -m pytest`) and it passes. Or this change cannot affect it, and I say why: 
- [ ] Every commit is signed off (`git commit -s`, `Signed-off-by:` line), see [CONTRIBUTING.md](../CONTRIBUTING.md).
- [ ] New or changed user-visible GUI strings are wrapped in `tr()`, and the `.ts`/`.qm` catalogs are updated (or this change has no UI text).
- [ ] The diff contains no personal paths, user names, Hugging Face tokens, recordings or transcripts.
- [ ] I did not change a dependency pin, or I agreed it in an issue first.
- [ ] I agree to license my contribution under GPL-3.0-or-later.

<!-- Security problems: do not describe them in a public pull request. See SECURITY.md. -->
