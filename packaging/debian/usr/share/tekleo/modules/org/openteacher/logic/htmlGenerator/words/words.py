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

import html
import re
import unicodedata


class WordsHtmlGeneratorModule(object):
    def __init__(self, moduleManager, *args, **kwargs):
        super(WordsHtmlGeneratorModule, self).__init__(*args, **kwargs)
        self._mm = moduleManager

        self.type = "htmlGenerator"
        self.dataType = "words"
        self.requires = (
            self._mm.mods(type="wordsStringComposer"),
        )

    @staticmethod
    def _escape(value):
        return html.escape(str(value if value is not None else ""), quote=True)

    def generate(self, lesson, margin="0", coloredRows=True):
        """Generate an HTML overview of all questions and answers."""

        # Accept ordinary CSS lengths while preventing CSS injection.
        margin = str(margin)
        if not re.match(
            r"^(?:0|auto|(?:\d+(?:\.\d+)?|\.\d+)(?:px|pt|pc|mm|cm|in|em|rem|ex|%)?)$",
            margin
        ):
            margin = "0"

        title, question_language, answer_language, entries = self._content(lesson)
        title = self._escape(title)
        question_language = self._escape(question_language)
        answer_language = self._escape(answer_language)
        rows = []
        for number, (question, answer) in enumerate(entries, 1):
            question, answer = self._escape(question), self._escape(answer)
            row_class = (
                ' class="even"' if coloredRows and number % 2 == 0 else ""
            )

            rows.append(
                '<tr{row_class}>'
                '<td class="number">{number}</td>'
                '<td class="question">{question}</td>'
                '<td class="answer">{answer}</td>'
                '</tr>'.format(
                    row_class=row_class,
                    number=number,
                    question=question,
                    answer=answer
                )
            )

        return """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>{title}</title>
<style type="text/css">
body {{
    font-family: Verdana, Helvetica, Arial, sans-serif;
    margin: {margin};
}}
h1 {{
    font-size: 1.4em;
}}
table {{
    border-collapse: collapse;
    width: 100%;
}}
th, td {{
    padding: .25em;
    vertical-align: top;
}}
th {{
    border-bottom: 1px solid black;
    text-align: left;
}}
.number {{
    color: #888;
    text-align: right;
    white-space: nowrap;
}}
.question {{
    padding-left: 1em;
}}
.answer {{
    padding-left: 2em;
    padding-right: 0;
}}
.even {{
    background-color: #ddd;
}}
</style>
</head>
<body>
<h1>{title}</h1>
<table>
<thead>
<tr>
<th>#</th>
<th>{question_language}</th>
<th>{answer_language}</th>
</tr>
</thead>
<tbody>
{rows}
</tbody>
</table>
</body>
</html>""".format(
            title=title,
            margin=margin,
            question_language=question_language,
            answer_language=answer_language,
            rows="\n".join(rows)
        )


    def _content(self, lesson):
        """Compose lesson entries once, keeping the original group semantics."""
        word_list = lesson.list or {}
        entries = [
            (self.compose(word.get("questions", [])),
             self.compose(word.get("answers", [])))
            for word in word_list.get("items", [])
        ]
        return (
            word_list.get("title", ""),
            word_list.get("questionLanguage", ""),
            word_list.get("answerLanguage", ""),
            entries,
        )

    @staticmethod
    def _printFont(char):
        """Prefer bundled fonts for scripts that need special coverage."""
        code = ord(char)
        if 0x0530 <= code <= 0x058f or 0xfb13 <= code <= 0xfb17:
            return "Noto Sans Armenian"
        if 0x10a0 <= code <= 0x10ff or 0x1c90 <= code <= 0x1cbf or 0x2d00 <= code <= 0x2d2f:
            return "Noto Sans Georgian"
        if 0x0e00 <= code <= 0x0e7f:
            return "Noto Looped Thai"
        if (0x1100 <= code <= 0x11ff or 0x3130 <= code <= 0x318f
                or 0xa960 <= code <= 0xa97f or 0xac00 <= code <= 0xd7ff
                or 0xffa0 <= code <= 0xffdc):
            return "Noto Sans CJK KR"
        if 0x0b00 <= code <= 0x0b7f:
            return "Noto Sans Oriya"
        if 0x0b80 <= code <= 0x0bff:
            return "Noto Sans Tamil"
        if 0x0c80 <= code <= 0x0cff:
            return "Noto Sans Kannada"
        if 0x0d00 <= code <= 0x0d7f:
            return "Noto Sans Malayalam"
        if 0x0980 <= code <= 0x09ff:
            return "Noto Sans Bengali"
        if 0x0a00 <= code <= 0x0a7f:
            return "Noto Sans Gurmukhi"
        if 0x0a80 <= code <= 0x0aff:
            return "Noto Sans Gujarati"
        if 0x0900 <= code <= 0x097f or 0xa8e0 <= code <= 0xa8ff:
            return "Noto Sans Devanagari"
        if 0x0c00 <= code <= 0x0c7f:
            return "Noto Sans Telugu"
        if (0x1000 <= code <= 0x109f or 0xaa60 <= code <= 0xaa7f
                or 0xa9e0 <= code <= 0xa9ff):
            return "Noto Sans Myanmar"
        if 0x1780 <= code <= 0x17ff or 0x19e0 <= code <= 0x19ff:
            return "Noto Sans Khmer"
        if (0x0600 <= code <= 0x06ff or 0x0750 <= code <= 0x077f
                or 0x0870 <= code <= 0x08ff or 0xfb50 <= code <= 0xfdff
                or 0xfe70 <= code <= 0xfeff or 0x1ee00 <= code <= 0x1eeff):
            return "Noto Sans Arabic"
        if (0x1200 <= code <= 0x139f or 0x2d80 <= code <= 0x2ddf
                or 0xab00 <= code <= 0xab2f or 0x1e7e0 <= code <= 0x1e7ff):
            return "Noto Sans Ethiopic"
        if 0x0d80 <= code <= 0x0dff or 0x111e0 <= code <= 0x111ff:
            return "Noto Sans Sinhala"
        if (0x2200 <= code <= 0x22ff or 0x27c0 <= code <= 0x27ef
                or 0x2980 <= code <= 0x2aff or 0x1d400 <= code <= 0x1d7ff):
            return "Noto Sans Math"
        return None

    @classmethod
    def _printText(cls, value):
        """Escape user content; retain mixed-script text in one paragraph."""
        from itertools import groupby
        text = str(value if value is not None else "")
        runs = []
        last_font = None
        for char in text:
            family = cls._printFont(char)
            # Keep join controls and combining marks with the preceding script.
            if char in ("\u200c", "\u200d") or unicodedata.category(char).startswith("M"):
                family = family or last_font
            runs.append((family, char))
            last_font = family
        output = []
        for family, group in groupby(runs, key=lambda run: run[0]):
            escaped = cls._escape("".join(char for _, char in group))
            if family:
                escaped = '<span style="font-family: %s;">%s</span>' % (
                    family, escaped
                )
            output.append(escaped)
        return "".join(output)

    def preparePrint(self, lesson, coloredRows=True):
        """Create reusable fragments for printer-dependent pagination."""
        title, question_language, answer_language, entries = self._content(lesson)
        title = str(title if title is not None else "").strip()
        title_html = (
            '<p style="margin: 0; margin-bottom: 6pt;">'
            '<span style="font-size: 22pt; font-weight: bold;">'
            + self._printText(title) + '</span></p>'
        ) if title else ""
        header = (
            '<table width="100%"><thead><tr>'
            '<th width="6%">#</th>'
            '<th width="47%">' + self._printText(question_language) + '</th>'
            '<th width="47%">' + self._printText(answer_language) + '</th>'
            '</tr></thead><tbody>'
        )
        rows = []
        for number, (question, answer) in enumerate(entries, 1):
            background = "#ddd" if coloredRows and number % 2 == 0 else "#fff"
            rows.append(
                '<tr style="background-color: {background}">'
                '<td>{number}</td><td>{question}</td><td>{answer}</td></tr>'
                .format(background=background, number=number,
                        question=self._printText(question),
                        answer=self._printText(answer))
            )
        return title_html, header, rows

    @staticmethod
    def wrapPrint(body):
        """Rich text shared by every measurement and the final document."""
        return """<!DOCTYPE html><html><head><meta charset="utf-8">
<style>
body { font-family: DejaVu Sans; font-size: 12pt; margin: 0; }
table { border-collapse: collapse; width: 100%; }
th, td { padding: .25em; vertical-align: top; }
th { border-bottom: 1px solid black; text-align: left; }
</style></head><body>""" + body + "</body></html>"

    @property
    def compose(self):
        return self._modules.default(
            "active",
            type="wordsStringComposer"
        ).compose

    def enable(self):
        self._modules = set(self._mm.mods(type="modules")).pop()
        self.active = True

    def disable(self):
        self.active = False
        if hasattr(self, "_modules"):
            del self._modules


def init(moduleManager):
    return WordsHtmlGeneratorModule(moduleManager)
