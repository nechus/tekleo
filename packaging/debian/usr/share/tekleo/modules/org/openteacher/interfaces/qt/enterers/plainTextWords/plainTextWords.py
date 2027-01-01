#!/usr/bin/env python3
# -*- coding: utf-8 -*-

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

import contextlib

def installQtClasses():
	global EnterPlainTextDialog

	class EnterPlainTextDialog(QtWidgets.QDialog):
		def __init__(self, parseList, charsKeyboard, *args, **kwargs):
			super(EnterPlainTextDialog, self).__init__(*args, **kwargs)

			self._parseList = parseList

			buttonBox = QtWidgets.QDialogButtonBox(
				QtWidgets.QDialogButtonBox.Cancel | QtWidgets.QDialogButtonBox.Ok,
				parent=self
			)
			buttonBox.accepted.connect(self.accept)
			buttonBox.rejected.connect(self.reject)

			self._label = QtWidgets.QLabel()
			self._label.setWordWrap(True)
			#make sure the label doesn't claim too much space when e.g.
			#being full screen.
			self._label.setSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Fixed)
			self._titleLabel = QtWidgets.QLabel()
			self._titleTextBox = QtWidgets.QLineEdit(self)
			self._titleLabel.setBuddy(self._titleTextBox)
			self._instructionsLabel = QtWidgets.QLabel()
			# QTextEdit uses the paragraph's natural direction for alignment;
			# QPlainTextEdit anchors RTL paragraphs to the physical left.
			self._instructionsTextBox = QtWidgets.QTextEdit(self)
			self._instructionsTextBox.setAcceptRichText(False)
			self._instructionsLabel.setBuddy(self._instructionsTextBox)
			self._instructionsTextBox.setTabChangesFocus(True)
			self._instructionsTextBox.setMinimumHeight(56)
			self._instructionsTextBox.setMaximumHeight(76)
			self._textEdit = QtWidgets.QTextEdit()
			self._textEdit.setAcceptRichText(False)

			self._charsKeyboard = charsKeyboard
			splitter = QtWidgets.QSplitter()
			splitter.addWidget(self._textEdit)
			splitter.setStretchFactor(0, 1)
			if charsKeyboard:
				splitter.addWidget(charsKeyboard)
				splitter.setStretchFactor(1, 0)
				splitter.setCollapsible(1, False)
				self._reserveKeyboardWidth()
				splitter.setSizes([560, charsKeyboard.minimumWidth()])
				charsKeyboard.letterChosen.handle(self._addLetter)

			layout = QtWidgets.QVBoxLayout()
			metadataLayout = QtWidgets.QGridLayout()
			metadataLayout.addWidget(self._titleLabel, 0, 0)
			metadataLayout.addWidget(self._titleTextBox, 0, 1)
			metadataLayout.addWidget(self._instructionsLabel, 1, 0, QtCore.Qt.AlignTop)
			metadataLayout.addWidget(self._instructionsTextBox, 1, 1)
			metadataLayout.setColumnStretch(1, 1)
			layout.addLayout(metadataLayout)
			layout.addWidget(self._label)
			layout.addWidget(splitter)
			layout.addWidget(buttonBox)
			self.setLayout(layout)

		def _reserveKeyboardWidth(self):
			keyboard = self._charsKeyboard
			if keyboard is None:
				return
			width = 240
			scroll = keyboard.findChild(QtWidgets.QScrollArea)
			if scroll is not None and scroll.widget() is not None:
				buttons = scroll.widget().findChildren(QtWidgets.QPushButton, options=QtCore.Qt.FindDirectChildrenOnly)
				contentWidth = max((b.sizeHint().width() + 4 for b in buttons), default=0)
				width = max(width, contentWidth + scroll.verticalScrollBar().sizeHint().width() + 2 * scroll.frameWidth())
			keyboard.setMinimumWidth(width)

		def _addLetter(self, letter):
			self._textEdit.insertPlainText(letter)
			self._textEdit.setFocus(True)

		def retranslate(self):
			self._titleLabel.setText(_("Title:"))
			self._instructionsLabel.setText(_("Instructions:"))
			self._label.setText(_("Enter the plain text in the text area. Put each question on a new line and separate it from its answer with an equals sign ( = ) or a tab."))
			self.setWindowTitle(_("Create lesson by entering plain text"))

			QtCore.QTimer.singleShot(0, self._reserveKeyboardWidth)

		def focus(self):
			self._textEdit.setFocus(True)

		@property
		def lesson(self):
			text = str(self._textEdit.toPlainText())
			try:
				lesson = self._parseList(text)
				title = self._titleTextBox.text()
				instructions = self._instructionsTextBox.toPlainText()
				if title.strip():
					lesson["list"]["title"] = title
				if instructions.strip():
					lesson["list"]["instructions"] = instructions
				return lesson
			except ValueError:
				QtWidgets.QMessageBox.warning(
					self,
					_("Missing equals sign or tab"),
					_("Please make sure every line contains an '='-sign or tab between the questions and answers.")
				)

