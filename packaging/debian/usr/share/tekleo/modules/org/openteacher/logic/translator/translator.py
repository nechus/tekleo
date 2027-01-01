#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#	Copyright 2011, 2013, Marten de Vries
#	Copyright 2012, Milan Boers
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

import gettext
import locale
import os
import re
from functools import lru_cache

class TranslatorModule(object):
	def __init__(self, moduleManager, *args, **kwargs):
		super(TranslatorModule, self).__init__(*args, **kwargs)
		self._mm = moduleManager

		self.type = "translator"
		self.requires = (
			self._mm.mods(type="event"),
		)
		self.uses = (
			self._mm.mods(type="settings"),
		)
		self.filesWithTranslations = ("translator.py",)

	def enable(self):
		self._modules = set(self._mm.mods(type="modules")).pop()
		createEvent = self._modules.default(type="event").createEvent
		self.languageChanged = createEvent()
		self.languageChangeDone = createEvent()

		try:
			settings = self._modules.default(type="settings")
		except IndexError as e:
			self._languageSetting = {
				"value": None,
			}
		else:
			self._languageSetting = settings.registerSetting(**{
				"internal_name": "org.openteacher.translator.language",
				"type": "language",
				"category": "General",
				"subcategory": "Language",
				"defaultValue": None,
				"callback": {
					"args": ("active",),
					"kwargs": {"type": "translator"},
					"method": "sendLanguageChanged",
				}
			})
		#add the setting name, which needs to be translated itself
		self._retranslate()
		
		#subscribe this module's _retranslate to itself
		self.languageChanged.handle(self._retranslate)

		self.active = True

	def _retranslate(self):
		_, ngettext = self.gettextFunctions(
			self._mm.resourcePath("translations")
		)
		self._languageSetting.update({
			"name": "Language",
		})

	def sendLanguageChanged(self):
		"""A wrapper method called by the setting callback, which can't
		   call the send() methods directly

		"""
		self.languageChanged.send()
		self.languageChangeDone.send()

	@property
	def language(self):
		lang = self._languageSetting["value"]
		if not lang:
			return locale.getdefaultlocale()[0] or "C"
		return lang

	@language.setter
	def language(self, lang):
		self._languageSetting["value"] = lang
		self.sendLanguageChanged()

	def _moduleContextFromLocaleDir(self, localeDir):
		if not localeDir:
			return None
		norm = os.path.normpath(localeDir).replace("\\", "/")
		marker = "/modules/"
		if marker in norm:
			after = norm.split(marker, 1)[1]
			if after.endswith("/translations"):
				return after[:-len("/translations")]
			if "/translations/" in after:
				return after.split("/translations/", 1)[0]
		return None

	def _globalTranslationsDir(self):
		here = os.path.dirname(os.path.abspath(__file__))
		base = os.path.abspath(os.path.join(here, "..", "..", "..", "..", ".."))
		return os.path.join(base, "translations")

	def availableLanguages(self):
		"""Discover interface languages from the central compiled catalogs."""
		directory = self._globalTranslationsDir()
		if not os.path.isdir(directory):
			return ["C"]
		excluded = {"eo", "lb", "en", "en_AU", "en_GB"}
		codes = []
		for filename in os.listdir(directory):
			if not filename.endswith(".mo"):
				continue
			code = filename[:-3]
			if (code not in excluded
				and re.fullmatch(r"[a-z]{2,3}(?:_[A-Z]{2})?", code)
				and os.path.isfile(os.path.join(directory, filename))):
				codes.append(code)
		return ["C"] + sorted(set(codes))

	def _findMoFile(self, directory, language):
		if not directory or not os.path.isdir(directory):
			return None
		candidates = [
			os.path.join(directory, language + ".mo"),
			os.path.join(directory, language.split("_")[0] + ".mo"),
		]
		# Legacy locale codes, without exposing duplicate interface languages.
		alias = {"tl": "fil", "jw": "jv"}.get(language.split("_")[0])
		if alias:
			candidates.append(os.path.join(directory, alias + ".mo"))
		for cand in candidates:
			if os.path.isfile(cand):
				return cand
		return None

	@staticmethod
	@lru_cache(maxsize=64)
	def _loadCatalog(path, mtime_ns, size):
		with open(path, "rb") as stream:
			return gettext.GNUTranslations(stream)

	def gettextFunctions(self, localeDir=None, language=None):
		"""Central catalog only. localeDir identifies the module context."""
		language = language or self.language
		ctx = self._moduleContextFromLocaleDir(localeDir)
		path = self._findMoFile(self._globalTranslationsDir(), language)
		if not path:
			translation = gettext.NullTranslations()
		else:
			stat = os.stat(path)
			translation = self._loadCatalog(path, stat.st_mtime_ns, stat.st_size)

		def translate(message):
			if ctx:
				value = translation.pgettext(ctx, message)
				if value != message:
					return value
			return translation.gettext(message)

		def plural(singular, plural, n):
			if ctx:
				value = translation.npgettext(ctx, singular, plural, n)
				if value not in (singular, plural):
					return value
			return translation.ngettext(singular, plural, n)

		return translate, plural

	def disable(self):
		self.active = False

		del self._modules
		del self.languageChanged
		del self.languageChangeDone
		del self._languageSetting

def init(moduleManager):
	return TranslatorModule(moduleManager)
