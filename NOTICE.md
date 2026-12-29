# Third-party notices

Scribby itself is licensed under the **GNU General Public License v3.0 or
later** (see `LICENSE`). This file lists the main third-party components it
depends on and the terms they come under. It is information, not legal advice.

Scribby's repository contains **no third-party code, models or binaries**:
dependencies and models are downloaded onto your machine when you run the
installer or `setup.ps1` and when you first use the app. The installer also
downloads a Python interpreter and contains Inno Setup's setup program; see
"Installer components" below. Licence names below were read from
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
compatible with the GPL (permissive licences, LGPL, MPL-2.0), except NVIDIA's
proprietary CUDA libraries described below.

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

Among others: faster-whisper (MIT), CTranslate2 (MIT), onnx-asr (MIT),
onnxruntime and onnxruntime-gpu (MIT), pyannote.audio (MIT),
PyTorch (a three-clause BSD licence for PyTorch itself; its package metadata
declares `Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND
BSD-3-Clause AND BSL-1.0 AND MIT` for the package with the code it bundles),
torchaudio (BSD-2-Clause), torchcodec (BSD-3-Clause), Lightning (Apache-2.0),
huggingface_hub (Apache-2.0), llama-cpp-python (MIT), NumPy (`BSD-3-Clause AND
0BSD AND MIT AND Zlib AND CC0-1.0`), SoundCard (BSD-3-Clause), python-docx
(MIT), ReportLab (BSD), pypdf (BSD-3-Clause), arabic-reshaper (MIT), psutil
(BSD-3-Clause), pywin32 (PSF) and darkdetect (BSD-3-Clause), both installed
as dependencies of PySide6-Fluent-Widgets, pip (MIT), PyAV (`av`,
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
wheel, version 18.1.1, which contains FFmpeg 8.1.3 plus several codec
libraries enabled in its build configuration (for example dav1d, libmp3lame,
libopus, libvpx, libwebp, libx264, libx265, SVT-AV1). The wheel's `av.libs`
folder also holds libiconv and the MinGW runtime libraries (`libgcc_s_seh-1`,
`libstdc++-6`, `libwinpthread-1`). PyAV itself is BSD-3-Clause. The wheel
ships PyAV's own `LICENSE.txt` only, with no licence texts for FFmpeg or the
libraries it bundles.

What the installed wheel reports (`av.library_versions` and
`av._core.library_meta` in the engine environment):

- All seven FFmpeg libraries (avutil, avcodec, avformat, avdevice, avfilter,
  swscale, swresample) report their licence as "LGPL version 3 or later".
- Their build configuration contains `--enable-version3`, `--enable-libx264`
  and `--enable-libx265`, and does not contain `--enable-gpl` or
  `--enable-nonfree`.
- `av.codecs_available` lists the `libx264`, `libx264rgb` and `libx265`
  encoders, and `av.libs` contains `libx264-165-*.dll` and `libx265-*.dll`.
- The wheel's metadata declares `License-Expression: BSD-3-Clause` (PyAV
  itself) and says nothing about FFmpeg.

The README of <https://github.com/PyAV-Org/pyav-ffmpeg>, which builds the
FFmpeg used for PyAV's wheels, lists x264 and x265 among the built packages and
does not state a licence for the build. The libraries report
LGPL-3.0-or-later while the wheel contains x264 and x265, and PyAV publishes no
statement about the licence of the combined build.
Scribby only decodes audio and does not call those encoders. See also "Input
formats and limits" in docs/using.md about the security status of this FFmpeg
version.

## Installer components

The installer, `ScribbySetup-<version>.exe`, is built with Inno Setup and
downloads a Python interpreter while it installs. Neither is part of this
repository.

### Python (python-build-standalone)

