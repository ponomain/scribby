"""installer\\scribby.iss: static checks of the Inno Setup script.

Nothing is compiled or run here; the tests read the script as text and pin
the decisions the installer plan makes binding (per-user, no HKLM, Inno's
uninstaller only as a window shell around uninstall.ps1, no shortcuts, the pinned Python, the setup.ps1 contract, the
exit-code screens, the texts in English and Russian, no HF token).
"""

import re
from pathlib import Path

import pytest

import installer_texts
from iss_helpers import ISS, UNINSTALL_KEY, iss, routine as _routine, sections as _sections  # noqa: F401

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _messages(text):
    return {k: v for k, v in installer_texts.messages().items() if k[0] in ("en", "ru")}
UX_TABLE_HEADING = "## Тексты задачи 10"


def _ux_table_doc():
    """The git-ignored local doc holding the installer text table, or None.
    Found by its heading, so no private file name is written here."""
    for p in sorted(PROJECT_ROOT.glob("*.md")):
        if UX_TABLE_HEADING in p.read_text(encoding="utf-8", errors="replace"):
            return p
    return None

PY_URL = (
    "https://github.com/astral-sh/python-build-standalone/releases/download/20261124/"
    "cpython-3.12.16%2B20261124-x86_64-pc-windows-msvc-install_only_stripped.tar.gz"
)
PY_SHA256 = "96694b50dcfde13d56e40346ddaa552a9cd650290e9b933cecf83c1d82226960"
# The windowed uninstaller, whose [Code] runs uninstall.ps1.
UNINSTALL_STRING = '"{uninstallexe}" /SILENT /SCRIBBYUI'
NO_NVIDIA_EN = (
    "No NVIDIA graphics card was found. Scribby is built and tested for NVIDIA graphics cards. "
    "Without one, the program will automatically transcribe on the processor instead — this "
    "is much slower and has not been fully tested yet. Summaries will also run on the processor, "
    "only slower."
)
NO_NVIDIA_RU = (
    "Видеокарта NVIDIA не найдена. Scribby сделан и проверен для видеокарт NVIDIA. Без неё "
    "программа сама выберет расшифровку на процессоре — это намного медленнее и пока "
    "проверено не полностью. Пересказ тоже пойдёт на процессоре, только медленнее."
)





def _setup_directives(text):
    found = {}
    for line in _sections(text)["setup"].splitlines():
        m = re.match(r"^(\w+)=(.*)$", line.strip())
        if m:
            found[m.group(1)] = m.group(2)
    return found


# --- the plan's seven tests -------------------------------------------------


def test_iss_never_touches_hklm(iss):
    assert "HKLM" not in iss and "HKEY_LOCAL_MACHINE" not in iss
    assert "HKA" not in iss  # HKA = HKLM in admin install mode


def test_iss_is_per_user_with_the_inno_uninstaller_shell(iss):
    setup = _setup_directives(iss)
    assert setup["AppId"] == "Scribby"
    assert setup["DefaultDirName"] == "{userpf}\\Scribby"
    assert setup["PrivilegesRequired"] == "lowest"
    assert "PrivilegesRequiredOverridesAllowed" not in setup  # no "install for all users" dialog
    assert setup["Uninstallable"] == "yes"  # windows only; uninstall.ps1 deletes
    assert setup["CreateUninstallRegKey"] == "no"
    assert setup["SetupLogging"] == "no"
    assert setup["DisableDirPage"] == "yes"
    assert setup["ArchitecturesAllowed"] == "x64os"
    assert setup["MinVersion"] == "10.0.22000"


def test_iss_python_pin(iss):
    assert PY_SHA256 in iss and "3.12.16" in iss
    assert PY_URL in iss
    assert '#define PyVersion "3.12.16"' in iss
    assert f'#define PySha256 "{PY_SHA256}"' in iss
    # Downloaded with the hash checked by Inno, then handed to the helper.
    assert "DownloadPage.Add('{#PyUrl}', 'python.tar.gz', '{#PySha256}')" in iss
    assert "-Action InstallPython" in iss and "-Action CheckPython" in iss


def test_iss_creates_no_shortcuts(iss):
    assert not re.search(r"^\s*\[Icons\]", iss, re.M | re.I)
    assert "icons" not in _sections(iss)


def test_iss_uninstall_string_points_to_uninstall_ps1(iss):
    # The Installed apps entry starts unins000.exe, whose [Code] runs uninstall.ps1.
    code = _sections(iss)["code"]
    assert "UnScript := UnRoot + '\\uninstall.ps1';" in code
    assert "'-NoProfile -ExecutionPolicy Bypass -File ' + Q(UnScript)" in code


def test_iss_passes_installer_flags_to_setup(iss):
    assert "-FromInstaller" in iss and "-RepairBroken" in iss
    code = _sections(iss)["code"]
    assert "-FromInstaller -RepairBroken -CreateShortcut -PythonExe" in code
    assert "\\setup.ps1" in code and "\\python\\python.exe" in code
    # NET-5: after the private Python was replaced, EVERY run (also each Retry)
    # passes -RecreateStale, which rebuilds only venvs that Python did not build.
    # Plain -Recreate is never passed: a retry would delete the venv312 (with
    # torch) that the previous, failed run had just built.
    assert re.search(
        r"if RecreateStale then\s*\n\s*begin\s*\n\s*Params := Params \+ ' -RecreateStale';", code
    ), "the -RecreateStale parameter is not appended conditionally"
    assert "' -Recreate'" not in code
    assert "RecreatePending" not in code
    assert "RunSetupOnce(PythonReplaced, CleanEnv, Rc)" in code


def test_iss_maps_every_setup_exit_code(iss):
    code = _sections(iss)["code"]
    messages = _messages(iss)
    for rc in (2, 3, 4, 5):
        name = f"MsgErrExit{rc}"
        assert ("en", name) in messages and ("ru", name) in messages
        # The branch may span lines (exit 5 picks MsgErrExit5Damaged or MsgErrExit5),
        # but must not reach into the next case label.
        assert re.search(rf"^\s*{rc}:(?:(?!^\s*\d+:).)*?CustomMessage\('{name}'\)", code, re.M | re.S), name
    assert "CustomMessage('MsgErrExitOther')" in code  # 1, 6 and anything else


