# coding: utf-8
"""Чистая логика склейки границ live ASR окон (live-transcription-plan.md,
раздел 4; валидировано живым мини-спайком 2026-09-22, см.
feature-roadmap.md, секция C6, «Мини-спайк по C6, третья часть»). Без Qt,
без soundcard, без faster-whisper — обычная функция над строками, тот же
принцип "importable/testable independent of any GUI or model", что уже
использует gui_pyside/pii_redaction.py.

КРИТИЧНО, подтверждено измерениями, а не выбором дизайна: два механизма
здесь (перенос хвоста в initial_prompt следующего окна + word-level
overlap-trim) должны использоваться ВМЕСТЕ. Один только initial_prompt,
без trim, измеренно ХУЖЕ отсутствия склейки вообще (модель начинает
пересказывать содержимое промпта как будто это новая транскрипция -- см.
разбор в feature-roadmap.md). Никогда не подключать перенос prompt в
движок без вызова merge_window() на каждом ответе.
"""

# Минимум подряд идущих точных совпадений слов на границе, при котором
# trim() вообще что-то обрезает -- валидировано 2026-09-22 (наивное точное
# совпадение, 2+ слова): сильный эффект на реальной речи, с известным
# дефектом пере-обрезания на коротких/неоднозначных совпадениях (см.
# test_merge_window_does_not_over_trim_a_match_longer_than_the_physical_
# overlap_allows ниже) -- не устранено здесь полностью, задокументировано
# как открытый вопрос в live-transcription-plan.md, раздел 4.2.
MIN_OVERLAP_WORDS = 2

# Верхняя граница, насколько далеко назад в accepted_text разрешено искать
# совпадение. Физическое обоснование: соседние live-окна разделяет страйд
# 2.5с при длине окна 3.0с -- то есть РЕАЛЬНОЕ перекрытие аудио между ними
# не может быть больше 0.5с. Даже при быстрой речи (~4-5 слов/с) это самое
# большее несколько слов. Совпадение длиннее этого предела -- почти
# наверняка случайное повторение фразы в самой речи (обычное дело в
# протокольной/технической речи -- "elevator", "the east side", "repair"
# и т.п. закономерно повторяются), а не реальный дубль на границе окна;
# оставлять его непроверенным рискует вырезать реальный, неповторяющийся
# текст (найденный живым мини-спайком дефект пере-обрезания). Ограничение
# search-а -- дешёвая, консервативная защита; полноценным решением было бы
# fuzzy-совпадение (открытый вопрос, раздел 4.2 дизайн-документа).
MAX_OVERLAP_WORDS = 8

# Сколько символов хвоста уже подтверждённого (подрезанного) текста
# переносится как initial_prompt в следующее окно -- "~200 символов" из
# live-transcription-plan.md, раздел 4.2.
PROMPT_TAIL_CHARS = 200


def merge_window(accepted_text: str, new_window_text: str) -> tuple[str, str]:
    """Объединяет `accepted_text` (уже финализированный транскрипт) с
    `new_window_text` (сырой текст, который faster-whisper только что вернул
    для нового перекрывающегося окна), обрезая задублированную границу.

    Возвращает `(merged_text, appended_text)` -- `merged_text` это новый
    общий текст (что показывать пользователю), `appended_text` -- только
    новая добавленная часть (для вызывающего кода, которому нужно
    дописывать, а не перерисовывать весь live-текст целиком).

    Алгоритм (live-transcription-plan.md, раздел 4.2, условие C в
    мини-спайке): ищется САМОЕ ДЛИННОЕ точное совпадение (не короче
    MIN_OVERLAP_WORDS слов, не длиннее MAX_OVERLAP_WORDS) между хвостом
    `accepted_text` и началом `new_window_text`; найденное совпадение
    вырезается из НАЧАЛА `new_window_text` перед добавлением -- без
    fuzzy-совпадения (открытый вопрос, раздел 4.2)."""
    if not accepted_text:
        stripped = new_window_text.strip() if new_window_text else ""
        return stripped, stripped
    if not new_window_text or not new_window_text.strip():
        return accepted_text, ""

    accepted_words = accepted_text.split()
    new_words = new_window_text.split()

    max_k = min(len(accepted_words), len(new_words), MAX_OVERLAP_WORDS)
    best_k = 0
    for k in range(max_k, MIN_OVERLAP_WORDS - 1, -1):
        if accepted_words[-k:] == new_words[:k]:
            best_k = k
            break

    remaining = new_words[best_k:]
    if not remaining:
        return accepted_text, ""
    appended = " ".join(remaining)
    merged = accepted_text.rstrip() + " " + appended
    return merged, appended


def next_prompt(accepted_text: str) -> str | None:
    """Rolling initial_prompt для СЛЕДУЮЩЕГО вызова transcribe() -- хвост
    УЖЕ ПОДРЕЗАННОГО accepted_text (никогда не сырой, недедуплицированный
    текст окна -- см. docstring модуля, почему грязный промпт активно
    вредит). Символьный (не пословный) хвост -- "~200 символов" из
    live-transcription-plan.md, раздел 4.2."""
    if not accepted_text:
        return None
    tail = accepted_text[-PROMPT_TAIL_CHARS:]
    if len(accepted_text) > PROMPT_TAIL_CHARS and " " in tail:
        # Не начинать промпт с обрезанного посередине слова.
        tail = tail.split(" ", 1)[1]
    return tail or None
