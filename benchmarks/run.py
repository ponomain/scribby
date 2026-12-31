"""Runs Scribby on the benchmark recordings and stores the raw measurements.

Each measurement is one start of transcribe_with_speakers.py, the program the
GUI starts, with its default beam size and VAD. Times come from the program's
own output lines:
  load         "Loading speech recognition model" to "Recognizing speech"
  recognition  "Recognizing speech" to the last "[PROGRESS]transcribe" line
Finished measurements are skipped, so an interrupted run can be continued and
languages can be added later. Every measurement names the environment it was
made in, a file in the environments folder.
score.py turns the work folder into results.json.

    python benchmarks/run.py speech   --fleurs DIR --work DIR
    python benchmarks/run.py speakers --ami-audio DIR --ami-words DIR --work DIR

The work folder gets transcripts, so keep it outside the repository.
--fleurs is a folder made by fetch_fleurs.py. --ami-audio holds
<meeting>.Mix-Headset.wav, --ami-words is the words folder of AMI's manual
annotations 1.7. The models must be downloaded already: runs are offline.
"""
import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import threading
import time
from datetime import date
from pathlib import Path

import numpy as np
import psutil
import soundfile

REPO = Path(__file__).resolve().parent.parent
ENGINE = REPO / "transcribe_with_speakers.py"
SAMPLE_RATE = 16000
# The clips are unrelated sentences by different people, up to 45 dB apart in
# level. The program cuts at pauses of 2 s, so each clip is heard on its own.
CLIP_GAP_S = 3.0
CLIP_LEVEL_DB = -25.0

# FLEURS folder -> Scribby's --language
FLEURS = {"en_us": "en", "es_419": "es", "fr_fr": "fr", "pt_br": "pt", "de_de": "de",
          "ru_ru": "ru", "ar_eg": "ar", "hi_in": "hi", "cmn_hans_cn": "zh", "bn_in": "bn",
          "id_id": "id", "ur_pk": "ur", "ja_jp": "ja"}
MEETINGS = ("ES2004a", "ES2004b", "IS1009a", "TS3003a")
_ALL = tuple(FLEURS.values())
_PARAKEET = ("en", "es", "fr", "pt", "de", "ru")
# (model, device, precision, languages). The program picks the precision of
# GigaAM and Parakeet itself, it is written here only for the results.
SPEECH = [
    *((model, "cuda", precision, _ALL) for model in ("large-v3", "large-v3-turbo", "small")
      for precision in ("float16", "int8_float16")),
    ("parakeet-v3", "cuda", "fp16", _PARAKEET),
    ("gigaam-v4", "cuda", "fp32", ("ru", "en")),
    ("gigaam-v4", "cpu", "int8", ("ru", "en")),
    ("parakeet-v3", "cpu", "fp16", _PARAKEET),
    *((model, "cpu", "int8", _ALL) for model in ("small", "large-v3-turbo", "large-v3")),
]
SPEAKERS = [("large-v3", "cuda", "float16"), ("large-v3-turbo", "cuda", "float16"),
            ("parakeet-v3", "cuda", "fp16"), ("gigaam-v4", "cuda", "fp32")]
ONNX_MODELS = ("gigaam-v4", "parakeet-v3")
PACKAGES = ("faster-whisper", "ctranslate2", "onnx-asr", "onnxruntime-gpu", "torch", "pyannote.audio")


class GpuMemory:
    """Memory in use on the whole GPU every 100 ms: Windows reports none per process."""

    def __init__(self):
        self.samples = []
        self._process = subprocess.Popen(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits", "--loop-ms=100"],
            stdout=subprocess.PIPE, text=True)
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for line in self._process.stdout:
            self.samples.append((time.perf_counter(), int(line)))

    def since(self, start):
        return [mb for moment, mb in self.samples if moment >= start]

    def close(self):
        self._process.terminate()


class ProcessTree:
    """Peak memory and CPU time of a process and its children: python.exe in a
    Windows venv only starts the real interpreter."""

    def __init__(self, pid):
        self._root = psutil.Process(pid)
        self._peaks, self._cpu = {}, {}
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._poll, daemon=True)
        self._thread.start()

    def _poll(self):
        while not self._stop.wait(0.25):
            self.sample()

    def sample(self):
        try:
            for process in [self._root, *self._root.children(recursive=True)]:
                memory = process.memory_info()
                now = getattr(memory, "peak_wset", memory.rss)
                self._peaks[process.pid] = max(now, self._peaks.get(process.pid, 0))
                self._cpu[process.pid] = sum(process.cpu_times()[:2])
        except psutil.Error:
            pass  # the process has just ended

    def cpu_seconds(self):
        self.sample()
        return sum(self._cpu.values())

    def peak_mb(self):
        self._stop.set()
        self._thread.join()
        return round(sum(self._peaks.values()) / 2 ** 20)


