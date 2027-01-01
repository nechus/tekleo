#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#	Copyright 2011-2013, Marten de Vries
#	Copyright 2011, Cas Widdershoven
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

import datetime
import weakref
import contextlib

class EmptyLesson(object):
	def __init__(self, *args, **kwargs):
		super(EmptyLesson, self).__init__(*args, **kwargs)

		self.list = {}

def installQtClasses():
	global SpellingHighlighter, WordsTableView, WordsTableModel, EnterWidget

	class SpellingHighlighter(QtGui.QSyntaxHighlighter):
		_format = QtGui.QTextCharFormat()
		_format.setUnderlineColor(QtCore.Qt.red)
		_format.setUnderlineStyle(QtGui.QTextCharFormat.SpellCheckUnderline)

		def __init__(self, checkWord, splitWords, *args, **kwargs):
			super(SpellingHighlighter, self).__init__(*args, **kwargs)

			self._checkWord = checkWord
			self._splitWords = splitWords

		def highlightBlock(self, text):
			text = str(text)
			if text.endswith(u"…"):
				#might not be the best tokenization, but better than
				#what enchant can do in this situation...
				if u" " in text:
					text = text.rsplit(u" ", 1)[0]
				else:
					text = u""

			for word, pos in self._splitWords(text):
				if not self._checkWord(word):
					self.setFormat(pos, len(word), self._format)

	class WordsTableItemDelegate(QtWidgets.QStyledItemDelegate):
		"""A default delegate, with the difference that it installs an event
		   filter for some non-default keys. The equals key and return key
		   are, from the perspective of Qt, equal to the tab key. It
		   also allows callers to access the current editor via the
		   currentEditor property, and paints html when displaying.

		   Next to that, it offers spell checking. Set the
		   'checkQuestion' and 'checkAnswer' properties to a function
		   that checks one word before using this class because of that.

		"""
		def eventFilter(self, object, event):
			if (event.type() == QtCore.QEvent.KeyPress and event.key() in (QtCore.Qt.Key_Equal, QtCore.Qt.Key_Return)):
				event = QtGui.QKeyEvent(
					event.type(),
					QtCore.Qt.Key_Tab,
					event.modifiers(),
					event.text(),
					event.isAutoRepeat(),
					event.count()
				)
			return super(WordsTableItemDelegate, self).eventFilter(object, event)

		def paint(self, painter, option, index):
			self.initStyleOption(option, index)

			#set up document with syntax highlighting
			document = QtGui.QTextDocument()

			check = lambda item: True
			split = lambda words: []
			with contextlib.suppress(AttributeError):
				if index.column() == 0:
					check = self.checkQuestion
					split = self.splitQuestion
				elif index.column() == 1:
					check = self.checkAnswer
					split = self.splitAnswer
			SpellingHighlighter(check, split, document)

			# Give the document the cell width so Qt can align each
			# paragraph to its natural leading edge, including RTL text.
			textOption = document.defaultTextOption()
			textOption.setTextDirection(QtCore.Qt.LayoutDirectionAuto)
			textOption.setAlignment(QtCore.Qt.AlignLeading)
			textOption.setWrapMode(QtGui.QTextOption.NoWrap)
			document.setDefaultTextOption(textOption)
			document.setDefaultFont(option.font)
			width = max(1, option.rect.width())
			text = option.widget.fontMetrics().elidedText(
				option.text, option.textElideMode,
				max(0, int(width - 2 * document.documentMargin()))
			)
			document.setHtml(text)
			document.setTextWidth(width)

			#calculate place to start rendering
			yPos = option.rect.center().y() - option.widget.fontMetrics().height() / 2 - document.documentMargin()
			startPoint = QtCore.QPoint(int(option.rect.x()), int(yPos))

			#move to place to start rendering, render, and move back.
			painter.save()
			painter.setClipRect(option.rect, QtCore.Qt.IntersectClip)
			painter.translate(startPoint)
			document.drawContents(painter)
			painter.restore()

		def createEditor(self, parent, option, index):
			self.currentEditor = super(WordsTableItemDelegate, self).createEditor(
				parent, option, index
			)
			return self.currentEditor

	class WrappedHeader(QtWidgets.QHeaderView):
		"""Native header chrome with width-aware, shaped multilingual text."""
		def __init__(self, parent):
			super().__init__(QtCore.Qt.Horizontal, parent)
			self.setDefaultSectionSize(180)
			self.setMinimumSectionSize(48)
			self.setSectionsClickable(True)
			self.sectionResized.connect(self.refreshHeight)
			self.sortIndicatorChanged.connect(self.refreshHeight)

		def _option(self, section, rect):
			opt = QtWidgets.QStyleOptionHeader()
			self.initStyleOption(opt)
			opt.rect = rect
			opt.section = section
			opt.text = ""
			opt.textAlignment = QtCore.Qt.AlignCenter
			if self.count() == 1:
				opt.position = QtWidgets.QStyleOptionHeader.OnlyOneSection
			elif self.visualIndex(section) == 0:
				opt.position = QtWidgets.QStyleOptionHeader.Beginning
			elif self.visualIndex(section) == self.count() - 1:
				opt.position = QtWidgets.QStyleOptionHeader.End
			else:
				opt.position = QtWidgets.QStyleOptionHeader.Middle
			opt.sortIndicator = QtWidgets.QStyleOptionHeader.None_
			if self.isSortIndicatorShown() and section == self.sortIndicatorSection():
				opt.sortIndicator = (QtWidgets.QStyleOptionHeader.SortDown
					if self.sortIndicatorOrder() == QtCore.Qt.AscendingOrder
					else QtWidgets.QStyleOptionHeader.SortUp)
			return opt

		def _layout(self, section, width):
			label = self.model().headerData(section, QtCore.Qt.Horizontal, QtCore.Qt.DisplayRole) or ""
			opt = self._option(section, QtCore.QRect(0, 0, width, 100))
			rect = self.style().subElementRect(QtWidgets.QStyle.SE_HeaderLabel, opt, self)
			layout = QtGui.QTextLayout(str(label), self.font())
			textopt = QtGui.QTextOption()
			textopt.setWrapMode(QtGui.QTextOption.WrapAtWordBoundaryOrAnywhere)
			textopt.setAlignment(QtCore.Qt.AlignHCenter)
			textopt.setTextDirection(self.layoutDirection())
			layout.setTextOption(textopt)
			layout.beginLayout()
			height = 0
			while True:
				line = layout.createLine()
				if not line.isValid():
					break
				line.setLineWidth(max(1, rect.width() - 8))
				line.setPosition(QtCore.QPointF(0, height))
				height += line.height()
			layout.endLayout()
			return layout, height

		def refreshHeight(self, *args):
			if self.model() is None or not self.count():
				return
			height = max((self._layout(i, self.sectionSize(i))[1]
				for i in range(self.count()) if not self.isSectionHidden(i)), default=0)
			margin = self.style().pixelMetric(QtWidgets.QStyle.PM_HeaderMargin, None, self)
			self.setFixedHeight(max(self.fontMetrics().height(), int(height + 0.999)) + 2 * margin + 4)
			self.viewport().update()

		def changeEvent(self, event):
			super().changeEvent(event)
			if event.type() in (QtCore.QEvent.FontChange, QtCore.QEvent.StyleChange, QtCore.QEvent.LayoutDirectionChange):
				self.refreshHeight()

		def paintSection(self, painter, rect, section):
			if not rect.isValid():
				return
			opt = self._option(section, rect)
			self.style().drawControl(QtWidgets.QStyle.CE_Header, opt, painter, self)
			labelrect = self.style().subElementRect(QtWidgets.QStyle.SE_HeaderLabel, opt, self)
			layout, height = self._layout(section, rect.width())
			painter.save()
			painter.setClipRect(labelrect)
			painter.setPen(opt.palette.color(QtGui.QPalette.ButtonText))
			layout.draw(painter, QtCore.QPointF(labelrect.x() + 4, labelrect.y() + (labelrect.height() - height) / 2))
			painter.restore()

	class WordsTableView(QtWidgets.QTableView):
		def __init__(self, createChecker, *args, **kwargs):
			super(WordsTableView, self).__init__(*args, **kwargs)

			self._createChecker = createChecker

			self.setHorizontalHeader(WrappedHeader(self))
			self.setItemDelegate(WordsTableItemDelegate())
			self.setAlternatingRowColors(True)
			self.setSortingEnabled(True)

		def _questionLanguageChanged(self):
			try:
				lang = self.model().lesson.list["questionLanguage"]
			except KeyError:
				pass
			else:
				checker = self._createChecker(lang)
				self.itemDelegate().checkQuestion = checker.check
				self.itemDelegate().splitQuestion = checker.split
				self._wholeModelChanged()

		def _answerLanguageChanged(self):
			try:
				lang = self.model().lesson.list["answerLanguage"]
			except KeyError:
				pass
			else:
				checker = self._createChecker(lang)
				self.itemDelegate().checkAnswer = checker.check
				self.itemDelegate().splitAnswer = checker.split
				self._wholeModelChanged()

		def _wholeModelChanged(self):
			self.model().dataChanged.emit(
				self.model().index(0, 0),
				self.model().index(self.model().rowCount() -1, self.model().columnCount() -1)
			)

		def setModel(self, *args, **kwargs):
			with contextlib.suppress(AttributeError):
				#AttributeError: first time.
				self.model().modelReset.disconnect(self._modelReset)
				self.model().headerDataChanged.disconnect(self._headerChanged)
				self.model().questionLanguageChanged.disconnect(self._questionLanguageChanged)
				self.model().answerLanguageChanged.disconnect(self._answerLanguageChanged)

			result = super(WordsTableView, self).setModel(*args, **kwargs)

			self.model().modelReset.connect(self._modelReset)
			self.model().headerDataChanged.connect(self._headerChanged)
			self.model().questionLanguageChanged.connect(self._questionLanguageChanged)
			self.model().answerLanguageChanged.connect(self._answerLanguageChanged)

			#setting the model is 'resetting' too.
			self._modelReset()

			return result

		def _headerChanged(self, orientation, first, last):
			if orientation == QtCore.Qt.Horizontal:
				self._ensureColumnWidths()

		def _ensureColumnWidths(self):
			header = self.horizontalHeader()
			# Fit translated optional labels into two lines by default,
			# without forcing them onto one long horizontal line.
			for column, minimum in ((2, 180), (3, 220)):
				if column >= header.count():
					continue
				width = minimum
				while width < 360 and header._layout(column, width)[0].lineCount() > 2:
					width += 10
				self.setColumnWidth(column, width)
			header.refreshHeight()

		def _modelReset(self):
			self._questionLanguageChanged()
			self._answerLanguageChanged()
			self._ensureColumnWidths()

			#If the model is empty, let the user start editing
			#(model has always one starting row.)
			if self.model().rowCount() == 1:
				i = self.model().createIndex(0, 0)
				self.setCurrentIndex(i)
				self.edit(i)

		def moveCursor(self, cursorAction, modifiers):
			"""Reimplentation of moveCursor that makes sure that tab only
			   moves between the questions and answers column (so not the
			   comment column). This way, inserting words is way faster.

			"""
			if cursorAction not in (QtWidgets.QAbstractItemView.MoveNext, QtWidgets.QAbstractItemView.MovePrevious):
				return super(WordsTableView, self).moveCursor(cursorAction, modifiers)
			if self.model().columnCount() == 0 or self.model().rowCount() == 0:
				return QtCore.QModelIndex()

			cur_idx = self.currentIndex()
			row = cur_idx.row() if cur_idx.isValid() else 0
			column = cur_idx.column() if cur_idx.isValid() else 0
			max_row = self.model().rowCount() - 1
			max_col = min(1, self.model().columnCount() - 1)
			if max_row < 0 or max_col < 0:
				return QtCore.QModelIndex()
			if row < 0 or row > max_row:
				row = 0
			if column < 0 or column > max_col:
				column = 0
			if cursorAction == QtWidgets.QAbstractItemView.MoveNext:
				column += 1
				if column > max_col:
					column = 0
					row += 1
				if row > max_row:
					row = 0
			elif cursorAction == QtWidgets.QAbstractItemView.MovePrevious:
				column -= 1
				if column < 0:
					column = max_col
					row -= 1
				if row < 0:
					row = max_row

			idx = self.model().index(row, column)
			return idx if idx.isValid() else QtCore.QModelIndex()

	class WordsTableModel(QtCore.QAbstractTableModel):
		questionLanguageChanged = QtCore.pyqtSignal()
		answerLanguageChanged = QtCore.pyqtSignal()
		QUESTIONS, ANSWERS, COMMENT, COMMENT_AFTER_ANSWERING = range(4)

		def __init__(self, compose, parse, *args, **kwargs):
			super(WordsTableModel, self).__init__(*args, **kwargs)

			self.updateLesson(EmptyLesson())
			self._compose = compose
			self._parse = parse
			self._headers = ["", "", "", ""]

		def retranslate(self):
			self._headers = [_("Questions"), _("Answers"), _("Clue (optional)"), _("Information after answering (optional)")]
			self.headerDataChanged.emit(QtCore.Qt.Horizontal, 0, len(self._headers) - 1)

		def updateLesson(self, lesson):
			self.beginResetModel()
			self.lesson = lesson
			try:
				self.indexes = list(range(len(self.lesson.list["items"])))
			except KeyError:
				self.indexes = []
			self.endResetModel()

		def sort(self, column, order):
			items = self.lesson.list.get("items", [])
			if column == self.QUESTIONS:
				sortedItems = sorted(items, key=lambda word: word.get("questions", []))
			elif column == self.ANSWERS:
				sortedItems = sorted(items, key=lambda word: word.get("answers", []))
			elif column == self.COMMENT:
				sortedItems = sorted(items, key=lambda word: word.get("comment", u""))
			elif column == self.COMMENT_AFTER_ANSWERING:
				sortedItems = sorted(items, key=lambda word: word.get("commentAfterAnswering", u""))

			if order == QtCore.Qt.DescendingOrder:
				items.reverse()

			self.layoutAboutToBeChanged.emit()
			self.indexes = [self.lesson.list["items"].index(item) for item in items]
			self.layoutChanged.emit()

		def updateTitle(self, title):
			self.lesson.list["title"] = str(title)
			self.lesson.changed = True

		def updateQuestionLanguage(self, questionLanguage):
			self.lesson.list["questionLanguage"] = str(questionLanguage)
			self.questionLanguageChanged.emit()
			self.lesson.changed = True

		def updateAnswerLanguage(self, answerLanguage):
			self.lesson.list["answerLanguage"] = str(answerLanguage)
			self.answerLanguageChanged.emit()
			self.lesson.changed = True

		def headerData(self, section, orientation, role):
			if role not in (QtCore.Qt.DisplayRole, QtCore.Qt.ToolTipRole):
				return
			if orientation == QtCore.Qt.Horizontal:
				return self._headers[section]
			elif orientation == QtCore.Qt.Vertical:
				return section +1

		def rowCount(self, parent=None):
			try:
				return len(self.lesson.list["items"]) +1
			except KeyError:
				return 1

		def columnCount(self, parent=None):
			return 4

		def data(self, index, role=QtCore.Qt.DisplayRole):
			if not (index.isValid() and
				role in (QtCore.Qt.DisplayRole, QtCore.Qt.EditRole)):
				return
			try:
				listIndex = self.indexes[index.row()]
			except IndexError:
				return u"" #last (empty) row
			else:
				word = self.lesson.list["items"][listIndex]

				if index.column() == self.QUESTIONS:
					return self._compose(word.get("questions", []))
				elif index.column() == self.ANSWERS:
					return self._compose(word.get("answers", []))
				elif index.column() == self.COMMENT:
					return word.get("comment", u"")
				elif index.column() == self.COMMENT_AFTER_ANSWERING:
					return word.get("commentAfterAnswering", u"")

		def flags(self, index):
			return (
				QtCore.Qt.ItemIsEnabled |
				QtCore.Qt.ItemIsSelectable |
				QtCore.Qt.ItemIsEditable
			)

		def setData(self, index, value, role=QtCore.Qt.EditRole):
			if not (index.isValid() and role == QtCore.Qt.EditRole):
				return False
			#add 'items' key to the list if not there already, since setData needs it.
			if "items" not in self.lesson.list:
				self.lesson.list["items"] = []
			while True:
				#repeat because this does two things:
				#- add a row if needed
				#- enter the data in that row (and then break the loop)
				try:
					listIndex = self.indexes[index.row()]
				except IndexError:
					#insert row
					if not value:
						return False

					word = {"created": datetime.datetime.now()}
					try:
						word["id"] = self.lesson.list["items"][-1]["id"] +1
					except IndexError:
						word["id"] = 0
					self.beginInsertRows(
						QtCore.QModelIndex(),
						self.rowCount(),
						self.rowCount()
					)
					self.lesson.list["items"].append(word)
					if not isinstance(self.indexes, list):
						self.indexes = list(self.indexes)
					self.indexes.append(self.lesson.list["items"].index(word))
					self.endInsertRows()
				else:
					#set data
					word = self.lesson.list["items"][listIndex]

					if index.column() == self.QUESTIONS:
						word["questions"] = self._parse(value)
					elif index.column() == self.ANSWERS:
						word["answers"] = self._parse(value)
					elif index.column() == self.COMMENT:
						word["comment"] = value.strip()
						if not len(word["comment"]):
							del word["comment"]
					elif index.column() == self.COMMENT_AFTER_ANSWERING:
						word["commentAfterAnswering"] = value.strip()
						if not len(word["commentAfterAnswering"]):
							del word["commentAfterAnswering"]
					break
			self.lesson.changed = True
			return True

		def removeRow(self, row, parent=QtCore.QModelIndex()):
			listIndex = self.indexes[row]
			self.beginRemoveRows(parent, row, row)
			del self.indexes[row]
			#update self.indexes
			for i in range(len(self.indexes)):
				if self.indexes[i] > listIndex:
					self.indexes[i] -= 1
			del self.lesson.list["items"][listIndex]
			self.lesson.changed = True
			self.endRemoveRows()

	class EnterWidget(QtWidgets.QSplitter):
		def __init__(self, createChecker, keyboardWidget, compose, parse, *args, **kwargs):
			super(EnterWidget, self).__init__(*args, **kwargs)

			#Initialize all widgets
			self._buildUi(createChecker, keyboardWidget)

			#Install the table model
			self._wordsTableModel = WordsTableModel(compose, parse)
			self._wordsTableView.setModel(self._wordsTableModel)

			self._connectSignals()

		@property
		def lesson(self):
			return self._wordsTableModel.lesson

		def updateLesson(self, lesson):
			self._wordsTableModel.updateLesson(lesson)
			self._titleTextBox.setText(lesson.list.get("title", u""))
			if hasattr(self, "_instructionsTextBox"):
				self._instructionsTextBox.blockSignals(True)
				self._instructionsTextBox.setPlainText(lesson.list.get("instructions", u""))
				self._instructionsTextBox.blockSignals(False)

		def removeSelectedRows(self):
			while True:
				try:
					i = self._wordsTableView.selectedIndexes()[0]
				except IndexError:
					break
				try:
					self._wordsTableModel.removeRow(i.row())
				except IndexError:
					#trying to remove the empty add row isn't going to work
					break

		def addLetter(self, letter):
			i = self._wordsTableView.currentIndex()
			if not i.isValid():
				return

			data = self._wordsTableModel.data(i) + letter
			self._wordsTableModel.setData(i, data)
			self._wordsTableView.edit(i)
			self._wordsTableView.itemDelegate().currentEditor.deselect()

		def _buildUi(self, createChecker, keyboardWidget):
			self._titleLabel = QtWidgets.QLabel()
			self._titleTextBox = QtWidgets.QLineEdit(self)
			self._instructionsLabel = QtWidgets.QLabel()
			# QTextEdit uses the paragraph's natural direction for alignment;
			# QPlainTextEdit anchors RTL paragraphs to the physical left.
			self._instructionsTextBox = QtWidgets.QTextEdit(self)
			self._instructionsTextBox.setAcceptRichText(False)
			self._instructionsTextBox.setTabChangesFocus(True)
			self._instructionsTextBox.setMinimumHeight(56)
			self._instructionsTextBox.setMaximumHeight(76)
			self._wordsTableView = WordsTableView(createChecker)

			topLayout = QtWidgets.QGridLayout()
			topLayout.addWidget(self._titleLabel, 0, 0)
			topLayout.addWidget(self._titleTextBox, 0, 1)

			topLayout.addWidget(self._instructionsLabel, 1, 0, QtCore.Qt.AlignTop)
			topLayout.addWidget(self._instructionsTextBox, 1, 1, 2, 1)

			leftLayout = QtWidgets.QVBoxLayout()
			leftLayout.addLayout(topLayout)
			leftLayout.addWidget(self._wordsTableView)

			leftLayoutWidget = QtWidgets.QWidget()
			leftLayoutWidget.setLayout(leftLayout)

			if keyboardWidget is not None:
				self._keyboardWidget = keyboardWidget
			self._removeSelectedRowsButton = QtWidgets.QToolButton(self)
			self._removeSelectedRowsButton.setIcon(
				self.style().standardIcon(QtWidgets.QStyle.SP_TrashIcon)
			)
			self._removeSelectedRowsButton.setAutoRaise(True)
			shortcut = QtWidgets.QShortcut(QtGui.QKeySequence.Delete, self)
			shortcut.activated.connect(self._removeSelectedRowsButton.animateClick)

			self._openStudyTabButton = QtWidgets.QPushButton(self)
			_btn_font = self._openStudyTabButton.font()
			_btn_font.setBold(True)
			self._openStudyTabButton.setFont(_btn_font)
			self._openStudyTabButton.setStyleSheet(
				"QPushButton { padding: 5px 12px; border: 1px solid #4a7c9b; border-radius: 4px; background-color: rgba(74, 124, 155, 0.10); }"
				"QPushButton:hover { background-color: rgba(74, 124, 155, 0.18); }"
				"QPushButton:pressed { background-color: rgba(74, 124, 155, 0.28); }"
			)

			bottomLeftLayout = QtWidgets.QHBoxLayout()
			bottomLeftLayout.setContentsMargins(0, 0, 0, 0)
			bottomLeftLayout.addWidget(self._openStudyTabButton)
			bottomLeftLayout.addStretch(1)
			bottomLeftLayout.addWidget(self._removeSelectedRowsButton)
			leftLayout.addLayout(bottomLeftLayout)

			rightLayout = QtWidgets.QVBoxLayout()
			with contextlib.suppress(AttributeError):
				rightLayout.addWidget(self._keyboardWidget)

			rightLayoutWidget = QtWidgets.QWidget()
			rightLayoutWidget.setLayout(rightLayout)

			self._rightLayoutWidget = rightLayoutWidget
			self._accordion_width_px = 240
			self._rightLayoutWidget.setMinimumWidth(self._accordion_width_px)

			self.addWidget(leftLayoutWidget)
			self.addWidget(rightLayoutWidget)

			self.setStretchFactor(0, 1)
			self.setStretchFactor(1, 0)
			QtCore.QTimer.singleShot(0, self._applyFixedAccordionWidth)

		def _applyFixedAccordionWidth(self):
			if hasattr(self, "_rightLayoutWidget") and hasattr(self, "_accordion_width_px"):
				self._rightLayoutWidget.setFixedWidth(self._accordion_width_px)
				total = sum(self.sizes())
				if total > self._accordion_width_px:
					self.setSizes([total - self._accordion_width_px, self._accordion_width_px])

		def retranslate(self):
			self._titleLabel.setText(_("Title:"))
			self._instructionsLabel.setText(_("Instructions:"))
			self._instructionsTextBox.setPlaceholderText("")
			self._removeSelectedRowsButton.setToolTip(_("Remove selected row(s)"))
			self._openStudyTabButton.setText(_("Open the Study tab"))

			self._wordsTableModel.retranslate()


		def _onOpenStudyTabClicked(self):
			def _focus(tw, idx):
				if tw is None or idx < 0 or idx >= tw.count():
					return
				tw.setCurrentIndex(idx)
				page = tw.widget(idx)
				if page is not None:
					page.show(); page.raise_(); page.setFocus(QtCore.Qt.OtherFocusReason)
				tw.tabBar().setCurrentIndex(idx)
				tw.setFocus(QtCore.Qt.OtherFocusReason)

			tw = None
			w_cur = self.parentWidget()
			while w_cur is not None:
				if isinstance(w_cur, QtWidgets.QTabWidget):
					tw = w_cur
					for i in range(w_cur.count()):
						name = w_cur.tabText(i).replace("&", "").strip().lower()
						if name in ("study", "a estudiar", "abrir la pestaña study"):
							_focus(w_cur, i)
							QtCore.QTimer.singleShot(0, lambda t0=w_cur, i0=i: _focus(t0, i0))
							return
				w_cur = w_cur.parentWidget()

			gui = getattr(tw, "_tekleoGui", None) if tw is not None else None
			if gui is None:
				for tl in QtWidgets.QApplication.topLevelWidgets():
					for sub in tl.findChildren(QtWidgets.QTabWidget):
						gui = getattr(sub, "_tekleoGui", None)
						if gui is not None:
							break
					if gui is not None:
						break
			if gui is not None and hasattr(gui, "openStudyTab"):
				try:
					gui.openStudyTab(self)
				except TypeError:
					gui.openStudyTab()
		def _connectSignals(self):
			self._removeSelectedRowsButton.clicked.connect(
				self.removeSelectedRows
			)
			self._openStudyTabButton.clicked.connect(self._onOpenStudyTabClicked)
			with contextlib.suppress(AttributeError):
				self._keyboardWidget.letterChosen.handle(self.addLetter)

			self._titleTextBox.textEdited.connect(
				self._wordsTableModel.updateTitle
			)
			def _on_instructions_changed():
				lesson = getattr(self, "lesson", None) or getattr(getattr(self, "_wordsTableModel", None), "lesson", None)
				if lesson is not None and hasattr(lesson, "list"):
					new_text = self._instructionsTextBox.toPlainText()
					if lesson.list.get("instructions", u"") != new_text:
						lesson.list["instructions"] = new_text
						lesson.changed = True
			self._instructionsTextBox.textChanged.connect(_on_instructions_changed)

