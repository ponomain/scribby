# How to uninstall Scribby

1. Close Scribby. While it runs, the uninstaller stops and deletes nothing. This
   includes a command-line run from this folder and a Scribby window started
   from another copy of Scribby.
2. Start the uninstaller in one of these ways:
   - double-click **Uninstall Scribby** in the Scribby folder (`setup.ps1`
     puts that shortcut there);
   - for a copy set up by the installer, open Windows Settings, Apps,
     Installed apps, Scribby, Uninstall (see [Installed apps](#installed-apps));
   - from PowerShell in the Scribby folder, run:

     ```powershell
     powershell -NoProfile -ExecutionPolicy Bypass -File .\uninstall.ps1
     ```

3. Read the list it shows (what it found, with sizes) and type `yes`. Any other
   answer cancels.

A copied Scribby folder keeps the **Uninstall Scribby** shortcut, and it
uninstalls the original folder; the first screen shows which folder it is. In a
copy, use the command above.

The uninstaller needs no administrator rights. If you start it by
double-click, the window waits for Enter before it closes. Options for the
command:

- `-DryRun` shows the list and changes nothing.
- `-Yes` answers the first question with yes. It never answers the git
  question: in a git checkout the source code and git history are kept.
- `-KeepModels` leaves Scribby's models in the Hugging Face cache.

## Installed apps

The Installed apps entry runs the same `uninstall.ps1` of the installed folder,
but asks in a window instead of the console. The window has the check box "Also
delete Scribby's speech models", ticked by default; clear it to keep the
models. Once deletion starts, it cannot be cancelled. Run it as a normal user:
started as administrator, it deletes nothing.

## What is deleted

- Scribby's own files, even if you edited them (in a git checkout only if you
  say so, see [A git checkout](#a-git-checkout)), the two environments
  `venv312` and `venv_gui` (about 7.5 GB) and, for a copy set up by the
  installer, its private `python` folder. The environments, the `python`
  folder and the `__pycache__` and `.pytest_cache` folders are removed whole,
  so do not keep files of your own in them. The Scribby folder itself goes
  only if nothing is left in it.
- Your Scribby data in `%APPDATA%\Scribby`: settings, terminology presets,
  redaction patterns, summary templates, saved voice profiles (voice data) and
  model check records.
- Temporary files: setup logs (`scribby-setup-*.log`), installer logs
  (`scribby-installer-*.log`), earlier uninstaller logs
  (`scribby-uninstall-*.log`), requirement lists that an interrupted setup
  left behind (`scribby-gui-requirements-*.txt`,
  `scribby-llama-requirement-*.txt`), Live preview chunk folders
  (`scribby_live_chunks_*`) and, once it is empty, the `Scribby` temporary
  folder. They are looked for in `%TEMP%` and in the temporary folder Scribby
  itself would use (the first of `TMPDIR`, `TEMP`, `TMP` that is an existing
  folder); usually these are the same place.
- Shortcuts: `Uninstall Scribby` in the Scribby folder, and `Scribby.lnk` in
  your Start menu, on your Desktop and pinned to your taskbar if it points into
  this folder. If an icon stays on the taskbar, unpin it yourself. A shortcut
  you made under another name stays.
- Scribby's models in the shared Hugging Face cache (normally
  `~\.cache\huggingface\hub`, or where `HF_HOME` / `HF_HUB_CACHE` point), as
  whole model folders, including models only earlier versions used:
  `Systran/faster-whisper-` in the sizes `tiny`, `base`, `small`, `medium`,
  `large-v2` and `large-v3`; `dropbox-dash/faster-whisper-large-v3-turbo`;
  `istupakov/gigaam-v4-onnx`, `istupakov/parakeet-tdt-0.6b-v3-onnx`;
  `pyannote/speaker-diarization-community-1`,
  `pyannote/speaker-diarization-3.1`, `pyannote/segmentation-3.0`;
  `bartowski/Qwen_Qwen3.5-9B-GGUF`, `ggml-org/Qwen3.5-4B-GGUF`,
  `Qwen/Qwen2.5-7B-Instruct-GGUF`, `Qwen/Qwen2.5-3B-Instruct-GGUF` and
  `Vikhrmodels/Vikhr-Qwen-2.5-1.5B-Instruct-GGUF`. If other tools on this
  computer used any of these, they will have to download them again. The first
  screen lists the ones found. To keep them, use `-KeepModels` or clear the
  check box in the Installed apps window.
- Windows records. The installer writes exactly one registry key, the
  Installed apps entry
  `HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\Scribby`; the
  uninstaller deletes it when it points at this folder. `setup.ps1` itself
  writes no registry key. Windows keeps a few records about programs you run;
  the uninstaller removes those, in two of these per-user lists, that name a
  program inside Scribby's environments or its private `python` folder.

If you also keep a copy of Scribby you set up from source, note that the
installer redirects a `Scribby.lnk` that points at that copy (its
`venv_gui\Scripts\pythonw.exe` and `gui_pyside\main.py`) to the installed copy,
without asking. The source copy keeps working, but without that shortcut, and
its own uninstaller leaves a shortcut that points elsewhere alone. A shortcut
with another name or a different form is kept, with a warning in the setup log.

## What is moved, not deleted

The files directly in `%TEMP%\Scribby\live_recordings` (raw Live recordings,
and the Live transcripts and summaries written there when "Save to" was empty;
also in the other temporary folder named above, if it differs) are moved to
`Documents\Scribby Live transcripts`. Nothing is overwritten: a taken name gets
` (2)`. If your Documents folder is synced to a cloud service such as OneDrive,
the moved recordings are synced with it.

If that place overlaps the Scribby folder, Scribby's data or temporary folders
or the model cache, or cannot be used (a file is in the way, or it or a folder
above it is a junction or symbolic link), the files go to
`%USERPROFILE%\Scribby-saved\Live transcripts`. If that cannot be used either,
they stay where they are, and the summary says Scribby was only partly removed
and names their folder. The first screen warns about this before you type
`yes`: cancel, move the files yourself and run the uninstaller again (or move
them afterwards and run it again to finish). If moving fails, the summary says
which folder still holds them; move them yourself and run the uninstaller
again.

## Left on purpose

- Your transcripts and exports in other folders.
- Files Scribby did not create (apart from the cases above). The summary at the
  end lists the ones found in the places the uninstaller cleans.
- Your Hugging Face login: `HF_TOKEN`, or the token file
  `~\.cache\huggingface\token` and its neighbour `stored_tokens`, also when
  the token was saved from Scribby's dialog. Revoke it at
  <https://huggingface.co/settings/tokens> if you no longer need it (see
  [Revoking the token](speaker-labels.md#revoking-the-token)).
- Everything else in the Hugging Face cache, including other models and its
  `xet` folder.
- Python 3.12, pip's download cache and the NVIDIA driver's cache: they are
  shared with other programs. (`pip cache purge` empties pip's cache for all
  your Python projects.) A copy set up by the Scribby installer has its own
  Python in its `python` folder; that one is removed with the rest.
- Windows microphone permission for Python (Settings > Privacy > Microphone).

## A git checkout

If the folder has `.git`, the console uninstaller asks a second question after
the rest is done: delete Scribby's source code and git history too? The default
is to keep them. Deleting them loses uncommitted changes, unpushed commits,
stashes and local branches for good; files that are not part of Scribby stay
either way. If `.git` is a file (a linked worktree), only that file is removed;
run `git worktree prune` in the main repository afterwards.

## If something cannot be deleted

If something cannot be deleted (in use, or access denied), the summary names
it. Close the program that uses it and run the uninstaller again with the
command above.
