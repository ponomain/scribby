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


# ---------------------------------------------------------------- list_glossaries

def test_list_glossaries_is_empty_on_first_call_and_creates_nothing(isolated_glossaries_dir):
    assert glossaries.list_glossaries() == []
    assert not os.path.isdir(isolated_glossaries_dir)


def test_list_glossaries_is_sorted_by_name_case_insensitively(isolated_glossaries_dir):
    glossaries.create_glossary("Gamma", "Some text")
    glossaries.create_glossary("backend basics", "Some text")
    glossaries.create_glossary("Alpha", "Some text")

    result = glossaries.list_glossaries()

    assert [info.name for info in result] == ["Alpha", "backend basics", "Gamma"]


@pytest.mark.parametrize("name,content", [
    ("broken.json", "{not valid json"),
    ("malformed.json", json.dumps({"unexpected": "shape"})),
    # QA-confirmed P0: a non-string name used to crash the sort, and with it MainWindow at startup.
    ("bad-name.json", json.dumps({"name": 42, "text": "Some text"})),
    ("bad-text.json", json.dumps({"name": "Bad Text", "text": ["not", "a", "string"]})),
])
def test_list_glossaries_skips_an_unusable_file_without_raising(isolated_glossaries_dir, name, content):
    glossaries.create_glossary("Backend", "Some text")
    (isolated_glossaries_dir / name).write_text(content, encoding="utf-8")

    assert [info.id for info in glossaries.list_glossaries()] == ["backend"]


# ---------------------------------------------------------------- get_glossary_text

@pytest.mark.parametrize("preset_id", [None, "none", "does-not-exist"])
def test_get_glossary_text_returns_none_for_no_or_an_unknown_preset(isolated_glossaries_dir, preset_id):
    assert glossaries.get_glossary_text(preset_id) is None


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


@pytest.mark.parametrize("name,text", [("   ", "Some text"), ("Backend", "   ")])
def test_create_glossary_rejects_an_empty_name_or_text(isolated_glossaries_dir, name, text):
    with pytest.raises(glossaries.GlossaryError):
        glossaries.create_glossary(name, text)


def test_create_glossary_rejects_duplicate_name_case_insensitively(isolated_glossaries_dir):
    glossaries.create_glossary("Backend", "Some text")

    with pytest.raises(glossaries.GlossaryError):
        glossaries.create_glossary("backend", "Different text")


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
    glossaries.create_glossary("Frontend", "Some text")
    info = glossaries.create_glossary("Backend", "Some text")

    with pytest.raises(glossaries.GlossaryError):
        glossaries.update_glossary(info.id, "Frontend", "Some text")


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


# ---------------------------------------------------------------- non-Latin script

# Free-form text with no language restriction: non-Latin presets need no special code.

_ZH_TEXT = (
    "普通话技术术语：区块链、人工智能、云计算、微服务、容器化、卷积神经网络、"
    "深度学习、分布式系统、负载均衡、数据库、缓存、消息队列。"
)
_AR_TEXT = (
    "مصطلحات تقنية بالعربية: الذكاء الاصطناعي، الحوسبة السحابية، البرمجيات، "
    "قواعد البيانات، الشبكات العصبية، التعلم الآلي، أمن المعلومات."
)


@pytest.mark.parametrize("name,text", [("中文术语", _ZH_TEXT), ("مصطلحات عربية", _AR_TEXT)])
def test_create_and_read_back_a_non_latin_glossary_round_trips_exactly(isolated_glossaries_dir, name, text):
    info = glossaries.create_glossary(name, text)
    assert glossaries.get_glossary_text(info.id) == text


def test_non_latin_glossary_stored_as_literal_utf8_not_escaped(isolated_glossaries_dir):
    """json.dump(..., ensure_ascii=False) -- the file on disk should contain
    the real characters, not \\uXXXX escapes, so it's human-editable/
    diffable like any other preset file."""
    info = glossaries.create_glossary("中文术语", _ZH_TEXT)
    raw = (isolated_glossaries_dir / f"{info.id}.json").read_text(encoding="utf-8")
    assert "普通话" in raw


def test_non_latin_glossary_coexists_with_latin_presets(isolated_glossaries_dir):
    # Both non-Latin names slugify to the "preset" fallback, so this also covers its collision.
    glossaries.create_glossary("Backend", "Some text")
    glossaries.create_glossary("中文术语", _ZH_TEXT)
    glossaries.create_glossary("مصطلحات عربية", _AR_TEXT)

    names = sorted(info.name for info in glossaries.list_glossaries())

    assert names == ["Backend", "مصطلحات عربية", "中文术语"]
