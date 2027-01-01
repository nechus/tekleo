#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#	Copyright 2011-2012, Marten de Vries
#	Copyright 2011, Milan Boers
#	Copyright 2026, Nelson Álvarez Sáez
#
#	This file is part of Tekleo.
#
#	Tekleo is free software: you can redistribute it and/or modify
#	it under the terms of the GNU General Public License as published by
#	the Free Software Foundation, either version 3 of the License, or
#	(at your option) any later version.
#
#	Tekleo is distributed in the hope that it will be useful,
#	but WITHOUT ANY WARRANTY; without even the implied warranty of
#	MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#	GNU General Public License for more details.
#
#	You should have received a copy of the GNU General Public License
#	along with Tekleo.  If not, see <http://www.gnu.org/licenses/>.

import logging
from pathlib import Path

_LOG = logging.getLogger(__name__)
_CHECKED_FONTS = set()

class PrintModule(object):
    def __init__(self, moduleManager):
        self._mm = moduleManager

        self.type = "print"
        self.dataType = "words"

        self.uses = (
            self._mm.mods(type="translator"),
        )

        self.requires = (
            self._mm.mods(type="metadata"),
            self._mm.mods(type="htmlGenerator", dataType="words"),
        )

        self.filesWithTranslations = ("words.py",)

    def enable(self):
        global QtCore, QtGui, QtPrintSupport

        try:
            from PyQt5 import QtCore, QtGui, QtPrintSupport
        except ImportError:
            return

        self._modules = set(self._mm.mods(type="modules")).pop()

        try:
            translator = self._modules.default(
                "active", type="translator"
            )
        except IndexError:
            pass
        else:
            translator.languageChanged.handle(self._retranslate)

        self._retranslate()

        self.prints = ["words"]
        self.active = True

    def _retranslate(self):
        global _, ngettext

        try:
            translator = self._modules.default(
                "active", type="translator"
            )
        except IndexError:
            _, ngettext = str, lambda a, b, n: a if n == 1 else b
        else:
            _, ngettext = translator.gettextFunctions(
                self._mm.resourcePath("translations")
            )

    def disable(self):
        self.active = False

        if hasattr(self, "_modules"):
            del self._modules

        if hasattr(self, "prints"):
            del self.prints


    @staticmethod
    def _registerPrintFonts():
        # Resolve fonts relative to this project, not another installed copy.
        font_dir = Path(__file__).resolve().parents[7] / "fonts"
        names = (
            "DejaVuSans.ttf",
            "DejaVuMathTeXGyre.ttf",
            "IBMPlexSansArabic-Regular.ttf",
            "NotoSans-VariableFont_wdth,wght.ttf",
            "NotoSansEthiopic-VariableFont_wdth,wght.ttf",
            "NotoSansMath-Regular.ttf",
            "NotoSansSinhala-VariableFont_wdth,wght.ttf",
        )
        for name in names:
            path = font_dir / name
            if path in _CHECKED_FONTS:
                continue
            _CHECKED_FONTS.add(path)
            if path.is_file():
                font_id = QtGui.QFontDatabase.addApplicationFont(str(path))
                if font_id >= 0:
                    continue
            _LOG.warning("Print font unavailable: %s", path)

    @staticmethod
    def _newDocument(printer):
        document = QtGui.QTextDocument()
        document.setDocumentMargin(0)
        document.setDefaultFont(QtGui.QFont("DejaVu Sans", 12))
        document.documentLayout().setPaintDevice(printer)
        return document

    def _paginatedDocument(self, generator, lesson, printer):
        """Keep ordinary rows together and let Qt split truly oversized rows."""
        self._registerPrintFonts()
        title, header, rows = generator.preparePrint(lesson)
        wrap = generator.wrapPrint
        area = printer.pageRect(QtPrintSupport.QPrinter.DevicePixel)
        width, height = area.width(), area.height()
        if width <= 0 or height <= 0:
            raise ValueError("Invalid printable page area")
        page_size = QtCore.QSizeF(width, height)
        separator = (
            '<p style="page-break-before: always; margin: 0; font-size: 1pt;">'
            '&#160;</p>'
        )
        probe_separator = separator.replace("page-break-before: always; ", "", 1)

        def section(entries, first, separate=True):
            if first and not entries and rows and title:
                return title
            prefix = title if first else (separator if separate else probe_separator)
            return prefix + header + "\n".join(entries) + "</tbody></table>"

        def new_document(body, paginated):
            document = self._newDocument(printer)
            document.setHtml(wrap(body))
            if paginated:
                document.setPageSize(page_size)
            else:
                document.setTextWidth(width)
            return document

        def measure(entries, first):
            return new_document(section(entries, first, False), False).size().height()

        def plan(safety):
            usable = height - printer.logicalDpiY() * safety / 72.0
            pages = []
            if title and rows:
                title_height = new_document(title, False).size().height()
                combined = measure(rows[:1], True)
                alone = measure(rows[:1], False)
                if title_height > usable or (combined > usable and alone <= usable):
                    pages.append([])

            current = []
            for row in rows:
                candidate = current + [row]
                if measure(candidate, not pages) <= usable:
                    current = candidate
                    continue
                if current:
                    pages.append(current)
                current = [row]
                if measure(current, not pages) > usable:
                    # Preserve the entire oversized entry, allowing natural breaks.
                    pages.append(current)
                    current = []
            if current:
                pages.append(current)
            return pages or [[]]

        # Use the experimentally validated 8 pt reserve first. A bounded retry
        # handles additional layout rounding on different drivers or page sizes.
        for safety in (8, 12, 16, 24):
            pages = plan(safety)
            expected = sum(
                new_document(section(entries, index == 0, False), True).pageCount()
                for index, entries in enumerate(pages)
            )
            content = "\n".join(
                section(entries, index == 0) for index, entries in enumerate(pages)
            )
            document = new_document(content, True)
            if document.pageCount() == expected:
                return document

        # Final safety net for unexpected Qt layout differences. Do not omit
        # any rows or manually draw/clamp text to the edge of a page.
        _LOG.warning("Print pagination mismatch; using native Qt pagination")
        return new_document(title + header + "\n".join(rows) + "</tbody></table>", True)

    def print_(self, dataType, lesson, printer):
        generator = self._modules.default(
            "active", type="htmlGenerator", dataType="words"
        )
        metadata = self._modules.default("active", type="metadata").metadata
        title = str((lesson.list or {}).get("title") or "").strip()
        printer.setCreator(metadata["name"])
        printer.setDocName(title or _("Untitled list"))

        document = self._paginatedDocument(generator, lesson, printer)
        document.print_(printer)


def init(moduleManager):
    return PrintModule(moduleManager)
