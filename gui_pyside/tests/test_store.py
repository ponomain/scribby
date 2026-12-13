# coding: utf-8
"""Pure-Python tests for gui_pyside/store.py -- settings.json load/save, no
Qt involved. store.SETTINGS_DIR/SETTINGS_PATH are computed once at import
time from %APPDATA%; every test here monkeypatches those two module
attributes to a tmp_path location instead of touching the real
%APPDATA%/Scribby/settings.json. This works because load_settings()/
save_settings() look up SETTINGS_PATH/SETTINGS_DIR as module globals at call
time, not at def time, so monkeypatch.setattr(store, "SETTINGS_PATH", ...)
is picked up correctly.
"""
import json
import os

import pytest

import store


@pytest.fixture(autouse=True)
def isolated_settings_path(tmp_path, monkeypatch):
    """Points store's module-level SETTINGS_DIR/SETTINGS_PATH at a tmp_path
    location for every test in this file, so nothing here can ever read or
    write the real settings.json."""
    settings_dir = tmp_path / "Scribby"
    settings_path = settings_dir / "settings.json"
    monkeypatch.setattr(store, "SETTINGS_DIR", str(settings_dir))
    monkeypatch.setattr(store, "SETTINGS_PATH", str(settings_path))
    return settings_path


def write_raw(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


# ---------------------------------------------------------------- load_settings: missing / corrupt file

def test_load_settings_missing_file_returns_defaults(isolated_settings_path):
    assert not os.path.exists(isolated_settings_path)
    assert store.load_settings() == store.DEFAULT_SETTINGS
    # must be a copy, not the live DEFAULT_SETTINGS dict itself
    assert store.load_settings() is not store.DEFAULT_SETTINGS


def test_load_settings_corrupted_json_returns_defaults(isolated_settings_path):
    write_raw(isolated_settings_path, "{not valid json at all")
    assert store.load_settings() == store.DEFAULT_SETTINGS


def test_load_settings_empty_file_returns_defaults(isolated_settings_path):
    write_raw(isolated_settings_path, "")
    assert store.load_settings() == store.DEFAULT_SETTINGS


def test_load_settings_valid_json_but_not_an_object_returns_defaults(isolated_settings_path):
    """A settings.json containing a JSON array/string/number instead of an
    object -- `data.items()` would raise AttributeError, which the bare
    except in load_settings() catches, same as any other corruption."""
    write_raw(isolated_settings_path, json.dumps(["not", "a", "dict"]))
    assert store.load_settings() == store.DEFAULT_SETTINGS


def test_load_settings_absurdly_deep_nesting_does_not_crash(isolated_settings_path):
    """A settings.json crafted with hundreds of thousands of nested arrays
    (e.g. `{"system": [[[...]]]}`) -- json.load()'s decoder is recursive, so
    this risks either a graceful RecursionError (caught by the bare except,
    falls back to defaults -- fine) or, in the worst case, overflowing the
    real C stack and crashing the whole interpreter (not something Python
    can catch at all). Verified empirically up to millions of nesting levels
    that CPython's json module raises a catchable RecursionError well before
    that happens; this test pins that behavior at a smaller, fast-to-run
    depth so a future Python/json change that regresses it gets caught."""
    depth = 200_000
    content = '{"system": ' + ('[' * depth) + (']' * depth) + '}'
    write_raw(isolated_settings_path, content)
    assert store.load_settings() == store.DEFAULT_SETTINGS


def test_load_settings_nan_and_infinity_literals_do_not_crash(isolated_settings_path):
    """Python's json module accepts the bare (non-standard-JSON) `NaN`,
    `Infinity`, `-Infinity` tokens by default -- a hand-edited or
    partially-corrupted settings.json carrying one of these for a numeric
    field must not crash, and must not let a NaN/Infinity silently become
    the "real" value of a typed field (e.g. beam_size, a plain int)."""
    write_raw(isolated_settings_path, '{"beam_size": NaN, "summary_template": -Infinity}')
    merged = store.load_settings()
    assert merged["beam_size"] == store.DEFAULT_SETTINGS["beam_size"]
    assert merged["summary_template"] == store.DEFAULT_SETTINGS["summary_template"]


def test_load_settings_huge_string_value_round_trips(isolated_settings_path):
    """A multi-MB output_dir string (e.g. from a deeply corrupted or
    maliciously large settings.json) -- store.py itself has no length limit
    of its own (that's QLineEdit's job at the UI layer, see
    test_task_tab-level coverage), so this must simply not crash or hang."""
    huge = "C:\\" + ("x" * 3_000_000)
    write_raw(isolated_settings_path, json.dumps({"output_dir": huge}))
    assert store.load_settings()["output_dir"] == huge


# ---------------------------------------------------------------- load_settings: partial / unknown keys

def test_load_settings_partial_file_fills_missing_keys_from_defaults(isolated_settings_path):
    write_raw(isolated_settings_path, json.dumps({"model": "large-v3", "theme": "light"}))
    merged = store.load_settings()
    assert merged["model"] == "large-v3"
    assert merged["theme"] == "light"
    # everything else falls back to the default
    assert merged["language"] == store.DEFAULT_SETTINGS["language"]
    assert merged["beam_size"] == store.DEFAULT_SETTINGS["beam_size"]
    assert set(merged.keys()) == set(store.DEFAULT_SETTINGS.keys())


def test_load_settings_drops_unknown_keys_not_in_default_schema(isolated_settings_path):
    """Keys that don't exist in DEFAULT_SETTINGS (e.g. a field from a future
    schema version, or a stray typo written by a bug) are silently dropped
    by the `k in DEFAULT_SETTINGS` filter in load_settings() -- they must
    not leak into the merged result."""
    write_raw(isolated_settings_path, json.dumps({
        "model": "small",
        "some_removed_or_future_field": "should not survive",
        "another_bogus_key": 123,
    }))
    merged = store.load_settings()
    assert "some_removed_or_future_field" not in merged
    assert "another_bogus_key" not in merged
    assert set(merged.keys()) == set(store.DEFAULT_SETTINGS.keys())


def test_load_settings_old_schema_missing_new_speaker_mode_fields(isolated_settings_path):
    """Simulates a settings.json written before the speaker_mode/speakers
    redesign (see the comment on DEFAULT_SETTINGS in store.py): only the old
    min_speakers/max_speakers keys are present, speaker_mode/speakers are
    absent entirely. load_settings() must not crash and must fill in the
    new fields from DEFAULT_SETTINGS, while still preserving the old
    (now-unused-by-the-UI-but-kept-for-rollback) fields."""
    write_raw(isolated_settings_path, json.dumps({
        "min_speakers": "2",
        "max_speakers": "4",
    }))
    merged = store.load_settings()
    assert merged["min_speakers"] == "2"
    assert merged["max_speakers"] == "4"
    assert merged["speaker_mode"] == store.DEFAULT_SETTINGS["speaker_mode"]
    assert merged["speakers"] == store.DEFAULT_SETTINGS["speakers"]


def test_load_settings_null_values_for_nullable_fields_pass_through(isolated_settings_path):
    write_raw(isolated_settings_path, json.dumps({"system": None}))
    merged = store.load_settings()
    assert merged["system"] is None


def test_settings_from_before_the_security_check_removal_load_and_resave_without_its_keys(
        isolated_settings_path):
    """The in-app security check (removed 2026-11-22) stored three keys.
    A settings.json written by an older Scribby must still load -- every
    other value intact -- and the next save must not carry the old keys
    forward. No migration step: load_settings() drops keys that are not in
    DEFAULT_SETTINGS, and every writer persists a load_settings() result."""
    write_raw(isolated_settings_path, json.dumps({
        "model": "large-v3",
        "theme": "light",
        "output_dir": r"C:\kept",
        "security_last_check": 1234567.0,
        "security_result": {"findings": [{"severity": "critical", "title": "x"}], "outdated_count": 3},
        "security_offline": True,
    }))
    merged = store.load_settings()
    assert not any(k.startswith("security_") for k in merged)
    assert (merged["model"], merged["theme"], merged["output_dir"]) == ("large-v3", "light", r"C:\kept")

    store.save_settings(merged)
    on_disk = json.loads(open(isolated_settings_path, encoding="utf-8").read())
    assert not any(k.startswith("security_") for k in on_disk)
    assert on_disk["model"] == "large-v3"
    assert store.load_settings() == merged


# ---------------------------------------------------------------- load_settings: wrong JSON types
#
# A settings.json can carry the *right keys* but the *wrong JSON type* for
# one of them -- hand-edited by a user, written by a future/older schema
# version, or corrupted mid-write. load_settings() itself never crashes on
# this (the bare except covers total corruption), but before this fix a
# type-mismatched value passed straight through the `k in DEFAULT_SETTINGS`
# filter unchanged and could crash a *consumer* the first time the GUI
# started up with it: SettingsTab.__init__ calls `self.system.get(...)` via
# _render_system() assuming "system" is dict-or-None -- see
# test_malformed_settings_startup.py for the construction-time crash class
# this guards against.

def test_load_settings_non_dict_system_is_reset_to_none(isolated_settings_path):
    write_raw(isolated_settings_path, json.dumps({"system": "not-a-dict"}))
    assert store.load_settings()["system"] is None


def test_load_settings_valid_dict_system_passes_through(isolated_settings_path):
    """The coercion must not reject well-typed values -- only mismatches."""
    write_raw(isolated_settings_path, json.dumps({
        "system": {"cuda_available": True, "vram_gb": 8},
    }))
    merged = store.load_settings()
    assert merged["system"] == {"cuda_available": True, "vram_gb": 8}


def test_load_settings_wrong_type_string_field_falls_back_to_default(isolated_settings_path):
    write_raw(isolated_settings_path, json.dumps({"output_dir": 123, "model": True}))
    merged = store.load_settings()
    assert merged["output_dir"] == store.DEFAULT_SETTINGS["output_dir"]
    assert merged["model"] == store.DEFAULT_SETTINGS["model"]


def test_load_settings_wrong_type_bool_field_falls_back_to_default(isolated_settings_path):
    """A string "false" for a bool field must not become the classically
    surprising bool("false") == True -- it must fall back to the schema
    default instead of silently taking on the wrong meaning."""
    write_raw(isolated_settings_path, json.dumps({"vad": "false"}))
    assert store.load_settings()["vad"] == store.DEFAULT_SETTINGS["vad"]


def test_load_settings_wrong_type_int_field_falls_back_to_default(isolated_settings_path):
    write_raw(isolated_settings_path, json.dumps({"beam_size": "8"}))
    assert store.load_settings()["beam_size"] == store.DEFAULT_SETTINGS["beam_size"]


def test_update_keys_defaults_and_coercion(isolated_settings_path):
    """The update-check keys (update_check.py): on by default, nothing
    scheduled or seen yet; a wrong JSON type falls back to that default."""
    write_raw(isolated_settings_path, json.dumps({"model": "small"}))
    merged = store.load_settings()
    assert merged["update_check_auto"] is True
    assert merged["update_next_check"] == ""
    assert merged["update_latest_seen"] == ""

    write_raw(isolated_settings_path, json.dumps({
        "update_check_auto": "yes", "update_next_check": 5, "update_latest_seen": ["0.2.0"]}))
    merged = store.load_settings()
    assert merged["update_check_auto"] is True
    assert merged["update_next_check"] == ""
    assert merged["update_latest_seen"] == ""

    write_raw(isolated_settings_path, json.dumps({
        "update_check_auto": False, "update_next_check": "2026-12-19T10:00:00+00:00",
        "update_latest_seen": "0.2.0"}))
    merged = store.load_settings()
    assert merged["update_check_auto"] is False
    assert merged["update_next_check"] == "2026-12-19T10:00:00+00:00"
    assert merged["update_latest_seen"] == "0.2.0"


def test_load_settings_bool_is_not_accepted_for_a_nullable_field(isolated_settings_path):
    """A bare true/false for "system" (dict-or-None) is reset to None."""
    write_raw(isolated_settings_path, json.dumps({"system": True}))
    assert store.load_settings()["system"] is None


# ---------------------------------------------------------------- save_settings

def test_save_settings_creates_directory_and_file(isolated_settings_path):
    assert not os.path.isdir(os.path.dirname(isolated_settings_path))
    store.save_settings(dict(store.DEFAULT_SETTINGS))
    assert os.path.isfile(isolated_settings_path)


def test_save_settings_round_trips_through_load(isolated_settings_path):
    settings = dict(store.DEFAULT_SETTINGS)
    settings["model"] = "large-v2"
    settings["beam_size"] = 8
    settings["theme"] = "light"
    store.save_settings(settings)
    reloaded = store.load_settings()
    assert reloaded == settings


def test_save_settings_writes_utf8_non_ascii_content_readable(isolated_settings_path):
    """ensure_ascii=False in the dump -- Cyrillic/other non-ASCII text (e.g.
    an output_dir path) must round-trip without escaping."""
    settings = dict(store.DEFAULT_SETTINGS)
    settings["output_dir"] = r"C:\Пользователи\test\Документы"
    store.save_settings(settings)
    raw = open(isolated_settings_path, encoding="utf-8").read()
    assert "Пользователи" in raw
    assert store.load_settings()["output_dir"] == settings["output_dir"]


def test_save_settings_silently_swallows_write_errors(isolated_settings_path, monkeypatch):
    """save_settings() is called from several UI slots (_persist(),
    _on_theme_toggle(), ...) that can't sensibly propagate an exception --
    it must never raise, even if the underlying write fails."""
    def broken_makedirs(*a, **k):
        raise OSError("simulated disk failure")

    monkeypatch.setattr(os, "makedirs", broken_makedirs)
    store.save_settings(dict(store.DEFAULT_SETTINGS))  # must not raise
    assert not os.path.exists(isolated_settings_path)


def test_save_settings_non_serializable_value_does_not_raise(isolated_settings_path):
    settings = dict(store.DEFAULT_SETTINGS)
    settings["model"] = {"not", "json", "serializable"}  # a set
    store.save_settings(settings)  # must not raise
    # and must not have left a half-written/corrupt file behind that later
    # crashes load_settings()
    assert store.load_settings() == store.DEFAULT_SETTINGS


# ---------------------------------------------------------------- save_settings: atomic write
#
# save_settings() used to open(SETTINGS_PATH, "w") directly -- truncating the
# real file the instant the write started. If json.dump() then raised partway
# (a non-serializable value, a disk error, ...) or two writers interleaved
# (see the concurrent-writer test below), whatever was left on disk could be
# a truncated, unparseable fragment -- and worse, if there *was* a good
# settings.json before the failed call, that content is gone, not just
# stale: load_settings() falls back to full DEFAULT_SETTINGS, silently
# discarding every setting the user had, over one unrelated failed save.
# save_settings() now writes to a sibling temp file and os.replace()s it in,
# which is atomic on both Windows and POSIX -- a reader always sees either
# the fully-old or fully-new file, and a failed dump leaves the real
# SETTINGS_PATH completely untouched.

def test_save_settings_failed_write_does_not_clobber_previous_good_file(isolated_settings_path):
    good = dict(store.DEFAULT_SETTINGS)
    good["output_dir"] = r"C:\real\previous\output"
    store.save_settings(good)
    assert store.load_settings()["output_dir"] == r"C:\real\previous\output"

    broken = dict(store.DEFAULT_SETTINGS)
    broken["model"] = {"not", "json", "serializable"}
    store.save_settings(broken)  # must not raise, must not touch the file on disk

    # the previously-saved good settings must still be there, untouched --
    # not silently reset to DEFAULT_SETTINGS by the failed call.
    assert store.load_settings()["output_dir"] == r"C:\real\previous\output"


def test_save_settings_leaves_no_stray_temp_file_on_success(isolated_settings_path):
    store.save_settings(dict(store.DEFAULT_SETTINGS))
    leftovers = [n for n in os.listdir(os.path.dirname(isolated_settings_path))
                 if n != os.path.basename(isolated_settings_path)]
    assert leftovers == []


def test_save_settings_leaves_no_stray_temp_file_on_failure(isolated_settings_path):
    broken = dict(store.DEFAULT_SETTINGS)
    broken["model"] = {"not", "json", "serializable"}
    store.save_settings(broken)
    settings_dir = os.path.dirname(isolated_settings_path)
    assert not os.path.isdir(settings_dir) or os.listdir(settings_dir) == []


def test_save_settings_concurrent_writers_never_leave_unparseable_file(isolated_settings_path):
    """Hammers save_settings() from many real OS threads at once -- far more
    aggressive than two sequential calls close together. Before the atomic-
    write fix this could (rarely, but reproducibly under load) leave a
    truncated/interleaved, genuinely unparseable settings.json on disk if the
    process were inspected mid-run; the assertion here checks the file
    *after* every writer has finished, which must always be valid JSON
    matching whichever writer happened to finish last -- os.replace()
    guarantees every reader sees a complete file, never a partial one."""
    import threading

    settings_dir = os.path.dirname(isolated_settings_path)
    stop = threading.Event()

    def writer(tag):
        i = 0
        while not stop.is_set():
            s = dict(store.DEFAULT_SETTINGS)
            s["output_dir"] = f"{tag}-{i}" * 50
            store.save_settings(s)
            i += 1

    threads = [threading.Thread(target=writer, args=(f"T{n}",)) for n in range(8)]
    for t in threads:
        t.start()
    stop.wait(1.5)
    stop.set()
    for t in threads:
        t.join(timeout=5)

    with open(isolated_settings_path, "r", encoding="utf-8") as f:
        content = f.read()
    parsed = json.loads(content)  # must never raise json.JSONDecodeError
    assert parsed["output_dir"].startswith("T")
    # no abandoned .tmp files left behind by a losing writer
    leftovers = [n for n in os.listdir(settings_dir) if n != "settings.json"]
    assert leftovers == []