class WordsEntererModule(object):
	def __init__(self, moduleManager, *args, **kwargs):
		super(WordsEntererModule, self).__init__(*args, **kwargs)
		self._mm = moduleManager

		self.type = "wordsEnterer"
		self.priorities = {
			"default": 450,
		}
		self.uses = (
			self._mm.mods(type="translator"),
			self._mm.mods(type="spellChecker"),
			self._mm.mods(type="charsKeyboard"),
		)
		self.requires = (
			self._mm.mods(type="ui"),
			self._mm.mods(type="wordsStringComposer"),
			self._mm.mods(type="wordsStringParser"),
		)
		self.filesWithTranslations = ("words.py",)

	@property
	def _charsKeyboard(self):
		try:
			return self._modules.default(
				"active",
				type="charsKeyboard"
			).createWidget()
		except IndexError:
			return

	@property
	def _compose(self):
		return self._modules.default(
			"active",
			type="wordsStringComposer"
		).compose

	@property
	def _parse(self):
		return self._modules.default(
			"active",
			type="wordsStringParser"
		).parse

	@property
	def _createChecker(self):
		try:
			return self._modules.default("active", type="spellChecker").createChecker
		except IndexError:
			class Fallback(object):
				def __init__(self, *args, **kwargs):
					pass
				def check(self, item):
					#'everything is a well spelled word'
					return True
				def split(self, words):
					#'no words in there'
					return []
			return Fallback

	def createWordsEnterer(self):
		ew = EnterWidget(
			self._createChecker,
			self._charsKeyboard,
			self._compose,
			self._parse
		)
		self._activeWidgets.add(weakref.ref(ew))
		self._retranslate()

		return ew

	def enable(self):
		global QtCore, QtGui, QtWidgets
		try:
			from PyQt5 import QtCore, QtGui, QtWidgets
		except ImportError:
			return
		installQtClasses()

		self._modules = set(self._mm.mods(type="modules")).pop()
		self._activeWidgets = set()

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

		for widget in self._activeWidgets:
			r = widget()
			if r is not None:
				r.retranslate()

	def disable(self):
		self.active = False

		del self._modules
		del self._activeWidgets

def init(moduleManager):
	return WordsEntererModule(moduleManager)
