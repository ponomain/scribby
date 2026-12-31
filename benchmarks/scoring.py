"""Error counting for the benchmarks: recognition errors and wrong speakers.

No model and no file layout here, only text and times in, counts out.
"""
import re
import unicodedata
import xml.etree.ElementTree as ET
from bisect import bisect_left, bisect_right

import numpy as np

CHAR_LANGUAGES = frozenset({"zh", "hi", "ja"})  # scored by characters (CER), the rest by words (WER)

_AR_DIACRITICS = re.compile("[\u064b-\u065f\u0670\u0640]")
_AR_LETTERS = str.maketrans({
    "\u0623": "\u0627", "\u0625": "\u0627", "\u0622": "\u0627", "\u0671": "\u0627",
    "\u0649": "\u064a", "\u0629": "\u0647", "\u0624": "\u0648", "\u0626": "\u064a"})
_HI_SIGNS = str.maketrans({"\u093c": None, "\u0901": "\u0902"})  # nukta; chandrabindu to anusvara
# Arabic yeh, kaf and heh in place of the Urdu letters, and two spellings of a hamza
_UR_LETTERS = str.maketrans({
    "\u064a": "\u06cc", "\u0649": "\u06cc", "\u0626": "\u06cc", "\u0643": "\u06a9",
    "\u0647": "\u06c1", "\u06c2": "\u06c1", "\u0623": "\u0627", "\u0624": "\u0648"})
# Whisper sometimes writes "zh" in traditional characters: the frequent ones.
_ZH_SIMPLIFIED = str.maketrans(
    "們這個為說時來國會對學發經過還開關門問題實現與從後裡將當動種點長頭見間應東車無變電話機"
    "樣產業體議認進義氣處區員歲萬總書報線聯係級網際務價統計術歷華兩邊農專職運達遠選參備隊",
    "们这个为说时来国会对学发经过还开关门问题实现与从后里将当动种点长头见间应东车无变电话机"
    "样产业体议认进义气处区员岁万总书报线联系级网际务价统计术历华两边农专职运达远选参备队")

# A model writes "12" or "twelve" depending on its style, so numbers in either
# form are left out of both texts. Forms that are also articles or other frequent
# words (un, uma, ein; "not" in Bengali, "the same" in Urdu) stay.
_NUMBER_WORDS = {
    "en": r"zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\w+teen|"
          r"twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundreds?|thousands?|"
          r"millions?|billions?|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|"
          r"\w+teenth|\w+tieth|hundredth|thousandth",
    "es": r"cero|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce|trece|"
          r"catorce|quince|dieci\w+|veinte|veinti\w+|treinta|cuarenta|cincuenta|sesenta|"
          r"setenta|ochenta|noventa|cien|ciento|\w+cientos|quinientos|mil|mill\u00f3n|millones",
    "pt": r"zero|dois|duas|tr\u00eas|quatro|cinco|seis|sete|oito|nove|dez|onze|doze|treze|catorze|"
          r"quatorze|quinze|dezesseis|dezessete|dezoito|dezenove|vinte|trinta|quarenta|"
          r"cinquenta|sessenta|setenta|oitenta|noventa|cem|cento|\w+centos|quinhentos|mil|"
          r"milh\u00e3o|milh\u00f5es",
    "fr": r"z\u00e9ro|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|treize|quatorze|"
          r"quinze|seize|vingts?|trente|quarante|cinquante|soixante|cents?|mille|"
          r"millions?|milliards?",
    "de": r"null|eins|zwei|drei|vier|f\u00fcnf|sechs|sieben|acht|neun|zehn|elf|zw\u00f6lf|\w+zehn|"
          r"\w*(zwanzig|dreissig|vierzig|f\u00fcnfzig|sechzig|siebzig|achtzig|neunzig)\w*|"
          r"\w*hundert\w*|\w*tausend\w*|million\w*|milliard\w*",
    "ru": r"ноль|один|одна|одно|одного|одной|два|две|двух|двум|три|трех|трем|четыре|четырех|"
          r"пять|пяти|шесть|шести|семь|семи|восемь|восьми|девять|девяти|десять|десяти|"
          r"\w+надцат(ь|и|ый|ого|ом|ая|ой|ые|ых)|(двад|трид)цат(ь|и|ый|ого|ом|ая|ой)|"
          r"сорока?|\w+десяти?|девяност[оа]|ст[оа]|двести|триста|четыреста|\w+сот|"
          r"тысяч\w*|миллион\w*|миллиард\w*",
    "id": r"nol|satu|dua|tiga|empat|lima|enam|tujuh|delapan|sembilan|sepuluh|sebelas|belas|puluh|"
          r"seratus|ratus|seribu|ribu|sejuta|juta|miliar|triliun",
    "bn": r"(শূন্য|দুই|তিন|চার|পাঁচ|ছয়|সাত|আট|দশ|এগারো|বারো|তেরো|চৌদ্দ|পনেরো|ষোলো|সতেরো|আঠারো|"
          r"উনিশ|বিশ|কুড়ি|ত্রিশ|চল্লিশ|পঞ্চাশ|ষাট|সত্তর|আশি|নব্বই|শো|শত|হাজার|লাখ|লক্ষ|কোটি)(টি|টা|জন)?|"
          r"দু(টি|টো|জন)",
    "ur": r"(دو|تین|چار|پانچ|چھ|سات|آٹھ|نو|دس|گیارہ|بارہ|تیرہ|چودہ|پندرہ|سولہ|سترہ|اٹھارہ|انیس|"
          r"بیس|تیس|چالیس|پچاس|ساٹھ|ستر|نوے|سو|ہزار|لاکھ|کروڑ|ارب)(واں|ویں)?",
}
_NUMBER_RE = {language: re.compile(unicodedata.normalize("NFKC", words)) for language, words in _NUMBER_WORDS.items()}
_HAN_NUMBERS = frozenset("零〇一二三四五六七八九十百千万亿两億")
_NO_SPACES = ("zh", "ja")


