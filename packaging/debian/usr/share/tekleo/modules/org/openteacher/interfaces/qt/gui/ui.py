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

from PyQt5 import QtCore, QtWidgets, QtGui

#INFO: ICON_PATH is set by gui.py . Set it yourself when re-using this
#code in another context.

WINDOW_WIDTH = 820
WINDOW_HEIGHT = 582
AERO_BACKGROUND_ALPHA = 230

def _interfaceLanguageIcon(color):
	"""Monochrome globe, rendered at multiple sizes for Qt/HiDPI."""
	icon = QtGui.QIcon()
	for size in (16, 20, 22, 24, 32, 40, 48, 64, 96):
		pixmap = QtGui.QPixmap(size, size)
		pixmap.fill(QtCore.Qt.transparent)
		painter = QtGui.QPainter(pixmap)
		painter.setRenderHint(QtGui.QPainter.Antialiasing, True)
		painter.scale(size / 24.0, size / 24.0)
		pen = QtGui.QPen(color, 1.0, QtCore.Qt.SolidLine, QtCore.Qt.RoundCap, QtCore.Qt.RoundJoin)
		painter.setPen(pen)
		painter.drawEllipse(QtCore.QRectF(3.5, 3.5, 17, 17))
		painter.drawEllipse(QtCore.QRectF(8, 3.5, 8, 17))
		painter.drawLine(QtCore.QPointF(3.5, 12), QtCore.QPointF(20.5, 12))
		painter.end()
		icon.addPixmap(pixmap)
	return icon

def _hamburgerIcon():
	"""Scale the three menu strokes like the other toolbar icons."""
	icon = QtGui.QIcon()
	for size in (16, 20, 22, 24, 32, 40, 48, 64, 96):
		pixmap = QtGui.QPixmap(size, size)
		pixmap.fill(QtCore.Qt.transparent)
		painter = QtGui.QPainter(pixmap)
		painter.setRenderHint(QtGui.QPainter.Antialiasing, True)
		painter.scale(size / 24.0, size / 24.0)
		painter.setPen(QtGui.QPen(QtGui.QColor("#565656"), 1.4, QtCore.Qt.SolidLine, QtCore.Qt.RoundCap))
		for y in (6.5, 12.0, 17.5):
			painter.drawLine(QtCore.QPointF(3.5, y), QtCore.QPointF(20.5, y))
		painter.end()
		icon.addPixmap(pixmap)
	return icon

class LessonTabWidget(QtWidgets.QTabWidget):
	def __init__(self, enterWidget, teachWidget, resultsWidget, *args, **kwargs):
		super(LessonTabWidget, self).__init__(*args, **kwargs)

		self.enterWidget = enterWidget
		self.teachWidget = teachWidget
		self.resultsWidget = resultsWidget

		if enterWidget:
			self.addTab(self.enterWidget, "")
		if teachWidget:
			self.addTab(self.teachWidget, "")
		if resultsWidget:
			self.addTab(self.resultsWidget, "")

		self.setTabPosition(QtWidgets.QTabWidget.South)
		self.setDocumentMode(True)

		self.retranslate()

	def retranslate(self):
		self.setTabText(self.indexOf(self.enterWidget), _("Lesson"))
		self.setTabText(self.indexOf(self.teachWidget), _("Study"))
		self.setTabText(self.indexOf(self.resultsWidget), _("Lesson history"))

class _LeftTabTextStyle(QtWidgets.QProxyStyle):
	def drawControl(self, element, option, painter, widget=None):
		if element == QtWidgets.QStyle.CE_TabBarTabLabel and isinstance(option, QtWidgets.QStyleOptionTab):
			opt = QtWidgets.QStyleOptionTab(option)
			text = opt.text
			opt.text = ""
			super().drawControl(element, opt, painter, widget)
			if text:
				rect = self.subElementRect(QtWidgets.QStyle.SE_TabBarTabText, option, widget)
				if rect.isNull():
					rect = QtCore.QRect(opt.rect)
					rect.setLeft(rect.left() + 10)
					rect.setRight(rect.right() - 28)
				painter.save()
				painter.setPen(option.palette.color(QtGui.QPalette.ButtonText))
				elided = painter.fontMetrics().elidedText(text, QtCore.Qt.ElideRight, max(10, rect.width()))
				painter.drawText(rect, QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter, elided)
				painter.restore()
			return
		super().drawControl(element, option, painter, widget)

