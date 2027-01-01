#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#	Copyright 2009-2013, Marten de Vries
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

import datetime
import weakref
import contextlib
import copy
import html as html_lib

def installQtClasses():
	global TestModel, TestViewer

	class TestModel(QtCore.QAbstractTableModel):
		def __init__(self, list, test, testTable, *args, **kwargs):
			super(TestModel, self).__init__(*args, **kwargs)

			self._list = list
			self._test = test

			self._testTable = testTable

		def headerData(self, section, orientation, role):
			if role not in (QtCore.Qt.DisplayRole, QtCore.Qt.ToolTipRole):
				return
			if orientation == QtCore.Qt.Horizontal:
				return self._testTable.header[section]
			else:
				return section + 1

		def data(self, index, role):
			if not index.isValid():
				return

			if isinstance(self._testTable.data(index.row(), index.column()), bool):
				# Boolean
				if role == QtCore.Qt.CheckStateRole:
					return QtCore.Qt.Checked if self._testTable.data(index.row(), index.column()) else QtCore.Qt.Unchecked
			else:
				# Non-Boolean
				if role == QtCore.Qt.DisplayRole:
					return self._testTable.data(index.row(), index.column())

		def rowCount(self, parent):
			return len(self._test["results"])

		def columnCount(self, parent):
			return len(self._testTable.header)

	class CompactResultHeader(QtWidgets.QHeaderView):
		def paintSection(self, painter, rect, section):
			if section != 3:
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

	class TestViewer(QtWidgets.QSplitter):
		def __init__(self, list, test, testTable, calculateNote, progressWidget, *args, **kwargs):
			super(TestViewer, self).__init__(QtCore.Qt.Vertical, *args, **kwargs)

			self._test = test
			self._testTable = testTable

			self._calculateNote = calculateNote

			#Vertical splitter
			tableView = QtWidgets.QTableView()
			testModel = TestModel(list, test, testTable)
			self._tableView = tableView
			self._testModel = testModel
			tableView.setModel(testModel)
			if testModel.columnCount(None) == 4:
				header = CompactResultHeader(QtCore.Qt.Horizontal, tableView)
				tableView.setHorizontalHeader(header)
				header.setMinimumSectionSize(20)
				header.setStretchLastSection(False)
				for column in range(3):
					header.setSectionResizeMode(column, QtWidgets.QHeaderView.Stretch)
				header.setSectionResizeMode(3, QtWidgets.QHeaderView.Fixed)
				tableView.setColumnWidth(3, max(28, tableView.style().pixelMetric(QtWidgets.QStyle.PM_IndicatorWidth) + 12))
				tableView.setItemDelegateForColumn(3, CenteredCheckDelegate(tableView))

			self.totalThinkingTimeLabel = QtWidgets.QLabel()
			vertSplitter = QtWidgets.QSplitter(QtCore.Qt.Vertical)
			vertSplitter.addWidget(self.totalThinkingTimeLabel)
			vertSplitter.addWidget(tableView)

			#Horizontal splitter
			factsLayout = QtWidgets.QVBoxLayout()
			self.completedLabel = QtWidgets.QLabel()
			self.noteLabel = QtWidgets.QLabel()
			self.noteLabel.setWordWrap(True)
			self.completedLabel.setWordWrap(True)
			factsLayout.addWidget(self.noteLabel, 0, QtCore.Qt.AlignTop)
			self._factLabels = []
			with contextlib.suppress(AttributeError):
				for fact in self._testTable.funFacts:
					label = QtWidgets.QLabel()
					label.setTextFormat(QtCore.Qt.RichText)
					label.setWordWrap(True)
					factsLayout.addWidget(label, 0, QtCore.Qt.AlignTop)
					self._factLabels.append(label)

			factsLayout.addWidget(self.completedLabel)
			factsLayout.addStretch()

			factsWidget = QtWidgets.QWidget()
			factsWidget.setLayout(factsLayout)

			horSplitter = QtWidgets.QSplitter()
			horSplitter.addWidget(vertSplitter)
			horSplitter.addWidget(factsWidget)
			horSplitter.setStretchFactor(0, 2)
			horSplitter.setStretchFactor(1, 1)
			horSplitter.setCollapsible(0, False)
			horSplitter.setCollapsible(1, False)
			self._resultsSplitter = horSplitter
			QtCore.QTimer.singleShot(0, lambda: horSplitter.setSizes([540, 270]))

			#Main splitter
			self.addWidget(horSplitter)
			if progressWidget:
				self.addWidget(progressWidget)

		def retranslate(self):
			self.setWindowTitle(_("Results"))
			self._testModel.headerDataChanged.emit(QtCore.Qt.Horizontal, 0, self._testModel.columnCount(None) - 1)
			if self._testModel.rowCount(None):
				self._testModel.dataChanged.emit(
					self._testModel.index(0, 0),
					self._testModel.index(self._testModel.rowCount(None) - 1, self._testModel.columnCount(None) - 1))
			# The provider's translator is already updated by languageChangeDone.
			if self._factLabels:
				for label, (title, value) in zip(self._factLabels, self._testTable.funFacts):
					label.setText("%s<br /><span style=\"font-size: 14px\">%s</span>" % (
						html_lib.escape(str(title)), html_lib.escape("-" if value is None else str(value))))

			if self._calculateNote:
				html = "<br /><span style=\"font-size: 40px\">%s</span>"
				self.noteLabel.setText(_("Score:") + html % self._calculateNote(self._test))
			else:
				self.noteLabel.setText("")

			try:
				completedText = _("yes") if self._test["finished"] else _("no")
			except KeyError:
				self.completedLabel.setText("")
			else:
				self.completedLabel.setText(_("Completed: %s") % completedText)

			seconds = int(round(self._totalThinkingTime))
			if seconds < 180:
				#< 3 minutes
				self.totalThinkingTimeLabel.setText(ngettext(
					"Total thinking time: %s second",
					"Total thinking time: %s seconds",
					seconds
				) % seconds)
			else:
				#> 3 minutes
				minutes = int(round(seconds / 60.0))
				self.totalThinkingTimeLabel.setText(
					_("Total thinking time: %s minutes") % minutes
				)

		@property
		def _totalThinkingTime(self):
			totalThinkingTime = datetime.timedelta()
			for result in self._test["results"]:
				if "active" in result:
					totalThinkingTime += result["active"]["end"] - result["active"]["start"]
			return totalThinkingTime.total_seconds()