# --- additional pins --------------------------------------------------------


def test_iss_every_message_used_exists_in_en_and_ru(iss):
    messages = _messages(iss)
    en = {n for lang, n in messages if lang == "en"}
    ru = {n for lang, n in messages if lang == "ru"}
    assert en == ru, f"only en: {sorted(en - ru)}; only ru: {sorted(ru - en)}"
    used = set(re.findall(r"CustomMessage\('(\w+)'\)", iss)) | set(re.findall(r"\{cm:(\w+)", iss))
    assert used, "the script uses no custom messages"
    missing = sorted(used - en)
    assert not missing, f"messages used but not defined: {missing}"
    for (lang, name), value in messages.items():
        assert value.strip(), f"{lang}.{name} is empty"


def test_iss_writes_only_the_hkcu_uninstall_key(iss):
    lines = [ln for ln in _sections(iss)["registry"].splitlines() if ln.strip() and not ln.startswith(";")]
    assert lines
    for ln in lines:
        assert ln.startswith(f'Root: HKCU; Subkey: "{UNINSTALL_KEY}";'), ln
    names = set(re.findall(r'ValueName: "(\w+)"', "\n".join(lines)))
    # EstimatedSize is measured after setup.ps1 ([Code] WriteEstimatedSize), not a constant here.
    assert names == {
        "DisplayName", "DisplayVersion", "Publisher", "DisplayIcon", "InstallLocation",
        "NoModify", "NoRepair", "UninstallString", "QuietUninstallString",
    }
    assert 'ValueName: "DisplayVersion"; ValueData: "{#AppVersion}"' in iss
    assert 'ValueName: "InstallLocation"; ValueData: "{app}"' in iss
    assert 'ValueType: dword; ValueName: "NoModify"; ValueData: 1' in iss
    assert 'ValueType: dword; ValueName: "NoRepair"; ValueData: 1' in iss


def test_iss_uninstall_string_is_verbatim(iss):
    m = re.search(r'ValueName: "UninstallString"; ValueData: "((?:[^"]|"")*)"', iss)
    assert m, "no UninstallString value"
    assert m.group(1).replace('""', '"') == UNINSTALL_STRING


def test_iss_requires_build_defines(iss):
    for name in ("AppVersion", "MinDriverMajor", "StageDir"):
        assert re.search(rf"^#ifndef {name}\s*\n\s*#error .+\n#endif", iss, re.M), name


def test_iss_never_mentions_hf_token(iss):
    assert "HF_TOKEN" not in iss.upper() and "HUGGING_FACE_HUB_TOKEN" not in iss.upper()
    sections = _sections(iss)
    for name, body in sections.items():
        if name == "custommessages":
            continue
        # Code comments included: the installer never reads, asks or passes a
        # token. The uninstaller only opens the token web page (plan §3,
        # "Left on purpose"): these exact lines, each exactly once, are the
        # only exception (no broad substring exemptions).
        for allowed in TOKEN_PAGE_LINES:
            if name == "code":
                assert body.count(allowed) == 1, allowed
            body = body.replace(allowed, "")
        assert "token" not in body.lower(), f"[{name}] mentions a token"
    code = sections["code"]
    # The one web address the [Code] knows, and the only thing it opens with
    # the shell's "open" verb; the only environment variable it reads is TEMP.
    assert iss.count(TOKEN_PAGE_LINES[0]) == 1
    assert len(re.findall(r"https?://", code)) == 1
    assert re.findall(r"ShellExec\('open', ([^,]+),", code) == ["TokenPageUrl"]
    assert len(re.findall(r"ShellExec\(", code)) == 2  # + the notepad log viewer
    assert "ShellExec('', ExpandConstant('{win}\\notepad.exe'), '\"' + LogPath + '\"'," in code
    assert set(re.findall(r"GetEnv\(([^)]*)\)", code)) == {"'TEMP'"}
    # The only mentions: the finish text telling the user Scribby asks later,
    # and the uninstaller's "revoke it" line and its button.
    mentions = {n for (lang, n), v in _messages(iss).items() if "token" in v.lower()}
    assert mentions <= {"MsgFinishModels", "UnLeftToken", "UnBtnToken"}


# The uninstaller's token-page button: the complete lines allowed to say "token".
TOKEN_PAGE_LINES = (
    "  TokenPageUrl = 'https://huggingface.co/settings/tokens';",
    "procedure TokenPageClick(Sender: TObject);",
    "  WriteLog('user: open token page');",
    "  ShellExec('open', TokenPageUrl, '', '', SW_SHOWNORMAL, ewNoWait, Rc);",
    "      LeftBtn := NewUnButton(Form, CustomMessage('UnBtnToken'), mrNone);",
    "      LeftBtn.OnClick := @TokenPageClick;",
    "    '• ' + CustomMessage('UnLeftToken') + #13#10 +",
)


def test_iss_no_nvidia_text_and_policy(iss):
    messages = _messages(iss)
    assert messages[("en", "MsgWarnNoNvidia")] == NO_NVIDIA_EN
    assert messages[("ru", "MsgWarnNoNvidia")] == NO_NVIDIA_RU
    assert "Summaries will most likely not work" not in iss
    assert "скорее всего, работать не будет" not in iss
    assert '#define NoNvidiaPolicy "warn"' in iss


def test_iss_status_line_shows_only_stage_texts(iss):
    # One writer of the status line, and every caller passes a fixed text:
    # a raw setup.ps1 line ("run .\setup.ps1 again") never becomes the status.
    code = _sections(iss)["code"]
    assert len(re.findall(r"WizardForm\.StatusLabel\.Caption\s*:=", code)) == 1
    calls = re.findall(r"^\s*SetStatus\((.*)\);", code, re.M)  # calls, not the declaration
    assert calls
    for arg in calls:
        assert "CustomMessage('Msg" in arg, arg
    # The uninstaller's progress window: one writer, fixed texts too.
    assert len(re.findall(r"UninstallProgressForm\.StatusLabel\.Caption\s*:=", code)) == 1
    assert len(re.findall(r"StatusLabel\.Caption\s*:=", code)) == 2
    calls = re.findall(r"^\s*SetUnStatus\((.*)\);", code, re.M)
    assert calls
    for arg in calls:
        assert "CustomMessage('Un" in arg, arg