def tokens(language, text):
    """Words, or characters for CHAR_LANGUAGES, without case, punctuation and numbers."""
    text = unicodedata.normalize("NFKC", text).casefold()
    if language == "ru":
        text = text.replace("ё", "е")
    elif language == "ar":
        text = _AR_DIACRITICS.sub("", text).translate(_AR_LETTERS)
    elif language == "hi":
        text = text.translate(_HI_SIGNS)
    elif language == "zh":
        text = text.translate(_ZH_SIMPLIFIED)
    elif language == "ur":
        text = _AR_DIACRITICS.sub("", text).translate(_UR_LETTERS)
    # Marks (category M) stay: they are the vowels of Bengali and Hindi.
    text = "".join(" " if unicodedata.category(c)[0] in "PSZ" else c for c in text
                   if unicodedata.category(c) != "Cf")  # invisible joiners and direction marks
    # Before the split into characters: "2010" and Latin words are whole here.
    words = [word for word in text.split() if not any(c.isdigit() for c in word)] \
        if language not in _NO_SPACES else re.sub(r"\d+", " ", text).split()
    if language in CHAR_LANGUAGES:
        return [c for c in "".join(words) if language not in _NO_SPACES or c not in _HAN_NUMBERS]
    numbers = _NUMBER_RE.get(language)
    return [word for word in words if not (numbers and numbers.fullmatch(word))]


def errors_per_clip(references, hypothesis):
    """Aligns the token list of a whole recording with the token lists of its
    clips. Returns [(substitutions, deletions, insertions)] per clip; an
    insertion belongs to the clip of the reference token before it."""
    ref = [token for clip in references for token in clip]
    clip_of = [k for k, clip in enumerate(references) for _ in clip]
    width = len(hypothesis) + 1
    MATCH, SUBSTITUTE, DELETE, INSERT = range(4)
    previous = list(range(width))
    moves = [bytearray([INSERT]) * width]
    for i, r in enumerate(ref, start=1):
        current = [i]
        row = bytearray([DELETE]) * width
        for j, h in enumerate(hypothesis, start=1):
            best = previous[j - 1] + (r != h)
            move = SUBSTITUTE if r != h else MATCH
            if previous[j] + 1 < best:
                best, move = previous[j] + 1, DELETE
            if current[j - 1] + 1 < best:
                best, move = current[j - 1] + 1, INSERT
            current.append(best)
            row[j] = move
        moves.append(row)
        previous = current
    counts = [[0, 0, 0] for _ in references]
    i, j = len(ref), len(hypothesis)
    while i or j:
        move = moves[i][j]
        if move != MATCH:
            counts[clip_of[max(i - 1, 0)]][move - 1] += 1
        i -= move != INSERT
        j -= move != DELETE
    return [tuple(c) for c in counts]


