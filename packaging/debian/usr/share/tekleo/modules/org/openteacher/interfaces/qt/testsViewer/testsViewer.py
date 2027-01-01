#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#	Copyright 2009-2013, 2017, Marten de Vries
#	Copyright 2008-2011, Milan Boers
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

import weakref
import contextlib

def installQtClasses():
	global DetailsWidget, NotesWidget, TestViewerWidget, TestsModel, TestsViewer, TestsViewerWidget

	class CompactResultHeader(QtWidgets.QHeaderView):
		def paintSection(self, painter, rect, section):
			if section != 4:
				super().paintSection(painter, rect, section)
				return
			opt = QtWidgets.QStyleOptionHeader()
			self.initStyleOption(opt)
			opt.rect = rect
			opt.section = section
			opt.position = QtWidgets.QStyleOptionHeader.End
			opt.text = ""
			self.style().drawControl(QtWidgets.QStyle.CE_Header, opt, painter, self)
			# Draw the symbol, not a font-dependent Unicode character.
			painter.save()
			painter.setClipRect(rect)
			painter.setRenderHint(QtGui.QPainter.Antialiasing)
			pen = QtGui.QPen(opt.palette.color(QtGui.QPalette.ButtonText), 1.5)
			pen.setCapStyle(QtCore.Qt.RoundCap)
			pen.setJoinStyle(QtCore.Qt.RoundJoin)
			painter.setPen(pen)
			x, y = rect.center().x(), rect.center().y()
			painter.drawPolyline(QtGui.QPolygonF([
				QtCore.QPointF(x - 5, y), QtCore.QPointF(x - 1, y + 4),
				QtCore.QPointF(x + 6, y - 4)]))
			painter.restore()

	class CenteredCheckDelegate(QtWidgets.QStyledItemDelegate):
		def paint(self, painter, option, index):
			opt = QtWidgets.QStyleOptionViewItem(option)
			self.initStyleOption(opt, index)
			if not opt.features & QtWidgets.QStyleOptionViewItem.HasCheckIndicator:
				super().paint(painter, option, index)
				return
			style = opt.widget.style() if opt.widget else QtWidgets.QApplication.style()
			check = QtWidgets.QStyleOptionViewItem(opt)
			opt.features &= ~QtWidgets.QStyleOptionViewItem.HasCheckIndicator
			style.drawControl(QtWidgets.QStyle.CE_ItemViewItem, opt, painter, opt.widget)
			width = style.pixelMetric(QtWidgets.QStyle.PM_IndicatorWidth, check, opt.widget)
			height = style.pixelMetric(QtWidgets.QStyle.PM_IndicatorHeight, check, opt.widget)
			check.rect = QtCore.QRect(0, 0, width, height)
			check.rect.moveCenter(option.rect.center())
			check.state &= ~(QtWidgets.QStyle.State_On | QtWidgets.QStyle.State_Off | QtWidgets.QStyle.State_NoChange)
			check.state |= QtWidgets.QStyle.State_On if check.checkState == QtCore.Qt.Checked else QtWidgets.QStyle.State_Off
			style.drawPrimitive(QtWidgets.QStyle.PE_IndicatorItemViewItemCheck, check, painter, opt.widget)

	class TestsModel(QtCore.QAbstractTableModel):
		DATE, START, END, NOTE, COMPLETED = range(5)

		def __init__(self, calculateNote, *args, **kwargs):
			super(TestsModel, self).__init__(*args, **kwargs)

			self._calculateNote = calculateNote
			self._list = {
				"tests": [],
				"items": [],
			}
			self._headers = [""] * 5

		def headerData(self, section, orientation, role):
			if role not in (QtCore.Qt.DisplayRole, QtCore.Qt.ToolTipRole):
				return
			if orientation == QtCore.Qt.Horizontal:
				return self._headers[section]
			else:
				return section + 1

		def retranslate(self):
			self._headers = [
				_("Date"),
				_("Start"),
				_("End"),
				_("Score"),
				_("Completed"),
			]
			self.headerDataChanged.emit(QtCore.Qt.Horizontal, 0, len(self._headers) - 1)

		def data(self, index, role):
			if not index.isValid():
				return
			test = self._list["tests"][index.row()]
			if role == QtCore.Qt.TextAlignmentRole:
				return int(QtCore.Qt.AlignCenter)
			if role == QtCore.Qt.DisplayRole:
				if index.column() == self.DATE:
					try:
						return test["results"][0]["active"]["start"].date().isoformat()
					except (IndexError, KeyError):
						return u""
				elif index.column() in (self.START, self.END):
					first = index.column() == self.START
					try:
						moment = test["results"][0 if first else -1]["active"]["start" if first else "end"]
						return moment.strftime("%H:%M:%S")
					except (IndexError, KeyError, TypeError, AttributeError):
						return "—"
				elif index.column() == self.NOTE:
					return self._calculateNote(test)
			elif role == QtCore.Qt.CheckStateRole and index.column() == self.COMPLETED:
				#guess it's there.
				try:
					return QtCore.Qt.Checked if test["finished"] else QtCore.Qt.Unchecked
				except KeyError:
					return

		def testFor(self, index):
			if index.isValid():
				return self._list["tests"][index.row()]

		def rowCount(self, parent):
			try:
				return len(self._list["tests"])
			except KeyError:
				return 0

		def columnCount(self, parent):
			return 5

		def _getList(self):
			return self._list

		def _setList(self, list):
			self.beginResetModel()
			self._list = list
			self.endResetModel()

		list = property(_getList, _setList)

	class NotesWidget(QtWidgets.QWidget):
		def __init__(self, noteCalculator, calculatePercents, *args, **kwargs):
			super(NotesWidget, self).__init__(*args, **kwargs)

			self._noteCalculator = noteCalculator
			self._calculatePercents = calculatePercents

			self.highestLabel = QtWidgets.QLabel()
			self.averageLabel = QtWidgets.QLabel()
			self.lowestLabel = QtWidgets.QLabel()

			self.layout = QtWidgets.QFormLayout()
			for lbl in (self.highestLabel, self.averageLabel, self.lowestLabel):
				f = lbl.font()
				if f.pointSize() > 0:
					f.setPointSize(f.pointSize() + 2)
					lbl.setFont(f)
			self.layout.addRow(QtWidgets.QLabel(), self.highestLabel)
			self.layout.addRow(QtWidgets.QLabel(), self.averageLabel)
			self.layout.addRow(QtWidgets.QLabel(), self.lowestLabel)
			for field in (self.highestLabel, self.averageLabel, self.lowestLabel):
				lbl = self.layout.labelForField(field)
				if lbl is not None:
					f = lbl.font()
					if f.pointSize() > 0:
						f.setPointSize(f.pointSize() + 2)
						lbl.setFont(f)

			self.setLayout(self.layout)

		def retranslate(self):
			self.layout.labelForField(self.highestLabel).setText(
				_("Highest score:")
			)
			self.layout.labelForField(self.averageLabel).setText(
				_("Average score:")
			)
			self.layout.labelForField(self.lowestLabel).setText(
				_("Lowest score:")
			)

		def updateList(self, list):
			try:
				percents = __import__('builtins').list(map(self._calculatePercents, list["tests"]))
			except KeyError:
				percents = []
			try:
				maxTest = list["tests"][percents.index(max(percents))]
				self.highestLabel.setText(self._noteCalculator.calculateNote(maxTest))
			except (KeyError, ValueError):
				#TRANSLATORS: This is meant as 'here would normally
				#stand a note, but not today.' If '-' isn't
				#appropriate in you language for that, please replace.
				#Otherwise, just copy the original.
				self.highestLabel.setText(_("-"))
			try:
				minTest = list["tests"][percents.index(min(percents))]
				self.lowestLabel.setText(self._noteCalculator.calculateNote(minTest))
			except (KeyError, ValueError):
				self.lowestLabel.setText(_("-"))
			try:
				average = self._noteCalculator.calculateAverageNote(list["tests"])
			except (ZeroDivisionError, KeyError):
				average = _("-")
			self.averageLabel.setText(str(average))

	class DetailsWidget(QtWidgets.QWidget):
		def __init__(self, testTypes, *args, **kwargs):
			super(DetailsWidget, self).__init__(*args, **kwargs)

			self._testTypes = testTypes

			self.labels = []
			self._propertyKeys = []
			self.layout = QtWidgets.QFormLayout()
			self.layout.setContentsMargins(6, 18, 6, 6)

			self.setLayout(self.layout)

		def updateList(self, list, dataType):
			for module in self._testTypes:
				if module.dataType == dataType and hasattr(module, "properties"):
					# Only if there are any properties in this module
					# If the labels were not made yet, make them
					if len(self.labels) == 0:
						for property in module.properties:
							keyLabel = QtWidgets.QLabel(property[0])
							self._propertyKeys.append(property[1])
							valLabel = QtWidgets.QLabel(list.get(property[1], _("-")))
							valLabel.setWordWrap(True)
							for lbl in (keyLabel, valLabel):
								f = lbl.font()
								if f.pointSize() > 0:
									f.setPointSize(f.pointSize() + 2)
									lbl.setFont(f)
							self.layout.addRow(keyLabel, valLabel)
							self.labels.append(valLabel)
					# Else, update them
					else:
						i = 0
						for property in module.properties:
							self.labels[i].setText(list.get(property[1], _("-")))
							i += 1
						break

		def retranslate(self):
			for key, field in zip(self._propertyKeys, self.labels):
				if key == "title":
					self.layout.labelForField(field).setText(_("Title:"))

	class TestsViewerWidget(QtWidgets.QSplitter):
		testActivated = QtCore.pyqtSignal([object, object, object])

		def __init__(self, testTypes, noteCalculator, calculatePercents, createPercentNoteViewer=None, *args, **kwargs):
			super(TestsViewerWidget, self).__init__(QtCore.Qt.Vertical, *args, **kwargs)

			self._createPercentNotesViewer = createPercentNoteViewer

			self.testsModel = TestsModel(noteCalculator.calculateNote)
			testsView = QtWidgets.QTableView()
			testsView.setModel(self.testsModel)
			header = CompactResultHeader(QtCore.Qt.Horizontal, testsView)
			testsView.setHorizontalHeader(header)
			header.setMinimumSectionSize(20)
			header.setStretchLastSection(False)
			for column in range(4):
				header.setSectionResizeMode(column, QtWidgets.QHeaderView.Stretch)
			header.setSectionResizeMode(4, QtWidgets.QHeaderView.Fixed)
			testsView.setColumnWidth(4, max(28, testsView.style().pixelMetric(QtWidgets.QStyle.PM_IndicatorWidth) + 12))
			testsView.setItemDelegateForColumn(4, CenteredCheckDelegate(testsView))
			testsView.doubleClicked.connect(self.showTest)
			self.notesWidget = NotesWidget(noteCalculator, calculatePercents)
			self.detailsWidget = DetailsWidget(testTypes)

			horSplitter = QtWidgets.QSplitter()
			horSplitter.addWidget(testsView)
			horSplitter.addWidget(self.notesWidget)

			self.addWidget(self.detailsWidget)
			self.addWidget(horSplitter)
			self.setStretchFactor(0, 0)
			self.setStretchFactor(1, 1)
			self.setCollapsible(0, False)
			horSplitter.setSizes([550, 270])

		def showTest(self, index):
			list = self.testsModel.list
			dataType = self.testsModel.dataType
			test = self.testsModel.testFor(index)

			self.testActivated.emit(list, dataType, test)

		def updateList(self, list, dataType):
			self.testsModel.list = list
			self.testsModel.dataType = dataType
			self.notesWidget.updateList(list)
			self.detailsWidget.updateList(list, dataType)
			with contextlib.suppress(AttributeError):
				self.percentNotesViewer.hide()
			try:
				self.percentNotesViewer = self._createPercentNotesViewer(list["tests"])
			except (TypeError, KeyError):
				pass
			else:
				self.addWidget(self.percentNotesViewer)

		def retranslate(self):
			self.notesWidget.retranslate()
			self.testsModel.retranslate()
			self.detailsWidget.retranslate()

	class TestViewerWidget(QtWidgets.QWidget):
		backActivated = QtCore.pyqtSignal()

		def __init__(self, createTestViewer, list, dataType, test, *args, **kwargs):
			super(TestViewerWidget, self).__init__(*args, **kwargs)

			self.backButton = QtWidgets.QPushButton("")
			self.backButton.setSizePolicy(
				QtWidgets.QSizePolicy.Fixed,
				QtWidgets.QSizePolicy.Fixed
			)
			self.backButton.clicked.connect(self.backActivated.emit)

			testViewer = createTestViewer(list, dataType, test)

			layout = QtWidgets.QVBoxLayout()
			layout.addWidget(testViewer)
			layout.addWidget(self.backButton, 0, QtCore.Qt.AlignHCenter)
			self.setLayout(layout)

		def retranslate(self):
			self.backButton.setText(_("Back"))
			self.backButton.setMinimumWidth(0)
			self.backButton.setMinimumWidth(
				self.backButton.sizeHint().width() + 24
			)

	class TestsViewer(QtWidgets.QStackedWidget):
		def __init__(self, testTypes, noteCalculator, calculatePercents, createTestViewer, createPercentNotesViewer=None,  *args, **kwargs):
			super(TestsViewer, self).__init__(*args, **kwargs)

			self._createTestViewer = createTestViewer

			self.testsViewerWidget = TestsViewerWidget(testTypes, noteCalculator, calculatePercents, createPercentNotesViewer)
			self.testsViewerWidget.testActivated.connect(self.showList)
			self.addWidget(self.testsViewerWidget)

		def showList(self, list, dataType, test):
			testViewer = TestViewerWidget(self._createTestViewer, list, dataType, test)
			testViewer.backActivated.connect(self.showTests)
			self.addWidget(testViewer)
			self.setCurrentWidget(testViewer)
			self.retranslate()

		def showTests(self):
			self.setCurrentWidget(self.testsViewerWidget)

		def updateList(self, list, dataType):
			self.testsViewerWidget.updateList(list, dataType)

		def retranslate(self):
			for i in range(self.count()):
				self.widget(i).retranslate()

