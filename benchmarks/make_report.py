"""Writes the numbers of results.json into docs/benchmarks.md and draws its charts.

    python benchmarks/make_report.py
    python benchmarks/make_report.py --site DIR

With --site it does the same for benchmarks.html and ru/benchmarks.html in the
website folder DIR instead. In a page only the text between
"<!-- generated:NAME -->" and "<!-- /generated -->" is replaced; the rest is
edited by hand.
"""
import argparse
import json
import re
from datetime import date
from html import escape, unescape
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RESULTS = REPO / "benchmarks" / "results.json"
PAGE = REPO / "docs" / "benchmarks.md"
IMAGES = REPO / "docs" / "images"

NAMES = {"large-v3": "Whisper large-v3", "large-v3-turbo": "Whisper large-v3-turbo", "small": "Whisper small",
         "parakeet-v3": "Parakeet v3", "gigaam-v4": "GigaAM v4"}
LANGUAGES = {"en": "English", "ru": "Russian", "de": "German", "es": "Spanish", "fr": "French",
             "pt": "Portuguese", "id": "Indonesian", "ar": "Arabic", "bn": "Bengali", "ur": "Urdu",
             "hi": "Hindi", "ja": "Japanese", "zh": "Chinese"}
# The one precision per device that the charts and the first table show
MAIN = {("cuda", "float16"), ("cuda", "fp16"), ("cuda", "fp32"), ("cpu", "int8"), ("cpu", "fp16")}
DEVICES = {"cuda": "GPU", "cpu": "CPU"}
NOT_MEASURED = "–"

# The app's dark theme (gui_pyside/theme.py); the series colors are darker
# variants that stay apart for color-blind readers on this surface.
COLORS = ("#2e8bd6", "#bd8200")
SURFACE, INK, MUTED, EMPTY, AXIS = "#212126", "#f3f3f3", "#a4a4ac", "#2a2a30", "#3f3f46"
BORDER = "#35353b"
# (up to this percentage, cell color, text color)
HEAT = [(5, "#1d3a55", INK), (10, "#1c5079", INK), (20, "#1a6aa8", INK), (40, "#4cc2ff", "#0e0e11"),
        (float("inf"), "#b8e6ff", "#0e0e11")]
WIDTH, LEFT, RIGHT, BAR = 760, 190, 90, 14

SITE_BLOCKS = ("machine", "summary", "errors")
RUSSIAN = {
    "English": "Английский", "Russian": "Русский", "German": "Немецкий", "Spanish": "Испанский",
    "French": "Французский", "Portuguese": "Португальский", "Indonesian": "Индонезийский", "Arabic": "Арабский",
    "Bengali": "Бенгальский", "Urdu": "Урду", "Hindi": "Хинди", "Japanese": "Японский", "Chinese": "Китайский",
    "GPU": "Видеокарта", "CPU": "Процессор", "Model": "Модель", "Device": "Устройство", "Precision": "Точность",
    "GPU, s/min": "Видеокарта, с/мин", "CPU, s/min": "Процессор, с/мин", "GPU memory, GB": "Видеопамять, ГБ",
    "With speaker labels, GB": "С метками говорящих, ГБ", "Errors ru, %": "Ошибки, русский, %",
    "Errors en, %": "Ошибки, английский, %",
    "Recognition time, GPU and CPU": "Время распознавания на видеокарте и на процессоре",
    "Seconds per minute of audio, Russian and English. Shorter is faster.":
        "Секунды на минуту записи, русский и английский. Чем короче, тем быстрее.",
    "Peak GPU memory": "Пиковый расход видеопамяти",
    "GB above idle, Whisper at float16.": "ГБ сверх занятого до запуска, Whisper с точностью float16.",
    "Recognition only": "Только распознавание", "With speaker labels": "С метками говорящих",
    "not measured": "не измеряли",
    "Recognition errors on the GPU, 13 languages": "Ошибки распознавания на видеокарте, 13 языков",
    "Percent, Whisper at float16. Small numbers: 95% interval. Where intervals overlap, do not rank models.":
        "Проценты, Whisper с float16. Мелко: 95% интервал. Если интервалы пересекаются, модели не сравнивайте.",
    "Wrong words": "Ошибки в словах",
    "Wrong characters: not comparable with wrong words": "Ошибки в символах: с ошибками в словах не сравнивать",
    "Words given to the wrong speaker": "Слова, приписанные не тому говорящему",
    "Percent of compared words, four English meetings, GPU.":
        "Процент от сравнённых слов, четыре встречи на английском, видеокарта."}
RUSSIAN_MACHINE = ("Измерено {dates} на ноутбуке: видеокарта {gpu} ({gpu_gb:.0f} ГБ), процессор {cpu} "
                   "(ядер: {cores}), {ram_gb:.0f} ГБ оперативной памяти, {os}.")


