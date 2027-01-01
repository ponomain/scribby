"""Downloads the FLEURS clips the benchmarks use: the first 3 minutes of the
test split per language, about 10 MB each.

    python benchmarks/fetch_fleurs.py --out DIR

results.json holds the SHA-256 of the clips it was measured on (clips_sha256).
"""
import argparse
import io
import tarfile
import urllib.request
from pathlib import Path

import soundfile

from run import FLEURS

BASE = "https://huggingface.co/datasets/google/fleurs/resolve/main/data"
TARGET_S = 180


def fetch(language, out):
    (out / "audio").mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(f"{BASE}/{language}/test.tsv", timeout=120) as response:
        table = [line.split("\t") for line in response.read().decode("utf-8").splitlines()]
    texts = {fields[1]: fields[2] for fields in table if len(fields) > 2}
    seconds, rows = 0.0, []
    with urllib.request.urlopen(f"{BASE}/{language}/audio/test.tar.gz", timeout=120) as response, \
            tarfile.open(fileobj=response, mode="r|gz") as archive:
        for member in archive:
            name = Path(member.name).name  # only the base name: a member can't leave the folder
            if not (member.isfile() and name.endswith(".wav") and name in texts):
                continue
            data = archive.extractfile(member).read()
            (out / "audio" / name).write_bytes(data)
            length = soundfile.info(io.BytesIO(data)).duration
            seconds += length
            rows.append(f"{name}\t{length:.2f}\t{texts[name]}")
            if seconds >= TARGET_S:
                break
    (out / "clips.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"{language}: {len(rows)} clips, {seconds:.0f} s", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--languages", nargs="+", choices=FLEURS.values(), default=list(FLEURS.values()),
                        help="only these languages")
    args = parser.parse_args()
    for config, language in FLEURS.items():
        if language in args.languages:
            fetch(config, args.out / config)
