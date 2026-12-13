# Live mode

The "Live" button transcribes while you speak and then processes the finished
recording like a file ([using.md](using.md#processing-a-file)).

**Live mode records your computer's default microphone, so it captures
everyone who can be heard, not only you.** Recording people without their
knowledge or consent may be restricted or illegal where you live; the rules
differ by country, state and situation. Getting consent from everyone who is
recorded is your responsibility. Scribby does not check it.

The first time you start Live mode, and again after its wording changes,
Scribby shows a consent dialog. That wording is a draft without legal review,
and its translations are machine-written. Treat it as a reminder, not as
legal advice.

## What is stored and when it is deleted

- The recording is saved as a WAV file in `%TEMP%\Scribby\live_recordings`.
  It is deleted once it has been transcribed successfully.
- If the transcription fails or is cancelled, the WAV stays so you can retry.
  It is deleted when a retry succeeds, when you click "Discard live recording",
  or 24 hours after it was last written. That check runs only while Scribby is
  open (at start and every 10 minutes), so a file can stay longer.
- If you close Scribby during a recording, it asks first. If you confirm, what
  was recorded so far is not transcribed and stays in the same folder under
  the same 24-hour limit.
- Short preview pieces are kept in `%TEMP%\scribby_live_chunks_*` while you
  record and deleted when the recording stops. A leftover folder is deleted
  at a later start of Scribby, once it has not changed for 15 minutes.

**Transcripts and summaries are never deleted automatically.** Without a
"Save to" folder, the Live transcript is written to the temporary folder
above, so set a folder you will find again. A summary made in the Live window
is always saved in that temporary folder. Uninstalling moves these files to
`Documents\Scribby Live transcripts`, see
[uninstall.md](uninstall.md#what-is-moved-not-deleted).