class PlainTextWordsEntererModule(object):
	def __init__(self, moduleManager, *args, **kwargs):
		super(PlainTextWordsEntererModule, self).__init__(*args, **kwargs)
		self._mm = moduleManager

		self.type = "plainTextWordsEnterer"
		self.requires = (
			self._mm.mods(type="ui"),
			self._mm.mods(type="buttonRegister"),
			self._mm.mods(type="wordListStringParser"),
			self._mm.mods(type="loaderGui"),
		)
		self.uses = (
			self._mm.mods(type="translator"),
			self._mm.mods(type="charsKeyboard"),
		)
		x = 960
		self.priorities = {
			"all": x,
			"selfstudy": x,
			"student@home": x,
			"student@school": x,
			"teacher": x,
			"words-only": x,
			"code-documentation": x,
			"test-suite": x,
			"default": -1,
		}
		self.filesWithTranslations = ("plainTextWords.py",)

	@property
	def _charsKeyboard(self):
		try:
			return self._modules.default(
				"active",
				type="charsKeyboard"
			).createWidget()
		except IndexError:
			return

	def enable(self):
		global QtCore, QtWidgets
		try:
			from PyQt5 import QtCore, QtWidgets
		except ImportError:
			#stay disabled
			return
		installQtClasses()

		self._references = set()
		self._activeDialogs = set()

		self._modules = set(self._mm.mods(type="modules")).pop()
		self._uiModule = self._modules.default("active", type="ui")

		self._button = self._modules.default("active", type="buttonRegister").registerButton("create")
		self._button.clicked.handle(self.createLesson)
		self._button.changePriority.send(self.priorities["all"])
		self._button.changeSize.send("small")
		with contextlib.suppress(AttributeError):
			self._uiModule.plainTextLessonAction.triggered.handle(self.createLesson)

		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			pass
		else:
			translator.languageChanged.handle(self._retranslate)
		self._retranslate()

		self.active = True

	def _retranslate(self):
		#Translations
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

		self._button.changeText.send(_("Create lesson by entering plain text"))
		for dialog in self._activeDialogs:
			dialog.retranslate()
			dialog.tab.title = dialog.windowTitle()

	def createLesson(self):
		parseList = self._modules.default(
			"active",
			type="wordListStringParser"
		).parseList

		eptd = EnterPlainTextDialog(parseList, self._charsKeyboard)
		self._activeDialogs.add(eptd)

		tab = self._uiModule.addCustomTab(eptd)
		tab.closeRequested.handle(tab.close)
		eptd.tab = tab

		self._retranslate()

		eptd.focus()
		eptd.accepted.connect(lambda: self._loadLesson(eptd.lesson))
		eptd.finished.connect(tab.close)
		eptd.finished.connect(lambda: self._activeDialogs.remove(eptd))

	def _loadLesson(self, lesson):
		if not lesson:
			return
		lesson["changed"] = True
		with contextlib.suppress(NotImplementedError):
			self._modules.default("active", type="loaderGui").loadFromLesson("words", lesson)

	def disable(self):
		self.active = False

		self._modules.default("active", type="buttonRegister").unregisterButton(self._button)

		del self._references
		del self._activeDialogs
		del self._modules
		del self._uiModule
		del self._button

def init(moduleManager):
	return PlainTextWordsEntererModule(moduleManager)
