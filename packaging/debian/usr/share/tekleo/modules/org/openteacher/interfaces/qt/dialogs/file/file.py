#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#	Copyright 2011-2014, Marten de Vries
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

import os

class FileDialogsModule(object):
	"""The file dialogs; used to get filenames for loading and saving."""

	def __init__(self, moduleManager, *args, **kwargs):
		super(FileDialogsModule, self).__init__(*args, **kwargs)
		self._mm = moduleManager

		self.type = "fileDialogs"
		self.uses = (
			self._mm.mods(type="translator"),
		)
		self.requires = (
			self._mm.mods(type="ui"),
		)

	def getSavePath(self, onSuccess, startdir, exts, default, onError=None, filenameHint=""):
		stringExts = []

		filters = [name + " (*." + ext + ")" for ext, name in exts]

		fileDialog = QtWidgets.QFileDialog()
		fileDialog.setAcceptMode(QtWidgets.QFileDialog.AcceptSave)
		fileDialog.setWindowTitle(_("Save file"))
		fileDialog.setNameFilters(filters)
		fileDialog.selectNameFilter(default[1] + " (*." + default[0] + ")")

		# Resolve the initial save directory.
		from PyQt5 import QtCore
		directory = ""

		if startdir:
			path = os.path.abspath(os.path.expanduser(startdir))
			directory = path if os.path.isdir(path) else os.path.dirname(path)

		if not directory or not os.path.isdir(directory) or not os.access(directory, os.W_OK):
			directory = QtCore.QStandardPaths.writableLocation(
				QtCore.QStandardPaths.DocumentsLocation
			)

		if not directory or not os.path.isdir(directory) or not os.access(directory, os.W_OK):
			directory = os.path.expanduser("~")

		fileDialog.setDirectory(directory)

		# Suggest a portable filename, never a path. The lesson title is not changed.
		if filenameHint:
			invalid = '<>:"/\\|?*'
			name = "".join("_" if ch in invalid or ord(ch) < 32 else ch for ch in str(filenameHint)).strip(" .")
			if name:
				# Windows reserves these device names, even with an extension.
				stem = name.split(".", 1)[0].upper()
				if stem in {"CON", "PRN", "AUX", "NUL"} or (len(stem) == 4 and stem[:3] in {"COM", "LPT"} and stem[3] in "123456789"):
					name = "_" + name
				suffix = "." + default[0]
				if name.lower().endswith(suffix.lower()):
					name = name[:-len(suffix)] + suffix
				else:
					name += suffix
				fileDialog.selectFile(name)

		tab = self._ui.addCustomTab(fileDialog, previousTabOnClose=True)
		tab.title = fileDialog.windowTitle()
		tab.closeRequested.handle(tab.close)
		fileDialog.finished.connect(tab.close)

		def onFileDialogAccepted():
			rawExt = str(fileDialog.selectedNameFilter().split("(*")[1].split(")")[0]).strip()
			chosenExt = rawExt[1:] if rawExt.startswith("*") else rawExt
			filename = str(fileDialog.selectedFiles()[0])
			base, currentExt = os.path.splitext(filename)
			extensions = [u"." + e[0] for e in exts]
			if chosenExt in extensions:
				if currentExt != chosenExt:
					filename = (base if currentExt in extensions else filename) + chosenExt
			elif currentExt not in extensions:
				filename += chosenExt
			onSuccess(filename)
		fileDialog.accepted.connect(onFileDialogAccepted)
		if onError:
			fileDialog.rejected.connect(onError)

	def getLoadPath(self, onSuccess, startdir, exts, fileType=None, onError=None):
		if not fileType:
			fileType = _("Lessons")
		stringExts = ("*." + ext for ext, name in exts)
		ordered_exts = sorted(exts, key=lambda item: (0 if item[0] == "tklo" else 1, item[1].lower(), item[0]))
		filters = []
		for ext, name in ordered_exts:
			filters.append(u"%s (*.%s)" % (name, ext))
		filter = u";;".join(filters)

		fileDialog = QtWidgets.QFileDialog()
		fileDialog.setFileMode(QtWidgets.QFileDialog.ExistingFile)
		fileDialog.setWindowTitle(_("Choose file to open"))
		fileDialog.setNameFilter(filter)
		fileDialog.setDirectory(startdir)

		tab = self._ui.addCustomTab(fileDialog, previousTabOnClose=True)
		tab.title = fileDialog.windowTitle()
		tab.closeRequested.handle(tab.close)
		fileDialog.finished.connect(tab.close)

		def onFileDialogAccepted():
			onSuccess(str(fileDialog.selectedFiles()[0]))
		fileDialog.accepted.connect(onFileDialogAccepted)

		if onError:
			fileDialog.rejected.connect(onError)

	def enable(self):
		global QtWidgets
		try:
			from PyQt5 import QtWidgets
		except ImportError:
			#remain inactive
			return
		self._modules = set(self._mm.mods(type="modules")).pop()
		self._ui = self._modules.default("active", type="ui")

		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			pass
		else:
			translator.languageChanged.handle(self._retranslate)
		self._retranslate()

		self.active = True

	def _retranslate(self):
		global _
		global ngettext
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
		del self._ui

def init(moduleManager):
	return FileDialogsModule(moduleManager)