def bootstrap_interval(errors, sizes, rounds=10000, seed=0):
    """95 % interval, in percent, of sum(errors)/sum(sizes) over resampled clips."""
    errors, sizes = np.asarray(errors, float), np.asarray(sizes, float)
    picks = np.random.default_rng(seed).integers(0, len(sizes), (rounds, len(sizes)))
    rates = 100 * errors[picks].sum(1) / sizes[picks].sum(1)
    return [round(float(x), 1) for x in np.percentile(rates, [2.5, 97.5])]


# --- speakers ---------------------------------------------------------------

MATCH_WINDOW_S = 1.5


def _speaker_token(word):
    return re.sub(r"[^a-z0-9']", "", word.lower()).strip("'")


def _with_neighbours(words):
    """[(token, middle, speaker)] as dicts that also know the tokens around them."""
    return [{"token": token, "mid": mid, "speaker": speaker,
             "before": words[i - 1][0] if i else None,
             "after": words[i + 1][0] if i + 1 < len(words) else None}
            for i, (token, mid, speaker) in enumerate(words)]


def ami_reference(xml_paths_by_speaker):
    """Words of one meeting from AMI's manual annotation, one XML file per speaker."""
    reference = []
    for speaker, path in xml_paths_by_speaker.items():
        words = []
        for element in ET.parse(path).getroot():
            start, end = element.get("starttime"), element.get("endtime")
            token = _speaker_token(element.text or "")
            if element.tag == "w" and not element.get("punc") and start and end and token:
                words.append((token, (float(start) + float(end)) / 2, speaker))
        reference += _with_neighbours(words)
    return sorted(reference, key=lambda word: word["mid"])


def result_words(entries):
    """Words with speakers from Scribby's _result.json."""
    return _with_neighbours([
        (_speaker_token(word["word"]), (word["start"] + word["end"]) / 2, entry["speaker"])
        for entry in entries for word in entry["words"] if _speaker_token(word["word"])])


def wrong_speakers(hypothesis, reference):
    """Compares speakers on the words both sides have: the same text within
    MATCH_WINDOW_S, one to one, nearest first, preferring equal neighbours. The
    program's labels are mapped to people so that the most words agree; a label
    without a person, "Unknown" included, counts as wrong."""
    from scipy.optimize import linear_sum_assignment

    mids = [word["mid"] for word in reference]
    unmatched = 1e3
    cost = np.full((len(hypothesis), len(reference)), unmatched, dtype=np.float32)
    for i, word in enumerate(hypothesis):
        low = bisect_left(mids, word["mid"] - MATCH_WINDOW_S)
        for j in range(low, bisect_right(mids, word["mid"] + MATCH_WINDOW_S)):
            other = reference[j]
            if other["token"] == word["token"]:
                same = (word["before"] == other["before"]) + (word["after"] == other["after"])
                cost[i, j] = abs(word["mid"] - other["mid"]) - 0.5 * same
    pairs = [(hypothesis[i]["speaker"], reference[j]["speaker"])
             for i, j in zip(*linear_sum_assignment(cost)) if cost[i, j] < unmatched]
    labels = sorted({label for label, _ in pairs if label not in ("", "Unknown")})
    people = sorted({person for _, person in pairs})
    agree = np.zeros((len(labels), len(people)))
    for label, person in pairs:
        if label in labels:
            agree[labels.index(label), people.index(person)] += 1
    right = int(agree[linear_sum_assignment(-agree)].sum())
    return {"compared_words": len(pairs), "wrong_words": len(pairs) - right,
            "reference_words": len(reference), "speakers_found": len(labels),
            "speakers_real": len({word["speaker"] for word in reference})}
