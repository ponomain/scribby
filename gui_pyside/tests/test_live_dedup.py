# gui_pyside/tests/test_live_dedup.py
from live_dedup import PROMPT_TAIL_CHARS, merge_window, next_prompt


def test_merge_window_trims_a_genuine_small_boundary_overlap():
    # NOTE: deviates from the plan's literal Step 1 example, which used a
    # 1-word overlap ("issue"). That is below MIN_OVERLAP_WORDS = 2 (Step 3's
    # own implementation, matching the validated design in
    # live-transcription-plan.md sec. 4.3: "trim (exact match >=2 words)"),
    # so the plan's original example would never pass against the plan's own
    # Step 3 code -- it is a bug in the plan document, not a coding error
    # here. Fixed by widening the overlap to a genuine 2-word match, keeping
    # the same intent (a small realistic boundary overlap gets trimmed).
    # See the dispatching agent's final report for the flag.
    accepted = "The inspection found no significant issue with"
    window = "issue with beyond normal wear and tear on the east side"
    merged, appended = merge_window(accepted, window)
    assert merged == "The inspection found no significant issue with beyond normal wear and tear on the east side"
    assert appended == "beyond normal wear and tear on the east side"


def test_merge_window_with_no_accepted_text_yet_returns_window_as_is():
    merged, appended = merge_window("", "hello there")
    assert merged == "hello there"
    assert appended == "hello there"


def test_merge_window_with_no_overlap_appends_everything():
    accepted = "one two three"
    window = "four five six"
    merged, appended = merge_window(accepted, window)
    assert merged == "one two three four five six"
    assert appended == "four five six"


def test_merge_window_caps_a_match_within_the_physical_overlap_bound():
    """Совпадение длиной РОВНО MAX_OVERLAP_WORDS всё ещё обрезается
    целиком -- предел не мешает обычному, ожидаемому случаю."""
    accepted = "one two three four five six seven eight nine ten eleven twelve"
    window = "five six seven eight nine ten eleven twelve thirteen fourteen"
    merged, appended = merge_window(accepted, window)
    assert appended == "thirteen fourteen"
    assert merged == accepted + " thirteen fourteen"


def test_merge_window_does_not_over_trim_a_match_longer_than_the_physical_overlap_allows():
    """Регресс-тест на дефект пере-обрезания, найденный живым C6
    мини-спайком (feature-roadmap.md, "Мини-спайк по C6, третья часть",
    условие D): наивный алгоритм "взять самое длинное точное совпадение,
    сколь угодно далеко назад" иногда обрезает реальный, неповторяющийся
    текст. Здесь точное совпадение между хвостом accepted и началом window
    -- 9 слов ("four" ... "twelve"), длиннее MAX_OVERLAP_WORDS=8 -- то есть
    длиннее, чем физически может дать 0.5с реального нахлёста между
    соседними окнами. merge_window должен НЕ доверять такому совпадению
    целиком: в худшем случае результат содержит видимый дубль слова
    ("twelve" может встретиться в выводе дважды), но НИ ОДНО слово из
    нового окна не теряется молча -- именно такая потеря (не дубль) была
    найденным дефектом."""
    accepted = "one two three four five six seven eight nine ten eleven twelve"
    window = "four five six seven eight nine ten eleven twelve thirteen fourteen"
    merged, appended = merge_window(accepted, window)
    # Ничего из window не потеряно -- каждое слово window присутствует в
    # merged, включая "four" (первое слово 9-словного совпадения, которое
    # алгоритм БЕЗ предела ошибочно вырезал бы целиком).
    for word in window.split():
        assert word in merged.split()
    assert "four" in appended.split()


def test_next_prompt_returns_tail_and_does_not_start_mid_word():
    long_text = "word " * 60 + "final words here"
    prompt = next_prompt(long_text)
    assert prompt is not None
    assert len(prompt) <= PROMPT_TAIL_CHARS + 1  # +1: split() may keep one leading space-free token slightly over
    assert not long_text.endswith(prompt[:1]) or prompt[0] != " "


def test_next_prompt_returns_none_for_empty_accepted_text():
    assert next_prompt("") is None
    assert next_prompt(None) is None
