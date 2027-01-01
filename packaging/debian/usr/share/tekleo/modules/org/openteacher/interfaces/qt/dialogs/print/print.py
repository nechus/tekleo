#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#	Copyright 2011-2013, Marten de Vries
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
import re
from pathlib import Path

class PrintDialogModule(object):
	"""The print dialog."""

	def __init__(self, moduleManager, *args, **kwargs):
		super(PrintDialogModule, self).__init__(*args, **kwargs)
		self._mm = moduleManager

		self.type = "printDialog"

		self.requires = (
			self._mm.mods(type="ui"),
		)


	@staticmethod
	def _defaultPdfPath(title):
		"""Return a portable default PDF output path."""

		title = str(title or "Untitled list").strip()

		# Replace characters forbidden in Windows filenames.
		name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", title)
		name = name.strip(" .")

		if name.lower().endswith(".pdf"):
			name = name[:-4].rstrip(" .")

		if not name:
			name = "Untitled list"

		# Avoid reserved Windows device names.
		reserved = {"CON", "PRN", "AUX", "NUL"}
		reserved.update("COM%d" % n for n in range(1, 10))
		reserved.update("LPT%d" % n for n in range(1, 10))

		if name.split(".")[0].upper() in reserved:
			name = "_" + name

		# Keep the filename within a conservative length limit.
		while len(name.encode("utf-8")) > 180:
			name = name[:-1]

		name = name.rstrip(" .")

		documents = QtCore.QStandardPaths.writableLocation(
			QtCore.QStandardPaths.DocumentsLocation
		)

		if (
			not documents
			or not os.path.isdir(documents)
			or not os.access(documents, os.W_OK)
		):
			documents = str(Path.home())

		return str(Path(documents) / (name + ".pdf"))

	@staticmethod
	def _newPrinter():
		printer = QtPrintSupport.QPrinter(QtPrintSupport.QPrinter.HighResolution)
		# Qt may initialize A4 even if the driver's default is Letter.
		name = printer.printerName()
		if name:
			info = QtPrintSupport.QPrinterInfo.printerInfo(name)
			if not info.isNull():
				size = info.defaultPageSize()
				if size.isValid():
					printer.setPageSize(size)

		# Keep the driver's minimum printable margins when they exceed 15 mm.
		layout = printer.pageLayout()
		layout.setUnits(QtGui.QPageLayout.Millimeter)
		minimum = layout.minimumMargins()
		printer.setPageMargins(
			max(15.0, minimum.left()), max(15.0, minimum.top()),
			max(15.0, minimum.right()), max(15.0, minimum.bottom()),
			QtPrintSupport.QPrinter.Millimeter
		)
		return printer

	def getConfiguredPrinter(self, title="Untitled list"):
		"""Returns a completely configured QPrinter, or None when the
		   user cancels the configuration dialog.

		"""
		printer = self._newPrinter()

		printer.setDocName(title)
		printer.setOutputFileName(self._defaultPdfPath(title))

		printDialog = QtPrintSupport.QPrintDialog(printer)
		result = printDialog.exec_()
		if not result:
			return
		return printer

	def enable(self):
		global QtCore, QtGui, QtPrintSupport
		try:
			from PyQt5 import QtCore, QtGui, QtPrintSupport
		except ImportError:
			#remain inactive
			return
		self.active = True

	def disable(self):
		self.active = False

def init(moduleManager):
	return PrintDialogModule(moduleManager)
