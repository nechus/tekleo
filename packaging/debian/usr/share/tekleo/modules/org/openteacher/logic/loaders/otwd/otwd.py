#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#	Copyright 2011, Milan Boers
#	Copyright 2011-2013, Marten de Vries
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

class OpenTeachingWordsLoaderModule(object):
	def __init__(self, moduleManager, *args, **kwargs):
		super(OpenTeachingWordsLoaderModule, self).__init__(*args, **kwargs)

		self.type = "load"
		self.priorities = {
			"default": 432,
		}
		self._mm = moduleManager
		self.uses = (
			self._mm.mods(type="translator"),
		)
		self.requires = (
			self._mm.mods(type="otxxLoader"),
		)
		self.filesWithTranslations = ("otwd.py",)
		self.loads = {"tklo": ["words"], "otwd": ["words"]}

	def _retranslate(self):
		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			_, ngettext = str, lambda a, b, n: a if n == 1 else b
		else:
			_, ngettext = translator.gettextFunctions(
				self._mm.resourcePath("translations")
			)
		#TRANSLATORS: This is one of the file formats OpenTeacher
		#TRANSLATORS: can read.
		self.name = _("Open Teaching Words")
		self.loadNames = {
			"tklo": _("Tekleo files"),
			"otwd": _("OpenTeacher 3.x files"),
		}

	def enable(self):
		self.mimetype = "application/x-openteachingwords"

		self._modules = set(self._mm.mods(type="modules")).pop()
		self._otxxLoader = self._modules.default("active", type="otxxLoader")

		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			pass
		else:
			translator.languageChanged.handle(self._retranslate)
		self._retranslate()

		self.active = True

	def disable(self):
		self.active = False

		del self.name
		del self.mimetype

		del self._modules
		del self._otxxLoader

	def getFileTypeOf(self, path):
		if path.lower().endswith((".tklo", ".otwd")):
			return "words"

	def load(self, path):
		if path.lower().endswith(".otwd"):
			print("TEKKLEO_WARNING: opening legacy .otwd file; compatibility may be partial:", path)
			_tekleo_show_dialog(
				self._mm,
				"warning",
				_tekleo_tr(self._mm, "Legacy .otwd file"),
				_tekleo_tr(self._mm, "This file was created with OpenTeacher. It may have compatibility issues with Tekleo and any changes will be saved in .tklo format."),
			)
		return self._otxxLoader.load(path)


def _tekleo_tr(modules, text):
	try:
		if modules is not None:
			mods = set(modules.mods(type="modules")).pop()
			translator = mods.default("active", type="translator")
			_, ngettext = translator.gettextFunctions(modules.resourcePath("translations"))
			return _(text)
	except Exception:
		pass
	return text

def _tekleo_get_parent_window(modules):
	try:
		if modules is not None:
			mods = set(modules.mods(type="modules")).pop()
			ui = mods.default("active", type="ui")
			for attr in ("_window", "window", "mainWindow", "_mainWindow"):
				if hasattr(ui, attr):
					w = getattr(ui, attr)
					return w() if callable(w) else w
	except Exception:
		pass
	try:
		from PyQt5 import QtWidgets
		return QtWidgets.QApplication.activeWindow()
	except Exception:
		return None

def _tekleo_show_dialog(modules, kind, title, text):
	print(f"TEKKLEO_DIALOG[{kind}]: {title} - {text}")
	try:
		from PyQt5 import QtWidgets
		parent = _tekleo_get_parent_window(modules)
		box = QtWidgets.QMessageBox(parent)
		box.setWindowTitle(title)
		box.setText(text)
		box.setIcon(QtWidgets.QMessageBox.Warning if kind == "warning" else QtWidgets.QMessageBox.Information)
		box.setStandardButtons(QtWidgets.QMessageBox.Ok)
		box.exec_()
		return True
	except Exception as e:
		print("TEKKLEO_DIALOG_ERR:", e)
		return False

def init(moduleManager):
	return OpenTeachingWordsLoaderModule(moduleManager)
