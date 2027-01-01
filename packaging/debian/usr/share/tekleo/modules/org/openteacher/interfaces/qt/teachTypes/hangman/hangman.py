#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#	Copyright 2011-2012, Cas Widdershoven
#	Copyright 2012-2013, Marten de Vries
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

import datetime
import contextlib
import weakref

def installQtClasses():
	global HangmanTeachWidget

	class HangmanTeachWidget(QtWidgets.QWidget):
		def __init__(self, wordModule, graphicsWidget, letterChosen, fadeDurationSetting, *args, **kwargs):
			super(HangmanTeachWidget, self).__init__(*args, **kwargs)
			self.wordModule = wordModule

			self.wrongCharacters = []
			self.guesses = []

			self.word = None
			self._lost = False

			self.hgraph = graphicsWidget

			letterChosen.handle(self._addLetter)
			self.fadeDurationSetting = fadeDurationSetting

			self.wordLabel = QtWidgets.QLabel()
			self.alreadyTriedLabel = QtWidgets.QLabel()
			self.triedLabel = QtWidgets.QLabel()

			hbox = QtWidgets.QHBoxLayout()

			self.inputLineEdit = QtWidgets.QLineEdit()
			self.inputLineEdit.textEdited.connect(self._textEdited)

			self.checkButton = QtWidgets.QPushButton()
			self.checkButton.setShortcut(QtCore.Qt.Key_Return)

			hbox.addWidget(self.inputLineEdit)
			hbox.addWidget(self.checkButton)

			self.hgraph.setMinimumSize(210, 140)
			self.hgraph.setMaximumSize(300, 165)
			self.hgraph.setSizePolicy(QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
			self.hgraph.show()
			vbox = QtWidgets.QVBoxLayout()
			vbox.addWidget(self.hgraph, 0, QtCore.Qt.AlignHCenter)
			vbox.addWidget(self.wordLabel)
			vbox.addWidget(self.alreadyTriedLabel)
			self.alreadyTriedLabel.hide()
			vbox.addWidget(self.triedLabel)
			vbox.addLayout(hbox)

			self.setLayout(vbox)

			self.retranslate()

			self.checkButton.clicked.connect(self._checkGuess)
			self.inputLineEdit.returnPressed.connect(self._checkGuess)

		def _addLetter(self, letter):
			# Only the currently visible edit
			if self.inputLineEdit.isVisible():
				self.inputLineEdit.insert(letter)
				self.inputLineEdit.setFocus()

		def updateLessonType(self, lessonType):
			self.lessonType = lessonType

			self.lessonType.newItem.handle(self._newWord)
			self.lessonType.lessonDone.handle(self._lessonDone)

		def _newWord(self, word):
			self.otWord = word
			self.guesses = []
			self.wrongCharacters = []

			self._lost = False
			self.triedLabel.setText('')
			self.word = None
			self.wordLabel.setText("")
			if self.isVisible():
				if self.hgraph.parent() is None:
					p = self.parent()
					while p is not None and not hasattr(p, 'addTopWidget'):
						p = p.parent()
					if p is not None:
						p.addTopWidget(self.hgraph)
					else:
						self.hgraph.setParent(self)
				self.hgraph.show()
			else:
				self.hgraph.hide()
			self.hgraph.mistakes = 0
			self.hgraph.update()

			self._start = datetime.datetime.now()
			self.word = self.wordModule.Word(word["answers"][0][0])
			self.inputLineEdit.clear()
			labelString = "-" * self.word.length
			self.wordLabel.setText(labelString)

			self.inputLineEdit.setFocus()

		def _lessonDone(self):
			self.lessonType.newItem.unhandle(self._newWord)
			self.lessonType.lessonDone.unhandle(self._lessonDone)
			del self.lessonType

		def retranslate(self):
			self.checkButton.setText(_("Check!"))
			self.alreadyTriedLabel.setText(_('Already tried'))
			self._renderTried()

		def _renderTried(self):
			if self._lost:
				self.triedLabel.setText(_("You lose, the answer was: ") + self._answerText())
			elif self.wrongCharacters:
				self.triedLabel.setText(_('Mistakes:  ') + '  |  '.join(self.wrongCharacters))
			else:
				self.triedLabel.clear()

		def _textEdited(self, text):
			try:
				self._end
			except AttributeError:
				self._end = datetime.datetime.now()
			else:
				if not str(text).strip():
					del self._end

		def _checkGuess(self):
			guess = str(self.inputLineEdit.text())
			if guess in self.guesses:
				self.alreadyTriedLabel.show()
				return
			self.alreadyTriedLabel.hide()
			wordLabelList = list(self.wordLabel.text())
			if len(guess) == 1:
				self.guesses.append(guess)
				results = self.word.guessCharacter(guess)
				if results:
					for i in results:
						wordLabelList[i[0]] = i[1]
					resultingString = ""
					for i in wordLabelList:
						resultingString += i
					self.wordLabel.setText(resultingString)
					if resultingString == str(self.word):
						self._showEndOfGame(True)
				else:
					self.wrongCharacters.append(str(guess))
					self._renderTried()
					self.hgraph.mistakes = self.word.mistakes
					self.hgraph.update()
					if self.word.mistakes >= 6:
						self._showEndOfGame(False)
			elif len(guess) > 1:
				self.guesses.append(guess)
				if self.word.guessWord(guess):
					self._showEndOfGame(True)
				else:
					self.hgraph.mistakes = self.word.mistakes
					self.hgraph.update()
					if self.word.mistakes >= 6:
						self._showEndOfGame(False)
			self.inputLineEdit.clear()
			if self.inputLineEdit.isVisible():
				self.inputLineEdit.setFocus(True)

		def _answerText(self):
			try:
				ans = self.otWord['answers'][0][0]
				if ans:
					return str(ans)
			except (AttributeError, KeyError, IndexError, TypeError):
				pass
			for attr in ('word', 'text', 'string'):
				val = getattr(self.word, attr, None)
				if isinstance(val, str) and val:
					return val
			return str(self.word)

		def _showEndOfGame(self, win):
			if win:
				self._previousResult = {"result": "right"}
				givenAnswer = self._answerText()
			else:
				self._previousResult = {"result": "wrong"}
				givenAnswer = _("hanged man")

			self._previousResult.update({
				"itemId": self.otWord["id"],
				"givenAnswer": givenAnswer,
			})

			self.guesses = []

			try:
				self._end
			except AttributeError:
				self._end = datetime.datetime.now()
			self._previousResult.update({
				"active": {
					"start": self._start,
					"end": self._end,
				},
			})


			if win:
				self._timerFinished()
			else:
				self._lost = True
				self._renderTried()
				timeLine = QtCore.QTimeLine(self.fadeDurationSetting["value"], self)
				timeLine.setFrameRange(0, 255) #256 color steps
				timeLine.frameChanged.connect(self._fade)
				timeLine.finished.connect(self._timerFinished)
				timeLine.start()
				self.inputLineEdit.setEnabled(False)

		def _fade(self, step):
			stylesheet = "QLabel {color: rgb(%s, %s, %s, %s)}" % (255, 00, 00, 255-step)
			self.triedLabel.setStyleSheet(stylesheet)

		def _timerFinished(self):
			self.inputLineEdit.setEnabled(True)
			del self._end
			self.triedLabel.setStyleSheet("")

			self.guesses = []
			self.wrongCharacters = []

			self.triedLabel.setText('')
			self._lost = False
			self.word = None
			self.wordLabel.setText("")
			self.hgraph.mistakes = 0
			self.hgraph.update()

			self.lessonType.setResult(self._previousResult)

class TypingTeachTypeModule(object):
	def __init__(self, moduleManager, *args, **kwargs):
		super(TypingTeachTypeModule, self).__init__(*args, **kwargs)
		self._mm = moduleManager

		self.type = "teachType"

		self.uses = (
			self._mm.mods(type="translator"),
			self._mm.mods(type="settings"),
			#for the fade duration setting.
			self._mm.mods(type="typingInput"),
		)

		self.filesWithTranslations = ("hangman.py",)

		x = 890
		self.priorities = {
			"all": x,
			"selfstudy": x,
			"student@home": x,
			"code-documentation": x,
			"test-suite": x,
			"default": -1,
		}

	def enable(self):
		global QtCore, QtWidgets, graphics, word
		try:
			from PyQt5 import QtCore, QtWidgets
		except ImportError:
			return
		installQtClasses()
		self._activeWidgets = weakref.WeakSet()

		graphics = self._mm.import_("graphics")
		word = self._mm.import_("word")

		self._modules = set(self._mm.mods(type="modules")).pop()

		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			pass
		else:
			translator.languageChanged.handle(self._retranslate)
		try:
			self._fadeDurationSetting = self._modules.default(
				"active",
				type="settings"
			).setting("org.openteacher.inputTyping.fadeDuration")
		except (IndexError, KeyError):
			self._fadeDurationSetting = {
				"value": 4000
			}
		self._retranslate()

		self.dataType = "words"
		self.active = True

	def disable(self):
		self.active = False

		del self.dataType
		del self.name
		del self._modules
		del self._fadeDurationSetting
		del self._activeWidgets

	def _retranslate(self):
		global _, ngettext

		#Translations
		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			_, ngettext = str, lambda a, b, n: a if n == 1 else b
		else:
			_, ngettext = translator.gettextFunctions(
				self._mm.resourcePath("translations")
			)
		#. TRANSLATORS: Practice mode tab referring to the Hangman word game for answers (e.g. 'Colgado' in Spanish).
		self.name = _("Hangman")
		for widget in list(self._activeWidgets):
			try:
				widget.retranslate()
			except RuntimeError:
				self._activeWidgets.discard(widget)

	def createWidget(self, tabChanged, letterChosen, addSideWidget, removeSideWidget, addTopWidget=None, removeTopWidget=None):
		graphicWidget = graphics.HangmanGraphics()
		graphicWidget.hide()
		widget = HangmanTeachWidget(word, graphicWidget, letterChosen, self._fadeDurationSetting)

		@tabChanged.connect
		def addRemoveGraphicsWidget(newWidget):
			removeSideWidget(graphicWidget)
			if newWidget is widget:
				if callable(addTopWidget):
					addTopWidget(graphicWidget)
				else:
					parent = widget.parent()
					while parent is not None and not hasattr(parent, 'addTopWidget'):
						parent = parent.parent()
					if parent is not None:
						parent.addTopWidget(graphicWidget)
				graphicWidget.show()
				graphicWidget.update()
			else:
				graphicWidget.hide()
				if callable(removeTopWidget):
					removeTopWidget(graphicWidget)
				graphicWidget.setParent(None)

		self._activeWidgets.add(widget)
		return widget

def init(moduleManager):
	return TypingTeachTypeModule(moduleManager)
