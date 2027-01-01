#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#	Copyright 2011-2013, Marten de Vries
#	Copyright 2011-2012, Cas Widdershoven
#	Copyright 2011-2012, Milan Boers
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

DATA_TYPE = "words"

class Lesson(object):
	def __init__(self, fileTab, Event, okToClose, enterWidget, teachWidget, resultsWidget=None, *args, **kwargs):
		super(Lesson, self).__init__(*args, **kwargs)

		self.fileTab = fileTab
		self._studyTab = None
		self._resultsTab = None
		self._closingGroup = False
		self.fileTab.closeRequested.handle(self.stop)

		self.stopped = Event()
		self.changedEvent = Event()

		self._okToClose = okToClose

		self._enterWidget = enterWidget
		self._teachWidget = teachWidget
		if resultsWidget:
			self._resultsWidget = resultsWidget

		self._teachWidget.lessonDone.connect(self._lessonDone)
		self._teachWidget.listChanged.connect(self._updateResultsWidgetWrapper)

		self.list = {}
		self.resources = {}
		self.changed = False
		self.dataType = DATA_TYPE

		self.retranslate()

	def addTeachSideWidget(self, widget):
		self._teachWidget.addSideWidget(widget)

	def removeTeachSideWidget(self, widget):
		self._teachWidget.removeSideWidget(widget)

	@property
	def list(self):
		return self._list

	@list.setter
	def list(self, list):
		self._list = list

		self._enterWidget.updateLesson(self)
		self._teachWidget.updateLesson(self)
		self._updateUi()

	@property
	def changed(self):
		return self._changed

	@changed.setter
	def changed(self, value):
		self._changed = value
		self._updateUi()
		self.changedEvent.send()

	def _updateUi(self):
		self._updateTabTitle()
		self._updateResultsWidget()

	def _updateTabTitle(self):
		title = self.list.get("title", "") or _("Unnamed")
		self.fileTab.title = _("Lesson: %s") % title

	retranslate = _updateTabTitle

	def _lessonDone(self):
		self.fileTab.currentTab = self._enterWidget

	def _updateResultsWidgetWrapper(self, list):
		self._updateResultsWidget()

	def _updateResultsWidget(self):
		with contextlib.suppress(AttributeError):
			self._resultsWidget.updateList(self.list, DATA_TYPE)

	def attachSecondaryTabs(self, studyTab=None, resultsTab=None):
		self._studyTab = studyTab
		self._resultsTab = resultsTab
		if studyTab is not None:
			studyTab.closeRequested.handle(self._closeStudyTab)
		if resultsTab is not None:
			resultsTab.closeRequested.handle(self._closeResultsTab)

	def revealSecondaryTabs(self):
		if self._studyTab is not None or self._resultsTab is not None:
			return self._studyTab, self._resultsTab
		uiModule = getattr(self, "_uiModule", None)
		if uiModule is None or not hasattr(uiModule, "attachLessonSecondaryTabs"):
			return None, None
		studyTab, resultsTab = uiModule.attachLessonSecondaryTabs(
			self.fileTab, self._teachWidget, self._resultsWidget
		)
		self.attachSecondaryTabs(studyTab, resultsTab)
		tabWidget = getattr(getattr(uiModule, "_widget", None), "tabWidget", None)
		main_w = getattr(self.fileTab, "wrapperWidget", self.fileTab)
		if tabWidget is not None and main_w is not None and tabWidget.indexOf(main_w) != -1:
			tabWidget.setCurrentWidget(main_w)
		return studyTab, resultsTab

	def _closeStudyTab(self):
		if self._closingGroup or self._studyTab is None:
			return
		confirm = getattr(self._lessonDialogs_ref(), "confirmCloseStudy", None) if hasattr(self, "_lessonDialogs_ref") else None
		if callable(confirm):
			if not confirm(self._teachWidget, parent=self._teachWidget):
				return
		try:
			self._studyTab.close()
		except Exception:
			pass

	def _closeResultsTab(self):
		if self._closingGroup or self._resultsTab is None:
			return
		confirm = getattr(self._lessonDialogs_ref(), "confirmCloseResults", None) if hasattr(self, "_lessonDialogs_ref") else None
		if callable(confirm):
			if not confirm(parent=getattr(self, "_resultsWidget", None)):
				return
		try:
			self._resultsTab.close()
		except Exception:
			pass

	def stop(self):
		confirm = getattr(self._lessonDialogs_ref(), "confirmCloseLesson", None) if hasattr(self, "_lessonDialogs_ref") else None
		if callable(confirm):
			if not confirm(parent=self._enterWidget):
				return False
		elif self.changed:
			if not self._okToClose(parent=self._enterWidget):
				return False

		self._closingGroup = True
		for tab in (self._resultsTab, self._studyTab):
			if tab is not None:
				try:
					tab.close()
				except Exception:
					pass
		self.fileTab.close()
		self.stopped.send()
		return True

