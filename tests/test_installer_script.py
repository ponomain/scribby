"""installer\\scribby.iss: static checks of the Inno Setup script.

Nothing is compiled or run here; the tests read the script as text and pin
the decisions the installer plan makes binding (per-user, no HKLM, no own
uninstaller, no shortcuts, the pinned Python, the setup.ps1 contract, the
exit-code screens, the texts in English and Russian, no HF token).
"""

import re
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ISS = PROJECT_ROOT / "installer" / "scribby.iss"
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
UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\Scribby"
UNINSTALL_STRING = (
    r'"{win}\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile '
    r'-ExecutionPolicy Bypass -File "{app}\uninstall.ps1"'
)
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


@pytest.fixture(scope="module")
def iss():
    return ISS.read_text(encoding="utf-8-sig")


def _sections(text):
    """{section name (lower case): body} of an .iss script."""
    result = {}
    name = None
    for line in text.splitlines():
        m = re.match(r"^\[(\w+)\]\s*$", line)
        if m:
            name = m.group(1).lower()
            result.setdefault(name, [])
            continue
        if name is not None:
            result[name].append(line)
    return {k: "\n".join(v) for k, v in result.items()}


def _messages(text):
    """{(lang, name): value} from [CustomMessages]."""
    body = _sections(text)["custommessages"]
    found = {}
    for line in body.splitlines():
        m = re.match(r"^(en|ru)\.(\w+)=(.*)$", line)
        if m:
            key = (m.group(1), m.group(2))
            assert key not in found, f"duplicate message {key}"
            found[key] = m.group(3)
    return found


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


def test_iss_is_per_user_without_own_uninstaller(iss):
    assert "PrivilegesRequired=lowest" in iss
    assert "Uninstallable=no" in iss
    assert "DefaultDirName={userpf}\\Scribby" in iss
    setup = _setup_directives(iss)
    assert setup["PrivilegesRequired"] == "lowest"
    assert "PrivilegesRequiredOverridesAllowed" not in setup  # no "install for all users" dialog
    assert setup["Uninstallable"] == "no"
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
    assert "[Icons]" not in iss
    assert "icons" not in _sections(iss)


def test_iss_uninstall_string_points_to_uninstall_ps1(iss):
    assert "-NoProfile -ExecutionPolicy Bypass -File" in iss and "uninstall.ps1" in iss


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
    assert "RunSetupOnce(PythonReplaced, Rc)" in code


def test_iss_maps_every_setup_exit_code(iss):
    code = _sections(iss)["code"]
    messages = _messages(iss)
    for rc in (2, 3, 4, 5):
        name = f"MsgErrExit{rc}"
        assert ("en", name) in messages and ("ru", name) in messages
        assert re.search(rf"^\s*{rc}:.*CustomMessage\('{name}'\)", code, re.M), name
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


def test_iss_has_no_icons_section(iss):
    assert not re.search(r"^\s*\[Icons\]", iss, re.M | re.I)


def test_iss_writes_only_the_hkcu_uninstall_key(iss):
    lines = [ln for ln in _sections(iss)["registry"].splitlines() if ln.strip() and not ln.startswith(";")]
    assert lines
    for ln in lines:
        assert ln.startswith(f'Root: HKCU; Subkey: "{UNINSTALL_KEY}";'), ln
    names = set(re.findall(r'ValueName: "(\w+)"', "\n".join(lines)))
    assert names == {
        "DisplayName", "DisplayVersion", "Publisher", "DisplayIcon", "InstallLocation",
        "EstimatedSize", "NoModify", "NoRepair", "UninstallString",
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
        # Code comments included: the installer never reads, asks or passes a token.
        assert "token" not in body.lower(), f"[{name}] mentions a token"
    # The only mention: the finish text telling the user Scribby asks later.
    mentions = {n for (lang, n), v in _messages(iss).items() if "token" in v.lower()}
    assert mentions <= {"MsgFinishModels"}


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
    assert len(re.findall(r"StatusLabel\.Caption\s*:=", code)) == 1
    calls = re.findall(r"^\s*SetStatus\((.*)\);", code, re.M)  # calls, not the declaration
    assert calls
    for arg in calls:
        assert "CustomMessage('Msg" in arg, arg


def test_iss_files_section(iss):
    files = _sections(iss)["files"]
    assert 'Source: "{#StageDir}\\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion' in files
    # The helper and the new manifest go to {tmp} only.
    assert re.search(r'installer-helper\.ps1".*Flags: dontcopy', files)
    assert re.search(r'uninstall-manifest\.txt".*Flags: dontcopy', files)


def test_iss_powershell_runs_with_bypass_only_on_its_command_line(iss):
    code = _sections(iss)["code"]
    assert "Set-ExecutionPolicy" not in iss
    assert code.count("-NoProfile -ExecutionPolicy Bypass -File") >= 2  # helper + setup.ps1
    assert "{sys}\\WindowsPowerShell\\v1.0\\powershell.exe" in code


def test_iss_log_file_name(iss):
    code = _sections(iss)["code"]
    assert "'scribby-installer-'" in code and "'yyyymmdd-hhnnss'" in code and "'.log'" in code
    assert "GetEnv('TEMP')" in code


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
    assert "LogPath := NewLogPath(" in init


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
    assert len(calls) == 2  # helper + setup.ps1
    for call in calls:
        assert "ExpandConstant('{tmp}'), SW_HIDE" in call, call


def test_iss_app_dir_literal_matches_code(iss):
    # InitializeSetup needs the folder before {app} exists; same literal.
    assert "ExpandConstant('{userpf}\\Scribby')" in _sections(iss)["code"]


def test_iss_languages_en_ru(iss):
    langs = re.findall(r'^Name: "(\w+)"; MessagesFile:', _sections(iss)["languages"], re.M)
    assert langs == ["en", "ru"]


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


def _routine(code, name):
    """Body of one top-level Pascal procedure/function, up to the next one."""
    m = re.search(rf"^(?:procedure|function) {name}\b.*?(?=^(?:procedure|function) |\Z)", code, re.M | re.S)
    assert m, f"no routine {name}"
    return m.group(0)


def test_iss_older_version_refuses_in_initialize_setup(iss):
    body = _routine(_sections(iss)["code"], "InitializeSetup")
    m = re.search(r"if VersionState = 'OLDER' then\s*begin(.*?)\bend\b", body, re.S)
    assert m, "no OLDER branch in InitializeSetup"
    assert "Result := False;" in m.group(1)
    assert "CustomMessage('MsgDowngradeTitle')" in m.group(1)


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
    # Every powershell.exe in the code comes from the absolute {sys} path.
    for m in re.finditer(r"powershell\.exe", code, re.I):
        start = code.rfind("'", 0, m.start())
        assert code[start:m.end()] == "'{sys}\\WindowsPowerShell\\v1.0\\powershell.exe", code[start:m.end()]
    assert not re.search(r"\bExec\(", code)  # only ExecAndLogOutput (and ShellExec for notepad)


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
    assert post.count("ErrorScreen(CustomMessage('MsgErrTitle')") == 2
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
    assert code.count("EnableWindow(") == 2  # the declaration + this one call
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