def test_iss_files_section(iss):
    files = _sections(iss)["files"]
    assert ('Source: "{#StageDir}\\*"; DestDir: "{app}"; '
            'Flags: recursesubdirs ignoreversion uninsneveruninstall') in files
    # The helper and the new manifest go to {tmp} only.
    assert re.search(r'installer-helper\.ps1".*Flags: dontcopy', files)
    assert re.search(r'uninstall-manifest\.txt".*Flags: dontcopy', files)


def test_iss_powershell_runs_with_bypass_only_on_its_command_line(iss):
    code = _sections(iss)["code"]
    assert "Set-ExecutionPolicy" not in iss
    launches = re.findall(r"'([^']*)-ExecutionPolicy Bypass -File", code)
    assert len(launches) == 3  # helper + setup.ps1 + uninstall.ps1
    for prefix in launches:
        assert "-NoProfile" in prefix, prefix
    assert "{sys}\\WindowsPowerShell\\v1.0\\powershell.exe" in code


def test_iss_log_name_is_unpredictable_and_never_appended_to_an_existing_file(iss):
    code = _sections(iss)["code"]
    body = _routine(code, "NewLogPath")
    # scribby-installer-<yyyymmdd-hhnnss>-<random hex>.log: still matches
    # uninstall.ps1's "scribby-installer-*.log".
    assert re.search(r"'scribby-installer-' \+ GetDateTimeString\('yyyymmdd-hhnnss'.*\+\s*'-'\s*\+.*Random\(.*\+ '\.log'", body, re.S), body
    assert "FileExists(" in body
    # The file is created fresh (no append) before any line is appended.
    assert "SaveStringsToUTF8FileWithoutBOM(Result, Lines, False)" in body
    init = _routine(code, "InitializeSetup")
    assert "LogPath := NewLogPath(" in init and "GetEnv('TEMP')" in init


def test_iss_refuses_a_custom_install_folder(iss):
    code = _sections(iss)["code"]
    body = _routine(code, "PrepareToInstall")
    assert "CompareText(RemoveBackslashUnlessRoot(ExpandConstant('{app}')), AppRoot) <> 0" in body
    assert "CustomMessage('MsgErrCustomDir')" in body
    messages = _messages(iss)
    assert ("en", "MsgErrCustomDir") in messages and ("ru", "MsgErrCustomDir") in messages


def test_iss_children_run_in_the_temp_folder(iss):
    code = _sections(iss)["code"]
    calls = re.findall(r"ExecAndLogOutput\((.*?)\);", code, re.S)
    assert len(calls) == 2  # setup.ps1 + uninstall.ps1
    for call in calls:
        assert "ExpandConstant('{tmp}'), SW_HIDE" in call, call
    helper = re.findall(r"CreateProcess\((.*?)\) = 0 then", code, re.S)
    assert len(helper) == 1 and "ExpandConstant('{tmp}'), SI, PI" in helper[0], helper


def test_iss_helper_runs_have_a_time_limit(iss):
    """VM run 2026-12-20: a hung helper kept the wizard waiting forever."""
    code = _sections(iss)["code"]
    body = _routine(code, "RunHelper")
    assert "ExecAndLogOutput" not in body
    # Started suspended, put in a job, and the whole job stopped past the
    # deadline or on Cancel (CancelButtonClick sets HelperCancelled).
    assert "CREATE_SUSPENDED" in body and "AssignProcessToJobObject(Job, PI.hProcess)" in body
    assert re.search(r"if HelperCancelled then.*?TicksSince\(Start\) >= TimeoutSec \* 1000 then"
                     r".*?TerminateJobObject\(Job, 1\)", body, re.S)
    assert "HelperCancelled := True;" in _routine(code, "CancelButtonClick")
    # A stopped helper is a failure with no result lines.
    assert re.search(r"if Stopped <> '' then\s*HelperLines\.Clear", body)
    assert "Result := True;" in body.split("else if GetExitCodeProcess")[1]
    # Back/Next off during the run and restored in finally: no nested run.
    assert body.index("WizardForm.NextButton.Enabled := False;") < body.index("try")
    assert "WizardForm.NextButton.Enabled := NextWas;" in body.split("finally")[1]
    calls = re.findall(r"RunHelper\('-Action (\w+).*?, (\w+), Rc\)", code, re.S)
    assert sorted(a for a, _ in calls) == sorted(
        ["UiLanguage", "CompareVersion", "Preflight", "CheckPython", "InstallPython", "PruneStale"])
    for _action, limit in calls:
        assert re.search(rf"^\s*{limit} = \d+;", code, re.M), limit


def test_iss_helper_records_fully_set_before_create_process(iss):
    """Zeroing of Pascal Script local records is unverified, so RunHelper sets
    every declared field; stdin is a real NUL handle, not an unset 0."""
    code = _sections(iss)["code"]
    body = _routine(code, "RunHelper")
    before = body[:body.index("if CreateProcess(")]
    for rec, var in (("TSecurityAttributes", "SA"), ("TStartupInfo", "SI")):
        decl = re.search(rf"{rec} = record(.*?)end;", code, re.S).group(1)
        fields = re.findall(r"(\w+)\s*[,:]", re.sub(r"\{.*?\}", "", decl))
        assert len(fields) == (3 if var == "SA" else 17), fields
        for field in fields:
            assert re.search(rf"^\s*{var}\.{field} := ", before, re.M), f"{var}.{field}"
    assert re.search(r"HIn := CreateFile\('NUL', GENERIC_READ,.*?, SA, OPEN_EXISTING", before)
    assert "SI.hStdInput := HIn;" in before
    assert "CloseHandle(HIn);" in body.split("finally")[1]


def test_iss_app_dir_literal_matches_code(iss):
    # InitializeSetup needs the folder before {app} exists; same literal.
    assert "ExpandConstant('{userpf}\\Scribby')" in _sections(iss)["code"]