class TestsViewerModule(object):
	def __init__(self, moduleManager, *args, **kwargs):
		super(TestsViewerModule, self).__init__(*args, **kwargs)
		self._mm = moduleManager

		self.type = "testsViewer"
		self.requires = (
			self._mm.mods(type="ui"),
			self._mm.mods(type="noteCalculatorChooser"),
			self._mm.mods(type="percentsCalculator"),
			self._mm.mods(type="testViewer"),
		)
		self.uses = (
			self._mm.mods(type="percentNoteViewer"),
			self._mm.mods(type="translator"),
		)
		self.filesWithTranslations = ("testsViewer.py",)

	def enable(self):
		global QtCore, QtGui, QtWidgets
		try:
			from PyQt5 import QtCore, QtGui, QtWidgets
		except ImportError:
			return
		installQtClasses()

		self._modules = set(self._mm.mods(type="modules")).pop()

		self._testsViewers = set()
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

		del self._modules
		del self._testsViewers

	def _retranslate(self):
		global _, ngettext
		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			_, ngettext = str, lambda x, y, n: x if n == 1 else y
		else:
			_, ngettext = translator.gettextFunctions(
				self._mm.resourcePath("translations")
			)
		for tv in self._testsViewers:
			r = tv() #check weak reference
			if r is not None:
				r.retranslate()

	def createTestsViewer(self):
		testTypes = self._mm.mods("active", type="testType")
		noteCalculator = self._modules.default(
			"active",
			type="noteCalculatorChooser"
		).noteCalculator
		calculatePercents = self._modules.default(
			"active",
			type="percentsCalculator"
		).calculatePercents
		createTestViewer = self._modules.default(
			"active",
			type="testViewer"
		).createTestViewer
		try:
			createPercentNotesViewer = self._modules.default(
				"active",
				type="percentNotesViewer"
			).createPercentNotesViewer
		except IndexError:
			createPercentNotesViewer = None

		tv = TestsViewer(testTypes, noteCalculator, calculatePercents, createTestViewer, createPercentNotesViewer)
		#Weak reference so gc can still get into action
		self._testsViewers.add(weakref.ref(tv))
		self._retranslate()
		return tv

def init(moduleManager):
	return TestsViewerModule(moduleManager)
