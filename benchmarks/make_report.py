"""Writes the numbers of results.json into docs/benchmarks.md and draws its charts.

    python benchmarks/make_report.py

In the page only the text between "<!-- generated:NAME -->" and
"<!-- /generated -->" is replaced; the rest is edited by hand.
"""
import json
import re
from html import escape
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RESULTS = REPO / "benchmarks" / "results.json"
PAGE = REPO / "docs" / "benchmarks.md"
IMAGES = REPO / "docs" / "images"

NAMES = {"large-v3": "Whisper large-v3", "large-v3-turbo": "Whisper large-v3-turbo", "small": "Whisper small",
         "parakeet-v3": "Parakeet v3", "gigaam-v4": "GigaAM v4"}
LANGUAGES = {"en": "English", "ru": "Russian", "de": "German", "es": "Spanish", "fr": "French",
             "pt": "Portuguese", "ar": "Arabic", "hi": "Hindi", "zh": "Chinese"}
# The one precision per device that the charts and the first table show
MAIN = {("cuda", "float16"), ("cuda", "fp16"), ("cuda", "fp32"), ("cpu", "int8"), ("cpu", "fp16")}
DEVICES = {"cuda": "GPU", "cpu": "CPU"}
NOT_MEASURED = "–"

COLORS = ("#257de0", "#f47230")
SURFACE, INK, MUTED, GRID, AXIS = "#ffffff", "#191919", "#666666", "#e7e7e7", "#c2c2c2"
WIDTH, LEFT, RIGHT, BAR = 760, 190, 90, 14


def table(header, rows, text_columns=1):
    align = ["---"] * text_columns + ["---:"] * (len(header) - text_columns)
    return "\n".join("| " + " | ".join(map(str, row)) + " |" for row in [header, align, *rows])


def gb(mb):
    return NOT_MEASURED if mb is None else f"{mb / 1024:.1f}"


def bar_chart(title, subtitle, groups, series, digits, ticks=()):
    """Horizontal bars. groups: [(label, [value or None, or (value, low, high)])], one value per series."""
    top = 92 if len(series) > 1 else 68
    pitch = len(series) * (BAR + 2) + 16
    height = top + pitch * len(groups) + (24 if ticks else 8)
    bars = [[value if isinstance(value, tuple) else (value, value, value) for value in values]
            for _, values in groups]
    largest = max(high for row in bars for _, _, high in row if high is not None)
    scale = (WIDTH - LEFT - RIGHT) / max(largest, *ticks, 0)

    def text(x, y, content, size=13, color=INK, extra=""):
        return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}"{extra}>{escape(content)}</text>'

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" '
           f'height="{height}" role="img" aria-label="{escape(title)}" '
           'font-family="system-ui, -apple-system, \'Segoe UI\', sans-serif">',
           f'<rect width="{WIDTH}" height="{height}" rx="8" fill="{SURFACE}"/>',
           text(20, 30, title, 17, extra=' font-weight="600"'), text(20, 51, subtitle, 13, MUTED)]
    if len(series) > 1:
        for k, name in enumerate(series):
            x = 20 + 190 * k
            out += [f'<rect x="{x}" y="65" width="12" height="12" rx="3" fill="{COLORS[k]}"/>',
                    text(x + 18, 75.5, name, 13, MUTED)]
    bottom = top + pitch * len(groups)
    for tick in ticks:
        x = LEFT + tick * scale
        out += [f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{bottom}" stroke="{GRID}"/>',
                text(x, bottom + 16, str(tick), 12, MUTED, ' text-anchor="middle"')]
    for g, ((label, _), row) in enumerate(zip(groups, bars)):
        y = top + pitch * g + 8
        out.append(text(LEFT - 12, y + (pitch - 16) / 2 + 3.5, label, extra=' text-anchor="end"'))
        for k, (value, low, high) in enumerate(row):
            y0 = y + k * (BAR + 2)
            if value is None:
                out.append(text(LEFT + 8, y0 + 11.5, "not measured", 12, MUTED))
                continue
            end = LEFT + value * scale
            out.append(f'<path d="M{LEFT} {y0}H{end - 4:.1f}a4 4 0 0 1 4 4v{BAR - 8}a4 4 0 0 1 -4 4H{LEFT}z" '
                       f'fill="{COLORS[k]}"/>')
            if high > low:
                x1, x2, middle = LEFT + low * scale, LEFT + high * scale, y0 + BAR / 2
                out.append(f'<path d="M{x1:.1f} {middle}H{x2:.1f}M{x1:.1f} {middle - 3}v6M{x2:.1f} {middle - 3}v6" '
                           f'stroke="{INK}" stroke-width="1.5" fill="none"/>')
            label, x = f"{value:.{digits}f}", LEFT + high * scale + 8
            out += [f'<rect x="{x - 2:.1f}" y="{y0}" width="{8 * len(label) + 4}" height="{BAR}" fill="{SURFACE}"/>',
                    text(x, y0 + 11.5, label)]  # the rectangle hides a gridline behind the number
    out += [f'<line x1="{LEFT}" y1="{top}" x2="{LEFT}" y2="{bottom}" stroke="{AXIS}"/>', "</svg>"]
    return "\n".join(out) + "\n"