def russian(phrase):
    """The Russian text of a chart label or table cell; model names stay as they are."""
    phrase = RUSSIAN.get(phrase, phrase)
    phrase = re.sub(r"([\d.]+) to ([\d.]+)", r"\1–\2", phrase)
    phrase = re.sub(r"^over (\d+%)$", r"больше \1", phrase)
    return re.sub(r"(?<=\d)\.(?=\d)", ",", phrase)


def russian_svg(content):
    return re.sub(r'(?<=aria-label=")[^"]+|(?<=>)[^<>]+(?=</text>)',
                  lambda match: escape(russian(unescape(match[0]))), content)


def table(header, rows, text_columns=1):
    align = ["---"] * text_columns + ["---:"] * (len(header) - text_columns)
    return "\n".join("| " + " | ".join(map(str, row)) + " |" for row in [header, align, *rows])


def html_table(header, rows, text_columns=1, translate=str):
    def line(row, tag):
        cells = [re.sub("`(.+)`", r"<code>\1</code>", escape(translate(str(cell)))) for cell in row]
        return "<tr>" + "".join(f"<{tag}>{cell}</{tag}>" if k < text_columns else f'<{tag} class="number">{cell}</{tag}>'
                                for k, cell in enumerate(cells)) + "</tr>"

    return "\n".join(["<table>", f"<thead>{line(header, 'th')}</thead>", "<tbody>",
                      *(line(row, "td") for row in rows), "</tbody>", "</table>"])


def gb(mb):
    return NOT_MEASURED if mb is None else f"{mb / 1024:.1f}"


def text(x, y, content, size=13, color=INK, extra=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}"{extra}>{escape(content)}</text>'


def svg(title, subtitle, height, body):
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" width="{WIDTH}" '
        f'height="{height}" role="img" aria-label="{escape(title)}" '
        'font-family="system-ui, -apple-system, \'Segoe UI\', sans-serif">',
        f'<rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{height - 1}" rx="8" fill="{SURFACE}" '
        f'stroke="{BORDER}"/>',
        text(20, 30, title, 17, extra=' font-weight="600"'), text(20, 51, subtitle, 13, MUTED),
        *body, "</svg>"]) + "\n"


def bar_chart(title, subtitle, groups, series):
    """Horizontal bars. groups: [(label, [value or None])], one value per series."""
    top = 92 if len(series) > 1 else 68
    pitch = len(series) * (BAR + 2) + 16
    scale = (WIDTH - LEFT - RIGHT) / max(v for _, values in groups for v in values if v is not None)
    out = []
    if len(series) > 1:
        for k, name in enumerate(series):
            x = 20 + 190 * k
            out += [f'<rect x="{x}" y="65" width="12" height="12" rx="3" fill="{COLORS[k]}"/>',
                    text(x + 18, 75.5, name, 13, MUTED)]
    for g, (label, values) in enumerate(groups):
        y = top + pitch * g + 8
        out.append(text(LEFT - 12, y + (pitch - 16) / 2 + 3.5, label, extra=' text-anchor="end"'))
        for k, value in enumerate(values):
            y0 = y + k * (BAR + 2)
            if value is None:
                out.append(text(LEFT + 8, y0 + 11.5, "not measured", 12, MUTED))
                continue
            end = LEFT + value * scale
            out += [f'<path d="M{LEFT} {y0}H{end - 4:.1f}a4 4 0 0 1 4 4v{BAR - 8}a4 4 0 0 1 -4 4H{LEFT}z" '
                    f'fill="{COLORS[k]}"/>', text(end + 8, y0 + 11.5, f"{value:.1f}")]
    bottom = top + pitch * len(groups)
    out.append(f'<line x1="{LEFT}" y1="{top}" x2="{LEFT}" y2="{bottom}" stroke="{AXIS}"/>')
    return svg(title, subtitle, bottom + 8, out)


def heat_table(title, subtitle, columns, sections):
    """A colored table of percentages. columns: [(line, line)], sections:
    [(heading, [(label, [(value, (low, high)) or None])])], one value per column."""
    left, row_height = 116, 38
    width = (WIDTH - 20 - left) / len(columns)
    out, low = [], 0
    for k, (high, color, _) in enumerate(HEAT):
        name = f"{low} to {high}%" if high < float("inf") else f"over {low}%"
        out += [f'<rect x="{20 + 110 * k}" y="65" width="12" height="12" rx="3" fill="{color}"/>',
                text(38 + 110 * k, 75.5, name, 13, MUTED)]
        low = high
    for k, lines in enumerate(columns):
        out += [text(left + width * (k + 0.5), 104 + 16 * i, line, extra=' text-anchor="middle"')
                for i, line in enumerate(lines)]
    y = 128
    for heading, rows in sections:
        out.append(text(20, y + 16, heading, 13, extra=' font-weight="600"'))
        y += 26
        for label, cells in rows:
            out.append(text(20, y + 23, label))
            for k, cell in enumerate(cells):
                x, middle = left + width * k, left + width * (k + 0.5)
                # value <= high of a step, so 5.0 has the color of "0 to 5%"
                _, color, ink = (next(step for step in HEAT if cell[0] <= step[0]) if cell
                                 else (None, EMPTY, MUTED))
                out.append(f'<rect x="{x + 1:.1f}" y="{y + 1}" width="{width - 2:.1f}" height="{row_height - 2}" '
                           f'rx="3" fill="{color}"/>')
                centered = ' text-anchor="middle"'
                if cell:
                    value, (interval_low, interval_high) = cell
                    out += [text(middle, y + 17, f"{value:.1f}", 14, ink, centered + ' font-weight="600"'),
                            text(middle, y + 31, f"{interval_low:.1f} to {interval_high:.1f}", 11, ink, centered)]
                else:
                    out.append(text(middle, y + 23, "not measured", 12, ink, centered))
            y += row_height
        y += 10
    return svg(title, subtitle, y + 2, out)