class FilesTabBar(QtWidgets.QTabBar):
	MIN_TAB_WIDTH = 150

	def __init__(self, *args, **kwargs):
		super(FilesTabBar, self).__init__(*args, **kwargs)
		self.setStyle(_LeftTabTextStyle(self.style()))

	def tabSizeHint(self, index):
		sz = super(FilesTabBar, self).tabSizeHint(index)
		if sz.width() < self.MIN_TAB_WIDTH:
			sz.setWidth(self.MIN_TAB_WIDTH)
		return sz

	def minimumTabSizeHint(self, index):
		sz = super(FilesTabBar, self).minimumTabSizeHint(index)
		if sz.width() < self.MIN_TAB_WIDTH:
			sz.setWidth(self.MIN_TAB_WIDTH)
		return sz

class FilesTabWidget(QtWidgets.QTabWidget):
	def __init__(self, startWidget, *args, **kwargs):
		super(FilesTabWidget, self).__init__(*args, **kwargs)

		self.startWidget = startWidget

		self._tabBar = FilesTabBar(self)
		self.setTabBar(self._tabBar)
		if self.startWidget is not None:
			idx = self.addTab(self.startWidget, "")
			for side in (QtWidgets.QTabBar.RightSide, QtWidgets.QTabBar.LeftSide):
				self._tabBar.setTabButton(idx, side, None)
			self._tabBar.setVisible(False)
		self.setTabsClosable(True)
		self.setDocumentMode(True)

		self._tabBar.setVisible(False)

	def _wrapWidget(self, w):
		# We wrap the layout in a QVBoxLayout widget, so messages can be added on top of the tab.
		wrapperWidget = QtWidgets.QWidget()
		wrapperLayout = QtWidgets.QVBoxLayout()
		#no borders
		wrapperLayout.setContentsMargins(0, 0, 0, 0)

		wrapperLayout.addWidget(w)
		wrapperWidget.setLayout(wrapperLayout)
		w.wrapperWidget = wrapperWidget

		return wrapperWidget

	def _syncStartTabVisibility(self):
		if getattr(self, 'startWidget', None) is None or not hasattr(self.startWidget, 'wrapperWidget'):
			return
		start_idx = self.indexOf(self.startWidget.wrapperWidget)
		if start_idx < 0:
			return
		has_secondary = self.count() > 1
		if hasattr(self, 'setTabVisible'):
			self.setTabVisible(start_idx, not has_secondary)
		btn = self._tabBar.tabButton(start_idx, QtWidgets.QTabBar.RightSide) or self._tabBar.tabButton(start_idx, QtWidgets.QTabBar.LeftSide)
		if btn is not None:
			btn.hide()
		self._tabBar.setVisible(has_secondary)

	def addTab(self, w, *args, **kwargs):
		w.setAutoFillBackground(True)
		return self.insertTab(self.count(), w, *args, **kwargs)

	def insertTab(self, i, w, *args, **kwargs):
		wrappedWidget = self._wrapWidget(w)

		#create tab
		i = super(FilesTabWidget, self).insertTab(i, wrappedWidget, *args, **kwargs)
		has_secondary = self.count() > (1 if getattr(self, 'startWidget', None) is not None else 0)
		self._tabBar.setVisible(self.count() > 1 or has_secondary)

		#set new tab to current
		self.setCurrentIndex(i)
		self.setCurrentWidget(wrappedWidget)
		wrappedWidget.show()
		w.show()

		self._syncStartTabVisibility()
		return i

	def tabRemoved(self, index):
		super(FilesTabWidget, self).tabRemoved(index)

