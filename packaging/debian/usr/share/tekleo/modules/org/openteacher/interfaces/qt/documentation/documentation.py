#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Copyright 2026, Nelson Álvarez Sáez
# SPDX-License-Identifier: GPL-3.0-or-later
"""Teacher's guides, independent of the interface language."""

import os
from pathlib import Path
from urllib.parse import quote

GUIDES = {
    "es": ("Español", "Tekleo_0.9_Guia_para_docentes_2026.pdf"),
    "en": ("English", "Tekleo_0.9_Teachers_Guide_EN.pdf"),
    "fr": ("Français", "Tekleo_0.9_Guide_pour_les_enseignants_FR.pdf"),
    "pt_BR": ("Português (Brasil)", "Tekleo_0.9_Guia_para_docentes_PT-BR.pdf"),
    "sw": ("Kiswahili", "Tekleo_0.9_Mwongozo_wa_Walimu_SW.pdf"),
    "ru": ("Русский", "Tekleo_0.9_Teachers_Guide_RU.pdf"),
    "ar": ("العربية", "Tekleo_0.9_Teachers_Guide_AR.pdf"),
    "hi": ("हिन्दी", "Tekleo_0.9_Teachers_Guide_HI.pdf"),
    "zh_CN": ("简体中文", "Tekleo_0.9_Teachers_Guide_ZH-CN.pdf"),
}
# Strong suggestions only; do not infer comprehension from citizenship,
# ethnicity, religion, a writing system, or an IP address.
BRIDGES = {
    "ht": "fr", "mg": "fr",
    "ca": "es", "eu": "es", "qu": "es", "ay": "es", "gn": "es",
    "be": "ru", "kk": "ru", "ky": "ru", "tt": "ru",
    "mai": "hi",
    "zh": "zh_CN",
}
LOCALE_BRIDGES = {
    "ca_fr": "fr", "eu_fr": "fr",
    "gu_in": "hi", "mr_in": "hi", "pa_in": "hi", "sd_in": "hi",
    "om_ke": "sw",
}
# The repository is intentionally private until the initial release.
# Keeping the base URL here makes future documentation hosting changes easy.
BASE_URL = "https://github.com/nechus/tekleo/blob/main/docs/"
INDEX_URL = BASE_URL + "README.md"


def normalize(code):
    return str(code or "").split(".")[0].split("@")[0].replace("-", "_").lower()


def exact_guide(code):
    """Find a matching edition of the same language, if available."""
    lang = normalize(code)
    base = lang.split("_")[0]
    if base in ("c", "posix"):
        return "en"
    if base == "pt":
        return "pt_BR"
    if base == "zh":
        parts = lang.split("_")[1:]
        if "hant" in parts or any(p in ("tw", "hk", "mo") for p in parts):
            return None
        return "zh_CN" if not parts or "hans" in parts or "cn" in parts or "sg" in parts else None
    return base if base in GUIDES else None


def suggest_guide(interface, preferred=(), system_languages=(), system_locale=""):
    direct = exact_guide(interface)
    if direct:
        return direct
    for lang in preferred:
        candidate = exact_guide(lang)
        if candidate and normalize(lang) not in ("c", "posix", ""):
            return candidate
    lang = normalize(interface)
    system = normalize(system_locale)
    if "_" not in lang and system.split("_")[0] == lang:
        lang = system
    bridge = LOCALE_BRIDGES.get(lang, BRIDGES.get(lang.split("_")[0]))
    if bridge:
        return bridge
    for lang in system_languages:
        candidate = exact_guide(lang)
        if candidate and normalize(lang) not in ("c", "posix", ""):
            return candidate
    return "en"


def guide_url(code, app_root):
    """Use an optional local PDF or the repository's online PDF page."""
    from PyQt5.QtCore import QUrl
    filename = GUIDES[code][1]
    app_root = Path(app_root).resolve()
    locations = [app_root.parent / "doc" / "tekleo"]
    # A source checkout contains the guides beside packaging/, not inside
    # the Debian payload. No user-specific paths are stored or inspected.
    if app_root.parent.parent.parent.name == "debian":
        package = app_root.parent.parent.parent
        if package.parent.name == "packaging":
            locations.append(package.parent.parent / "docs")
    for directory in locations:
        path = directory / filename
        if path.is_file():
            return QUrl.fromLocalFile(str(path))
    return QUrl(BASE_URL + quote(filename))


class DocumentationModule:
    def __init__(self, moduleManager):
        self._mm = moduleManager
        self.type = "documentation"
        self.uses = (
            self._mm.mods(type="translator"),
        )
        self.filesWithTranslations = ("documentation.py",)

    def enable(self):
        try:
            from PyQt5 import QtCore, QtGui, QtWidgets
        except ImportError:
            return
        self._qt = (QtCore, QtGui, QtWidgets)
        self._modules = next(iter(self._mm.mods(type="modules")))
        self.active = True

    def disable(self):
        self.active = False

    def automatic_language(self):
        QtCore, _, _ = self._qt
        try:
            interface = self._modules.default("active", type="translator").language
        except IndexError:
            interface = QtCore.QLocale.system().name()
        preferred = os.environ.get("LANGUAGE", "").split(":")
        system = QtCore.QLocale.system()
        return suggest_guide(interface, preferred, system.uiLanguages(), system.name())

    def show(self):
        url = guide_url(self.automatic_language(), Path(__file__).resolve().parents[6])
        self._open(url)

    def show_all(self):
        # The online index is maintained independently of the application.
        QtCore, QtGui, QtWidgets = self._qt
        self._open(QtCore.QUrl(INDEX_URL))

    def _open(self, url):
        QtCore, QtGui, QtWidgets = self._qt
        if not QtGui.QDesktopServices.openUrl(url):
            try:
                translator = self._modules.default("active", type="translator")
                _, ngettext = translator.gettextFunctions(self._mm.resourcePath("translations"))
            except IndexError:
                _ = str
            dialog = QtWidgets.QMessageBox(QtWidgets.QMessageBox.Warning,
                _("&Documentation").replace("&", ""),
                _("Couldn't open the documentation."))
            dialog.setInformativeText(url.toString())
            dialog.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse | QtCore.Qt.TextSelectableByKeyboard)
            dialog.exec_()


def init(moduleManager):
    return DocumentationModule(moduleManager)
