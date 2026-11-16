# Third-party notices

Scribby itself is licensed under the **GNU General Public License v3.0 or
later** (see `LICENSE`). This file lists the main third-party components it
depends on and the terms they come under. It is information, not legal advice.

Scribby's repository contains **no third-party code, models or binaries**:
dependencies and models are downloaded onto your machine when you run
`setup.ps1` and when you first use the app. Licence names below were read from
the installed packages' metadata (and, for models, from their Hugging Face
pages) when this file was written. The exact versions Scribby is built and
tested with are pinned in `requirements-engine.txt` and `requirements-gui.txt`;
the full licence text of each package ships inside that package after
installation. Check them for the versions you actually install.

## Why Scribby is GPL-3.0-or-later

The GUI imports **PySide6-Fluent-Widgets** (`qfluentwidgets`), which is
licensed under the GNU GPL v3 (its authors also offer a separate commercial
licence, which Scribby does not use). Because Scribby loads that library into
the same process, Scribby is published as a whole under GPL-3.0-or-later, so
that combining the two is permitted. Other components are under licences
compatible with the GPL (permissive licences, LGPL, MPL-2.0).

If you want to use Scribby's code under different terms, that depends on this
library's licensing as well; ask a lawyer. This is not legal advice.

## Components by licence

### GPL

| Package | Licence | Used for |
|---|---|---|
| PySide6-Fluent-Widgets (1.11.3 when written) | GPLv3 | A few GUI widgets in `gui_pyside` |

### LGPL

| Package | Licence | Used for |
|---|---|---|
| PySide6 / PySide6-Essentials / PySide6-Addons / shiboken6 (Qt for Python, 6.11.2 when written) | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only (triple licence; Scribby uses it under LGPL-3.0 / GPL-3.0) | The GUI toolkit (Qt) |
| PySideSix-Frameless-Window (0.8.2) | LGPLv3 | Installed as a dependency of PySide6-Fluent-Widgets; Scribby's own code does not import it |
| python-bidi (0.6.11) | LGPL (its package ships `COPYING` and `COPYING.LESSER`) | Right-to-left text ordering for PDF export |

These libraries are installed from PyPI by pip and used as separately
replaceable packages; they are not copied into this repository.

### MPL-2.0

| Package | Licence | Used for |
|---|---|---|
| certifi | MPL-2.0 | CA certificates for HTTPS |
| tqdm | MPL-2.0 AND MIT | Progress bars |

### Permissive licences (MIT, BSD, Apache-2.0 and similar)

Among others: faster-whisper (MIT), CTranslate2 (MIT), pyannote.audio (MIT),
PyTorch and torchaudio (BSD-style), Lightning (Apache-2.0), huggingface_hub
(Apache-2.0), llama-cpp-python (MIT), NumPy (BSD-3-Clause and others),
SoundCard (BSD-3-Clause), python-docx (MIT), ReportLab (BSD), pypdf
(BSD-3-Clause), arabic-reshaper (MIT), psutil (BSD-3-Clause), PyAV (`av`,
BSD-3-Clause; see FFmpeg below). This is not a complete list of every
transitive dependency; run `pip-licenses` or inspect the packages' metadata in
the two environments for the complete list.

### NVIDIA CUDA runtime libraries (proprietary)

The engine environment installs NVIDIA's CUDA runtime wheels from PyPI
(`nvidia-cublas-cu12`, `nvidia-cuda-runtime-cu12`, `nvidia-cudnn-cu12`,
`nvidia-cuda-nvrtc-cu12`), and the PyTorch `cu130` build uses NVIDIA's CUDA
libraries as well. These are under NVIDIA's proprietary licence terms
(`LicenseRef-NVIDIA-Proprietary` in their package metadata) and are **not
redistributed by this repository**; pip installs them on your machine, and you
are bound by NVIDIA's terms for them. Do not repackage them without reading
those terms.

The GUI environment installs two more NVIDIA packages from PyPI, for the
optional summaries: `nvidia-cublas==13.2.2.2` and `nvidia-cuda-nvrtc==13.2.86`
(the CUDA 13 cuBLAS libraries `cublas64_13.dll` and `cublasLt64_13.dll`, and
the NVRTC library they depend on), about 430 MB to download and about 586 MB on
disk. They are pinned in `requirements-gui.txt` and installed by `setup.ps1`
from PyPI on your machine; this repository does not include or redistribute
them. Their package metadata declares `License-Expression:
LicenseRef-NVIDIA-Proprietary` and ships a `License.txt`; those are NVIDIA's
terms. They are used so that the CUDA Toolkit does not need to be installed
separately. The llama-cpp-python CUDA wheel (MIT) is downloaded by `setup.ps1`
from the official `abetlen/llama-cpp-python` GitHub release, not from PyPI.

### FFmpeg (inside PyAV)

Audio and video are decoded by FFmpeg libraries bundled in the `av` (PyAV)
wheel, version 18.1.0, which contains FFmpeg 8.1.2 plus several codec
libraries (for example dav1d, libmp3lame, libopus, libvpx, libwebp, libx264,
libx265, SVT-AV1, OpenCORE AMR). PyAV itself is BSD-3-Clause.

**Licence flavour of the bundled FFmpeg: [VERIFY].** What was observed in the
installed wheel: the FFmpeg build reports its own licence as "LGPL version 3
or later" and its configuration includes `--enable-version3`; the configuration
string does not contain `--enable-gpl`. At the same time the wheel contains
`libx264` and `libx265`, which are GPL-licensed encoders and which FFmpeg
normally only links with `--enable-gpl`. This could not be resolved from the
installed files alone. Scribby only decodes audio and does not use those
encoders. Either way (LGPL or GPL) the terms are compatible with Scribby's
GPL-3.0-or-later licence. See also "Known limitations" in the README about
the security status of this FFmpeg version.

## Models (not part of this repository)

Models are downloaded from Hugging Face on first use and are covered by their
own terms. Check each model page for the current licence.

| Model | Licence | Notes |
|---|---|---|
| Whisper, as `Systran/faster-whisper-*` (CTranslate2 conversions of OpenAI Whisper) | MIT | Public |
| `pyannote/speaker-diarization-community-1` | CC-BY-4.0 | **Gated.** Each user must accept the terms on Hugging Face and use their own access token. Scribby does not mirror or redistribute it. Attribution: pyannote, <https://huggingface.co/pyannote/speaker-diarization-community-1> |
| `Qwen/Qwen2.5-7B-Instruct-GGUF` (Qwen2.5-7B-Instruct, Q4_K_M) | Apache-2.0 | Optional, for summaries |
| `Vikhrmodels/Vikhr-Qwen-2.5-1.5B-Instruct-GGUF` (Vikhr-Qwen-2.5-1.5B-Instruct, Q4_K_M) | Apache-2.0 | Optional, for summaries. The licence of the data used to fine-tune it was not checked **[VERIFY]** |

## Project assets

The Scribby icon (`assets/icon`) and the UI translations (`gui_pyside/translations`)
are the author's own work, released under the same licence as the code
(GPL-3.0-or-later). The translations were machine-written and have not been
reviewed by native speakers.