class _TekleoTabBar(FilesTabBar):
	def __init__(self, parent=None, min_width=140):
		super().__init__(parent)
		self._min_width = min_width

	def tabSizeHint(self, index):
		sz = super().tabSizeHint(index)
		if sz.width() < self._min_width:
			sz.setWidth(self._min_width)
		return sz

	def paintEvent(self, event):
		# Mantiene el estilo nativo del tema y dibuja etiquetas alineadas a la izquierda
		painter = QtWidgets.QStylePainter(self)
		for index in range(self.count()):
			opt = QtWidgets.QStyleOptionTab()
			self.initStyleOption(opt, index)
			painter.drawControl(QtWidgets.QStyle.CE_TabBarTabShape, opt)
			label_opt = QtWidgets.QStyleOptionTab(opt)
			label_opt.text = ""
			painter.drawControl(QtWidgets.QStyle.CE_TabBarTabLabel, label_opt)
			text_rect = self.style().subElementRect(
				QtWidgets.QStyle.SE_TabBarTabText, opt, self
			)
			if not text_rect.isNull():
				text_rect.setLeft(text_rect.left() + 4)
				painter.drawText(
					text_rect,
					QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter,
					self.tabText(index),
				)

class _LanguageNameLabel(QtWidgets.QLabel):
	def __init__(self, radio, parent=None):
		super().__init__(parent)
		self._radio = radio
		self.setTextFormat(QtCore.Qt.PlainText)
		self.setWordWrap(True)
		self.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignAbsolute | QtCore.Qt.AlignVCenter)
		self.setSizePolicy(QtWidgets.QSizePolicy.Preferred, QtWidgets.QSizePolicy.Preferred)

	def mouseReleaseEvent(self, event):
		if event.button() == QtCore.Qt.LeftButton and self.rect().contains(event.pos()):
			self._radio.setFocus(QtCore.Qt.MouseFocusReason)
			self._radio.click()
			event.accept()
		else:
			super().mouseReleaseEvent(event)