class TestViewerModule(object):
	def __init__(self, moduleManager, *args, **kwargs):
		super(TestViewerModule, self).__init__(*args, **kwargs)

		self._mm = moduleManager
		self.type = "testViewer"
		self.requires = (
			self._mm.mods(type="ui"),
		)
		self.uses = (
			self._mm.mods(type="translator"),
			self._mm.mods(type="noteCalculatorChooser"),
			self._mm.mods(type="testType"),
			self._mm.mods(type="progressViewer"),
		)
		self.filesWithTranslations = ("testViewer.py",)

	def createTestViewer(self, list, dataType, test):
		"""This creates a widget that gives an overview of the passed in
		   `test`. Test should be inside `list["tests"]` and `list`
		   should be passed in. `dataType` should be the data type of
		   `list`.

		"""
		# Providers store the currently selected lesson and test. Each
		# results tab needs its own binding, even when another tab opens.
		testTable = copy.copy(self._modules.default("active", type="testType", dataType=dataType))
		testTable.updateList(list, test)

		try:
			calculateNote = self._modules.default(
				"active",
				type="noteCalculatorChooser"
			).noteCalculator.calculateNote
		except IndexError:
			calculateNote = None

		try:
			progressWidget = self._modules.default(
				"active",
				type="progressViewer"
			).createProgressViewer(test)
		except (IndexError, KeyError):
			#IndexError: self._modules.default if the mod isn't there.
			#KeyError: a progress widget needs time info which might
			#not be there.
			progressWidget = None

		tv = TestViewer(list, test, testTable, calculateNote, progressWidget)
		self._testViewers.add(tv)
		self._retranslate()

		return tv

	def enable(self):
		global QtCore, QtGui, QtWidgets
		try:
			from PyQt5 import QtCore, QtGui, QtWidgets
		except ImportError:
			return
		installQtClasses()

		self._modules = set(self._mm.mods(type="modules")).pop()

		self._testViewers = weakref.WeakSet()
		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			pass
		else:
			translator.languageChangeDone.handle(self._retranslate)
		self._retranslate()
		self.active = True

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
		for tv in tuple(self._testViewers):
			tv.retranslate()

	def disable(self):
		self.active = False
		with contextlib.suppress(IndexError):
			translator = self._modules.default("active", type="translator")
			translator.languageChangeDone.unhandle(self._retranslate)

		del self._testViewers
		del self._modules

def init(moduleManager):
	return TestViewerModule(moduleManager)
