#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#	Copyright 2011, Milan Boers
#	Copyright 2011-2012, 2014 Marten de Vries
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

class OpenTeachingWordsSaverModule(object):
	def __init__(self, moduleManager, *args, **kwargs):
		super(OpenTeachingWordsSaverModule, self).__init__(*args, **kwargs)
		self._mm = moduleManager

		self.type = "save"
		self.priorities = {
			"default": 280,
		}
		
		self.requires = (
			self._mm.mods(type="otxxSaver"),
		)
		self.uses = (
			self._mm.mods(type="translator"),
			self._mm.mods(type="settings"),
		)
		self.filesWithTranslations = ("otwd.py",)

	def _retranslate(self):
		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			_, ngettext = str, lambda a, b, n: a if n == 1 else b
		else:
			_, ngettext = translator.gettextFunctions(
				self._mm.resourcePath("translations")
			)
		self.saves = {"words": {
			"tklo": _("Tekleo file (.tklo)"),
		}}
		try:
			from PyQt5 import QtWidgets
			self._QtWidgets = QtWidgets
		except Exception:
			self._QtWidgets = None
		if hasattr(self, "_otwdSetting") and isinstance(self._otwdSetting, dict):
			self._otwdSetting.update({
				"name": _("Save .tklo files with standard formatting"),
				"category": _("Input and output"),
				"subcategory": _("Saving .tklo"),
			})

	def enable(self):		
		self._modules = set(self._mm.mods(type="modules")).pop()
		self._otxxSaver = self._modules.default("active", type="otxxSaver")
		try:
			_settings = self._modules.default(type="settings")
			self._otwdSetting = _settings.registerSetting(**{
				"internal_name": "org.openteacher.savers.otwd.enabled",
				"type": "boolean",
				"defaultValue": True,
			})
		except IndexError:
			self._otwdSetting = {"value": True}

		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			pass
		else:
			translator.languageChanged.handle(self._retranslate)
		self._retranslate()

		self.active = True

	def save(self, type, lesson, path):
		src_path = getattr(lesson, "path", "") or ""
		is_legacy_import = isinstance(src_path, str) and src_path.lower().endswith(".otwd")
		if path.lower().endswith(".otwd"):
			path = path[:-5] + ".tklo"
		if is_legacy_import:
			print("TEKKLEO_WARNING: converting legacy .otwd to .tklo on save:", src_path, "->", path)
			_tekleo_show_dialog(
				self._mm,
				"info",
				_tekleo_tr(self._mm, "Converting to .tklo"),
				_tekleo_tr(self._mm, "This lesson came from a legacy .otwd file and will be saved as .tklo (the original .otwd file will not be overwritten)."),
			)
		self._otxxSaver.save(lesson, path)

	def disable(self):
		self.active = False

		del self._modules
		del self._otxxSaver
		del self.saves
		if hasattr(self, "_otwdSetting"):
			del self._otwdSetting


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
	return OpenTeachingWordsSaverModule(moduleManager)
