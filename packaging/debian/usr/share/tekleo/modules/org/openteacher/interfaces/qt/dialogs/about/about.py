#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#	Copyright 2011-2013, Marten de Vries
#	Copyright 2008-2011, Roel Huybrechts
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

from string import Template
from html import escape
import weakref

def installQtClasses():
	global AboutDialog

	class AboutTextLabel(QtWidgets.QLabel):
		def __init__(self, metadata, templatePath, *args, **kwargs):
			super(AboutTextLabel, self).__init__(*args, **kwargs)

			self._metadata = metadata
			self._templatePath = templatePath

			self.setOpenExternalLinks(True)
			self.setAlignment(QtCore.Qt.AlignCenter)

		def retranslate(self):
			with open(self._templatePath, encoding="utf-8") as file:
				template = Template(file.read())
			data = {
				key: escape(str(self._metadata[key]), quote=True)
				for key in ("version", "copyrightYears", "authors", "website")
			}
			data["websiteText"] = escape(str(_("Project website")), quote=True)
			data["versionText"] = escape(_("Version %s") % self._metadata["version"], quote=True)
			self.setText(template.substitute(data))

	class AboutImageLabel(QtWidgets.QLabel):
		def __init__(self, metadata, *args, **kwargs):
			super(AboutImageLabel, self).__init__(*args, **kwargs)

			self._sourcePixmap = QtGui.QPixmap(metadata["comicPath"])
			self.setAlignment(QtCore.Qt.AlignCenter)
			self.setMinimumSize(1, 1)
			self._updateScaledPixmap()

		def _updateScaledPixmap(self):
			if self._sourcePixmap.isNull():
				return
			target_w = max(1, min(self.width() if self.width() > 0 else 700, 700))
			target_h = max(1, min(self.height() if self.height() > 0 else 378, 378))
			scaled = self._sourcePixmap.scaled(
				target_w,
				target_h,
				QtCore.Qt.KeepAspectRatio,
				QtCore.Qt.SmoothTransformation,
			)
			super(AboutImageLabel, self).setPixmap(scaled)

		def resizeEvent(self, event):
			super(AboutImageLabel, self).resizeEvent(event)
			self._updateScaledPixmap()

	class AboutWidget(QtWidgets.QWidget):
		"""The about page (shows some metadata)."""

		def __init__(self, metadata, templatePath, *args, **kwargs):
			super(AboutWidget, self).__init__(*args, **kwargs)

			imageLabel = AboutImageLabel(metadata)
			self.textLabel = AboutTextLabel(metadata, templatePath)

			layout = QtWidgets.QVBoxLayout()
			layout.addStretch()
			layout.addWidget(imageLabel)
			layout.addStretch()
			layout.addWidget(self.textLabel)
			layout.addStretch()
			self.setLayout(layout)

		def retranslate(self):
			self.textLabel.retranslate()

	class ShortLicenseWidget(QtWidgets.QWidget):
		def __init__(self, metadata, *args, **kwargs):
			super(ShortLicenseWidget, self).__init__(*args, **kwargs)

			label = QtWidgets.QLabel()
			label.setText(metadata["licenseIntro"])
			self.fullLicenseButton = QtWidgets.QPushButton()

			vbox = QtWidgets.QVBoxLayout()
			vbox.addWidget(label)
			vbox.addWidget(self.fullLicenseButton)

			self.layout = QtWidgets.QHBoxLayout()
			self.layout.addStretch()
			self.layout.addLayout(vbox)
			self.layout.addStretch()
			self.setLayout(self.layout)

		def retranslate(self):
			self.fullLicenseButton.setText(_("Full license text"))

	class LongLicenseWidget(QtWidgets.QTextEdit):
		def __init__(self, metadata, *args, **kwargs):
			super(LongLicenseWidget, self).__init__(*args, **kwargs)

			self.setReadOnly(True)
			self.setText(metadata["license"])

	class LicenseWidget(QtWidgets.QStackedWidget):
		"""The license page. Can show both the short copyright notice,
		   and the full license.

		"""
		def __init__(self, metadata, *args, **kwargs):
			super(LicenseWidget, self).__init__(*args, **kwargs)

			self.shortLicenseWidget = ShortLicenseWidget(metadata)
			self.longLicenseWidget = LongLicenseWidget(metadata)

			self.shortLicenseWidget.fullLicenseButton.clicked.connect(self.showFullLicense)

			self.addWidget(self.shortLicenseWidget)
			self.addWidget(self.longLicenseWidget)

		def retranslate(self):
			self.shortLicenseWidget.retranslate()

		def showFullLicense(self):
			self.setCurrentIndex(1) #longLicenseWidget

	class AuthorsWidget(QtWidgets.QWidget):
		"""The authors widget. Displays all authors of OpenTeacher as a
		   simple static text list.

		"""
		def __init__(self, authors, *args, **kwargs):
			super(AuthorsWidget, self).__init__(*args, **kwargs)

			self.textView = QtWidgets.QTextEdit()
			self.textView.setReadOnly(True)


			self.layout = QtWidgets.QVBoxLayout()
			self.layout.addWidget(self.textView)
			self.setLayout(self.layout)
			self.setAuthors(authors)

		def setAuthors(self, authors):
			grouped = {}
			translators_by_lang = {}
			for task, name, language in sorted(authors, key=lambda x: (x[1].casefold(), x[0], x[2] or "")):
				if language is None:
					grouped.setdefault(task, []).append(name)
				else:
					translators_by_lang.setdefault(language, []).append(name)
			lines = []
			for task, names in grouped.items():
				lines.append(f"<b>{escape(task)}</b>")
				for name in dict.fromkeys(names):
					lines.append(f"&nbsp;&nbsp;• {escape(name)}")
				lines.append("")
			if translators_by_lang:
				lines.append(f"<b>{escape(_('Translators'))}</b>")
				for lang in sorted(translators_by_lang, key=str.casefold):
					lines.append(f"&nbsp;&nbsp;<b>{escape(lang)}</b>")
					for name in dict.fromkeys(translators_by_lang[lang]):
						lines.append(f"&nbsp;&nbsp;&nbsp;&nbsp;• {escape(name)}")
				lines.append("")
			self.textView.setHtml("<br>".join(lines))

	class AboutDialog(QtWidgets.QTabWidget):
		"""The about dialog, consists of an about page, a license page
		   and an authors page.

		"""
		def __init__(self, authors, metadata, templatePath, *args, **kwargs):
			super(AboutDialog, self).__init__(*args, **kwargs)

			self.setTabPosition(QtWidgets.QTabWidget.South)
			self.setDocumentMode(True)

			self.aboutWidget = AboutWidget(metadata, templatePath)
			self.licenseWidget = LicenseWidget(metadata)
			self.authorsWidget = AuthorsWidget(authors)

			self.addTab(self.aboutWidget, "")
			self.addTab(self.licenseWidget, "")
			self.addTab(self.authorsWidget, "")

		def retranslate(self):
			self.setWindowTitle(_("About"))
			self.setTabText(0, _("About"))
			self.setTabText(1, _("License"))
			self.setTabText(2, _("OpenTeacher authors"))

			self.aboutWidget.retranslate()
			self.licenseWidget.retranslate()

