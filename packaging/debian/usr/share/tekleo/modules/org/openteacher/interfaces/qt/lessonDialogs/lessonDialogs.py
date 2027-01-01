#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#	Copyright 2012, Milan Boers
#	Copyright 2012, Marten de Vries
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

class LessonDialogsModule(object):
	"""This module isn't retranslated, since it only has very short
	   lasting dialogs. It's not worth the effort.

	'"""
	def __init__(self, moduleManager, *args, **kwargs):
		super(LessonDialogsModule, self).__init__(*args, **kwargs)
		self._mm = moduleManager

		self.type = "lessonDialogs"

		self.uses = (
			self._mm.mods(type="translator"),
		)
		self.requires = (
			self._mm.mods(type="ui"),
		)
		self.filesWithTranslations = ("lessonDialogs.py",)

	def enable(self):
		global QtWidgets
		try:
			from PyQt5 import QtWidgets
		except ImportError:
			return
		self._modules = set(self._mm.mods(type="modules")).pop()

		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			pass
		else:
			translator.languageChanged.handle(self._retranslate)
		self._retranslate()

		self.active = True

	def _retranslate(self):
		#setup translation
		global _, ngettext

		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			_, ngettext = str, lambda a, b, n: a if n == 1 else b
		else:
			_, ngettext = translator.gettextFunctions(
				self._mm.resourcePath("translations")
			)

	def disable(self):
		self.active = False

		del self._modules

	def _confirm(self, parent, title, message, icon):
		box = QtWidgets.QMessageBox(parent)
		box.setIcon(icon)
		box.setWindowTitle(title)
		box.setText(message)
		box.setStandardButtons(QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No)
		for button, text in ((QtWidgets.QMessageBox.Yes, _("yes")), (QtWidgets.QMessageBox.No, _("no"))):
			box.button(button).setText(text[:1].upper() + text[1:])
		box.setDefaultButton(QtWidgets.QMessageBox.No)
		return box.exec_() == QtWidgets.QMessageBox.Yes

	def confirmCloseResults(self, parent=None):
		return self._confirm(parent, _("Close tab"),
			_('Do you want to close the "Lesson history" tab?'), QtWidgets.QMessageBox.Question)

	def confirmCloseStudy(self, teachWidget, parent=None):
		if self._confirm(parent, _("Warning"),
			_("This will end your study session. Any unsaved items or results will be lost. Do you want to close this tab?"),
			QtWidgets.QMessageBox.Warning):
			if teachWidget is not None and getattr(teachWidget, "inLesson", False):
				teachWidget.stopLesson(showResults=False)
			return True
		return False

	def confirmCloseLesson(self, parent=None):
		return self._confirm(parent, _("Unsaved data"),
			_("This will close the lesson. Any unsaved items or results will be lost. Are you sure?"),
			QtWidgets.QMessageBox.Question)

	def okToClose(self, parent=None):
		return self.confirmCloseLesson(parent)

def init(moduleManager):
	return LessonDialogsModule(moduleManager)