def report(results):
    """Returns ({block name: Markdown}, {file name: SVG})."""
    speech = {(r["model"], r["device"], r["precision"], r["language"]): r for r in results["speech"]}
    speed = {(r["model"], r["device"], r["precision"]): r for r in results["speed_summary"]}
    speakers = {r["model"]: r for r in results["speakers"]}
    configurations = sorted(speed, key=lambda c: (list(NAMES).index(c[0]), c[1] == "cpu", c[2]))
    main = {(model, device): (model, device, precision) for model, device, precision in configurations
            if (device, precision) in MAIN}

    def seconds(configuration):
        return speed[configuration]["recognition_s_per_min_ru_en"]

    def memory(configuration, languages=("ru", "en")):
        # Over ru and en, like the speed: the peak depends on the language and
        # not every model was run on all of them.
        values = [r["peak_vram_above_idle_mb"] for key, r in speech.items()
                  if key[:3] == configuration and key[3] in languages]
        return None if None in values else max(values)

    def memory_with_speakers(model):
        meetings = speakers.get(model, {"meetings": []})["meetings"]
        return max((m["peak_vram_above_idle_mb"] for m in meetings), default=None)

    def error(configuration, language):
        row = speech.get((*configuration, language))
        return f"{row['error_rate']:.1f}" if row else NOT_MEASURED

    blocks, images = {}, {}
    environment = results["environment"]["speech"]
    blocks["machine"] = (
        f"Measured on {environment['date']} on a laptop with an {environment['gpu']} "
        f"({environment['gpu_memory_mb'] / 1024:.0f} GB), an {environment['cpu']} "
        f"({environment['cpu_cores']} cores), {environment['ram_gb']:.0f} GB of RAM and "
        f"{environment['os'].split(' (')[0]}.")
    blocks["summary"] = table(
        ["Model", "GPU, s/min", "CPU, s/min", "GPU memory, GB", "With speaker labels, GB",
         "Errors ru, %", "Errors en, %"],
        [[NAMES[m], f"{seconds(main[m, 'cuda']):.1f}", f"{seconds(main[m, 'cpu']):.1f}",
          gb(memory(main[m, "cuda"])), gb(memory_with_speakers(m)),
          error(main[m, "cuda"], "ru"), error(main[m, "cuda"], "en")] for m in NAMES])
    blocks["settings"] = table(
        ["Model", "Device", "Precision", "Recognition, s/min", "Model load, s", "GPU memory, GB", "RAM, GB",
         "CPU cores busy"],
        [[NAMES[c[0]], DEVICES[c[1]], f"`{c[2]}`", f"{seconds(c):.1f}", f"{speed[c]['load_s']:.1f}",
          gb(memory(c)), gb(speed[c]["peak_ram_mb"]), f"{speed[c]['cpu_cores_busy']:.0f}"]
         for c in configurations], text_columns=3)
    blocks["errors"] = table(
        ["Model", "Device", "Precision", *LANGUAGES],
        [[NAMES[c[0]], DEVICES[c[1]], f"`{c[2]}`", *(error(c, language) for language in LANGUAGES)]
         for c in configurations], text_columns=3)
    minutes = sum(m["audio_min"] for m in results["datasets"]["ami"]["meetings"].values())
    ranked = [m for m in NAMES if m in speakers]
    blocks["speakers"] = table(
        ["Model", "Wrong speaker, %", "Per meeting, %", "Words compared", "Recognition, s/min",
         "Whole run, s/min"],
        [[NAMES[m], f"{speakers[m]['wrong_speaker_rate']:.1f}",
          "{:.1f} to {:.1f}".format(*(f(x["wrong_speaker_rate"] for x in speakers[m]["meetings"])
                                      for f in (min, max))),
          f"{100 * speakers[m]['compared_words'] / speakers[m]['reference_words']:.0f}%",
          f"{speakers[m]['recognition_s_per_min']:.2f}",
          f"{sum(x['total_s'] for x in speakers[m]['meetings']) / minutes:.1f}"] for m in ranked])
    fleurs = results["datasets"]["fleurs"]["languages"]
    units = {r["language"]: f"{r['reference_units']} {'words' if r['metric'] == 'WER' else 'characters'}"
             for r in results["speech"]}
    blocks["fleurs"] = table(
        ["Code", "Language", "FLEURS folder", "Clips", "Speech, min", "Compared text"],
        [[f"`{code}`", name, f"`{fleurs[code]['config']}`", fleurs[code]["clips"],
          f"{fleurs[code]['speech_min']:.1f}", units[code]] for code, name in LANGUAGES.items()], text_columns=3)
    blocks["ami"] = ", ".join(f"{name} ({m['audio_min']:.0f} min)" for name, m in
                              results["datasets"]["ami"]["meetings"].items()) + "."

    images["bench-speed.svg"] = bar_chart(
        "Recognition time, GPU and CPU",
        "Seconds per minute of audio, Russian and English. Shorter is faster.",
        [(NAMES[m], [seconds(main[m, d]) for d in DEVICES]) for m in NAMES], ["GPU", "CPU"], 1)
    images["bench-memory.svg"] = bar_chart(
        "Peak GPU memory", "GB above idle, Whisper at float16.",
        [(NAMES[m], [mb if mb is None else mb / 1024 for mb in (memory(main[m, "cuda"]), memory_with_speakers(m))])
         for m in NAMES], ["Recognition only", "With speaker labels"], 1)
    images["bench-errors.svg"] = bar_chart(
        "Wrong words on the GPU",
        "Percent. The thin line is the 95% interval; where intervals overlap, do not rank models.",
        [(NAMES[m], [(r["error_rate"], *r["ci95"]) for r in
                     (speech[(*main[m, "cuda"], language)] for language in ("ru", "en"))]) for m in NAMES],
        ["Russian", "English"], 1, ticks=(0, 5, 10, 15))
    images["bench-speakers.svg"] = bar_chart(
        "Words given to the wrong speaker", "Percent of compared words, four English meetings, GPU.",
        [(NAMES[m], [speakers[m]["wrong_speaker_rate"]]) for m in ranked], ["Wrong speaker"], 1)
    return blocks, images


def fill(page, blocks):
    """The page with every generated block replaced."""
    names = re.findall(r"<!-- generated:(\w+) -->", page)
    if sorted(names) != sorted(blocks):
        raise ValueError(f"the page has the blocks {sorted(names)}, expected {sorted(blocks)}")
    return re.sub(r"(<!-- generated:(\w+) -->\n).*?(<!-- /generated -->)",
                  lambda match: f"{match[1]}\n{blocks[match[2]]}\n\n{match[3]}", page, flags=re.DOTALL)


def files():
    """{path: text} of everything this script writes."""
    blocks, images = report(json.loads(RESULTS.read_text(encoding="utf-8")))
    return {PAGE: fill(PAGE.read_text(encoding="utf-8"), blocks),
            **{IMAGES / name: svg for name, svg in images.items()}}


if __name__ == "__main__":
    for path, content in files().items():
        changed = not path.exists() or path.read_text(encoding="utf-8") != content
        if changed:
            path.write_text(content, encoding="utf-8", newline="\n")
        print(f"{'wrote' if changed else 'unchanged'} {path.relative_to(REPO)}")
