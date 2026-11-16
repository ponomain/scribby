# coding: utf-8
"""Pure-Python tests for gui_pyside/glossaries.py -- no Qt involved.
glossaries.GLOSSARIES_DIR is a module global read at call time (not
captured in a default argument), exactly like gui_pyside/store.py's
SETTINGS_DIR/SETTINGS_PATH -- every test here monkeypatches it to a
tmp_path location so nothing ever touches the real
%APPDATA%/Scribby/glossaries/.
"""
import json
import os

import pytest

import glossaries


@pytest.fixture(autouse=True)
def isolated_glossaries_dir(tmp_path, monkeypatch):
    path = tmp_path / "glossaries"
    monkeypatch.setattr(glossaries, "GLOSSARIES_DIR", str(path))
    return path


# ---------------------------------------------------------------- list_glossaries / seeding

def test_list_glossaries_seeds_defaults_on_first_call(isolated_glossaries_dir):
    assert not os.path.isdir(isolated_glossaries_dir)

    result = glossaries.list_glossaries()

    names = sorted(info.name for info in result)
    assert names == ["Android", "Java"]
    assert os.path.isfile(isolated_glossaries_dir / "android.json")
    assert os.path.isfile(isolated_glossaries_dir / "java.json")


def test_list_glossaries_does_not_reseed_once_directory_exists(isolated_glossaries_dir):
    glossaries.list_glossaries()
    glossaries.delete_glossary("java")

    result = glossaries.list_glossaries()

    assert [info.id for info in result] == ["android"]


def test_list_glossaries_is_sorted_by_name_case_insensitively(isolated_glossaries_dir):
    glossaries.list_glossaries()  # seeds Android / Java
    glossaries.create_glossary("backend basics", "Some text")

    result = glossaries.list_glossaries()

    assert [info.name for info in result] == ["Android", "backend basics", "Java"]


def test_list_glossaries_skips_a_corrupt_json_file_without_raising(isolated_glossaries_dir):
    glossaries.list_glossaries()  # seeds defaults, creates the directory
    (isolated_glossaries_dir / "broken.json").write_text("{not valid json", encoding="utf-8")

    result = glossaries.list_glossaries()

    assert sorted(info.id for info in result) == ["android", "java"]


def test_list_glossaries_skips_a_json_file_missing_expected_keys(isolated_glossaries_dir):
    glossaries.list_glossaries()
    (isolated_glossaries_dir / "malformed.json").write_text(
        json.dumps({"unexpected": "shape"}), encoding="utf-8")

    result = glossaries.list_glossaries()

    assert sorted(info.id for info in result) == ["android", "java"]


def test_list_glossaries_skips_a_file_with_non_string_name_without_raising(isolated_glossaries_dir):
    # QA-confirmed P0: a syntactically valid JSON preset with a wrong-typed
    # "name" used to pass the read-path try/except unnoticed, get appended
    # to result as GlossaryInfo(name=42, ...), and then blow up
    # AttributeError on info.name.lower() inside the .sort() call --
    # crashing MainWindow.__init__ (via SettingsTab._reload_preset_combo())
    # at startup with no error message pointing at the real cause.
    glossaries.list_glossaries()  # seeds defaults, creates the directory
    (isolated_glossaries_dir / "bad-name.json").write_text(
        json.dumps({"name": 42, "text": "Some text"}), encoding="utf-8")

    result = glossaries.list_glossaries()  # must not raise

    assert sorted(info.id for info in result) == ["android", "java"]


def test_list_glossaries_skips_a_file_with_non_string_text_without_raising(isolated_glossaries_dir):
    glossaries.list_glossaries()  # seeds defaults, creates the directory
    (isolated_glossaries_dir / "bad-text.json").write_text(
        json.dumps({"name": "Bad Text", "text": ["not", "a", "string"]}), encoding="utf-8")

    result = glossaries.list_glossaries()  # must not raise

    assert sorted(info.id for info in result) == ["android", "java"]


# ---------------------------------------------------------------- get_glossary_text

def test_get_glossary_text_returns_none_for_none():
    assert glossaries.get_glossary_text(None) is None