BASE_ISL = {
    "en": "compiler:Default.isl", "ru": r"compiler:Languages\Russian.isl",
    "zh_CN": r"{#LangDir}\ChineseSimplified.isl", "hi": r"{#LangDir}\Hindi.isl",
    "es": r"compiler:Languages\Spanish.isl", "fr": r"compiler:Languages\French.isl",
    "ar": r"compiler:Languages\Arabic.isl", "pt_BR": r"compiler:Languages\BrazilianPortuguese.isl",
    "de": r"compiler:Languages\German.isl",
}


def test_iss_languages_match_the_app(iss):
    entries = installer_texts.language_entries(iss)
    assert [name for name, _files in entries] == [code for code, _name in installer_texts.app_ui_locales()]
    for name, files in entries:
        assert files == rf"{BASE_ISL[name]},{{#LangDir}}\scribby-{name}.isl", name


def test_iss_texts_match_ux_table(iss):
    doc = _ux_table_doc()
    if doc is None:
        pytest.skip("the local installer text table is not in this checkout")
    plan = doc.read_text(encoding="utf-8")
    section = plan[plan.index(UX_TABLE_HEADING):]
    rows = re.findall(r"^\| (Msg\w+) \| (.*?) \| (.*?) \|$", section, re.M)
    assert len(rows) >= 58
    messages = _messages(iss)
    for name, en, ru in rows:
        assert messages.get(("en", name)) == en, name
        assert messages.get(("ru", name)) == ru, name


# --- review follow-ups --------------------------------------------------------


def test_iss_older_version_refuses_in_initialize_setup(iss):
    body = _routine(_sections(iss)["code"], "InitializeSetup")
    m = re.search(r"if VersionState = 'OLDER' then\s*begin(.*?)\bend\b", body, re.S)
    assert m, "no OLDER branch in InitializeSetup"
    assert "Result := False;" in m.group(1)
    assert "CustomMessage('MsgDowngradeTitle')" in m.group(1)
    # A failed or timed-out check with Scribby installed asks Retry/Close
    # instead of going on as a repair (it could hide a newer install).
    m = re.search(r"if \(Line <> ''\) or not FileExists\(AppRoot \+ '\\scribby_version\.py'\) then\s*Break;"
                  r"(.*?)until False;", body, re.S)
    assert m, "no retry loop for a failed version check"
    assert "MB_RETRYCANCEL" in m.group(1) and "Result := False;" in m.group(1)

def test_iss_refuses_elevated_run_first(iss):
    body = _routine(_sections(iss)["code"], "InitializeSetup")
    m = re.search(r"if IsAdmin then\s*begin(.*?)\bend;", body, re.S)
    assert m, "no IsAdmin refusal"
    assert "CustomMessage('MsgErrElevated')" in m.group(1)
    assert "Result := False;" in m.group(1) and "Exit;" in m.group(1)
    # Before the log, the helper extraction and any helper run.
    assert body.index("if IsAdmin then") < body.index("ExtractTemporaryFile")
    assert body.index("if IsAdmin then") < body.index("RunHelper(")
    messages = _messages(iss)
    assert ("en", "MsgErrElevated") in messages and ("ru", "MsgErrElevated") in messages


def test_iss_prune_stale_and_install_python_run_in_their_steps(iss):
    code = _sections(iss)["code"]
    step = _routine(code, "CurStepChanged")
    install_branch = step[step.index("if CurStep = ssInstall then"):step.index("ssPostInstall")]
    assert "-Action PruneStale" in install_branch
    assert code.count("-Action PruneStale") == 1
    assert "else if CurStep = ssPostInstall then\n    DoPostInstall" in step.replace("\r\n", "\n")
    assert code.count("-Action InstallPython") == 1
    assert "-Action InstallPython" in _routine(code, "DoPostInstallSteps")


def test_iss_launch_entry_only_after_success(iss):
    run = [ln for ln in _sections(iss)["run"].splitlines() if ln.strip() and not ln.startswith(";")]
    assert len(run) == 1
    assert "Flags: postinstall nowait skipifsilent; Check: SetupSucceeded" in run[0]
    assert "SetupSucceeded" in _sections(iss)["code"]


def test_iss_never_elevates_or_uses_a_bare_powershell(iss):
    low = iss.lower()
    assert "runascurrentuser" not in low and "runasoriginaluser" not in low
    assert "'runas'" not in low and '"runas"' not in low
    code = _sections(iss)["code"]
    # Every powershell.exe in the code comes from an absolute system path
    # (Sysnative: the helper's CreateProcess from 32-bit Setup in 64-bit mode).
    for m in re.finditer(r"powershell\.exe", code, re.I):
        start = code.rfind("'", 0, m.start())
        assert code[start:m.end()] in (
            "'{sys}\\WindowsPowerShell\\v1.0\\powershell.exe",
            "'{win}\\Sysnative\\WindowsPowerShell\\v1.0\\powershell.exe"), code[start:m.end()]
    # Only ExecAndLogOutput (and ShellExec for notepad / the token page), except
    # the one detached cleanup of the uninstaller's temporary copy.
    assert len(re.findall(r"\bExec\(", code)) == 1
    assert re.search(r"\bExec\(", _routine(code, "StartTempCleanup"))


def test_iss_cancel_is_off_during_the_install_phase(iss):
    code = _sections(iss)["code"]
    post = _routine(code, "DoPostInstall")
    assert "WizardForm.CancelButton.Enabled := False;" in post
    assert "DoPostInstallSteps;" in post and "finally" in post
    cancel = _routine(code, "CancelButtonClick")
    assert re.search(r"if CurPageID = wpInstalling then\s*\n\s*Cancel := False", cancel)


# --- installer task 15 findings (UX-1, UX-3, UX-4, details button) -------------


