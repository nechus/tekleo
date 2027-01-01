#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#	Copyright 2011-2013, 2017, Marten de Vries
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

import sys
import os
from pathlib import Path
import contextlib
import hashlib
import json
import platform
import logging
import warnings

qtLogger = logging.getLogger("qt")

class Action(object):
	"""A high-level interface to a menu and/or a toolbar item."""

	def __init__(self, createEvent, qtMenu, qtAction, *args, **kwargs):
		super(Action, self).__init__(*args, **kwargs)

		self._qtMenu = qtMenu
		self._qtAction = qtAction

		self.triggered = createEvent()
		self.toggled = createEvent()
		#lambda to prevent useless Qt arguments to pass
		self._qtAction.triggered.connect(lambda: self.triggered.send())
		self._qtAction.toggled.connect(self.toggled.send)

	def remove(self):
		self._qtMenu.removeAction(self._qtAction)
		self._qtMenu.menuActions.remove(self._qtAction)

	text = property(
		lambda self: str(self._qtAction.text()),
		lambda self, value: self._qtAction.setText(value)
	)

	enabled = property(
		lambda self: self._qtMenu.isEnabled(),
		lambda self, value: self._qtAction.setEnabled(value)
	)

class Menu(object):
	"""A high-level interface to a menu (as in File, Edit, etc.)."""

	def __init__(self, event, qtMenu, *args, **kwargs):
		super(Menu, self).__init__(*args, **kwargs)

		self._createEvent = event
		self._qtMenu = qtMenu
		self._qtMenu.menuActions = set()

	def _actionAfter(self, priority):
		actions = sorted(
			self._qtMenu.menuActions,
			key=lambda a: getattr(a, "menuPriority", 0)
		)
		for action in actions:
			if getattr(action, "menuPriority", 0) > priority:
				return action
		#explicit is better than implicit
		return None

	def addAction(self, priority):
		qtAction = QtWidgets.QAction(self._qtMenu)
		qtAction.menuPriority = priority
		self._qtMenu.insertAction(self._actionAfter(priority), qtAction)
		self._qtMenu.menuActions.add(qtAction)
		return Action(self._createEvent, self._qtMenu, qtAction)

	def addMenu(self, priority):
		qtSubMenu = QtWidgets.QMenu()
		self._qtMenu.insertMenu(self._actionAfter(priority), qtSubMenu)
		return Menu(self._createEvent, qtSubMenu)

	def remove(self):
		self._qtMenu.hide()

	text = property(
		lambda self: str(self._qtMenu.title()),
		lambda self, value: self._qtMenu.setTitle(value)
	)

	enabled = property(
		lambda self: self._qtMenu.isEnabled(),
		lambda self, value: self._qtMenu.setEnabled(value)
	)

class StatusViewer(object):
	"""A high-level interface to the status bar."""
	def __init__(self, statusBar, *args, **kwargs):
		super(StatusViewer, self).__init__(*args, **kwargs)

		self._statusBar = statusBar
		self._messageFactory = None
		self._rendered = None

	def show(self, message):
		# A callable resolves the original message in the current language.
		# Plain strings remain supported for non-interface/user text.
		self._messageFactory = message if callable(message) else None
		self._rendered = message() if callable(message) else message
		self._statusBar.showMessage(self._rendered)

	def retranslate(self):
		if self._messageFactory is None:
			return
		if self._statusBar.currentMessage() != self._rendered:
			# Do not resurrect a cleared/replaced status message.
			self._messageFactory = None
			return
		self._rendered = self._messageFactory()
		self._statusBar.showMessage(self._rendered)

class FileTab(object):
	def __init__(self, moduleManager, tabWidget, widget, lastWidget, *args, **kwargs):
		super(FileTab, self).__init__(*args, **kwargs)

		self._modules = next(iter(moduleManager.mods(type="modules")))

		self._tabWidget = tabWidget
		self._widget = widget
		self._lastWidget = lastWidget

		self.closeRequested = self._modules.default(
			type="event"
		).createEvent()

		tabBar = self._tabWidget.tabBar()
		closeButton = tabBar.tabButton(self._index, QtWidgets.QTabBar.RightSide)
		if not closeButton:
			#the mac os x case
			closeButton = tabBar.tabButton(self._index, QtWidgets.QTabBar.LeftSide)
		closeButton.clicked.connect(lambda: self.closeRequested.send())
		closeButton.setShortcut(QtGui.QKeySequence.Close)

	@property
	def wrapperWidget(self):
		return self._widget.wrapperWidget

	@property
	def _index(self):
		return self._tabWidget.indexOf(self._widget.wrapperWidget)

	def close(self):
		self._tabWidget.removeTab(self._index)
		if self._lastWidget and self._tabWidget.indexOf(self._lastWidget) != -1:
			curr = self._tabWidget.currentWidget()
			if curr is None or curr == self._widget.wrapperWidget:
				self._tabWidget.setCurrentWidget(self._lastWidget)

	title = property(
		lambda self: self._tabWidget.tabText(self._index),
		lambda self, val: self._tabWidget.setTabText(self._index, val)
	)

class LessonFileTab(FileTab):
	def __init__(self, *args, **kwargs):
		super(LessonFileTab, self).__init__(*args, **kwargs)

		#properties are defined in parent class
		self.tabChanged = self._modules.default(type="event").createEvent()
		self._widget.currentChanged.connect(lambda: self.tabChanged.send())

	def retranslate(self):
		"""Called by the uiController module."""
		self._widget.retranslate()

	currentTab = property(
		lambda self: self._widget.currentWidget(),
		lambda self, value: self._widget.setCurrentWidget(value)
	)

