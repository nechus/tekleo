#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#	Copyright 2011-2014, 2017, Marten de Vries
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

class MetadataModule(object):
	def __init__(self, moduleManager, *args, **kwargs):
		super(MetadataModule, self).__init__(*args, **kwargs)
		self._mm = moduleManager

		self.type = "metadata"
		self.uses = (
			self._mm.mods(type="translator"),
		)
		self.filesWithTranslations = ("metadata.py",)

	def enable(self):
		self._modules = set(self._mm.mods(type="modules")).pop()

		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			pass
		else:
			translator.languageChanged.handle(self._retranslate)
		self._retranslate()

	def _retranslate(self):
		#Translations
		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			_, ngettext = str, lambda a, b, n: a if n == 1 else b
		else:
			_, ngettext = translator.gettextFunctions(
				self._mm.resourcePath("translations")
			)
		# Brand, version, copyright years and link targets are not UI text.
		version = "0.9.1"
		self.metadata = {
			"name": "Tekleo",
			"version": version,
			"authors": _("OpenTeacher authors"),
			"copyrightYears": "2008-2014, 2017",
			"website": "https://sourceforge.net/projects/tekleo/",
			"email": "openteachermaintainers@lists.launchpad.net",
			"documentationUrl": "https://github.com/nechus/tekleo/blob/main/docs/README.md",
			"newsFeedUrl": "http://feeds.launchpad.net/openteacher/announcements.atom",
			"iconPath": self._mm.resourcePath("tekleo.png"),
			"licenseIntro": open(self._mm.resourcePath("license_intro.txt")).read(),
			"license": open(self._mm.resourcePath("license.txt")).read(),
			"comicPath": self._mm.resourcePath("comic.png"),
			"mainColorHue": 196, #OpenTeacher blue = 196; green = 120
			#Not translated because this is for the packaging only,
			#packages are normally translated in other ways.
			"short_description": "Your personal tutor",
			"description": """Tekleo is a free and open source application for studying a variety of subjects.
Create lessons with questions and answers, then study them at your own pace.

Tekleo {version} includes:
 - Flexible study modes and question order
 - Lesson history and percentage scores
 - Optional clues and information after answering
 - Import and export of lesson lists, including legacy OpenTeacher .otwd import
 - Printing of lesson lists
 - An interface available in 103 languages

Tekleo is developed for Linux and is derived from OpenTeacher.""".format(version=version)
		}
		self.metadata["userAgent"] = "%s/%s (+%s)" % (
			self.metadata["name"],
			self.metadata["version"],
			self.metadata["website"]
		)
		#build doc string
		self.__doc__ = (
			"Provides access to all kinds of stuff related to the " +
			"'Tekleo' brand. Available keys in the ``metadata`` " +
			"property with a small preview of their current values):" +
			"\n\n" +
			"\n".join((
				"- `%s`: %s" % (k, str(v).split("\n")[0])
				for k, v in sorted(self.metadata.items())
			))
		)

		self.active = True

	def disable(self):
		self.active = False

		del self._modules
		del self.metadata
		del self.__doc__

def init(moduleManager):
	return MetadataModule(moduleManager)