class WordsLessonModule(object):
	def __init__(self, moduleManager, *args, **kwargs):
		super(WordsLessonModule, self).__init__(*args, **kwargs)

		self._mm = moduleManager
		self.type = "lesson"
		x = 493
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
		self.requires = (
			self._mm.mods(type="ui"),
			self._mm.mods(type="event"),
			self._mm.mods(type="wordsEnterer"),
			self._mm.mods(type="wordsTeacher"),
			self._mm.mods(type="lessonDialogs"),
			self._mm.mods(type="buttonRegister"),
		)
		self.uses = (
			self._mm.mods(type="dataTypeIcons"),
			self._mm.mods(type="translator"),
			self._mm.mods(type="testsViewer"),
		)
		self.filesWithTranslations = ("words.py",)

	def enable(self):
		global QtWidgets
		try:
			from PyQt5 import QtWidgets
		except ImportError:
			return
		self.dataType = DATA_TYPE

		self._modules = set(self._mm.mods(type="modules")).pop()
		self._uiModule = self._modules.default("active", type="ui")

		self._lessons = set()

		self._button = self._modules.default("active", type="buttonRegister").registerButton("create")
		self._button.clicked.handle(self.createLesson)
		try:
			iconPath = self._modules.default("active", type="dataTypeIcons").findIcon(DATA_TYPE)
		except (IndexError, KeyError):
			pass
		else:
			self._button.changeIcon.send(iconPath)
		#reasonable priority
		self._button.changePriority.send(self.priorities["all"])

		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			pass
		else:
			translator.languageChanged.handle(self._retranslate)
		self._retranslate()

		self.lessonCreated = self._modules.default(type="event").createEvent()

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
		
		self._button.changeText.send(_("Create lesson"))
		for ref in self._lessons:
			lesson = ref()
			if lesson:
				lesson.retranslate()

	def disable(self):
		self.active = False

		self._modules.default("active", type="buttonRegister").unregisterButton(self._button)

		del self.dataType
		del self._modules
		del self._uiModule
		del self._lessons
		del self.lessonCreated
		del self._button

	_createEvent = property(
		lambda self: self._modules.default(type="event").createEvent
	)

	_lessonDialogs = property(
		lambda self: self._modules.default("active", type="lessonDialogs")
	)

	def createLesson(self):
		#create widgets
		self.enterWidget = self._modules.default(
			"active",
			type="wordsEnterer"
		).createWordsEnterer()

		self.teachWidget = self._modules.default(
			"active",
			type="wordsTeacher"
		).createWordsTeacher()

		widgets = [
			self.enterWidget,
			self.teachWidget,
		]
		try:
			resultsWidget = self._modules.default(
				"active",
				type="testsViewer"
			).createTestsViewer()
		except IndexError:
			pass
		else:
			widgets.append(resultsWidget)

		resultsWidget = widgets[2] if len(widgets) > 2 else None
		if hasattr(self._uiModule, "addLessonTopTabs"):
			self.fileTab, studyTab, resultsTab = self._uiModule.addLessonTopTabs(
				self.enterWidget, self.teachWidget, resultsWidget, showSecondaryTabs=False
			)
		else:
			self.fileTab = self._uiModule.addFileTab(*widgets)
			studyTab, resultsTab = None, None

		lesson = Lesson(
			self.fileTab,
			self._createEvent,
			self._lessonDialogs.okToClose,
			*widgets
		)
		lesson._lessonDialogs_ref = lambda: self._lessonDialogs
		lesson._uiModule = self._uiModule
		lesson.attachSecondaryTabs(studyTab, resultsTab)
		self._lessons.add(weakref.ref(lesson))
		self._uiModule.currentFileTab = self.fileTab

		self.lessonCreated.send(lesson)

		return lesson

def init(moduleManager):
	return WordsLessonModule(moduleManager)