def test_iss_error_title_before_install_says_not_finished(iss):
    """UX-3: the Python download fails before any file is installed; its
    error screen must not say "not installed completely"."""
    code = _sections(iss)["code"]
    pre = _routine(code, "PreparePython")
    assert "ErrorScreen(CustomMessage('MsgErrTitleNotStarted')" in pre
    assert "CustomMessage('MsgErrTitle')" not in pre
    # After the file copy (Python unpack, setup.ps1) the old title stays.
    post = _routine(code, "DoPostInstallSteps")
    assert post.count("ErrorScreen(CustomMessage('MsgErrTitle')") == 1  # Python unpack
    assert post.count("ErrorScreenChoice(CustomMessage('MsgErrTitle')") == 1  # setup.ps1
    messages = _messages(iss)
    assert messages[("en", "MsgErrTitleNotStarted")] == "The installation didn't finish"
    assert messages[("ru", "MsgErrTitleNotStarted")] == "Установка не завершена"


def test_iss_log_path_is_the_long_form(iss):
    """UX-4: %TEMP% is an 8.3 path when the account name has a space."""
    code = _sections(iss)["code"]
    assert "external 'GetLongPathNameW@kernel32.dll stdcall'" in code
    assert "LogPath := NewLogPath(LongPathOf(TempDir));" in _routine(code, "InitializeSetup")


def test_iss_details_button_works_while_setup_runs(iss):
    """Bug 6: Exec* disables the wizard (TWindowDisabler); the setup.ps1 line
    callback re-enables the wizard window so "Show details" can be clicked."""
    code = _sections(iss)["code"]
    assert "external 'EnableWindow@user32.dll stdcall'" in code
    assert "EnableWindow(WizardForm.Handle, 1);" in _routine(code, "OnSetupLine")
    assert code.count("EnableWindow(") == 3  # the declaration + this call + the uninstaller's
    assert "EnableWindow(UninstallProgressForm.Handle, 1);" in _routine(code, "OnUninstallLine")
    # What makes that safe: no cancel and no other click target in this phase.
    assert "WizardForm.CancelButton.Enabled := False;" in _routine(code, "DoPostInstall")
    assert re.search(r"begin\s*DetailsMemo\.Visible := not DetailsMemo\.Visible;", _routine(code, "DetailsClick"))


def test_iss_welcome_text_is_never_cut_off(iss):
    """UX-1: a welcome text taller than the label's room moves into a
    scrolling read-only box instead of being cut off."""
    code = _sections(iss)["code"]
    fit = _routine(code, "FitWelcomeText")
    assert "WizardForm.AdjustLabelHeight(Lbl);" in fit
    assert "Memo.ScrollBars := ssVertical;" in fit and "Memo.ReadOnly := True;" in fit
    assert "Memo.Text := Lbl.Caption;" in fit and "Lbl.Visible := False;" in fit
    init = _routine(code, "InitializeWizard")
    assert init.index("CustomMessage('MsgWelcomeBody')") < init.index("FitWelcomeText;")
    assert init.index("CustomMessage('MsgUpdateBody')") < init.index("FitWelcomeText;")
    assert init.index("CustomMessage('MsgRepairBody')") < init.index("FitWelcomeText;")


def test_iss_torch_file_host_is_a_warning_not_a_block(iss):
    """User decision 2026-12-07: WARN|no_torch_files|<host> (an unreachable
    PyTorch file host) shows a warning naming the host and lets the install
    go on; it never adds to the blocking texts."""
    code = _sections(iss)["code"]
    pre = _routine(code, "RunPreflight")
    warn_part = pre[pre.index("else if Kind = 'WARN' then"):]
    block_part = pre[pre.index("else if Kind = 'BLOCK' then"):pre.index("else if Kind = 'WARN' then")]
    assert "Code = 'no_torch_files'" in warn_part
    assert "FmtMessage(CustomMessage('MsgWarnNoTorchFiles'), [FieldOf(Line, 2)])" in warn_part
    assert "no_torch_files" not in block_part
    messages = _messages(iss)
    for lang, words in (("en", ("speech engine", "firewall")), ("ru", ("распознавания речи", "файрвол"))):
        text = messages[(lang, "MsgWarnNoTorchFiles")]
        assert text.count("%1") >= 2, lang  # names the host
        assert all(w in text for w in words), lang


# --- T16 package 4: damaged install (findings 26, 27, 28) -----------------------


def test_iss_reinstall_cleanly_only_on_exit_5_for_the_named_venv(iss):
    """Finding 26, user decision 1 = b: a venv left by a killed run can hold
    truncated package files that pip counts as installed, so Retry repeats
    exit 5. The error screen then offers "Reinstall cleanly", which reruns
    setup.ps1 with -RecreateVenv for the venv setup.ps1 named; nothing is
    ever rebuilt without that click (NET-5 stays: a retry keeps torch)."""
    code = _sections(iss)["code"]
    post = _routine(code, "DoPostInstallSteps")
    assert "(Rc = 5) and (BrokenEnv <> '')" in post
    assert re.search(r"if Choice = ErrChoiceClean then\s*\n\s*CleanEnv := BrokenEnv;", post), post
    # Used for one run only, then back to a plain retry.
    run_at = post.index("Ok := RunSetupOnce(PythonReplaced, CleanEnv, Rc);")
    assert post.index("CleanEnv := '';", run_at) < post.index("if Ok and (Rc = 0) then", run_at)
    run = _routine(code, "RunSetupOnce")
    assert re.search(r"if \(CleanEnv = 'venv312'\) or \(CleanEnv = 'venv_gui'\) then\s*\n\s*begin\s*\n"
                     r"\s*Params := Params \+ ' -RecreateVenv ' \+ CleanEnv;", run), run
    line = _routine(code, "OnSetupLine")
    assert "'[BROKEN-ENV] '" in line
    assert "if (T = 'venv312') or (T = 'venv_gui') then" in line
    # The button exists only on the setup.ps1 error screen.
    assert code.count("CustomMessage('MsgBtnReinstallClean')") == 2  # width + caption
    assert "CustomMessage('MsgBtnReinstallClean')" in _routine(code, "ErrorScreenChoice")
    assert re.search(r"ErrorScreenChoice\(Title, Body, False, False\)", _routine(code, "ErrorScreen"))
    messages = _messages(iss)
    assert messages[("en", "MsgBtnReinstallClean")] == "Reinstall &cleanly"
    assert messages[("ru", "MsgBtnReinstallClean")] == "Переустановить &начисто"
    assert "Reinstall cleanly" in messages[("en", "MsgErrExit5")]
    assert "Переустановить начисто" in messages[("ru", "MsgErrExit5")]