class AboutDialogModule(object):
	"""Provides the about dialog."""

	def __init__(self, moduleManager, *args, **kwargs):
		super(AboutDialogModule, self).__init__(*args, **kwargs)

		self._mm = moduleManager
		self.type = "about"

		self.requires = (
			self._mm.mods(type="ui"),
		)
		self.uses = (
			self._mm.mods(type="translator"),
			self._mm.mods(type="authors"),
		)
		self.filesWithTranslations = ("about.py",)

	def show(self):
		try:
			module = self._modules.default("active", type="authors")
		except IndexError:
			authors = set()
		else:
			authors = module.registeredAuthorDetails
		metadata = self._modules.default("active", type="metadata").metadata
		templatePath = self._mm.resourcePath("about.html")
		dialog = AboutDialog(authors, metadata, templatePath)
		self._activeDialogs.add(dialog)

		tab = self._modules.default("active", type="ui").addCustomTab(dialog)
		dialog.tab = tab
		tab.closeRequested.handle(tab.close)

		self._retranslate()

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
		if not self._activeDialogs:
			return
		try:
			authors = self._modules.default("active", type="authors").registeredAuthorDetails
		except IndexError:
			authors = set()
		metadata = self._modules.default("active", type="metadata").metadata
		for dialog in list(self._activeDialogs):
			try:
				dialog.aboutWidget.textLabel._metadata = metadata
				dialog.authorsWidget.setAuthors(authors)
				dialog.retranslate()
				dialog.tab.title = dialog.windowTitle()
			except RuntimeError:
				self._activeDialogs.discard(dialog)

	def enable(self):
		global QtCore, QtWidgets, QtGui
		try:
			from PyQt5 import QtCore, QtWidgets, QtGui
		except ImportError:
			return #remain inactive
		installQtClasses()

		self._modules = set(self._mm.mods(type="modules")).pop()
		self._activeDialogs = weakref.WeakSet()

		#load translator
		self._translator = None
		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			pass
		else:
			self._translator = translator
			translator.languageChangeDone.handle(self._retranslate)
		self._retranslate()

		self.active = True

	def disable(self):
		self.active = False
		if self._translator is not None:
			self._translator.languageChangeDone.unhandle(self._retranslate)
		del self._translator

		del self._modules
		del self._activeDialogs

def init(moduleManager):
	return AboutDialogModule(moduleManager)
