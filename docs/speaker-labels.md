# Speaker labels and the Hugging Face token

Transcription needs no account. Speaker labels come from the model
`pyannote/speaker-diarization-community-1`, which is gated on Hugging Face:
each user accepts its terms and gives Scribby their own access token. Scribby
ships no token.

A recording with exactly one speaker needs no token: set Speakers to "Exact"
and 1 in the GUI, or use `--speakers 1` on the command line. Speaker
identification is then skipped, and the transcript has no speaker labels.

Scribby assigns the speaker word by word and splits a line wherever the speaker
changes, but a change of only one or two words inside a line is ignored. When
you translate to English, lines are not split: each gets the speaker of most of
its words.

## Getting a token

1. Create a free account at <https://huggingface.co/join>.
2. Open <https://huggingface.co/pyannote/speaker-diarization-community-1> and
   accept the terms. The form asks for some details about you and how you will
   use the model; read it before you submit it.
3. Create an access token with the Read role at
   <https://huggingface.co/settings/tokens>.

## Giving the token to Scribby

Scribby reads the `HF_TOKEN` environment variable first. If it is not set,
Scribby reads the standard Hugging Face token file: `%HF_TOKEN_PATH%` if set,
else `%HF_HOME%\token`, else `~\.cache\huggingface\token`. A value that does
not look like a token (for example a file with spaces or binary content)
counts as no token. Use one of these ways:

- In the app. When you press Start with speaker labels on and no working token
  is found, Scribby opens the "Set up speaker identification" dialog; the link
  of that name in the banner on the Task tab opens it too. It has link buttons
  for the three steps above and a masked field: paste the token and click
  "Save and check". Scribby first asks Hugging Face whether the token works.
  Only then does it save the token, through Hugging Face's own login code, to
  the standard token file and to Hugging Face's `stored_tokens` file in the
  same folder. On Windows it then limits both files to your user account (and
  SYSTEM).
- From PowerShell, in the Scribby folder, run the command below. When it asks
  how you want to log in, choose "Paste an access token" and paste the token
  you created above. It is saved to the standard token file and used from the
  next run on; no restart is needed.

  ```powershell
  venv312\Scripts\hf.exe auth login
  ```

- As a Windows variable. Press Start, type "Edit environment variables for
  your account" and open it. Under "User variables" click New, enter `HF_TOKEN`
  as the name and the token as the value, then restart Scribby and any open
  terminals. `HF_TOKEN` takes priority over the saved file.

Do not put the token into a command line (for example `setx` or
`hf auth login --token ...`): it would stay in your shell history. Never post
it in an issue, a bug report or anywhere else.

Every run with speaker labels needs the token, also after the speaker model is
downloaded. Only in [Offline mode](privacy.md#offline-mode) does a downloaded
speaker model load without one.

## Revoking the token

Delete or regenerate the token at <https://huggingface.co/settings/tokens>;
every saved copy then stops working. To remove the copy on this computer, run
`venv312\Scripts\hf.exe auth logout` in the Scribby folder. It deletes the
token file and `stored_tokens`, so every Hugging Face token saved there goes,
also one that other tools use, and it asks git to forget a stored
`huggingface.co` login. If you set `HF_TOKEN`, delete that variable too. The
[uninstaller](uninstall.md) leaves your Hugging Face login in place.