class GuiModule(object):
	def __init__(self, moduleManager, *args, **kwargs):
		super(GuiModule, self).__init__(*args, **kwargs)
		self._mm = moduleManager

		self.type = "ui"
		self.requires = (
			self._mm.mods(type="event"),
			self._mm.mods(type="startWidget"),
			self._mm.mods(type="metadata"),
		)
		self.uses = (
			self._mm.mods(type="buttonRegister"),
			self._mm.mods(type="translator"),
			self._mm.mods(type="friendlyTranslationNames"),
			self._mm.mods(type="documentation"),
			self._mm.mods(type="settings"),
		)
		self.priorities = {
			"gtk": -1,
		}
		self.filesWithTranslations = ("gui.py", "ui.py")

	def _registerManagedFonts(self):
		"""Load versioned, application-local fonts without altering system fonts."""
		if not getattr(self, "_app", None):
			return {}
		if hasattr(self, "_managedFontFamilies"):
			return self._managedFontFamilies
		families = self._managedFontFamilies = {}
		folder = Path(__file__).resolve().parents[6] / "fonts" / "tekleo-noto"
		manifest = folder / "manifest.json"
		if not manifest.is_file():
			return families
		try:
			data = json.loads(manifest.read_text(encoding="utf-8"))
			if data["schema"] != 1 or not isinstance(data["fonts"], list):
				raise ValueError("Unsupported font manifest")
			for entry in data["fonts"]:
				try:
					name = entry["file"]
					path = folder / name
					if Path(name).name != name or path.suffix.lower() not in (".ttf", ".otf", ".ttc") or path.is_symlink():
						raise ValueError("Invalid font path")
					if hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
						raise ValueError("Font checksum mismatch")
					font_id = QtGui.QFontDatabase.addApplicationFont(str(path))
					if font_id < 0:
						raise ValueError("Qt could not load font")
					family = entry["family"]
					aliases = entry.get("language_families", {})
					available = set(QtGui.QFontDatabase.applicationFontFamilies(font_id))
					if not isinstance(aliases, dict) or not {family, *aliases.values()} <= available:
						QtGui.QFontDatabase.removeApplicationFont(font_id)
						raise ValueError("Unexpected font family")
					if entry["style"] == "Regular":
						for code in entry["languages"]:
							families[code] = family
						families.update(aliases)
				except (OSError, ValueError, KeyError, TypeError) as error:
					qtLogger.warning("Tekleo font: %s", error)
		except (OSError, ValueError, KeyError, TypeError) as error:
			qtLogger.warning("Tekleo font manifest: %s", error)
		return families

	def _managedLanguageFamily(self, code):
		if not code:
			return None
		code = str(code).replace("-", "_").lower()
		families = self._registerManagedFonts()
		return families.get(code) or families.get(code.split("_")[0])

	def _interfaceLanguageGroup(self, code):
		# A script preference is distinct from the managed fallback registry.
		code = str(code or "").replace("-", "_").split("_")[0].split(".")[0].split("@")[0].lower()
		if code in ("ar", "ur", "fa", "ps", "sd", "ckb", "ug"):
			return "arabic"
		if code in ("c", "en", "af", "ay", "az", "bi", "bs", "ca", "ceb", "cs", "cy", "da",
				"de", "es", "et", "eu", "fi", "fil", "fj", "fr", "ga", "gd", "gn", "ha", "hr",
				"ht", "hu", "id", "ig", "ilo", "is", "it", "jv", "kl", "lt", "lv", "mg", "mi",
				"ms", "mt", "nb", "nl", "om", "pis", "pl", "pt", "qu", "ro", "sk", "sm", "sq", "su", "tk", "to", "tpi",
				"sv", "sw", "tr", "uz", "vi", "xh", "yo", "zu", "tl", "jw"):
			return "latin"
		return None

	def _interfaceLanguageFamily(self, code):
		group = self._interfaceLanguageGroup(code)
		if group == "latin":
			return self._latinFontFamily()
		if group == "arabic":
			return self._arabicFontFamily()
		return self._managedLanguageFamily(code)

	def _fontWithManagedFallbacks(self, font, code=None):
		# An explicit ordered chain also handles Qt 5 font fallback caches.
		families = list(dict.fromkeys(f for f in [font.family(), self._managedLanguageFamily("fa" if self._interfaceLanguageGroup(code) == "arabic" else "vi" if self._interfaceLanguageGroup(code) == "latin" else code)] + list(self._registerManagedFonts().values()) if f))
		if len(families) > 1 and hasattr(font, "setFamilies"):
			font.setFamilies(families)
		return font

	def _applyManagedLanguageLabels(self, page):
		# Autonyms must remain readable even when the interface uses another script.
		for code, label in page.labels.items():
			family = self._interfaceLanguageFamily(code)
			if family:
				font = QtGui.QFont(label.font())
				font.setFamily(family)
				label.setFont(self._fontWithManagedFallbacks(font, code))

	def _registerBundledFallbackFonts(self):
		if not hasattr(self, "_app") or not self._app:
			return
		self._registerManagedFonts()
		if getattr(self, "_bundledFontsRegistered", False):
			return
		project = Path(__file__).resolve().parents[6]
		font_dirs = [project / "fonts", project / "modules" / "fonts", Path("/usr/share/tekleo/fonts")]
		seen = set()
		for fdir in font_dirs:
			if not fdir.is_dir():
				continue
			for fpath in sorted(fdir.iterdir()):
				if fpath.suffix.lower() not in (".ttf", ".otf", ".ttc") or not fpath.is_file():
					continue
				if fpath.name in seen:
					continue
				if QtGui.QFontDatabase.addApplicationFont(str(fpath)) != -1:
					seen.add(fpath.name)
		self._bundledFontsRegistered = True

	def _latinFontPath(self):
		candidates = [
			Path(__file__).resolve().parents[6] / "fonts" / "DejaVuSans.ttf",
			Path("/usr/share/tekleo/fonts/DejaVuSans.ttf"),
			Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
		]
		for cand in candidates:
			if cand.is_file():
				return str(cand)
		return None
	def _latinFontFamily(self):
		if getattr(self, "_latinFontFamilyCache", None):
			return self._latinFontFamilyCache
		font_path = self._latinFontPath()
		family = "DejaVu Sans"
		if font_path and hasattr(self, "_app") and self._app:
			font_id = QtGui.QFontDatabase.addApplicationFont(font_path)
			if font_id != -1:
				families = QtGui.QFontDatabase.applicationFontFamilies(font_id)
				if families:
					family = families[0]
		self._latinFontFamilyCache = family
		return family
	def _arabicFontPath(self):
		candidates = [
			Path(__file__).resolve().parents[6] / "fonts" / "IBMPlexSansArabic-Regular.ttf",
			Path("/usr/share/tekleo/fonts/IBMPlexSansArabic-Regular.ttf"),
			Path("/usr/share/tekleo/fonts/NotoSansArabic-VariableFont_wdth,wght.ttf"),
			Path(__file__).resolve().parents[6] / "fonts" / "NotoSansArabic-VariableFont_wdth,wght.ttf",
		]
		for cand in candidates:
			if cand.is_file():
				return str(cand)
		return None
	def _arabicFontFamily(self):
		if getattr(self, "_arabicFontFamilyCache", None):
			return self._arabicFontFamilyCache
		font_path = self._arabicFontPath()
		family = ("IBM Plex Sans Arabic" if "IBM Plex Sans Arabic" in QtGui.QFontDatabase().families()
			else self._managedLanguageFamily("fa") or "DejaVu Sans")
		if font_path and hasattr(self, "_app") and self._app:
			font_id = QtGui.QFontDatabase.addApplicationFont(font_path)
			if font_id != -1:
				families = QtGui.QFontDatabase.applicationFontFamilies(font_id)
				if families:
					family = families[0]
		self._arabicFontFamilyCache = family
		return family
	def _ethiopicFontPath(self):
		candidates = [
			Path("/usr/share/tekleo/fonts/NotoSansEthiopic-VariableFont_wdth,wght.ttf"),
			Path(__file__).resolve().parents[6] / "fonts" / "NotoSansEthiopic-VariableFont_wdth,wght.ttf",
		]
		for p in candidates:
			if p.is_file():
				return str(p)
		return None


	def _updateEthiopicFont(self, *args):
		if not hasattr(self, "_app") or not self._app:
			return
		self._registerBundledFallbackFonts()
		if hasattr(self, "_defaultAppFont"):
			self._app.setFont(self._defaultAppFont)

	def _sinhalaFontPath(self):
		candidates = [
			Path("/usr/share/tekleo/fonts/NotoSansSinhala-VariableFont_wdth,wght.ttf"),
			Path(__file__).resolve().parents[6] / "fonts" / "NotoSansSinhala-VariableFont_wdth,wght.ttf",
		]
		for p in candidates:
			if p.is_file():
				return str(p)
		return None

	def _updateSinhalaFont(self, *args):
		if not hasattr(self, "_app") or not self._app:
			return
		self._registerBundledFallbackFonts()
		if not hasattr(self, "_defaultAppFont"):
			self._defaultAppFont = QtGui.QFont(self._app.font())

		lang = ""
		try:
			transMod = self._modules.default("active", type="translator")
			lang_attr = getattr(transMod, "language", "")
			lang = str(lang_attr() if callable(lang_attr) else (lang_attr or ""))
		except (IndexError, AttributeError):
			pass

		lang_l = lang.lower()
		arabic_langs = ("ar", "fa", "ur", "ps", "sd", "ug", "ku", "ckb")
		base_font = QtGui.QFont(self._defaultAppFont)

		def _resolve_bundled_family(attr_name, path_method, fallback_name):
			if getattr(self, attr_name, None):
				return getattr(self, attr_name)
			family = fallback_name
			font_path = path_method() if callable(path_method) else None
			if font_path:
				font_id = QtGui.QFontDatabase.addApplicationFont(font_path)
				if font_id != -1:
					families = QtGui.QFontDatabase.applicationFontFamilies(font_id)
					if families:
						family = families[0]
			setattr(self, attr_name, family)
			return family

		def _apply_family(family_name, point_delta=0, pixel_delta=0):
			font = QtGui.QFont(family_name)
			if base_font.pointSizeF() > 0:
				font.setPointSizeF(max(1.0, base_font.pointSizeF() + point_delta))
			elif base_font.pixelSize() > 0:
				font.setPixelSize(max(1, int(round(base_font.pixelSize() + pixel_delta))))
			font = self._fontWithManagedFallbacks(font, lang_l)
			# Snapshot before QApplication changes inherited fonts. Preserve
			# intentional sizes (e.g. 24 pt question, score, bold headings).
			previous = self._app.font()
			snapshot = [(w, QtGui.QFont(w.font())) for w in self._app.allWidgets()]
			self._app.setFont(font)
			for w, old in snapshot:
				w_font = QtGui.QFont(old)
				if hasattr(w_font, "setFamilies"):
					w_font.setFamilies(font.families())
				else:
					w_font.setFamily(font.family())
				if (old.pointSizeF(), old.pixelSize()) == (previous.pointSizeF(), previous.pixelSize()):
					if font.pointSizeF() > 0:
						w_font.setPointSizeF(font.pointSizeF())
					elif font.pixelSize() > 0:
						w_font.setPixelSize(font.pixelSize())
				w.setFont(w_font)

		group = self._interfaceLanguageGroup(lang_l)
		managed_family = self._interfaceLanguageFamily(lang_l)
		if group == "latin":
			_apply_family(managed_family, point_delta=-0.5, pixel_delta=-1)
		elif group == "arabic":
			_apply_family(managed_family)
		elif managed_family:
			_apply_family(managed_family)
		elif lang_l.startswith(arabic_langs):
			_apply_family(self._arabicFontFamily())
		elif lang_l.startswith("am"):
			_apply_family(_resolve_bundled_family("_ethiopicFontFamily", self._ethiopicFontPath, "Noto Sans Ethiopic"))
		elif lang_l.startswith("si"):
			_apply_family(_resolve_bundled_family("_sinhalaFontFamily", self._sinhalaFontPath, "Noto Sans Sinhala"))
		else:
			_apply_family(self._latinFontFamily(), point_delta=-0.5, pixel_delta=-1)
		# The bulk widget update above must not erase selector script overrides.
		tab = getattr(self, "_languageTab", None)
		if tab is not None and tab._index >= 0:
			self._applyManagedLanguageLabels(tab._widget)
	def _msgHandler(self, type, ctx, message):
		logFunc = {
			QtCore.QtDebugMsg: qtLogger.debug,
			QtCore.QtWarningMsg: qtLogger.warning,
			QtCore.QtCriticalMsg: qtLogger.critical,
			QtCore.QtFatalMsg: qtLogger.critical,
			QtCore.QtSystemMsg: qtLogger.critical,
		}[type]
		logFunc(message)

	def enable(self):
		warnings.warn("On Ubuntu, when going out of fullscreen mode, the native menu bar isn't restored due to a Unity bug. Remove that check when it's fixed from gui.py. Problem was still there 08/04/2017.")

		global QtCore, QtGui, QtWidgets
		try:
			from PyQt5 import QtCore, QtGui, QtWidgets
		except ImportError as e:
			print(e)
			return

		QtCore.qInstallMessageHandler(self._msgHandler)
		if hasattr(QtWidgets.QApplication, "x11EventFilter") and os.getenv("DISPLAY") is None:
			#if on a system that could potentially support X11, but
			#doesn't have it installed/running, leave this mod disabled.
			#Otherwise the whole application crashes on a 'Can't connect
			#to display' error message.
			#
			#checking for x11EventFilter because that is only defined
			#when Q_WS_X11 is set. No other way as far as I know to get
			#the value of that macro. :(
			return

		#prevents that calling enable() and disable() multiple times
		#segfaults.
		self._app = QtWidgets.QApplication.instance()
		if not self._app:
			self._app = QtWidgets.QApplication(sys.argv)
		self._registerManagedFonts()

		self._modules = set(self._mm.mods(type="modules")).pop()
		createEvent = self._modules.default(type="event").createEvent

		self.tabChanged = createEvent()
		self.tabChanged.__doc__ = (
			"This ``Event`` allows you to detect when the user " +
			"switches to another tab."
		)
		self.applicationActivityChanged = createEvent()
		self.applicationActivityChanged.__doc__ = (
			"Handlers of this ``Event`` are called whenever the user " +
			"is switching between OpenTeacher and some other " +
			"program. They get one argument: ``'active'`` or " +
			"``'inactive'`` depending on if the user started to use " +
			"OpenTeacher or stopped using it."
		)

		self._ui = self._mm.import_("ui")
		self._ui.ICON_PATH = self._mm.resourcePath("icons/")

		self._registerAeroSettingOnWindows()

		# Qt translations follow the language selected in Tekleo.
		self._qtTranslator = None
		self._qtTranslationLanguage = None

		self._widget = self._ui.OpenTeacherWidget(
			self._modules.default("active", type="startWidget").createStartWidget(),
			self._onCloseRequested,
			self._aeroSetting and self._aeroSetting["value"],
		)

		try:
			br = self._modules.default("active", type="buttonRegister")
		except IndexError:
			pass
		else:
			#add the open action as a load button too.
			self._loadButton = br.registerButton("load")
			self._loadButton.clicked.handle(lambda: self._widget.openAction.triggered.emit(False))
			#always the load button first.
			self._loadButton.changePriority.send(0)
			self._loadButton.changeSize.send("small")

			#add a documentation button

		metadata = self._modules.default("active", type="metadata").metadata
		self._widget.setWindowTitle(metadata["name"])
		self._widget.setWindowIcon(QtGui.QIcon(metadata["iconPath"]))

		self._fileTabs = {}

		#Make menus accessable
		#file
		self.fileMenu = Menu(createEvent, self._widget.fileMenu)
		self.newAction = Action(createEvent, self._widget.fileMenu, self._widget.newAction)
		self.openAction = Action(createEvent, self._widget.fileMenu, self._widget.openAction)
		self.openIntoAction = Action(createEvent, self._widget.fileMenu, self._widget.openIntoAction)
		self.plainTextLessonAction = Action(createEvent, self._widget.fileMenu, self._widget.plainTextLessonAction)
		self._updateRecentMenu()
		self._languageTab = None
		self._widget.languageAction.triggered.connect(self.openInterfaceLanguageTab)
		try:
			recentMod = self._modules.default("active", type="recentlyOpened")
			recentMod.updated.handle(self._updateRecentMenu)
		except IndexError:
			pass
		try:
			transMod = self._modules.default("active", type="translator")
			transMod.languageChanged.handle(self._updateSinhalaFont)
		except IndexError:
			pass
		self.saveAction = Action(createEvent, self._widget.fileMenu, self._widget.saveAction)
		self.historyAction = Action(createEvent, self._widget.fileMenu, self._widget.historyAction)
		self.historyAction.triggered.handle(self.openLessonHistoryTab)
		self.saveAsAction = Action(createEvent, self._widget.fileMenu, self._widget.saveAsAction)
		self.printAction = Action(createEvent, self._widget.fileMenu, self._widget.printAction)
		self.quitAction = Action(createEvent, self._widget.fileMenu, self._widget.quitAction)

		#edit
		self.editMenu = Menu(createEvent, self._widget.editMenu)
		self.reverseAction = Action(createEvent, self._widget.editMenu, self._widget.reverseAction)
		self.settingsAction = Action(createEvent, self._widget.editMenu, self._widget.settingsAction)

		#view
		self.viewMenu = Menu(createEvent, self._widget.viewMenu)
		self.fullscreenAction = Action(createEvent, self._widget.viewMenu, self._widget.fullscreenAction)

		#help
		self.helpMenu = Menu(createEvent, self._widget.helpMenu)
		self.documentationAction = Action(createEvent, self._widget.helpMenu, self._widget.docsAction)
		self._connectDocumentationLanguagesAction()
		self.aboutAction = Action(createEvent, self._widget.helpMenu, self._widget.aboutAction)

		self._widget.tabWidget.currentChanged.connect(self._onTabChanged)
		self._widget.activityChanged.connect(
			lambda activity: self.applicationActivityChanged.send(
				"active" if activity else "inactive"
			)
		)

		#make the statusViewer available
		self.statusViewer = StatusViewer(self._widget.statusBar())
		self._updateSinhalaFont()

		#set application name (handy for e.g. Phonon)
		self._app.setApplicationName(metadata["name"])
		self._app.setApplicationVersion(metadata["version"])

		#load translator
		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			pass
		else:
			translator.languageChanged.handle(self._retranslate)
			translator.languageChangeDone.handle(self.statusViewer.retranslate)
		self._retranslate()

		self._addingTab = False

		self.active = True

	def _registerAeroSettingOnWindows(self):
		# Add Aero glass option on Windows
		try:
			settings = self._modules.default(type="settings")
		except IndexError as e:
			self._aeroSetting = None
		else:
			if platform.system() == "Windows" and platform.version() >= 6.0:
				self._aeroSetting = settings.registerSetting(**{
					"internal_name": "org.openteacher.gui.aero",
					"name": "Use Aero glass (experimental)",
					"type": "boolean",
					"category": "User interface",
					"subcategory": "Effects",
					"defaultValue": False,
					"advanced": True,
				})
			else:
				self._aeroSetting = None

	def _onTabChanged(self):
		#when adding a tab, this triggers a bit too early. Because of
		#that, it's called manually by the functions that add a tab.
		if not self._addingTab:
			self.tabChanged.send()

	def disable(self):
		self.active = False

		with contextlib.suppress(IndexError, KeyError, ValueError):
			translator = self._modules.default("active", type="translator")
			translator.languageChangeDone.unhandle(self.statusViewer.retranslate)

		try:
			br = self._modules.default("active", type="buttonRegister")
		except IndexError:
			pass
		else:
			#we don't unhandle the event, since PyQt5 does some weird
			#memory stuff making it impossible to find the right item,
			#and it's unneeded anyway.
			br.unregisterButton(self._loadButton)
			del self._loadButton

		del self._modules
		del self._ui
		del self._fileTabs
		del self._widget
		del self._aeroSetting
		if self._qtTranslator is not None:
			self._app.removeTranslator(self._qtTranslator)
		del self._qtTranslator
		del self._qtTranslationLanguage
		del self._app

		del self.tabChanged
		del self.applicationActivityChanged

		del self.fileMenu
		del self.newAction
		del self.openAction
		del self.openIntoAction
		del self.saveAction
		del self.saveAsAction
		del self.printAction
		del self.quitAction

		del self.editMenu
		del self.reverseAction
		del self.settingsAction

		del self.viewMenu
		del self.fullscreenAction

		del self.helpMenu
		del self.documentationAction
		del self.aboutAction

		del self.statusViewer

		del self._addingTab


	def _updateQtTranslations(self, language):
		"""Synchronize Qt translations with Tekleo's language."""

		language = (language or "C").split(".")[0]
		language = language.split("@")[0].replace("-", "_")

		if language == self._qtTranslationLanguage:
			return

		if self._qtTranslator is not None:
			self._app.removeTranslator(self._qtTranslator)
			self._qtTranslator = None

		self._qtTranslationLanguage = language

		# English is Qt's default source language.
		base = language.split("_")[0]
		if base.lower() in ("en", "c", "posix"):
			return

		directory = QtCore.QLibraryInfo.location(
			QtCore.QLibraryInfo.TranslationsPath
		)

		candidates = list(dict.fromkeys((language, base)))

		for prefix in ("qtbase_", "qt_"):
			for candidate in candidates:
				qtTranslator = QtCore.QTranslator()

				if qtTranslator.load(
					prefix + candidate, directory
				):
					if self._app.installTranslator(qtTranslator):
						self._qtTranslator = qtTranslator
						return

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

		try:
			qtLanguage = translator.language
		except UnboundLocalError:
			qtLanguage = QtCore.QLocale.system().name()
		self._updateQtTranslations(qtLanguage)
		base_language = str(qtLanguage or "C").replace("-", "_").split("_")[0].split(".")[0].split("@")[0].lower()
		rtl = base_language in ("ar", "ur", "fa", "ps", "sd", "ckb")
		self._app.setLayoutDirection(QtCore.Qt.RightToLeft if rtl else QtCore.Qt.LeftToRight)

		self._ui._, self._ui.ngettext = _, ngettext
		self._widget.retranslate()
		self._refreshInterfaceLanguageTab()

		for fileTab in self._fileTabs.values():
			if fileTab.__class__ == LessonFileTab:
				fileTab.retranslate()
			msgid = getattr(fileTab, "_titleMsgid", None)
			if msgid is not None and fileTab._index >= 0:
				fileTab.title = _(msgid)

		self._loadButton.changeText.send(_("Open from file"))
		with contextlib.suppress(AttributeError):
			self._updateRecentMenu()

	def run(self, onCloseRequested):
		"""Starts the event loop of the Qt application.
		   Can only be called once.

		"""
		self._closeCallback = onCloseRequested

		self._widget.show()
		self._app.exec_()
		try:
			self._app.processEvents()
		except Exception:
			pass
		# os._exit bypasses atexit: flush preferences first.
		try:
			self._modules.default("active", type="dataStore").store.write()
		except Exception:
			qtLogger.exception("Error saving Tekleo preferences")
			return
		os._exit(0)

	def _onCloseRequested(self):
		#if not running, there's nothing that can be closed, so don't
		#check if the method exists. (The callback is assigned in
		#run().)
		return self._closeCallback()

	def interrupt(self):
		"""Closes all windows currently opened. (Including windows from
		   other modules.)

		"""
		# Respect a rejected close request.
		if self._widget.close():
			self._app.closeAllWindows()
			self._app.quit()

	def setFullscreen(self, enabled):
		"""Enables or disables full screen."""
		try:
			from PyQt5 import QtCore, QtWidgets
			w = self._widget
			screen_handle = w.windowHandle()
			screen = screen_handle.screen() if screen_handle else QtWidgets.QApplication.primaryScreen()
			available = screen.availableGeometry() if screen else None

			if enabled:
				if not w.isFullScreen() and not w.isMaximized():
					self._prev_geometry = QtCore.QRect(w.geometry())
				if not w.isFullScreen():
					w.showFullScreen()
			else:
				if w.isFullScreen():
					w.showNormal()

				def restore_geometry():
					if w.isFullScreen():
						return
					current_handle = w.windowHandle()
					current_screen = current_handle.screen() if current_handle else QtWidgets.QApplication.primaryScreen()
					area = current_screen.availableGeometry() if current_screen else available
					if area is None or not area.isValid():
						return
					prev = getattr(self, '_prev_geometry', None)
					if prev is not None and prev.isValid():
						width = min(prev.width(), area.width() - 20)
						height = min(prev.height(), area.height() - 20)
						x = prev.x()
						y = prev.y()
					else:
						width = min(820, area.width() - 20)
						height = min(594, area.height() - 20)
						x = area.x() + (area.width() - width) // 2
						y = area.y() + (area.height() - height) // 2
					width = max(600, width)
					height = max(420, height)
					x = min(max(x, area.x()), area.x() + area.width() - width)
					y = min(max(y, area.y()), area.y() + area.height() - height)
					w.setGeometry(QtCore.QRect(x, y, width, height))

				# Dar tiempo a Qt y al gestor de ventanas para salir de fullscreen.
				QtCore.QTimer.singleShot(150, restore_geometry)
		except Exception:
			qtLogger.exception('Error while changing fullscreen state')

	def _updateRecentMenu(self):
		menu = self._widget.recentMenu
		menu.clear()
		try:
			recentMod = self._modules.default("active", type="recentlyOpened")
			items = recentMod.getRecentlyOpened()
		except IndexError:
			items = []

		translate = globals().get("_", str)
		if not items:
			emptyAct = menu.addAction(translate("(Empty)"))
			emptyAct.setEnabled(False)
			return

		for item in items:
			act = menu.addAction(item.get("label", ""))
			def _open_item(_checked=False, entry=item):
				try:
					mod = self._modules.default(
						*entry["moduleArgsSelectors"],
						**entry["moduleKwargsSelectors"]
					)
					getattr(mod, entry["method"])(*entry["args"], **entry["kwargs"])
				except Exception:
					QtWidgets.QMessageBox.critical(
						self._widget,
						translate("Can't open anymore"),
						translate("It's not possible anymore to open this kind of list.")
					)
			act.triggered.connect(_open_item)

	def _connectDocumentationLanguagesAction(self):
		action = self._widget.docsLanguagesAction
		try:
			documentation = self._modules.default("active", type="documentation")
		except IndexError:
			action.setEnabled(False)
		else:
			action.triggered.connect(lambda checked=False: documentation.show_all())

	def _interfaceLanguages(self):
		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			return None, {}, None
		codes = translator.availableLanguages()
		try:
				names = self._modules.default("active", type="friendlyTranslationNames").friendlyNames
		except IndexError:
				names = {}
		friendly = {code: names.get(code, "English" if code == "C" else code) for code in codes}
		return translator, friendly, translator._languageSetting.get("value")

	def _refreshInterfaceLanguageTab(self):
		tab = getattr(self, "_languageTab", None)
		if tab is None or tab._index < 0:
			return
		translator, friendly, selected = self._interfaceLanguages()
		tab._widget.setLanguages(friendly, selected)
		self._applyManagedLanguageLabels(tab._widget)
		tab.title = _("Interface language")

	def _selectInterfaceLanguage(self, code):
		translator, friendly, selected = self._interfaceLanguages()
		if translator is not None and (code is None or code in friendly) and code != selected:
			translator.language = code

	def openInterfaceLanguageTab(self):
		tab = getattr(self, "_languageTab", None)
		if tab is not None and tab._index >= 0:
			self.currentFileTab = tab
			self._refreshInterfaceLanguageTab()
			return
		translator, friendly, selected = self._interfaceLanguages()
		if translator is None:
			return
		page = self._ui.InterfaceLanguageWidget()
		page.setLanguages(friendly, selected)
		self._applyManagedLanguageLabels(page)
		page.languageSelected.connect(self._selectInterfaceLanguage)
		tab = self.addCustomTab(page, previousTabOnClose=True)
		self._languageTab = tab
		tab.title = _("Interface language")
		tab._titleMsgid = "Interface language"
		tab.closeRequested.handle(self._closeInterfaceLanguageTab)

	def _closeInterfaceLanguageTab(self):
		tab = getattr(self, "_languageTab", None)
		if tab is None:
			return
		widget = tab.wrapperWidget
		tabs = self._widget.tabWidget
		was_current = tabs.currentWidget() is widget
		self._languageTab = None
		self._fileTabs.pop(widget, None)
		if tab._index >= 0:
			tab.close()
		if was_current and tab._lastWidget is not None and tabs.indexOf(tab._lastWidget) >= 0:
			tabs.setCurrentWidget(tab._lastWidget)
		tabs._syncStartTabVisibility()
		widget.deleteLater()

	def startTab(self):
		"""Gives access to the start tab widget."""

		return self._widget.tabWidget.startWidget

	def showStartTab(self):
		"""Changes the current tab to be the same as the one shown on
		   application start.

		"""
		self._widget.tabWidget.setCurrentWidget(self._widget.tabWidget.startWidget.wrapperWidget)


	def _createSecondaryTab(self, widget, title, lastWidget=None, titleMsgid=None):
		self._addingTab = True
		self._widget.tabWidget.addTab(widget, title)
		self._addingTab = False
		tab = FileTab(self._mm, self._widget.tabWidget, widget, lastWidget)
		tab._titleMsgid = titleMsgid
		tabBar = self._widget.tabWidget.tabBar()
		idx = self._widget.tabWidget.indexOf(widget.wrapperWidget)
		closeBtn = tabBar.tabButton(idx, QtWidgets.QTabBar.RightSide) or tabBar.tabButton(idx, QtWidgets.QTabBar.LeftSide)
		if closeBtn is not None:
			closeBtn.setShortcut(QtGui.QKeySequence())
		self._fileTabs[widget.wrapperWidget] = tab
		def _close_sec():
			if titleMsgid == "Lesson history":
				caption = _("Close tab")
				message = _('Do you want to close the "Lesson history" tab?')
			else:
				caption = _("Warning")
				message = _("This will end your study session. Any unsaved items or results will be lost. Do you want to close this tab?")
			box = QtWidgets.QMessageBox(self._widget)
			box.setIcon(QtWidgets.QMessageBox.Question)
			box.setWindowTitle(caption)
			box.setText(message)
			box.setStandardButtons(QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No)
			for button, text in ((QtWidgets.QMessageBox.Yes, _("yes")), (QtWidgets.QMessageBox.No, _("no"))):
				box.button(button).setText(text[:1].upper() + text[1:])
			box.setDefaultButton(QtWidgets.QMessageBox.No)
			reply = box.exec_()
			if reply != QtWidgets.QMessageBox.Yes:
				return
			key = widget.wrapperWidget
			idx = self._widget.tabWidget.indexOf(key)
			if idx != -1:
				self._widget.tabWidget.removeTab(idx)
			self._fileTabs.pop(key, None)
			if lastWidget and self._widget.tabWidget.indexOf(lastWidget) != -1:
				self._widget.tabWidget.setCurrentWidget(lastWidget)
		tab.closeRequested.handle(_close_sec)
		return tab


	def _resetStudyWidget(self, w):
		if w is None:
			return
		candidates = [w]
		for attr in ("widget", "_widget", "teachWidget", "_teachWidget", "contentWidget", "_contentWidget"):
			obj = getattr(w, attr, None)
			if obj is not None:
				candidates.append(obj)
		for obj in candidates:
			if hasattr(obj, "inLesson"):
				try:
					obj.inLesson = False
				except Exception:
					pass
			if hasattr(obj, "_showSettings"):
				try:
					obj._showSettings()
				except Exception:
					pass
			if hasattr(obj, "setVisible"):
				try:
					obj.setVisible(True)
				except Exception:
					pass

	def openStudyTab(self, enterWidget=None):
		study_map = getattr(self, "_studyTabsByEnterWidget", None) or {}
		w = None
		lastW = None
		if enterWidget is not None:
			key_enter = getattr(enterWidget, "wrapperWidget", enterWidget)
			entry = study_map.get(id(enterWidget)) or study_map.get(id(key_enter))
			if entry:
				w, lastW = entry
		if w is None:
			w = getattr(self, "_pendingStudyWidget", None)
			lastW = getattr(self, "_pendingStudyLastWidget", None)
		if w is None:
			return
		key = getattr(w, "wrapperWidget", w)
		idx = self._widget.tabWidget.indexOf(key)
		if idx == -1:
			self._resetStudyWidget(w)
			self._createSecondaryTab(w, _("Study"), lastWidget=lastW, titleMsgid="Study")
			idx = self._widget.tabWidget.indexOf(key)
		if idx != -1:
			self._widget.tabWidget.setCurrentIndex(idx)
			page = self._widget.tabWidget.widget(idx)
			if page is not None:
				self._resetStudyWidget(page)
				page.show()
				page.raise_()
				page.setFocus(QtCore.Qt.OtherFocusReason)
			self._widget.tabWidget.tabBar().setCurrentIndex(idx)
			self._widget.tabWidget.setFocus(QtCore.Qt.OtherFocusReason)
	def openLessonHistoryTab(self):
		w = getattr(self, "_pendingResultsWidget", None)
		if w is None:
			return
		key = getattr(w, "wrapperWidget", w)
		idx = self._widget.tabWidget.indexOf(key)
		if idx == -1:
			lastW = getattr(self, "_pendingResultsLastWidget", None)
			self._createSecondaryTab(w, _("Lesson history"), lastWidget=lastW, titleMsgid="Lesson history")
			idx = self._widget.tabWidget.indexOf(key)
		if idx != -1:
			self._widget.tabWidget.setCurrentIndex(idx)

	def attachLessonSecondaryTabs(self, mainTab, teachWidget, resultsWidget=None):
		if mainTab is None:
			return None, None
		lastW = getattr(mainTab, "wrapperWidget", mainTab)
		studyTab = None
		resultsTab = None
		if teachWidget is not None:
			self._pendingStudyWidget = teachWidget
			self._pendingStudyLastWidget = lastW
			if not hasattr(self, "_studyTabsByEnterWidget"):
				self._studyTabsByEnterWidget = {}
			self._studyTabsByEnterWidget[id(mainTab)] = (teachWidget, lastW)
			self._studyTabsByEnterWidget[id(lastW)] = (teachWidget, lastW)
			try:
				self._widget.tabWidget._tekleoGui = self
			except Exception:
				pass
			key = getattr(teachWidget, "wrapperWidget", teachWidget)
			if key in self._fileTabs:
				studyTab = self._fileTabs[key]
			elif self._widget.tabWidget.indexOf(key) != -1:
				studyTab = self._fileTabs.get(key)
			else:
				studyTab = None
		if resultsWidget is not None:
			self._pendingResultsWidget = resultsWidget
			self._pendingResultsLastWidget = lastW
			key = getattr(resultsWidget, "wrapperWidget", resultsWidget)
			if key in self._fileTabs:
				resultsTab = self._fileTabs[key]
		return studyTab, resultsTab

	def addLessonTopTabs(self, enterWidget, teachWidget, resultsWidget=None, previousTabOnClose=False, showSecondaryTabs=True):
		mainTab = self.addCustomTab(enterWidget, previousTabOnClose=previousTabOnClose)
		if showSecondaryTabs:
			studyTab, resultsTab = self.attachLessonSecondaryTabs(mainTab, teachWidget, resultsWidget)
		else:
			studyTab, resultsTab = None, None
		self._widget.tabWidget.setCurrentWidget(mainTab.wrapperWidget)
		mainTab.wrapperWidget.show()
		enterWidget.show()
		self._onTabChanged()
		return mainTab, studyTab, resultsTab

	def addFileTab(self, enterWidget=None, teachWidget=None, resultsWidget=None, previousTabOnClose=False):
		"""The same as ``addCustomTab``, except that it takes three
		   widgets (one for enteringItems, on for teaching them and one
		   for showing the teaching results) that are combined into a
		   single tab.

		"""
		widget = self._ui.LessonTabWidget(enterWidget, teachWidget, resultsWidget)

		return self.addCustomTab(widget, previousTabOnClose)

	def addCustomTab(self, widget, previousTabOnClose=False):
		"""Adds ``widget`` as a tab in the main window. If
		   ``previousTabOnClose`` is true, the currently visible tab is
		   shown again when the created tab is closed.

		"""

		if previousTabOnClose:
			lastWidget = self._widget.tabWidget.currentWidget()
		else:
			lastWidget = None

		self._addingTab = True
		self._widget.tabWidget.addTab(widget, "")
		self._addingTab = False

		args = (self._mm, self._widget.tabWidget, widget, lastWidget)

		if widget.__class__ == self._ui.LessonTabWidget:
			fileTab = LessonFileTab(*args)
		else:
			fileTab = FileTab(*args)
		self._fileTabs[widget.wrapperWidget] = fileTab
		self._widget.tabWidget.setCurrentWidget(widget.wrapperWidget)
		widget.wrapperWidget.show()
		widget.show()
		if widget.__class__ == self._ui.LessonTabWidget:
			for ft in self._fileTabs.values():
				if ft is not fileTab and getattr(ft, "_lastWidget", None) is not None:
					ft._lastWidget = widget.wrapperWidget

		self._onTabChanged()
		return fileTab

	@property
	def currentFileTab(self):
		"""Gives access to the currently shown file tab (if any,
		   otherwise this returns ``None``.)

		"""
		try:
			return self._fileTabs[self._widget.tabWidget.currentWidget()]
		except KeyError:
			return

	@currentFileTab.setter
	def currentFileTab(self, value):
		#reverse dictionary lookup.
		for widget, fileTab in self._fileTabs.items():
			if fileTab == value:
				target_w = getattr(widget, 'wrapperWidget', widget)
				self._widget.tabWidget.setCurrentWidget(target_w)
				target_w.show()
				widget.show()

	def addStyleSheetRules(self, rules):
		"""Adds global Qt style sheet rules to the current QApplication.
		   An example use is to theme OpenTeacher.

		"""
		self._app.setStyleSheet(self._app.styleSheet() + "\n\n" + rules)

	def setStyle(self, style):
		"""Allows you to set an app-wide QStyle. Handy for theming."""

		self._app.setStyle(style)

	@property
	def qtParent(self):
		"""Only use this as widget parent, or for application
		global Qt settings, and don't be surprised if another
		module sets that setting differently.

		"""
		return self._widget

	@property
	def startTabActive(self):
		"""Tells you if the start tab is active at the moment this
		   property is accessed.

		"""
		return self._widget.tabWidget.count() == 0

def init(moduleManager):
	return GuiModule(moduleManager)
