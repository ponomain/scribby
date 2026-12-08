# coding: utf-8
"""Start folder for Scribby's file dialogs (T16 #15).

An empty start folder makes QFileDialog open in the process's current
folder, which for the installed app is the install folder (its shortcuts set
WorkingDir to it). Instead every dialog opens in the folder the user last
picked something from (settings key "last_open_dir"), or in their Documents
folder the first time (user decision 2026-12-08).
"""
import os

from PySide6.QtCore import QStandardPaths

import store


def start_dir():
    """The saved last folder if it still exists, else Documents (else the
    home folder, if Qt reports no Documents location)."""
    saved = store.load_settings().get("last_open_dir") or ""
    if saved and os.path.isdir(saved):
        return saved
    documents = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DocumentsLocation)
    return documents or os.path.expanduser("~")


def remember(path):
    """Saves the folder of `path` (a chosen file) or `path` itself (a chosen
    folder) as the next start folder. Read-modify-write, like TaskTab/
    SettingsTab._persist, so no other component's keys are clobbered."""
    if not path:
        return
    folder = path if os.path.isdir(path) else os.path.dirname(path)
    if not folder:
        return
    settings = store.load_settings()
    settings["last_open_dir"] = os.path.normpath(folder)
    store.save_settings(settings)