def measure(audio, model, device, precision, language, output_dir, gpu, speakers=None):
    """One start of the program. Returns the numbers; the transcript is in output_dir."""
    command = [sys.executable, "-u", str(ENGINE), str(audio), "--model", model, "--device", device,
               "--language", language, "--output-dir", str(output_dir)]
    if model not in ONNX_MODELS:
        command += ["--compute-type", precision]
    if speakers:
        command += ["--speakers", str(speakers)]
    time.sleep(3)  # the previous process gives its GPU memory back
    launched = time.perf_counter()
    idle_mb = round(statistics.median(gpu.since(launched - 2))) if device == "cuda" else None

    marks, lines, cpu = {}, [], {}
    process = subprocess.Popen(command, cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
    tree = ProcessTree(process.pid)
    for line in process.stdout:
        now = time.perf_counter()
        lines.append(line)
        if line.startswith("Loading speech recognition model"):
            marks["load"] = now
        elif line.startswith("Recognizing speech"):
            marks["recognition"] = now
            cpu["start"] = tree.cpu_seconds()
        elif line.startswith("[PROGRESS]transcribe|"):
            marks["recognized"] = now
        elif "recognized" in marks and "end" not in cpu:
            cpu["end"] = tree.cpu_seconds()
    code = process.wait()
    log = "".join(lines)
    peak_ram_mb = tree.peak_mb()
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "log.txt").write_text(log, encoding="utf-8")
    used = re.search(r"^Model: .*device: (\w+)", log, re.MULTILINE)
    if code or "recognized" not in marks or not used or used.group(1) != device:
        raise RuntimeError(f"exit code {code}, see {output_dir / 'log.txt'}")
    recognition_s = marks["recognized"] - marks["recognition"]
    return {
        "load_s": round(marks["recognition"] - marks["load"], 2),
        "recognition_s": round(recognition_s, 2),
        "total_s": round(time.perf_counter() - launched, 2),
        "cpu_cores_busy": round((cpu["end"] - cpu["start"]) / recognition_s, 1),
        "idle_vram_mb": idle_mb,
        "peak_vram_above_idle_mb": max(gpu.since(launched)) - idle_mb if device == "cuda" else None,
        "peak_ram_mb": peak_ram_mb,
    }


