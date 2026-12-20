"""installer\\lang\\scribby-<code>.isl: one text file per installer language, same message set as English."""
import re

import pytest

from installer_texts import LANG_DIR, compile_scratch, iscc_path, language_entries, messages
from iss_helpers import iss, sections  # noqa: F401

# Inno messages that only the downloaded hi/zh_CN base files lack, so only their own files add them (task 7).
INNO_MESSAGES_ADDED_ONLY_FOR = set("""
    AbortRetryIgnoreCancel AbortRetryIgnoreIgnore AbortRetryIgnoreRetry AbortRetryIgnoreSelectAction
    ArchiveIncorrectPassword ArchiveIsCorrupted ArchiveUnsupportedFormat ButtonStopDownload ButtonStopExtraction
    ComponentsDiskSpaceGBLabel DiskSpaceGBLabel DownloadingLabel2 ErrorDownloadAborted ErrorDownloadFailed
    ErrorDownloadSizeFailed ErrorDownloading ErrorExtracting ErrorExtractionAborted ErrorExtractionFailed
    ErrorFileSize ErrorProgress ExistingFileNewer2 ExistingFileNewerKeepExisting ExistingFileNewerOverwriteExisting
    ExistingFileNewerOverwriteOrKeepAll ExistingFileNewerSelectAction ExistingFileReadOnly2
    ExistingFileReadOnlyKeepExisting ExistingFileReadOnlyRetry ExtractingLabel
    FileAbortRetryIgnoreIgnoreNotRecommended FileAbortRetryIgnoreSkipNotRecommended FileExists2
    FileExistsKeepExisting FileExistsOverwriteExisting FileExistsOverwriteOrKeepAll FileExistsSelectAction
    PrepareToInstallNeedsRestart PrivilegesRequiredOverrideAllUsers PrivilegesRequiredOverrideAllUsersRecommended
    PrivilegesRequiredOverrideCurrentUser PrivilegesRequiredOverrideCurrentUserRecommended
    PrivilegesRequiredOverrideInstruction PrivilegesRequiredOverrideText1 PrivilegesRequiredOverrideText2
    PrivilegesRequiredOverrideTitle RetryCancelCancel RetryCancelRetry RetryCancelSelectAction
    SourceVerificationFailed StatusDownloadFiles StopDownload StopExtraction UninstallDisplayNameMark
    UninstallDisplayNameMark32Bit UninstallDisplayNameMark64Bit UninstallDisplayNameMarkAllUsers
    UninstallDisplayNameMarkCurrentUser UninstallDisplayNameMarks VerificationFileHashIncorrect
    VerificationFileNameIncorrect VerificationFileSizeIncorrect VerificationFileTagIncorrect
    VerificationKeyNotFound VerificationSignatureDoesntExist VerificationSignatureInvalid
""".split())
# The only allowed ISCC warnings: the downloaded Hindi.isl is kept unchanged and still carries
# entries that Inno 5.5.3+ dropped. A warning gone after an Inno update is fine; a new one is not.
_HINDI_DROPPED = "MissingWOW64APIs|EntryAbortRetryIgnore|FileAbortRetryIgnore2?|ExistingFileReadOnly|FileExists|ExistingFileNewer"
ALLOWED_WARNINGS = [
    re.compile(r'Warning: The \[LangOptions\] section directive "(TitleFontSize|CopyrightFontSize)" '
               r"is obsolete and ignored in this version of Inno Setup\."),
    re.compile(rf'Warning: Message name "({_HINDI_DROPPED})" in "[^"]*\\Hindi\.isl" '
               r"is not recognized by this version of Inno Setup\. Ignoring\."),
]
DECIMAL_SEP = {"en": ".", "ru": ",", "zh_CN": ".", "hi": ".", "es": ",", "fr": ",", "ar": ".", "pt_BR": ",", "de": ","}


def _by_code(found):
    result = {}
    for (code, name), value in found.items():
        result.setdefault(code, {})[name] = value
    return result


def test_every_language_has_its_text_file(iss):
    entries = language_entries(iss)
    # A text file not wired into [Languages] would pass every other test unused.
    assert {f"scribby-{name}.isl" for name, _files in entries} == {p.name for p in LANG_DIR.glob("scribby-*.isl")}
    for name, files in entries:
        assert files.split(",")[1] == rf"{{#LangDir}}\scribby-{name}.isl", name
        path = LANG_DIR / f"scribby-{name}.isl"
        assert path.read_bytes().startswith(b"\xef\xbb\xbf"), path.name


@pytest.mark.parametrize("section", ["CustomMessages", "Messages"])
def test_all_languages_have_the_english_message_set(section):
    by_code = _by_code(messages(section))
    english = set(by_code["en"])
    for code, found in by_code.items():
        extra = INNO_MESSAGES_ADDED_ONLY_FOR if section == "Messages" and code in ("hi", "zh_CN") else set()
        assert set(found) - extra == english, code


@pytest.mark.parametrize("section", ["CustomMessages", "Messages"])
def test_placeholders_and_hotkeys_match_english(section):
    def shape(text):
        # A hotkey & stands before a letter; en UnLeftMic has a plain "Privacy & security".
        hotkeys = len(re.findall(r"&(?=\w)", text.replace("&&", "")))
        return sorted(re.findall(r"%[1-9]", text)), text.count("%n"), hotkeys

    by_code = _by_code(messages(section))
    for code, found in by_code.items():
        for name, value in found.items():
            if name in by_code["en"]:
                assert shape(value) == shape(by_code["en"][name]), f"{code}.{name}"


def test_no_bidi_isolates():
    # Segoe UI (Inno's dialog font) has no glyphs for LRI/RLI/FSI/PDI: they show as boxes. Use LRM/RLM.
    for (code, name), value in messages().items():
        assert not re.search("[\u2066-\u2069]", value), f"{code}.{name}"


def test_decimal_separator_per_language():
    for (code, name), value in messages().items():
        if name == "UnDecimalSep":
            assert value == DECIMAL_SEP[code], code


def test_no_texts_left_in_iss(iss):
    assert not {"messages", "custommessages"} & set(sections(iss))
    used = set(re.findall(r"CustomMessage\('(\w+)'\)", iss)) | set(re.findall(r"\{cm:(\w+)", iss))
    english = {name for code, name in messages() if code == "en"}
    assert used and not used - english, sorted(used - english)


def test_iscc_compiles_without_warnings(tmp_path):
    if iscc_path() is None:
        pytest.skip("Inno Setup 6 is not installed")
    rc, out = compile_scratch(tmp_path)
    assert rc == 0, out[-3000:]
    warnings = [ln.strip() for ln in out.splitlines() if "Warning" in ln]
    assert [w for w in warnings if not any(p.fullmatch(w) for p in ALLOWED_WARNINGS)] == []