The installer downloads CPython 3.12.16 as built by the python-build-standalone
project, release 20261124
(`cpython-3.12.16+20261124-x86_64-pc-windows-msvc-install_only_stripped.tar.gz`
from <https://github.com/astral-sh/python-build-standalone/releases>), checks
its SHA-256 and unpacks it into the `python` folder inside the Scribby folder.
Both Scribby environments are created from this interpreter. The exact URL and
checksum are in `installer\scribby.iss`. The archive is not part of the
installer file.

A copy of the same build contains these licence files:

- `LICENSE.txt`: the Python Software Foundation License Version 2 for Python
  itself (with the earlier BeOpen, CNRI and CWI licences and the Zero-Clause
  BSD licence for code in the documentation); the "Additional Conditions for
  this Windows binary build", which cover the Microsoft Distributable Code
  linked into its `.exe`, `.dll` and `.pyd` files (the build also ships
  `vcruntime140.dll` and `vcruntime140_1.dll`); and the licence texts of
  bzip2, Tcl/Tk and Tix.
- `tcl\tk8.6\license.terms`: the Tk licence.
- pip 26.3 in `Lib\site-packages` (MIT, from its package metadata), with the
  licence files of the packages it vendors in its `dist-info` folder.

The build also contains the libraries below. The archive does not include
their licence texts; the licence column gives the source it was read from.

| Library | In the build | Licence | Source |
|---|---|---|---|
| OpenSSL 3.5.9 | `libcrypto-3-x64.dll`, `libssl-3-x64.dll` | Apache-2.0 (OpenSSL 3.0 and later) | <https://docs.python.org/3.12/license.html> |
| expat 2.9.0 | `pyexpat` module | MIT-style permission notice | same page |
| libffi | `libffi-8.dll` | MIT-style permission notice | same page |
| libmpdec 2.5.1 | `_decimal` module | BSD-style (two-clause) | same page |
| zlib | `zlib1.dll` | zlib licence | same page |
| SQLite 3.54.1 | `sqlite3.dll` | Public domain: "SQLite is in the public domain and does not require a license." | <https://www.sqlite.org/copyright.html> |
| liblzma (XZ Utils) | `_lzma` module | 0BSD from XZ Utils 5.5.2beta, public domain before | <https://tukaani.org/xz/> |

The versions are those the interpreter reports (`ssl.OPENSSL_VERSION`,
`pyexpat.EXPAT_VERSION`, `decimal.__libmpdec_version__`,
`sqlite3.sqlite_version`). The XZ Utils version in this build was not
determined.

### Inno Setup

The installer is compiled with Inno Setup 6.7.4. The `.exe` contains Inno
Setup's setup program, and installing Scribby leaves Inno's uninstaller
(`unins000.exe`) in the Scribby folder. Inno Setup is distributed under the
Inno Setup License (`license.txt` in the Inno Setup installation). One of its
conditions is that redistributions in binary form keep its copyright notice
and web site addresses:

Copyright (C) 1997-2026 Jordan Russell. All rights reserved.
Portions Copyright (C) 2000-2026 Martijn Laan. All rights reserved.
<https://jrsoftware.org/>

Inno Setup ships neither of the two unofficial language files below. Both are
kept unchanged in `installer\lang` and compiled into the installer; Scribby's
own texts for these languages are in `scribby-zh_CN.isl` and `scribby-hi.isl`.

- `ChineseSimplified.isl`: maintained by Zhenghan Yang (Kira),
  <https://github.com/kira-96/Inno-Setup-Chinese-Simplified-Translation>. MIT
  License, "Copyright (c) 2019 - 2020 kirakira" (the repository's `LICENSE`).
- `Hindi.isl`: translated by Him Prasad Gautam for Inno Setup 5.5.3, from
  <https://jrsoftware.org/files/istrans/>. No licence stated. Messages added in
  later Inno Setup versions are supplied in `scribby-hi.isl`.

## Models (not part of this repository)

Models are downloaded from Hugging Face on first use and are covered by their
own terms. Check each model page for the current licence.

| Model | Licence | Notes |
|---|---|---|
| Whisper, as `Systran/faster-whisper-*` (CTranslate2 conversions of OpenAI Whisper) | MIT | Public |
| Whisper `large-v3-turbo`, as `dropbox-dash/faster-whisper-large-v3-turbo` (a CTranslate2 conversion of OpenAI Whisper) | MIT | Public |
| GigaAM v4, as `istupakov/gigaam-v4-onnx` (an ONNX conversion of `ai-sage/GigaAM-v4`) | MIT | Public |
| Parakeet TDT 0.6b v3, as `istupakov/parakeet-tdt-0.6b-v3-onnx` (an ONNX conversion of NVIDIA's model) | CC-BY-4.0 | Public. Attribution: NVIDIA, <https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3>; converted to ONNX by istupakov, <https://huggingface.co/istupakov/parakeet-tdt-0.6b-v3-onnx> |
| `pyannote/speaker-diarization-community-1` | CC-BY-4.0 | **Gated.** Each user must accept the terms on Hugging Face and use their own access token. Scribby does not mirror or redistribute it. Attribution: pyannote, <https://huggingface.co/pyannote/speaker-diarization-community-1> |
| `bartowski/Qwen_Qwen3.5-9B-GGUF` (Qwen3.5-9B, Q4_K_M) | Apache-2.0 | Optional, for summaries |
| `ggml-org/Qwen3.5-4B-GGUF` (Qwen3.5-4B, Q4_K_M) | Apache-2.0 | Optional, for summaries |
| `Qwen/Qwen2.5-7B-Instruct-GGUF` (Qwen2.5-7B-Instruct, Q4_K_M) | Apache-2.0 | Optional, for summaries |
| `Vikhrmodels/Vikhr-Qwen-2.5-1.5B-Instruct-GGUF` (Vikhr-Qwen-2.5-1.5B-Instruct, Q4_K_M) | Apache-2.0 | Optional, for summaries. The model file's metadata names the fine-tuning dataset `Vikhrmodels/GrandMaster-PRO-MAX`, whose dataset card declares `apache-2.0` (<https://huggingface.co/datasets/Vikhrmodels/GrandMaster-PRO-MAX>) |

## Project assets

The Scribby icon (`assets/icon`) and the UI translations (`gui_pyside/translations`)
are the author's own work, released under the same licence as the code
(GPL-3.0-or-later). The translations were machine-written and have not been
reviewed by native speakers.