def test_get_glossary_text_returns_none_for_literal_none_string():
    assert glossaries.get_glossary_text("none") is None


def test_get_glossary_text_returns_none_for_unknown_id(isolated_glossaries_dir):
    assert glossaries.get_glossary_text("does-not-exist") is None


def test_get_glossary_text_returns_saved_text_for_default_android_id(isolated_glossaries_dir):
    text = glossaries.get_glossary_text("android")
    assert text is not None
    assert "Kotlin" in text


def test_get_glossary_text_returns_none_for_non_string_text(isolated_glossaries_dir):
    # Same wrong-typed-"text" bug as list_glossaries(), but on the
    # get-by-id path: task_tab.py's _build_args() would otherwise put a
    # raw non-string value straight into a subprocess argv list, and
    # settings_tab.py's "Edit..." dialog would pass it straight into a
    # QTextEdit constructor.
    os.makedirs(isolated_glossaries_dir, exist_ok=True)
    (isolated_glossaries_dir / "bad-text.json").write_text(
        json.dumps({"name": "Bad Text", "text": ["not", "a", "string"]}), encoding="utf-8")

    assert glossaries.get_glossary_text("bad-text") is None


# ---------------------------------------------------------------- create_glossary

def test_create_glossary_writes_file_and_returns_info(isolated_glossaries_dir):
    info = glossaries.create_glossary("Backend", "Spring, Kafka, Docker.")

    assert info.name == "Backend"
    assert info.text == "Spring, Kafka, Docker."
    assert glossaries.get_glossary_text(info.id) == "Spring, Kafka, Docker."


def test_create_glossary_rejects_empty_name(isolated_glossaries_dir):
    with pytest.raises(glossaries.GlossaryError):
        glossaries.create_glossary("   ", "Some text")


def test_create_glossary_rejects_empty_text(isolated_glossaries_dir):
    with pytest.raises(glossaries.GlossaryError):
        glossaries.create_glossary("Backend", "   ")


def test_create_glossary_rejects_duplicate_name_case_insensitively(isolated_glossaries_dir):
    glossaries.list_glossaries()  # seeds "Android"

    with pytest.raises(glossaries.GlossaryError):
        glossaries.create_glossary("android", "Different text")


def test_create_glossary_slugifies_name_into_id(isolated_glossaries_dir):
    info = glossaries.create_glossary("Backend Basics!", "Some text")
    assert info.id == "backend-basics"


def test_create_glossary_disambiguates_id_when_names_differ_but_slug_collides(isolated_glossaries_dir):
    first = glossaries.create_glossary("Backend!", "Text one")
    second = glossaries.create_glossary("Backend?", "Text two")  # different name, same slug "backend"

    assert first.id == "backend"
    assert second.id == "backend-2"
    assert second.name == "Backend?"


# ---------------------------------------------------------------- update_glossary

def test_update_glossary_changes_name_and_text_keeps_id(isolated_glossaries_dir):
    info = glossaries.create_glossary("Backend", "Old text")

    updated = glossaries.update_glossary(info.id, "Backend v2", "New text")

    assert updated.id == info.id
    assert updated.name == "Backend v2"
    assert glossaries.get_glossary_text(info.id) == "New text"


def test_update_glossary_allows_keeping_its_own_name(isolated_glossaries_dir):
    info = glossaries.create_glossary("Backend", "Old text")

    updated = glossaries.update_glossary(info.id, "Backend", "New text")

    assert updated.name == "Backend"


def test_update_glossary_rejects_renaming_to_another_presets_name(isolated_glossaries_dir):
    glossaries.list_glossaries()  # seeds "Android" / "Java"
    info = glossaries.create_glossary("Backend", "Some text")

    with pytest.raises(glossaries.GlossaryError):
        glossaries.update_glossary(info.id, "Android", "Some text")


def test_update_glossary_rejects_empty_name_or_text(isolated_glossaries_dir):
    info = glossaries.create_glossary("Backend", "Some text")
    with pytest.raises(glossaries.GlossaryError):
        glossaries.update_glossary(info.id, "", "Some text")
    with pytest.raises(glossaries.GlossaryError):
        glossaries.update_glossary(info.id, "Backend", "")