class InterfaceLanguageWidget(QtWidgets.QWidget):
	"""One scrollable language page; language codes, never labels, identify choices."""
	languageSelected = QtCore.pyqtSignal(object)

	def __init__(self, parent=None):
		super().__init__(parent)
		self._choices = ()
		self.buttons = {}
		self.labels = {}
		outer = QtWidgets.QVBoxLayout(self)
		outer.setContentsMargins(12, 12, 12, 12)
		outer.setSpacing(10)
		self.heading = QtWidgets.QLabel()
		self.heading.setWordWrap(True)
		outer.addWidget(self.heading)
		self.scroll = QtWidgets.QScrollArea()
		self.scroll.setWidgetResizable(True)
		self.scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
		self.scroll.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAsNeeded)
		self.scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
		self.scroll.setLayoutDirection(QtCore.Qt.LeftToRight)
		outer.addWidget(self.scroll, 1)

	def setLanguages(self, friendly, selected):
		import unicodedata
		choices = ((None, ""),) + tuple(sorted(friendly.items(),
			key=lambda pair: (unicodedata.normalize("NFC", pair[1]).casefold(), pair[0])))
		if choices != self._choices:
			self._choices = choices
			old = self.scroll.takeWidget()
			if old is not None:
				old.deleteLater()
			self.buttons.clear()
			self.labels.clear()
			content = QtWidgets.QWidget()
			content.setLayoutDirection(QtCore.Qt.LeftToRight)
			self.grid = QtWidgets.QGridLayout(content)
			self.grid.setContentsMargins(4, 4, 4, 4)
			self.grid.setHorizontalSpacing(14)
			self.grid.setVerticalSpacing(3)
			self.group = QtWidgets.QButtonGroup(content)
			self.group.setExclusive(True)
			for col in range(3):
				self.grid.setColumnStretch(col, 1)
			for i, (code, name) in enumerate(choices):
				cell = QtWidgets.QWidget(content)
				layout = QtWidgets.QHBoxLayout(cell)
				layout.setContentsMargins(4, 2, 4, 2)
				layout.setSpacing(6)
				radio = QtWidgets.QRadioButton(cell)
				radio.setLayoutDirection(QtCore.Qt.LeftToRight)
				label = _LanguageNameLabel(radio, cell)
				label.setText(name)
				radio.setAccessibleName(name)
				self.group.addButton(radio, i)
				radio.clicked.connect(lambda checked, c=code:
					self.languageSelected.emit(c) if checked else None)
				layout.addWidget(radio)
				layout.addWidget(label, 1)
				cell.setMinimumHeight(28)
				self.grid.addWidget(cell, i // 3, i % 3)
				self.buttons[code], self.labels[code] = radio, label
			self.grid.setRowStretch((len(choices) + 2) // 3, 1)
			self.scroll.setWidget(content)
		self.retranslate(selected)

	def retranslate(self, selected):
		self.heading.setText(_("Select the interface language"))
		self.labels[None].setText(_("System default"))
		self.buttons[None].setAccessibleName(_("System default"))
		# Programmatic selection updates emit no clicked signal; keep scrolling
		# and focus unchanged during transcription of the existing page.
		if selected in self.buttons:
			self.buttons[selected].setChecked(True)
		else:
			self.group.setExclusive(False)
			for button in self.buttons.values():
				button.setChecked(False)
			self.group.setExclusive(True)


class OpenTeacherWidget(QtWidgets.QMainWindow):
	activityChanged = QtCore.pyqtSignal([object])

	def __init__(self, startWidget=None, requestClose=lambda: None, aeroSetting=False, *args, **kwargs):
		super(OpenTeacherWidget, self).__init__(*args, **kwargs)

		self.resize(WINDOW_WIDTH, WINDOW_HEIGHT)

		#used to ask for permission before closing the window.
		self._requestClose = requestClose

		#tabWidget
		self.tabWidget = FilesTabWidget(startWidget, self)

		self.setCentralWidget(self.tabWidget)

		#File menu
		self.fileMenu = QtWidgets.QMenu(self)
		self.menuBar().addMenu(self.fileMenu)

		newIcon = QtGui.QIcon(ICON_PATH + "tekleo-toolbar-new.svg")
		self.newAction = QtWidgets.QAction(newIcon, "", self)
		self.newAction.setShortcut(QtGui.QKeySequence.New)
		self.fileMenu.addAction(self.newAction)

		openIcon = QtGui.QIcon(ICON_PATH + "tekleo-toolbar-open.svg")
		self.openAction = QtWidgets.QAction(openIcon, "", self)
		self.openAction.setShortcut(QtGui.QKeySequence.Open)
		self.fileMenu.addAction(self.openAction)

		self.openIntoAction = QtWidgets.QAction(self)
		self.fileMenu.addAction(self.openIntoAction)

		self.plainTextLessonAction = QtWidgets.QAction(self)
		self.fileMenu.addAction(self.plainTextLessonAction)

		self.recentMenu = QtWidgets.QMenu(self)
		self.fileMenu.addMenu(self.recentMenu)

		self.fileMenu.addSeparator()

		saveIcon = QtGui.QIcon(ICON_PATH + "tekleo-toolbar-save.svg")
		self.saveAction = QtWidgets.QAction(saveIcon, "", self)
		self.saveAction.setShortcut(QtGui.QKeySequence.Save)

		historyIcon = QtGui.QIcon(ICON_PATH + "tekleo-toolbar-history.svg")
		_hist_label = globals().get("_", lambda s: s)("Lesson history")
		self.historyAction = QtWidgets.QAction(historyIcon, _hist_label, self)
		self.historyAction.setText(_hist_label)
		self.historyAction.setToolTip(_hist_label)
		self.historyAction.setStatusTip(_hist_label)
		self.fileMenu.addAction(self.historyAction)
		self.fileMenu.addAction(self.saveAction)

		saveAsIcon = QtGui.QIcon(ICON_PATH + "save_as.png")
		self.saveAsAction = QtWidgets.QAction(saveAsIcon, "", self)
		self.saveAsAction.setShortcut(QtGui.QKeySequence.SaveAs)
		self.fileMenu.addAction(self.saveAsAction)

		self.fileMenu.addSeparator()

		printIcon = QtGui.QIcon(ICON_PATH + "tekleo-toolbar-print.svg")
		self.printAction = QtWidgets.QAction(printIcon, "", self)
		self.printAction.setShortcut(QtGui.QKeySequence.Print)
		self.fileMenu.addAction(self.printAction)

		self.fileMenu.addSeparator()

		quitIcon = QtGui.QIcon(ICON_PATH + "tekleo-toolbar-quit.svg")
		self.quitAction = QtWidgets.QAction(quitIcon,	"", self)
		self.quitAction.setShortcut(QtGui.QKeySequence.Quit)
		self.fileMenu.addAction(self.quitAction)

		#Edit
		self.editMenu = QtWidgets.QMenu(self)
		self.menuBar().addMenu(self.editMenu)

		self.reverseAction = QtWidgets.QAction(self)
		self.editMenu.addAction(self.reverseAction)

		# Native SVG icon: its own viewBox defines the visual margins.
		settingsIcon = QtGui.QIcon(ICON_PATH + "tekleo-preferences.svg")
		self.settingsAction = QtWidgets.QAction(settingsIcon,	"", self)
		self.editMenu.addAction(self.settingsAction)

		#View
		self.viewMenu = QtWidgets.QMenu(self)
		self.menuBar().addMenu(self.viewMenu)

		fullscreenIcon = QtGui.QIcon(ICON_PATH + "tekleo-toolbar-fullscreen.svg")
		self.fullscreenAction = QtWidgets.QAction(fullscreenIcon, "", self)
		self.fullscreenAction.setCheckable(True)
		self.viewMenu.addAction(self.fullscreenAction)

		#Help
		self.helpMenu = QtWidgets.QMenu(self)
		self.menuBar().addMenu(self.helpMenu)

		docsIcon = QtGui.QIcon(ICON_PATH + "help.png")
		self.docsAction = QtWidgets.QAction(docsIcon, "", self)
		self.helpMenu.addAction(self.docsAction)

		self.docsLanguagesAction = QtWidgets.QAction(docsIcon, "", self)
		self.helpMenu.addAction(self.docsLanguagesAction)

		aboutIcon = QtGui.QIcon(ICON_PATH + "about.png")
		self.aboutAction = QtWidgets.QAction(aboutIcon, "", self)
		self.helpMenu.addAction(self.aboutAction)

		#Toolbar
		self.toolBar = self.addToolBar("")

		self.hamburgerMenu = QtWidgets.QMenu(self)
		self.hamburgerMenu.addMenu(self.fileMenu)
		self.hamburgerMenu.addMenu(self.editMenu)
		self.hamburgerMenu.addMenu(self.viewMenu)
		self.hamburgerMenu.addMenu(self.helpMenu)

		self.hamburgerButton = QtWidgets.QToolButton(self)
		self.hamburgerButton.setIcon(_hamburgerIcon())
		self.hamburgerButton.setToolButtonStyle(QtCore.Qt.ToolButtonIconOnly)
		self.hamburgerButton.setAutoRaise(True)
		self.hamburgerButton.setFocusPolicy(QtCore.Qt.StrongFocus)
		self.hamburgerButton.setIconSize(self.toolBar.iconSize())
		self.toolBar.iconSizeChanged.connect(self.hamburgerButton.setIconSize)
		self.hamburgerButton.setMenu(self.hamburgerMenu)
		self.hamburgerButton.setPopupMode(QtWidgets.QToolButton.InstantPopup)
		# Hide only the visual menu indicator; retain native popup semantics.
		self.hamburgerButton.setStyleSheet("QToolButton::menu-indicator { image: none; width: 0px; height: 0px; }")
		self.toolBar.addWidget(self.hamburgerButton)

		self.toolBar.addSeparator()
		self.toolBar.addAction(self.newAction)
		self.toolBar.addAction(self.openAction)
		self.toolBar.addAction(self.saveAction)
		self.toolBar.addAction(self.printAction)
		self.toolBar.addAction(self.historyAction)
		self.toolBar.addAction(self.settingsAction)
		self.toolBar.addSeparator()

		spacer = QtWidgets.QWidget(self)
		spacer.setSizePolicy(
			QtWidgets.QSizePolicy.Expanding,
			QtWidgets.QSizePolicy.Preferred
		)
		self.toolBar.addWidget(spacer)

		self.toolBar.addSeparator()

		self.toolBar.addAction(self.fullscreenAction)

		# A real icon/action uses the toolbar's icon size and button geometry.
		# Unlike the former Unicode globe, it is independent of the UI font.
		languageIcon = _interfaceLanguageIcon(QtGui.QColor("#565656"))
		self.languageAction = QtWidgets.QAction(languageIcon, "", self)
		self.toolBar.addAction(self.languageAction)
		self.languageButton = self.toolBar.widgetForAction(self.languageAction)

		self.toolBar.addAction(self.quitAction)

		self.menuBar().hide()

		self.toolBar.setToolButtonStyle(QtCore.Qt.ToolButtonIconOnly)

		# Aero glass
		if aeroSetting:
			self.setAttribute(QtCore.Qt.WA_TranslucentBackground, True)
			pal = self.palette()
			bg = pal.window().color()
			bg.setAlpha(AERO_BACKGROUND_ALPHA)
			pal.setColor(QtGui.QPalette.Window, bg)
			self.setPalette(pal)
			from ctypes import windll, c_int, byref
			windll.dwmapi.DwmExtendFrameIntoClientArea(c_int(self.winId()), byref(c_int(-1)))
			# Refill status bar
			self.statusBar().setAutoFillBackground(True)
			# Remove borders from toolbar
			self.toolBar.setStyleSheet("border: 0;")
			# Make menu bar transparent
			self.menuBar().setStyleSheet("QMenuBar { background-color:transparent; } QMenuBar::item { background-color: transparent; }")

	def closeEvent(self, event):
		if self._requestClose():
			try:
				mb = self.menuBar()
				if mb is not None:
					mb.hide()
					mb.setParent(None)
			except Exception:
				pass
			event.accept()
		else:
			event.ignore()

	def retranslate(self):
		def _tr(src):
			return _(src)

		self.fileMenu.setTitle(_tr("&File"))
		self.newAction.setText(_tr("&New"))
		self.openAction.setText(_tr("&Open"))
		self.openIntoAction.setText(_tr("Open &into current list"))
		self.plainTextLessonAction.setText(_tr("Create lesson by entering plain text"))
		self.recentMenu.setTitle(_tr("Recently opened"))
		_hist_label = _tr("Lesson history")
		self.historyAction.setText(_hist_label)
		self.historyAction.setToolTip(_hist_label)
		self.historyAction.setStatusTip(_hist_label)
		self.saveAction.setText(_tr("&Save"))
		self.saveAsAction.setText(_tr("Save &As"))
		self.printAction.setText(_tr("&Print"))
		self.quitAction.setText(_tr("&Quit"))

		self.editMenu.setTitle(_("&Edit"))
		self.reverseAction.setText(_("&Reverse list"))
		self.settingsAction.setText(_("&Settings"))

		self.viewMenu.setTitle(_("&View"))
		self.fullscreenAction.setText(_("Fullscreen"))

		self.helpMenu.setTitle(_("&Help"))
		self.docsAction.setText(_("&Documentation"))
		self.docsLanguagesAction.setText(_("Documentation in other languages"))
		self.aboutAction.setText(_("&About"))

		self.toolBar.setWindowTitle(_("Toolbar"))
		menuLabel = _("Menu")
		self.hamburgerButton.setAccessibleName(menuLabel)
		self.hamburgerButton.setToolTip(menuLabel)
		
		def _tip(src):
			return _(src)

		self.newAction.setToolTip(_tip("Create new lesson"))
		self.openAction.setToolTip(_tip("Open file"))
		self.saveAction.setToolTip(_tip("Save"))
		self.settingsAction.setToolTip(_tip("Preferences"))
		self.fullscreenAction.setToolTip(_tip("Fullscreen"))
		languageLabel = _tip("Interface language")
		self.languageAction.setText(languageLabel)
		self.languageAction.setToolTip(languageLabel)
		self.languageButton.setAccessibleName(languageLabel)
		self.quitAction.setToolTip(_tip("Quit"))

	def changeEvent(self, event):
		if event.type() == QtCore.QEvent.ActivationChange:
			self.activityChanged.emit(self.isActiveWindow())