def _levelled(clip):
    """The clip with its speech at CLIP_LEVEL_DB; frames 40 dB below the loudest are not speech."""
    frame = SAMPLE_RATE * 30 // 1000
    power = (clip[:len(clip) // frame * frame].reshape(-1, frame).astype(np.float64) ** 2).mean(1)
    speech = power[power > power.max() * 1e-4].mean()
    gain = 10 ** (CLIP_LEVEL_DB / 20) / np.sqrt(speech)
    return (clip * min(gain, 0.99 / np.abs(clip).max())).astype(np.float32)


def join_clips(folder, target):
    """Writes one WAV with all clips of a language. Returns its description."""
    parts, names, texts, speech_samples = [], [], [], 0
    digest = hashlib.sha256()
    gap = np.zeros(int(CLIP_GAP_S * SAMPLE_RATE), dtype=np.float32)
    for line in (folder / "clips.tsv").read_text(encoding="utf-8").splitlines():
        name, _seconds, text = line.split("\t")
        path = folder / "audio" / name
        digest.update(path.read_bytes())
        clip, rate = soundfile.read(path, dtype="float32")
        if rate != SAMPLE_RATE or clip.ndim != 1:
            raise ValueError(f"{name}: expected 16 kHz mono")
        parts += [_levelled(clip), gap]
        names.append(name)
        texts.append(text)
        speech_samples += len(clip)
    audio = np.concatenate(parts)
    soundfile.write(target, audio, SAMPLE_RATE, subtype="PCM_16")
    return {"clips": names, "texts": texts, "clips_sha256": digest.hexdigest(),
            "speech_s": speech_samples / SAMPLE_RATE, "audio_s": len(audio) / SAMPLE_RATE}


def _cpu_name():
    if sys.platform == "win32":
        import winreg

        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            return winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    match = re.search(r"model name\s*: (.+)", Path("/proc/cpuinfo").read_text())
    return match.group(1) if match else platform.processor()


def environment():
    def output(*command):
        return subprocess.run(command, cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()

    name, driver, vram_mb = output(
        "nvidia-smi", "--query-gpu=name,driver_version,memory.total",
        "--format=csv,noheader,nounits").splitlines()[0].split(", ")
    battery = psutil.sensors_battery()
    versions = {}
    for package in PACKAGES:
        versions[package] = importlib.metadata.version(package)
    return {
        "date": date.today().isoformat(),
        "gpu": name, "gpu_driver": driver, "gpu_memory_mb": int(vram_mb),
        "cpu": _cpu_name(), "cpu_cores": psutil.cpu_count(logical=False), "cpu_threads": psutil.cpu_count(),
        "ram_gb": round(psutil.virtual_memory().total / 2 ** 30, 1),
        "on_battery": bool(battery) and not battery.power_plugged,
        "os": f"{platform.system()} {platform.release()} ({platform.version()})",
        "python": platform.python_version(), "packages": versions,
        "app_commit": output("git", "rev-parse", "HEAD"),
        "engine_modified": bool(output("git", "status", "--porcelain", "--untracked-files=no", "--", "*.py",
                                       ":!gui_pyside", ":!tests", ":!benchmarks")),
    }


def run_all(jobs, work, repeats, environment_name):
    """jobs: [(name, audio, model, device, precision, language, speakers)]. Every
    job once, then every job again, so slow drift spreads over all of them."""
    gpu = GpuMemory() if any(job[3] == "cuda" for job in jobs) else None
    failed = 0
    for repeat in range(1, repeats + 1):
        for name, audio, model, device, precision, language, speakers in jobs:
            target = work / "runs" / f"{name}_{model}_{device}_{precision}_r{repeat}.json"
            if target.exists():
                continue
            output_dir = work / "transcripts" / target.stem
            shutil.rmtree(output_dir, ignore_errors=True)
            try:
                numbers = measure(audio, model, device, precision, language, output_dir, gpu, speakers)
            except RuntimeError as error:
                failed += 1
                print(f"FAILED {target.stem}: {error}", flush=True)
                continue
            (result,) = output_dir.glob("**/*_result.json")
            record = {"recording": name, "model": model, "device": device, "precision": precision,
                      "language": language, "repeat": repeat, "environment": environment_name, **numbers,
                      "result": str(result.relative_to(work))}
            target.write_text(json.dumps(record, indent=1), encoding="utf-8")
            print(f"{target.stem}: load {numbers['load_s']} s, recognition {numbers['recognition_s']} s, "
                  f"VRAM {numbers['peak_vram_above_idle_mb']} MB, RAM {numbers['peak_ram_mb']} MB", flush=True)
    if gpu:
        gpu.close()
    return failed


def _offline_without_token(work):
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    # The cached models need no token, so the program must not even find one.
    os.environ.pop("HF_TOKEN", None)
    os.environ["HF_TOKEN_PATH"] = str(work / "no-token")


def _keep_awake():
    if sys.platform == "win32":
        import ctypes

        # ES_CONTINUOUS | ES_SYSTEM_REQUIRED, until this process ends
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stage", choices=["speech", "speakers"])
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--fleurs", type=Path)
    parser.add_argument("--ami-audio", type=Path)
    parser.add_argument("--ami-words", type=Path)
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--models", nargs="+", help="only these models")
    parser.add_argument("--devices", nargs="+", help="only cuda or only cpu")
    parser.add_argument("--precisions", nargs="+", help="only these precisions")
    parser.add_argument("--languages", nargs="+", help="only these languages (speech)")
    parser.add_argument("--meetings", nargs="+", default=MEETINGS)
    args = parser.parse_args()
    if args.stage == "speech" and not args.fleurs:
        parser.error("speech needs --fleurs")
    if args.stage == "speakers" and not (args.ami_audio and args.ami_words):
        parser.error("speakers needs --ami-audio and --ami-words")
    work = args.work.resolve()
    if work.is_relative_to(REPO):
        parser.error("--work must be outside the repository: it holds transcripts")
    (work / "runs").mkdir(parents=True, exist_ok=True)
    _offline_without_token(work)
    _keep_awake()
    now = environment()
    environment_name = f"{now['date']}-{now['app_commit'][:7]}"
    (work / "environments").mkdir(exist_ok=True)
    (work / "environments" / f"{environment_name}.json").write_text(json.dumps(now, indent=1), encoding="utf-8")

    def wanted(model, device, precision):
        return ((not args.models or model in args.models) and (not args.devices or device in args.devices)
                and (not args.precisions or precision in args.precisions))

    jobs = []
    if args.stage == "speech":
        (work / "audio").mkdir(exist_ok=True)
        described = work / "fleurs.json"
        recordings = json.loads(described.read_text(encoding="utf-8")) if described.exists() else {}
        for folder, language in FLEURS.items():
            if args.languages and language not in args.languages:
                continue
            description = join_clips(args.fleurs / folder, work / "audio" / f"{language}.wav")
            recordings[language] = {"fleurs_config": folder, **description}
        described.write_text(json.dumps(recordings, ensure_ascii=False), encoding="utf-8")
        for model, device, precision, languages in SPEECH:
            jobs += [(language, work / "audio" / f"{language}.wav", model, device, precision, language, 1)
                     for language in languages if wanted(model, device, precision)
                     and (not args.languages or language in args.languages)]
    else:
        meetings = {}
        for meeting in args.meetings:
            info = soundfile.info(args.ami_audio / f"{meeting}.Mix-Headset.wav")
            words = {path.name.split(".")[1]: str(path.resolve())
                     for path in sorted(args.ami_words.glob(f"{meeting}.*.words.xml"))}
            if not words:
                parser.error(f"no {meeting}.*.words.xml in --ami-words")
            meetings[meeting] = {"audio_s": info.duration, "words": words}
        (work / "ami.json").write_text(json.dumps(meetings), encoding="utf-8")
        jobs = [(meeting, args.ami_audio / f"{meeting}.Mix-Headset.wav", *row, "en", None)
                for row in SPEAKERS if wanted(*row) for meeting in args.meetings]
    return 1 if run_all(jobs, work, args.repeats, environment_name) else 0


if __name__ == "__main__":
    sys.exit(main())