def test_iss_damaged_packages_make_reinstall_the_default(iss):
    line = _routine(_sections(iss)["code"], "OnSetupLine")
    assert "Pos('is not supported on this platform', T) > 0" in line
    screen = _routine(_sections(iss)["code"], "ErrorScreenChoice")
    assert re.search(r"if CleanDefault then\s*\n\s*begin\s*\n\s*RetryBtn\.Default := False;\s*\n\s*CleanBtn\.Default := True;",
                     screen), screen


def test_iss_shows_up_to_three_pip_check_lines(iss):
    """Finding 27: the exit-5 screen shows the pip check problems, not only
    the log path."""
    code = _sections(iss)["code"]
    line = _routine(code, "OnSetupLine")
    assert "InCheckStage := (T = '[STAGE] engine 4/4') or (T = '[STAGE] gui 4/4');" in line
    assert "if CheckLineCount <= 3 then" in line
    assert "Pos('No broken requirements', T) <> 1" in line
    exit_text = _routine(code, "SetupExitText")
    assert "Result := FmtMessage(CustomMessage('MsgErrExit5'), [CheckDetailsAndLog]);" in exit_text
    assert "Result := FmtMessage(CustomMessage('MsgErrExit5Damaged'), [CheckDetailsAndLog])" in exit_text
    assert "FmtMessage(CustomMessage('MsgErrDetails'), [CheckLines])" in _routine(code, "CheckDetailsAndLog")
    messages = _messages(iss)
    assert messages[("en", "MsgErrDetails")] == "Technical details:%n%1"
    assert messages[("ru", "MsgErrDetails")] == "Технические подробности:%n%1"


def test_iss_damaged_packages_get_their_own_exit5_text(iss):
    """UX review: when damaged packages make "Reinstall cleanly" the default
    button, the text must not ask for a Retry first (MsgErrExit5Damaged).
    Same condition as ErrorScreenChoice's CleanDefault (exit 5 + a named venv
    + PackagesDamaged)."""
    code = _sections(iss)["code"]
    exit_text = _routine(code, "SetupExitText")
    m = re.search(r"if PackagesDamaged and \(BrokenEnv <> ''\) then\s*\n"
                  r"\s*Result := FmtMessage\(CustomMessage\('MsgErrExit5Damaged'\), \[CheckDetailsAndLog\]\)\s*\n"
                  r"\s*else\s*\n"
                  r"\s*Result := FmtMessage\(CustomMessage\('MsgErrExit5'\), \[CheckDetailsAndLog\]\);", exit_text)
    assert m, exit_text
    # The text is chosen with the same flags the error screen gets.
    post = _routine(code, "DoPostInstallSteps")
    assert "(Rc = 5) and (BrokenEnv <> ''), PackagesDamaged);" in post
    assert post.index("Body := SetupExitText(Rc);") < post.index("ErrorScreenChoice(")
    messages = _messages(iss)
    for lang in ("en", "ru"):
        for name in ("MsgErrExit5", "MsgErrExit5Damaged"):
            assert re.findall(r"%\d", messages[(lang, name)]) == ["%1"], (lang, name)
    assert "Retry won't fix this." in messages[("en", "MsgErrExit5Damaged")]
    assert "Press Retry" not in messages[("en", "MsgErrExit5Damaged")]
    assert "«Повторить» здесь не поможет." in messages[("ru", "MsgErrExit5Damaged")]
    assert "Нажмите «Повторить»" not in messages[("ru", "MsgErrExit5Damaged")]
    assert "Press Retry once." in messages[("en", "MsgErrExit5")]


def test_iss_finish_page_after_failure_has_its_own_text(iss):
    """Finding 28: the finish page has no Retry button, so its text never
    says "press Retry"; the error screen's text stays on the error screen."""
    code = _sections(iss)["code"]
    post = _routine(code, "DoPostInstallSteps")
    assert "FailText := Body" not in post
    assert post.count("FailText := FinishFailText(") == 2
    finish = _routine(code, "FinishFailText")
    assert "CustomMessage('MsgFinishFailBodyDamaged')" in finish and "CustomMessage('MsgFinishFailBody')" in finish
    messages = _messages(iss)
    for name in ("MsgFinishFailBody", "MsgFinishFailBodyDamaged"):
        assert "Retry" not in messages[("en", name)], name
        assert "Повтор" not in messages[("ru", name)], name
    assert messages[("en", "MsgFinishFailBody")] == (
        "Scribby wasn't installed completely.%n%nTo try again, run this installer again — "
        "it continues from where it stopped.%n%n%1")
    # A plain re-run after exit 5 repeats the same check: no "continues" promise.
    assert "continues" not in messages[("en", "MsgFinishFailBodyDamaged")]
    assert "продолжит" not in messages[("ru", "MsgFinishFailBodyDamaged")]


def test_iss_never_shows_an_empty_log_path(iss):
    """Finding 28: no "The installation log is here:" without a path."""
    code = _sections(iss)["code"]
    loc = _routine(code, "LogLocation")
    assert re.search(r"if LogPath = '' then\s*\n\s*Result := ''", loc), loc
    # Every MsgLogLocation goes through LogLocation.
    assert code.count("CustomMessage('MsgLogLocation')") == 1
    pre = _routine(code, "RunPreflight")
    assert "CustomMessage('MsgPreflightHelperFailedNoLog')" in pre
    assert re.search(r"if LogPath = '' then\s*\n\s*PreflightMemo\.Text := CustomMessage\('MsgPreflightHelperFailedNoLog'\)", pre)
    assert "LogBtn.Enabled := LogPath <> '';" in _routine(code, "ErrorScreenChoice")
    finish = _routine(code, "ShowFinish")
    assert "FinishLogButton.Visible := (LogPath <> '') and" in finish
    assert "if LogPath = '' then\n    Exit;" in _routine(code, "OpenLogClick").replace("\r\n", "\n")


