# Getting started

From download to your first transcript. Check the
[requirements](install.md#requirements) first. The screenshots use made-up demo
data.

## 1. Download the installer

1. From the [latest release](https://github.com/ponomain/scribby/releases/latest),
   download `ScribbySetup-<version>.exe` and
   `ScribbySetup-<version>.exe.sha256`.
2. Open PowerShell and run these commands, with `<version>` replaced by the
   number in the names of your files. The first line assumes they are in your
   Downloads folder.

   ```powershell
   cd $HOME\Downloads
   Get-FileHash .\ScribbySetup-<version>.exe -Algorithm SHA256
   Get-Content .\ScribbySetup-<version>.exe.sha256
   ```

3. Compare the two hashes. Letter case does not matter. If they differ, do not
   run the file.

## 2. Install

1. Double-click the `.exe` as a normal user, not as administrator.
2. The installer is not code-signed, so Windows will probably show "Windows
   protected your PC". If the hashes matched, choose "More info", then "Run
   anyway" ([about this warning](install.md#windows-smartscreen-warning)).
3. Follow the installer and wait while it downloads and installs. If it stops
   with a message, see [Installer](install.md#installer).

## 3. Get a Hugging Face token

Skip this step if your recording has exactly one speaker. Telling speakers
apart uses a model that needs your own free token.

1. Follow [Getting a token](speaker-labels.md#getting-a-token): create an
   account, accept the model's terms and create a token with the Read role.
2. Copy the token for the next step. Do not post it anywhere.

## 4. Transcribe a file

1. Open "Scribby" from the Start menu or the desktop.
2. Drag an audio or video file onto the window, or click "Browse…". Open only
   files from sources you trust
   ([why](using.md#input-formats-and-limits)).
3. The "Profile" line shows the language code, such as `en`. If the recording is
   in another language, click "Change…" and set "Language" on the Recognition
   tab.
4. Leave "Speakers" on "Auto". For a recording with one speaker, choose "Exact"
   and 1.
5. Press "Start". Until a token is saved, a red note above the button says that
   none was found; that is expected on a first run.

![Main window with a file chosen, ready to start](images/guide-file-chosen.png)

6. If "Set up speaker identification" opens, scroll to Option A, paste the
   token, click "Save and check", then "Start transcription".

<img src="images/guide-token.png" width="620" alt="Set up speaker identification dialog with an empty token field">

7. Wait until the status says "Done". The first run takes longer because Scribby
   [downloads the models](privacy.md#what-goes-over-the-network) it needs.

## 5. Read, rename and export

1. On the "Transcript ready" card, click "Open transcript".

![Main window after a run, next to the transcript with speaker labels](images/main-window.png)

2. To replace "Speaker 1" and the others with names, click "Rename speakers…",
   type the names and click "Save".

<img src="images/guide-rename-speakers.png" width="500" alt="Rename speakers dialog with two names typed in">

3. Click "Export as DOCX" or "Export as PDF". Rename first, so the names are in
   the exported file.
4. TXT, SRT and VTT files are already saved: "Open folder" opens the folder
   they are in ([file names](using.md#result-files)).

If something fails, see [Troubleshooting](troubleshooting.md).