def machine(results, sentence="Measured on {dates} on a laptop with an {gpu} ({gpu_gb:.0f} GB), an {cpu} "
                              "({cores} cores), {ram_gb:.0f} GB of RAM and {os}.",
            conjunction=" and ", date_format="%Y-%m-%d"):
    environments = list(results["environments"].values())
    environment = environments[0]
    if any(other[key] != environment[key] for other in environments for key in ("gpu", "cpu", "ram_gb", "os")):
        raise ValueError("the page describes one machine, the results come from several")
    days = sorted({date.fromisoformat(e["date"]) for e in environments})
    return sentence.format(
        dates=conjunction.join(day.strftime(date_format) for day in days), gpu=environment["gpu"],
        gpu_gb=environment["gpu_memory_mb"] / 1024, cpu=environment["cpu"], cores=environment["cpu_cores"],
        ram_gb=environment["ram_gb"], os=environment["os"].split(" (")[0])


def report(results, table=table):
    """Returns ({block name: text}, {file name: SVG}); table renders the tables."""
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
    blocks["machine"] = machine(results)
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
        [(NAMES[m], [seconds(main[m, d]) for d in DEVICES]) for m in NAMES], ["GPU", "CPU"])
    images["bench-memory.svg"] = bar_chart(
        "Peak GPU memory", "GB above idle, Whisper at float16.",
        [(NAMES[m], [mb if mb is None else mb / 1024 for mb in (memory(main[m, "cuda"]), memory_with_speakers(m))])
         for m in NAMES], ["Recognition only", "With speaker labels"])
    metrics = {r["language"]: r["metric"] for r in results["speech"]}

    def error_cells(language):
        rows = [speech.get((*main[m, "cuda"], language)) for m in NAMES]
        return [row and (row["error_rate"], row["ci95"]) for row in rows]

    images["bench-errors.svg"] = heat_table(
        f"Recognition errors on the GPU, {len(LANGUAGES)} languages",
        "Percent, Whisper at float16. Small numbers: 95% interval. Where intervals overlap, do not rank models.",
        [NAMES[m].split(" ") for m in NAMES],
        [(heading, [(name, error_cells(code)) for code, name in LANGUAGES.items() if metrics[code] == metric])
         for heading, metric in (("Wrong words", "WER"), ("Wrong characters: not comparable with wrong words", "CER"))])
    images["bench-speakers.svg"] = bar_chart(
        "Words given to the wrong speaker", "Percent of compared words, four English meetings, GPU.",
        [(NAMES[m], [speakers[m]["wrong_speaker_rate"]]) for m in ranked], ["Wrong speaker"])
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


def site_files(site):
    """{path: text} of everything --site writes into the website folder."""
    results = json.loads(RESULTS.read_text(encoding="utf-8"))
    written = {}
    for language, page in (("en", site / "benchmarks.html"), ("ru", site / "ru" / "benchmarks.html")):
        translate = russian if language == "ru" else str
        blocks, images = report(results, lambda *args, **options: html_table(*args, **options, translate=translate))
        if language == "ru":
            blocks["machine"] = machine(results, RUSSIAN_MACHINE, " и ", "%d.%m.%Y")
            images = {name.replace(".svg", "-ru.svg"): russian_svg(svg) for name, svg in images.items()}
        blocks["machine"] = f"<p>{escape(blocks['machine'])}</p>"
        written[page] = fill(page.read_text(encoding="utf-8"), {name: blocks[name] for name in SITE_BLOCKS})
        written.update({site / "images" / name: svg for name, svg in images.items()})
    return written


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Write the benchmark tables and charts.")
    parser.add_argument("--site", type=Path, metavar="DIR", help="update the website in DIR, not the repository")
    folder = parser.parse_args().site
    for path, content in (site_files(folder) if folder else files()).items():
        changed = not path.exists() or path.read_text(encoding="utf-8") != content
        if changed:
            path.write_text(content, encoding="utf-8", newline="\n")
        print(f"{'wrote' if changed else 'unchanged'} {path.relative_to(folder or REPO)}")