# --- T16 package 5 ------------------------------------------------------------


def test_iss_one_stage_scale_without_part_numbers(iss):
    """Finding 30: "part 3 of 4" appeared for the engine and the program
    window. One forward-only scale; no part numbers; both pip checks read
    MsgStageVerify."""
    messages = _messages(iss)
    for lang in ("en", "ru"):
        for name in ("MsgStageEngine", "MsgStageGui", "MsgStageVerify"):
            text = messages[(lang, name)]
            assert "%1" not in text and " of 4" not in text and " из 4" not in text, (lang, name)
    code = _sections(iss)["code"]
    stage = _routine(code, "HandleStage")
    assert "FmtMessage" not in stage
    # Each stage's start value, in the order setup.ps1 prints the stages.
    values = [int(v) for v in re.findall(r"SetProgress\((\d+)\)", stage)]
    assert values == [4, 6, 8, 10, 45, 62, 65, 67, 80, 90, 94, 97], values
    assert stage.count("CustomMessage('MsgStageVerify')") == 2
    assert re.search(r"4: begin SetStatus\(CustomMessage\('MsgStageVerify'\)\); SetProgress\(62\)", stage)
    assert re.search(r"4: begin SetStatus\(CustomMessage\('MsgStageVerify'\)\); SetProgress\(90\)", stage)
    steps = _routine(code, "DoPostInstallSteps")
    assert re.search(r"CustomMessage\('MsgPyUnpacking'\)\);\s*SetProgress\(2\);", steps)
    assert re.search(r"CustomMessage\('MsgStageStarting'\)\);\s*SetProgress\(3\);", steps)
    assert re.search(r"until False;\s*SetProgress\(100\);\s*end;", steps)
    # Forward only, and reset once per installing phase (not per Retry /
    # "Reinstall cleanly", which loop inside DoPostInstallSteps).
    assert "if P > ProgressPos then" in _routine(code, "SetProgress")
    assert len(re.findall(r"(?<!Un)ProgressPos := 0;", code)) == 1
    assert "ProgressPos := 0;" in _routine(code, "PrepareInstallingPage")
    assert steps.index("PrepareInstallingPage;") < steps.index("repeat")


def test_iss_estimated_size_is_measured_after_setup(iss):
    """Finding 31: EstimatedSize was the constant 7700000 KB."""
    entries = [ln for ln in _sections(iss)["registry"].splitlines() if not ln.startswith(";")]
    assert not [ln for ln in entries if "EstimatedSize" in ln]
    assert "7700000" not in iss
    code = _sections(iss)["code"]
    post = _routine(code, "DoPostInstall")
    assert re.search(r"DoPostInstallSteps;\s*WriteEstimatedSize;", post)
    write = _routine(code, "WriteEstimatedSize")
    assert "TreeBytes(AppRoot) div 1024" in write
    assert f"RegKeyExists(HKCU, '{UNINSTALL_KEY}')" in write
    assert f"RegWriteDWordValue(HKCU, '{UNINSTALL_KEY}', 'EstimatedSize', Value)" in write
    assert "if Kb <= 0 then\n    Exit;" in write
    tree = _routine(code, "TreeBytes")
    assert "(FindRec.Attributes and $400) = 0" in tree        # no junction / symlink followed
    assert "FindClose(FindRec)" in tree
    assert "Int64(FindRec.SizeHigh) * 65536 * 65536" in tree


def test_iss_install_anyway_is_wide_focused_and_has_an_access_key(iss):
    """Findings 1+29: the caption was cut off, Enter went to the memo, no Alt key."""
    messages = _messages(iss)
    assert messages[("en", "MsgBtnInstallAnyway")] == "&Install anyway"
    assert messages[("ru", "MsgBtnInstallAnyway")] == "&Установить всё равно"
    # Other buttons on that page: Inno's Back ("< &Back" / "< &Назад"), Cancel
    # (no key), our Retry (hidden while the warnings are shown, no key).
    for lang, back_key in (("en", "b"), ("ru", "н")):
        key = messages[(lang, "MsgBtnInstallAnyway")][1].lower()
        assert key != back_key, lang
        assert "&" not in messages[(lang, "MsgBtnRetry")]
    code = _sections(iss)["code"]
    show = _routine(code, "ShowInstallAnyway")
    assert "WizardForm.CalculateButtonWidth([WizardForm.NextButton.Caption])" in show
    assert "if W > NextWidth0 then\n    SetNextButtonWidth(W);" in show
    assert "WizardForm.ActiveControl := WizardForm.NextButton;" in show
    assert show.index("RestoreNavButtons;") < show.index("CalculateButtonWidth")
    width = _routine(code, "SetNextButtonWidth").replace("\r\n", "\n")
    # Left-to-right: grows to the left, right edge and Cancel stay, Back moves by the same amount.
    # Mirrored (Arabic, VM E5): Back is right of Next; Next keeps its left edge and Back moves
    # right, else Back landed on top of the widened Next.
    rtl, ltr = width.split("  else\n", 1)
    assert "if WizardForm.BackButton.Left > WizardForm.NextButton.Left then" in rtl
    assert "WizardForm.BackButton.Left := WizardForm.BackButton.Left + D;" in rtl
    assert "NextButton.Left :=" not in rtl
    assert "WizardForm.NextButton.Left := WizardForm.NextButton.Left - D;" in ltr
    assert "WizardForm.BackButton.Left := WizardForm.BackButton.Left - D;" in ltr
    assert "CancelButton" not in width
    assert "if NextWidth0 > 0 then" in _routine(code, "RestoreNavButtons")
    pre = _routine(code, "RunPreflight")
    assert pre.index("RestoreNavButtons;") < pre.index("SetupMessage(msgButtonNext)")
    assert "ShowInstallAnyway;" in pre and "CustomMessage('MsgBtnInstallAnyway')" not in pre
    assert _routine(code, "CurPageChanged").split("begin", 1)[1].lstrip().startswith("{")
    assert "RestoreNavButtons;" in _routine(code, "CurPageChanged")
    init = _routine(code, "InitializeWizard")
    assert "NextWidth0 := WizardForm.NextButton.Width;" in init