def test_update_glossary_unknown_id_raises(isolated_glossaries_dir):
    with pytest.raises(glossaries.GlossaryError):
        glossaries.update_glossary("does-not-exist", "Name", "Text")


# ---------------------------------------------------------------- delete_glossary

def test_delete_glossary_removes_file(isolated_glossaries_dir):
    info = glossaries.create_glossary("Backend", "Some text")
    glossaries.delete_glossary(info.id)
    assert glossaries.get_glossary_text(info.id) is None


def test_delete_glossary_is_idempotent_for_unknown_id(isolated_glossaries_dir):
    glossaries.delete_glossary("does-not-exist")  # must not raise


# ---------------------------------------------------------------- non-Latin script (feature-roadmap.md C4(c))

# feature-roadmap.md C4(c)'s hypothesis was that this module already fully
# supports non-Latin/non-Cyrillic terminology with zero code changes, since
# it stores arbitrary free-form JSON text with no language restriction --
# confirmed true by live verification (see feature-roadmap.md's C4 write-up
# for the throwaway-script version of this against the real GUI/engine
# plumbing, not just this module in isolation). These are the permanent
# regression tests for that finding: nothing below required a code change
# to pass, they document that the gap the roadmap suspected doesn't exist.

_ZH_TEXT = (
    "普通话技术术语：区块链、人工智能、云计算、微服务、容器化、卷积神经网络、"
    "深度学习、分布式系统、负载均衡、数据库、缓存、消息队列。"
)
_AR_TEXT = (
    "مصطلحات تقنية بالعربية: الذكاء الاصطناعي، الحوسبة السحابية، البرمجيات، "
    "قواعد البيانات، الشبكات العصبية، التعلم الآلي، أمن المعلومات."
)


def test_create_and_read_back_chinese_glossary_round_trips_exactly(isolated_glossaries_dir):
    info = glossaries.create_glossary("中文术语", _ZH_TEXT)
    assert glossaries.get_glossary_text(info.id) == _ZH_TEXT


def test_create_and_read_back_arabic_rtl_glossary_round_trips_exactly(isolated_glossaries_dir):
    info = glossaries.create_glossary("مصطلحات عربية", _AR_TEXT)
    assert glossaries.get_glossary_text(info.id) == _AR_TEXT


def test_non_latin_glossary_stored_as_literal_utf8_not_escaped(isolated_glossaries_dir):
    """json.dump(..., ensure_ascii=False) -- the file on disk should contain
    the real characters, not \\uXXXX escapes, so it's human-editable/
    diffable like any other preset file."""
    info = glossaries.create_glossary("中文术语", _ZH_TEXT)
    raw = (isolated_glossaries_dir / f"{info.id}.json").read_text(encoding="utf-8")
    assert "普通话" in raw


def test_non_latin_glossary_coexists_with_seeded_defaults_without_special_casing(isolated_glossaries_dir):
    """android/java aren't hardcoded/protected ids that a non-Latin preset
    could somehow collide with or be blocked by -- they're just two more
    ordinary presets in the same listing."""
    glossaries.list_glossaries()  # seeds Android/Java
    glossaries.create_glossary("中文术语", _ZH_TEXT)
    glossaries.create_glossary("مصطلحات عربية", _AR_TEXT)

    names = sorted(info.name for info in glossaries.list_glossaries())

    assert names == ["Android", "Java", "مصطلحات عربية", "中文术语"]


def test_non_latin_glossary_update_round_trips(isolated_glossaries_dir):
    info = glossaries.create_glossary("中文术语", _ZH_TEXT)
    glossaries.update_glossary(info.id, "中文术语 v2", _ZH_TEXT + " 新增：量子计算。")
    assert "量子计算" in glossaries.get_glossary_text(info.id)


def test_non_latin_glossary_delete_works_normally(isolated_glossaries_dir):
    info = glossaries.create_glossary("مصطلحات عربية", _AR_TEXT)
    glossaries.delete_glossary(info.id)
    assert glossaries.get_glossary_text(info.id) is None
