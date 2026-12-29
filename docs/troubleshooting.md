# Troubleshooting

Find the message you see below. Setup's exit codes are listed in
[install.md](install.md#what-setupps1-changes).

## Setup

### "Python 3.12 was not found." (exit code 2)

With the installer, its private Python is missing or damaged: run the
installer again. From source, install Python 3.12 as described in
[install.md](install.md#python) and run setup again. If Python 3.12 is
installed but not found, give setup its path:
`powershell -File .\setup.ps1 -PythonExe "C:\path\to\python.exe"`

### "running scripts is disabled on this system"

Run setup with the full command from [install.md](install.md#from-source),
which includes `-ExecutionPolicy Bypass`.

### "Installing ... failed." (exit code 4)

Usually there is no internet, or a proxy, firewall or antivirus blocks the
download. Fix that and run setup again; it continues where it stopped. The
line starting with `Log:` names the log file with the details. Behind a
proxy, set it first in the same PowerShell window, with your proxy's address
in place of the example: `$env:HTTPS_PROXY = "http://proxy.example:8080"`

### 'The engine environment installed, but "import torch" fails.' (exit code 5)

Install the Microsoft Visual C++ Redistributable (x64),
`vc_redist.x64.exe`, or check whether antivirus quarantined a file.

## GPU

### Scribby does not see the NVIDIA GPU

Signs: setup warns "nvidia-smi was not found" or "PyTorch cannot see a CUDA
GPU here"; Settings, General, System shows "No CUDA detected" or
"<GPU name> · CUDA not working"; the GPU choice under Settings, Recognition,
Device is disabled and Scribby switches to the CPU. If GPU is still
selected, the Task tab warns "GPU is selected, but no working CUDA was
detected". Install the current driver from
<https://www.nvidia.com/Download/index.aspx>, restart the computer, then
click "Rescan" next to System in Settings, General. Without a working NVIDIA
GPU Scribby runs on the CPU, which is much slower and not supported.

### "NVIDIA driver ... is older than 580"

Update the driver as above, restart and click "Rescan".

### GigaAM or Parakeet runs on the CPU although the GPU works

Signs: the log says "ONNX Runtime could not use the GPU", or setup warns "ONNX
Runtime has no CUDA support here". This happens when the `onnxruntime` package
was reinstalled over `onnxruntime-gpu`; `pip check` does not notice it. Run
this in the Scribby folder, or run setup again:

```powershell
venv312\Scripts\python.exe -m pip install --no-deps --force-reinstall onnxruntime-gpu==1.32.0
```

### "ERROR: CUDA error: GigaAM stopped working on the GPU" (or Parakeet)

Update the NVIDIA driver, or set Device to CPU in Settings, Recognition.

### "ERROR: CUDA out of memory while running GigaAM" (or Parakeet)

Each needs about 2.6 GB of free GPU memory. Close other programs that use the
GPU, or set Device to CPU in Settings, Recognition.

## Speaker labels

### "No Hugging Face token found" (Task tab) or "ERROR: Hugging Face token is not set."

Speaker labels need a token, see [speaker-labels.md](speaker-labels.md). For
a recording with one speaker, set Speakers to "Exact" and 1, or click
"Transcribe without speaker labels" in the dialog that opens.

### "ERROR: couldn't load the speaker-identification model"

The token is wrong or expired, the model's terms are not accepted, or there
is no internet; the first download of this model needs it. Check
<https://huggingface.co/settings/tokens> and the model page, then try again.

## Models and disk space

### "ERROR: Offline mode is on, and ... is not downloaded yet"

Turn [Offline mode](privacy.md#offline-mode) off, run once to download the
model, then turn it back on.

### "ERROR: not enough free disk space to download ..."

Scribby checks the space before a download. Free some space, or set the
`HF_HOME` environment variable to a drive with more room, and start again.

### The window does not open

Start it with `venv_gui\Scripts\python.exe gui_pyside\main.py` instead of
`pythonw.exe` and read the error text.

## Summaries

- Vikhr 1.5B, the model for GPUs with less memory, was measured to be clearly
  less faithful than Qwen2.5-7B: it can attribute a name or a decision to the
  wrong person. The larger models make mistakes too. Check a summary before
  relying on it.
- The memory limits for Qwen3.5-9B and Qwen3.5-4B are calculated from
  measurements on a 12 GB GPU and were not tried on 6 GB or 8 GB cards. If a
  summary runs out of GPU memory, pick a smaller "Summary model" in Settings,
  Summarization.
- The first summary after Scribby starts is slow: about 20 to 30 seconds on
  the development GPU, up to about 36 seconds with a cold driver cache. The
  summary runtime has no native kernels for Blackwell (sm_120), so the driver
  compiles them on the first call. Later summaries are fast.
- Summaries need NVIDIA's cuBLAS 13 libraries, which `setup.ps1` installs into
  `venv_gui` ([details](install.md#what-setupps1-changes)). If setup warned
  that this part failed, run setup again. Only summaries are affected:
  transcription and speaker labels use the libraries in `venv312`. Another
  fallback is installing the NVIDIA CUDA Toolkit 13.x.
- Running out of GPU memory in the summary runtime can, in some cases, close
  the whole GUI. An estimate of free VRAM before the model loads reduces the
  risk but does not remove it.

## Known limitations

- Windows 11 only, and in practice an NVIDIA GPU only. Tested on one GPU
  model, an RTX 5070 Ti Laptop GPU.
- Speaker labels, single-speaker runs, Live mode and summaries have run only
  on the development machine. Without an NVIDIA GPU, only setup and the GUI
  start have been checked.
- The interface translations are machine-written and not reviewed by native
  speakers.
- You create the Hugging Face account, accept the model's terms and create the
  token on the Hugging Face website; the in-app dialog only links to those
  pages, checks the token and saves it.

## Reporting a problem

Report security problems privately, as described in [SECURITY.md](../SECURITY.md).
Other bugs go to <https://github.com/ponomain/scribby/issues>, using the bug
report template: say what you did and quote the error text.

Scribby sends no automatic error or crash reports and keeps no log file, so
a report is only as useful as what you paste. To collect it, run these in
PowerShell in the Scribby folder:

```powershell
venv312\Scripts\python.exe transcribe_with_speakers.py --version
venv312\Scripts\python.exe transcribe_with_speakers.py --detect-hardware
```

The second command prints the GPU, VRAM and RAM as JSON. If the window does
not open or closes by itself, start it with `venv_gui\Scripts\python.exe
gui_pyside\main.py` instead of `pythonw.exe` and copy the error text from the
console.

Never attach recordings, transcripts or your Hugging Face token. Before you
paste a log, remove your Windows user name and folder paths from it, for
example `C:\Users\<name>\...`, and anything else personal.