def test_iss_welcome_text_is_short_and_keeps_the_required_statements(iss):
    """Finding 2: the welcome page needed scrolling."""
    messages = _messages(iss)
    en, ru = messages[("en", "MsgWelcomeBody")], messages[("ru", "MsgWelcomeBody")]
    for text in (en, ru):
        assert text.count("%n") <= 7, text
        assert "%2" in text and "NVIDIA" in text and "15–30" in text
    assert len(en) <= 480 and len(ru) <= 520, (len(en), len(ru))
    for needed in ("never leaves this computer", "for your Windows account only", "no administrator rights",
                   "internet connection", "13 GB", "11 GB"):
        assert needed in en, needed
    for needed in ("никуда не отправляется", "только для вашей учётной записи Windows",
                   "права администратора не нужны", "интернет", "13 ГБ", "11 ГБ"):
        assert needed in ru, needed


def test_iss_ready_memo_wraps(iss):
    """Finding 2a: long lines of the Ready page ran past the box."""
    init = _routine(_sections(iss)["code"], "InitializeWizard")
    assert "WizardForm.ReadyMemo.WordWrap := True;" in init
    assert "WizardForm.ReadyMemo.ScrollBars := ssVertical;" in init


# --- installer i18n task 6: app language page -----------------------------------


def test_iss_language_list_matches_the_app(iss):
    m = re.search(r"^\s*UiLocaleList = '([^']*)';", _sections(iss)["code"], re.M)
    assert m, "no UiLocaleList constant"
    assert [tuple(p.split("=", 1)) for p in m.group(1).split("|")] == installer_texts.app_ui_locales()


def test_iss_app_language_is_read_before_the_log(iss):
    body = _routine(_sections(iss)["code"], "InitializeSetup")
    assert body.index("if IsAdmin then") < body.index("PreselectedLanguage") < body.index("NewLogPath(")


def test_iss_language_page_condition(iss):
    code = _sections(iss)["code"]
    assert re.search(r"if PageID = LanguagePage\.ID then\s*Result := not LanguagePageNeeded",
                     _routine(code, "ShouldSkipPage"))
    needed = _routine(code, "LanguagePageNeeded")
    assert "not WizardSilent" in needed and "AppLanguageSource = 'settings'" in needed
    assert "CurrentAppLanguage <> ActiveLanguage" in needed


def test_iss_setup_gets_ui_language(iss):
    run = _routine(_sections(iss)["code"], "RunSetupOnce")
    assert re.search(r"if LocaleName\(AppLanguage\) <> '' then\s*Params := Params \+ ' -UiLanguage ' \+ AppLanguage;",
                     run)


# --- VM run 2026-12-20 fixes --------------------------------------------------


def test_iss_finish_page_stacks_text_log_button_and_launch_box(iss):
    """VM E10/E12: a long warning pushed the Launch check box under "Open log",
    which sat at a fixed place at the page bottom."""
    finish = _routine(_sections(iss)["code"], "ShowFinish")
    assert "FinishedPage.Height - FinishLogButton.Height" not in finish
    # The button follows the real text bottom; the check box follows the button.
    order = ["TextBottom := WizardForm.FinishedLabel.Top + WizardForm.FinishedLabel.Height;",
             "if TextBottom + Below > Bottom then",
             "FinishLogButton.Top := TextBottom + ScaleY(8);",
             "WizardForm.RunList.Top := FinishLogButton.Top + FinishLogButton.Height + ScaleY(8);"]
    assert [finish.index(s) for s in order] == sorted(finish.index(s) for s in order)
    # Too tall: the same text in a scrolling box that ends above the button.
    assert "FinishMemo.Height := Bottom - Below - FinishMemo.Top;" in finish
    assert "FinishMemo.Text := Body;" in finish and "WizardForm.FinishedLabel.Visible := False;" in finish
    assert "Below := Below + ScaleY(8) + RunRowHeight;" in finish


def test_iss_finish_page_shows_the_language_save_warning(iss):
    """VM E12: setup.ps1 could not write settings.json; the finish page said nothing."""
    code = _sections(iss)["code"]
    setup = (Path(ISS).parent.parent / "setup.ps1").read_text(encoding="utf-8")
    marker = "Could not save the interface language"
    assert f"Say-Warn ('{marker} (" in setup
    assert f"Pos('[warn] {marker}', T) = 1" in _routine(code, "OnSetupLine")
    assert "LangSaveFailed := False;" in _routine(code, "DoPostInstallSteps")
    warn = _routine(code, "FinishWarnTexts")
    assert "if SetupOk and LangSaveFailed then" in warn
    assert "CustomMessage('MsgWarnUiLanguageNotSaved')" in warn
    finish = _routine(code, "ShowFinish")
    assert "Warnings := FinishWarnTexts;" in finish
    assert "[Warnings]" in finish and "WarnTexts" not in finish.replace("FinishWarnTexts", "")


def test_iss_unknown_language_means_english(iss):
    """User requirement 2026-12-20: English whenever the language is unknown."""
    code = _sections(iss)["code"]
    assert _setup_directives(iss)["LanguageDetectionMethod"] == "uilanguage"
    first = re.search(r"^Name:\s*\"(\w+)\"", _sections(iss)["languages"], re.M)
    assert first and first.group(1) == "en"
    pre = _routine(code, "PreselectedLanguage")
    assert "Result := 'en';" in pre and "ActiveLanguage" not in pre
    # Silent, no /LANG: an existing settings.json (even unreadable) or a failed helper is left
    # alone; interactive: the app's own language is not written again (it could only fail).
    chosen = _routine(code, "ChosenAppLanguage")
    assert re.search(r"else if \(AppLanguageSource = ''\) or \(AppLanguageSource = 'settings'\) then"
                     r"\s*(\{[^}]*\}\s*)?Result := ''", chosen)
    assert re.search(r"else if \(AppLanguageSource = 'settings'\) and \(CurrentAppLanguage = ActiveLanguage\) then"
                     r"\s*(\{[^}]*\}\s*)?Result := ''", chosen)
