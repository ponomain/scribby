"""Turns a work folder of run.py into results.json: numbers only, no transcripts.

    python benchmarks/score.py --work DIR [--out benchmarks/results.json]
"""
import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path

import scoring

SPEECH_NUMBERS = ("load_s", "recognition_s", "cpu_cores_busy", "peak_vram_above_idle_mb", "peak_ram_mb")
METHOD = {
    "invocation": "transcribe_with_speakers.py AUDIO --model M --device D --compute-type P --language L "
                  "--output-dir DIR, plus --speakers 1 for speech; a new process for every run; "
                  "HF_HUB_OFFLINE=1. GigaAM and Parakeet get no --compute-type.",
    "settings": "Program defaults: beam size 5, VAD on, language given, no prompt.",
    "recognition_s_per_min": "Seconds from the start of recognition to its end per minute of audio, median "
                             "of the runs. The silence added between FLEURS clips is not counted as audio. Model load, decoding and speaker detection are not included; the "
                             "first GPU computation of the process is.",
    "load_s": "Model load, including the program's file check. The files are usually in the Windows disk cache.",
    "error_rate": "Percent of wrong words (WER) or, for zh, ja and hi, characters (CER): substitutions, deletions "
                  "and insertions over the reference length. Case, punctuation and numbers are left out. "
                  "ci95 is a bootstrap over clips.",
    "peak_vram_above_idle_mb": "Peak memory of the whole GPU, read every 100 ms, minus the median before the "
                               "start. In the speakers rows speaker detection is included.",
    "peak_ram_mb": "Peak working set of the program's process.",
    "wrong_speaker_rate": "Percent of recognized words given to the wrong person, among words also found in the "
                          "manual annotation at the same time. Speaker count is detected automatically. "
                          "One run per meeting.",
}


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _groups(work, recordings, keys):
    groups = defaultdict(list)
    for path in sorted((work / "runs").glob("*.json")):
        run = _read(path)
        if run["recording"] in recordings:
            groups[tuple(run[key] for key in keys)].append(run)
    return groups


def _median(runs, key):
    values = [run[key] for run in runs if run[key] is not None]
    return round(statistics.median(values), 2) if values else None


def speech_rows(work, recordings):
    rows = []
    for (model, device, precision, language), runs in _groups(
            work, recordings, ("model", "device", "precision", "language")).items():
        recording = recordings[language]
        references = [scoring.tokens(language, text) for text in recording["texts"]]
        sizes = [len(clip) for clip in references]
        counted = {}  # repeats usually give the same text
        for run in runs:
            text = " ".join(entry["text"] for entry in _read(work / run["result"]))
            if text not in counted:
                counted[text] = scoring.errors_per_clip(references, scoring.tokens(language, text))
            run["clips"] = counted[text]
        errors = [statistics.mean(sum(run["clips"][k]) for run in runs) for k in range(len(sizes))]
        kinds = [statistics.mean(sum(clip[kind] for clip in run["clips"]) for run in runs) for kind in range(3)]
        rows.append({
            "model": model, "device": device, "precision": precision, "language": language,
            "metric": "CER" if language in scoring.CHAR_LANGUAGES else "WER",
            "error_rate": round(100 * sum(errors) / sum(sizes), 1),
            "ci95": scoring.bootstrap_interval(errors, sizes),
            "substitutions": kinds[0], "deletions": kinds[1], "insertions": kinds[2],
            "reference_units": sum(sizes),
            "recognition_s_per_min": round(_median(runs, "recognition_s") / recording["speech_s"] * 60, 2),
            **{key: _median(runs, key) for key in SPEECH_NUMBERS if key != "recognition_s"},
            "recognition_s_runs": [run["recognition_s"] for run in runs],
            "same_text_in_all_runs": len(counted) == 1,
            "environments": sorted({run["environment"] for run in runs}),
        })
    return rows


