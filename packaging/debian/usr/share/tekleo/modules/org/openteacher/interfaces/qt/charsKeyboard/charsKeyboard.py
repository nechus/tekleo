#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#	Copyright 2009-2012, 2014, Marten de Vries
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

def installQtClasses():
	global CharsKeyboardWidget, KeyboardsWidget

	class CharsKeyboardWidget(QtWidgets.QWidget):
		"""A keyboard widget that displays all characters passed to it
		   in the constructor, and emits the letterChosen signal when
		   one is clicked.

		"""
		letterChosen = QtCore.pyqtSignal([object])

		def __init__(self, characters, *args,  **kwargs):
			super(CharsKeyboardWidget, self).__init__(*args, **kwargs)

			topWidget = QtWidgets.QWidget()

			layout = QtWidgets.QGridLayout()
			layout.setSpacing(1)
			layout.setContentsMargins(0, 0, 0, 0)

			i = 0
			for line in characters:
				j = 0
				for item in line:
					b = QtWidgets.QPushButton(item)
					b.clicked.connect(self._letterChosen)
					b.setMinimumSize(1, 1)
					b.setFlat(True)
					b.setAutoFillBackground(True)
					palette = b.palette()
					if i % 2 == 0:
						brush = palette.brush(QtGui.QPalette.Base)
					else:
						brush = palette.brush(QtGui.QPalette.AlternateBase)
					palette.setBrush(QtGui.QPalette.Button, brush)
					b.setPalette(palette)
					if not item:
						b.setEnabled(False)
					layout.addWidget(b, i, j)
					j += 1
				i+= 1
			topWidget.setLayout(layout)
			palette = topWidget.palette()
			brush = palette.brush(QtGui.QPalette.WindowText)
			palette.setBrush(QtGui.QPalette.Window, QtCore.Qt.darkGray)
			topWidget.setPalette(palette)
			topWidget.setAutoFillBackground(True)

			mainLayout = QtWidgets.QVBoxLayout()
			mainLayout.addWidget(topWidget)
			mainLayout.addStretch()
			mainLayout.setContentsMargins(0, 0, 0, 0)
			self.setLayout(mainLayout)

			topWidget.setSizePolicy(
				QtWidgets.QSizePolicy.Expanding,
				QtWidgets.QSizePolicy.Maximum
			)

		def _letterChosen(self):
			text = str(self.sender().text())
			self.letterChosen.emit(text)

	class KeyboardsWidget(QtWidgets.QWidget):
		"""A vertical collapsible container of keyboard widgets, where clicking
		   a tab header reveals its characters underneath and shifts lower tabs.

		"""
		def __init__(self, createEvent, data, *args, **kwargs):
			super(KeyboardsWidget, self).__init__(*args, **kwargs)

			self.letterChosen = createEvent()
			self._data = data

			outerLayout = QtWidgets.QVBoxLayout()
			outerLayout.setContentsMargins(0, 0, 0, 0)
			outerLayout.setSpacing(0)

			self._scrollArea = QtWidgets.QScrollArea()
			self._scrollArea.setWidgetResizable(True)
			self._scrollArea.setFrameShape(QtWidgets.QFrame.NoFrame)
			self._scrollArea.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)

			self._container = QtWidgets.QWidget()
			self._vbox = QtWidgets.QVBoxLayout()
			self._vbox.setContentsMargins(2, 2, 2, 2)
			self._vbox.setSpacing(2)
			self._container.setLayout(self._vbox)

			self._scrollArea.setWidget(self._container)
			outerLayout.addWidget(self._scrollArea)
			self.setLayout(outerLayout)

			self._sections = []
			self.update()

		def _clearLayout(self):
			while self._vbox.count():
				item = self._vbox.takeAt(0)
				w = item.widget()
				if w is not None:
					w.setParent(None)
					w.deleteLater()
			self._sections = []

		def _toggleSection(self, btn, panel, base_title, checked):
			if checked:
				panel.setVisible(True)
				panel.adjustSize()
				hint_h = panel.sizeHint().height()
				if hint_h > 0:
					panel.setMinimumHeight(hint_h)
			else:
				panel.setVisible(False)
			prefix = "▾ " if checked else "▸ "
			btn.setText(prefix + base_title)

		def update(self):
			self._clearLayout()
			for module in self._data:
				base_title = str(module.name)
				btn = QtWidgets.QPushButton("▸ " + base_title)
				btn.setCheckable(True)
				btn.setChecked(False)
				btn.setStyleSheet("QPushButton { text-align: left; padding: 5px 8px; font-weight: bold; }")

				panel = CharsKeyboardWidget(module.data)
				panel.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
				panel.setVisible(False)
				panel.letterChosen.connect(self.letterChosen.send)

				btn.toggled.connect(
					lambda checked, b=btn, p=panel, t=base_title: self._toggleSection(b, p, t, checked)
				)

				self._vbox.addWidget(btn)
				self._vbox.addWidget(panel)
				self._sections.append((btn, panel, base_title))

			self._vbox.addStretch()

class CharsKeyboardModule(object):
	"""This module offers an onscreen character keyboard widget, which
	   makes use of the char modules as its data source.

	"""
	def __init__(self, moduleManager, *args, **kwargs):
		super(CharsKeyboardModule, self).__init__(*args, **kwargs)

		self._mm = moduleManager
		self.type = "charsKeyboard"
		self.requires = (
			self._mm.mods(type="ui"),
			self._mm.mods(type="event"),
			self._mm.mods(type="chars"),
			self._mm.mods(type="translator"),
		)

	def enable(self):
		global QtCore, QtGui, QtWidgets
		try:
			from PyQt5 import QtCore, QtGui, QtWidgets
		except ImportError:
			return
		installQtClasses()

		self._modules = set(self._mm.mods(type="modules")).pop()
		self._widgets = set()

		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			pass
		else:
			translator.languageChangeDone.handle(self._update)

		#to make sure the widgets are updated when their data sources
		#are updated.
		for dataMod in self._mm.mods("active", type="chars"):
			if hasattr(dataMod, "updated"):
				dataMod.updated.handle(self._update)

		self.active = True

	def disable(self):
		self.active = False

		del self._modules
		del self._widgets

	def createWidget(self):
		"""Creates a keyboard widget. It has one OT-style event:
		   letterChosen. Handlers should add the as argument passed char
		   to their input box.

		"""
		kw = KeyboardsWidget(
			self._modules.default(type="event").createEvent,
			self._modules.sort("active", type="chars")
		)
		self._widgets.add(weakref.ref(kw))
		return kw

	def _update(self):
		for ref in self._widgets:
			widget = ref()
			if widget is not None:
				widget.update()

def init(moduleManager):
	return CharsKeyboardModule(moduleManager)