def speed_summary(rows, recordings):
    """Speed over all languages of a model, and over ru and en, which every model has."""
    groups = defaultdict(list)
    for row in rows:
        groups[row["model"], row["device"], row["precision"]].append(row)

    def pooled(chosen):
        minutes = [recordings[row["language"]]["speech_s"] / 60 for row in chosen]
        return round(sum(row["recognition_s_per_min"] * m for row, m in zip(chosen, minutes)) / sum(minutes), 2)

    summary = []
    for (model, device, precision), chosen in groups.items():
        common = [row for row in chosen if row["language"] in ("ru", "en")]
        summary.append({
            "model": model, "device": device, "precision": precision,
            "languages": [row["language"] for row in chosen],
            "recognition_s_per_min": pooled(chosen),
            "recognition_s_per_min_ru_en": pooled(common) if len(common) == 2 else None,
            "load_s": _median(chosen, "load_s"),
            "cpu_cores_busy": _median(chosen, "cpu_cores_busy"),
            "peak_vram_above_idle_mb": max((row["peak_vram_above_idle_mb"] or 0) for row in chosen) or None,
            "peak_ram_mb": max(row["peak_ram_mb"] for row in chosen),
        })
    return summary


def speaker_rows(work, meetings):
    references = {name: scoring.ami_reference(meeting["words"]) for name, meeting in meetings.items()}
    rows = []
    for (model, device, precision), runs in _groups(
            work, meetings, ("model", "device", "precision")).items():
        by_meeting, seconds, minutes = [], 0, 0
        for name in meetings:
            repeats = [run for run in runs if run["recording"] == name]
            if not repeats:
                continue
            counts = scoring.wrong_speakers(
                scoring.result_words(_read(work / repeats[0]["result"])), references[name])
            recognition_s = _median(repeats, "recognition_s")
            seconds += recognition_s
            minutes += meetings[name]["audio_s"] / 60
            by_meeting.append({
                "meeting": name, **counts,
                "wrong_speaker_rate": round(100 * counts["wrong_words"] / counts["compared_words"], 1),
                "recognition_s_per_min": round(recognition_s / meetings[name]["audio_s"] * 60, 2),
                "total_s": _median(repeats, "total_s"),
                "peak_vram_above_idle_mb": _median(repeats, "peak_vram_above_idle_mb")})
        compared = sum(row["compared_words"] for row in by_meeting)
        rows.append({
            "model": model, "device": device, "precision": precision,
            "wrong_speaker_rate": round(100 * sum(row["wrong_words"] for row in by_meeting) / compared, 1),
            "compared_words": compared,
            "reference_words": sum(row["reference_words"] for row in by_meeting),
            "recognition_s_per_min": round(seconds / minutes, 2),
            "environments": sorted({run["environment"] for run in runs}),
            "meetings": by_meeting})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path(__file__).with_name("results.json"))
    args = parser.parse_args()
    results = {"method": METHOD, "environments": {}, "datasets": {}}
    if (args.work / "fleurs.json").exists():
        recordings = _read(args.work / "fleurs.json")
        results["datasets"]["fleurs"] = {
            "name": "google/fleurs, test split: read-aloud sentences",
            "preparation": "The first clips of the archive up to 3 minutes per language, brought to the same "
                           "speech level (-25 dBFS) and joined with 3 s of silence. Without the levelling "
                           "Whisper skips quiet clips that follow loud ones.",
            "languages": {language: {
                "config": recording["fleurs_config"], "clips": len(recording["clips"]),
                "speech_min": round(recording["speech_s"] / 60, 2), "audio_min": round(recording["audio_s"] / 60, 2),
                "clips_sha256": recording["clips_sha256"], "files": recording["clips"],
            } for language, recording in recordings.items()}}
        rows = speech_rows(args.work, recordings)
        results["speed_summary"] = speed_summary(rows, recordings)
        results["speech"] = rows
    if (args.work / "ami.json").exists():
        meetings = _read(args.work / "ami.json")
        results["datasets"]["ami"] = {
            "name": "AMI Meeting Corpus: English meetings of four people, headset microphones mixed into one track",
            "reference": "Manual annotations 1.7, words with times and speakers",
            "meetings": {name: {"audio_min": round(meeting["audio_s"] / 60, 1), "speakers": len(meeting["words"])}
                         for name, meeting in meetings.items()}}
        results["speakers"] = speaker_rows(args.work, meetings)
    used = {name for row in [*results.get("speech", []), *results.get("speakers", [])] for name in row["environments"]}
    results["environments"] = {name: _read(args.work / "environments" / f"{name}.json") for name in sorted(used)}
    args.out.write_text(json.dumps(results, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
