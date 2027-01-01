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

class OpenTeacherAuthorsModule(object):
	def __init__(self, moduleManager, *args, **kwargs):
		super(OpenTeacherAuthorsModule, self).__init__(*args, **kwargs)
		self._mm = moduleManager

		self.type = "openteacherAuthors"
		self.uses = (
			self._mm.mods(type="translator"),
		)
		self.requires = (
			self._mm.mods(type="authors"),
		)
		self.filesWithTranslations = ("openteacherAuthors.py",)

	def enable(self):
		self._modules = set(self._mm.mods(type="modules")).pop()

		self._authors = self._modules.default("active", type="authors")
		self._removers = set()

		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			pass
		else:
			translator.languageChanged.handle(self._retranslate)
		self._retranslate()

	def _retranslate(self):
		#setup translation
		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			_, ngettext = str, lambda a, b, n: a if n == 1 else b
		else:
			_, ngettext = translator.gettextFunctions(
				self._mm.resourcePath("translations")
			)

		a = self._authors
		r = self._removers

		for remove in self._removers.copy():
			#remove all authors with the wrong translated roles
			remove()
			self._removers.remove(remove)

		#Add all the contributors. With their newly translated role

		#Core development team
		r.add(a.registerAuthor(_("Core developer"), u"Milan Boers"))
		r.add(a.registerAuthor(_("Core developer"), u"Cas Widdershoven"))
		r.add(a.registerAuthor(_("Core developer"), u"Marten de Vries"))

		#Patches
		r.add(a.registerAuthor(_("Patches contributor"), u"Roel Huybrechts"))
		r.add(a.registerAuthor(_("Patches contributor"), u"David D Lowe"))

		#Packaging
		r.add(a.registerAuthor(_("Debian/Ubuntu packager"), u"Charlie Smotherman"))

		#Artwork
		r.add(a.registerAuthor(_("Artwork"), u"Yordi de Graaf"))
		r.add(a.registerAuthor(_("Artwork"), u"Oxygen icon theme"))
		r.add(a.registerAuthor(_("Topography maps"), u"Wikimedia Commons"))

		#IRC channel spammers
		r.add(a.registerAuthor(_("Chat channel spammer"), u"Stefan de Vries"))

		#Bug hunters
		r.add(a.registerAuthor(_("Bug hunter"), u"Michael Tel"))

		#Translators
		#This section can be auto-generated with the following command:
		#python openteacher.py -p get-translation-authors
		r.add(a.registerAuthor(_("Translator (%s)") % "Afrikaans", u"computergeoffrey", translatorLanguage="Afrikaans"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Arabic", u"Aminos Amigos", translatorLanguage="Arabic"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Arabic", u"El Achèche ANIS", translatorLanguage="Arabic"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Arabic", u"Slim KSOURI", translatorLanguage="Arabic"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Brazilian Portuguese", u"Adriano Steffler", translatorLanguage="Brazilian Portuguese"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Brazilian Portuguese", u"Marcelo Thomaz", translatorLanguage="Brazilian Portuguese"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Brazilian Portuguese", u"Rubens Bueno", translatorLanguage="Brazilian Portuguese"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Chinese (Simplified)", u"Ricardo Conde", translatorLanguage="Chinese (Simplified)"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Chinese (Simplified)", u"Wang Dianjin", translatorLanguage="Chinese (Simplified)"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Chinese (Simplified)", u"adam liu", translatorLanguage="Chinese (Simplified)"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Chinese (Traditional)", u"Louie Chen", translatorLanguage="Chinese (Traditional)"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Czech", u"Jakub Šnapka", translatorLanguage="Czech"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Czech", u"Jan Havran", translatorLanguage="Czech"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Czech", u"Jan Žárský", translatorLanguage="Czech"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Czech", u"Pavol_Ondercin", translatorLanguage="Czech"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Dutch", u"Cas Widdershoven", translatorLanguage="Dutch"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Dutch", u"Michael Tel", translatorLanguage="Dutch"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Dutch", u"Willem Sonke", translatorLanguage="Dutch"))
		r.add(a.registerAuthor(_("Translator (%s)") % "English (Australia)", u"Joel Pickett", translatorLanguage="English (Australia)"))
		r.add(a.registerAuthor(_("Translator (%s)") % "English (United Kingdom)", u"Andi Chandler", translatorLanguage="English (United Kingdom)"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Esperanto", u"Michael Moroni", translatorLanguage="Esperanto"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Finnish", u"Teemu Paavola", translatorLanguage="Finnish"))
		r.add(a.registerAuthor(_("Translator (%s)") % "French", u"EmmanuelLeNormand", translatorLanguage="French"))
		r.add(a.registerAuthor(_("Translator (%s)") % "French", u"Flames_in_Paradise", translatorLanguage="French"))
		r.add(a.registerAuthor(_("Translator (%s)") % "French", u"Florent (LSc)", translatorLanguage="French"))
		r.add(a.registerAuthor(_("Translator (%s)") % "French", u"Glyca", translatorLanguage="French"))
		r.add(a.registerAuthor(_("Translator (%s)") % "French", u"Hélion du Mas des Bourboux", translatorLanguage="French"))
		r.add(a.registerAuthor(_("Translator (%s)") % "French", u"Kcchouette", translatorLanguage="French"))
		r.add(a.registerAuthor(_("Translator (%s)") % "French", u"Messer Kevin", translatorLanguage="French"))
		r.add(a.registerAuthor(_("Translator (%s)") % "French", u"Pierre Slamich", translatorLanguage="French"))
		r.add(a.registerAuthor(_("Translator (%s)") % "French", u"SOMDA Sâaviel Constant", translatorLanguage="French"))
		r.add(a.registerAuthor(_("Translator (%s)") % "French", u"SarahSlean", translatorLanguage="French"))
		r.add(a.registerAuthor(_("Translator (%s)") % "French", u"Stanislas Michalak", translatorLanguage="French"))
		r.add(a.registerAuthor(_("Translator (%s)") % "French", u"Sylvie Gallet", translatorLanguage="French"))
		r.add(a.registerAuthor(_("Translator (%s)") % "French", u"YannUbuntu", translatorLanguage="French"))
		r.add(a.registerAuthor(_("Translator (%s)") % "French", u"c3d", translatorLanguage="French"))
		r.add(a.registerAuthor(_("Translator (%s)") % "French", u"pou", translatorLanguage="French"))
		r.add(a.registerAuthor(_("Translator (%s)") % "French", u"ymadec", translatorLanguage="French"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Frisian", u"Marten de Vries", translatorLanguage="Frisian"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Galician", u"Miguel Anxo Bouzada", translatorLanguage="Galician"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Galician", u"Xosé", translatorLanguage="Galician"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Galician", u"ghas", translatorLanguage="Galician"))
		r.add(a.registerAuthor(_("Translator (%s)") % "German", u"Alexander Haack", translatorLanguage="German"))
		r.add(a.registerAuthor(_("Translator (%s)") % "German", u"Daniel Winzen", translatorLanguage="German"))
		r.add(a.registerAuthor(_("Translator (%s)") % "German", u"Dennis Baudys", translatorLanguage="German"))
		r.add(a.registerAuthor(_("Translator (%s)") % "German", u"Hans Schmidt", translatorLanguage="German"))
		r.add(a.registerAuthor(_("Translator (%s)") % "German", u"Jonatan Zeidler", translatorLanguage="German"))
		r.add(a.registerAuthor(_("Translator (%s)") % "German", u"Macedon", translatorLanguage="German"))
		r.add(a.registerAuthor(_("Translator (%s)") % "German", u"Maximilian Mühlbauer", translatorLanguage="German"))
		r.add(a.registerAuthor(_("Translator (%s)") % "German", u"Phillip Sz", translatorLanguage="German"))
		r.add(a.registerAuthor(_("Translator (%s)") % "German", u"Raffael Menke", translatorLanguage="German"))
		r.add(a.registerAuthor(_("Translator (%s)") % "German", u"Simon Schütte", translatorLanguage="German"))
		r.add(a.registerAuthor(_("Translator (%s)") % "German", u"Tim O.", translatorLanguage="German"))
		r.add(a.registerAuthor(_("Translator (%s)") % "German", u"dagmalina", translatorLanguage="German"))
		r.add(a.registerAuthor(_("Translator (%s)") % "German", u"dubst3pp4", translatorLanguage="German"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Greek", u"Basilis Thomopoulos", translatorLanguage="Greek"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Greek", u"Yannis Kaskamanidis", translatorLanguage="Greek"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Greek", u"Yannis Kaskamanidis", translatorLanguage="Greek"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Greek", u"nask00s", translatorLanguage="Greek"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Hungarian", u"Molnár Krisztián", translatorLanguage="Hungarian"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Hungarian", u"Richard Somlói", translatorLanguage="Hungarian"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Italian", u"Guybrush88", translatorLanguage="Italian"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Italian", u"Leonardo Corato", translatorLanguage="Italian"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Italian", u"Pierdomenico", translatorLanguage="Italian"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Japanese", u"LeeAnna Kobayashi", translatorLanguage="Japanese"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Polish", u"Michał Kudela", translatorLanguage="Polish"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Polish", u"pp/bs", translatorLanguage="Polish"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Russian", u"AleXanDeR_G", translatorLanguage="Russian"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Russian", u"Dasha", translatorLanguage="Russian"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Russian", u"Egor Bushmelyov", translatorLanguage="Russian"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Russian", u"Nkolay Parukhin", translatorLanguage="Russian"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Russian", u"facepalm", translatorLanguage="Russian"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Sinhala", u"Mohamed Rizmi", translatorLanguage="Sinhala"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Sinhala", u"Sameera Nelson", translatorLanguage="Sinhala"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Sinhala", u"පසිඳු කාවින්ද", translatorLanguage="Sinhala"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Slovak", u"Alexander Suchan", translatorLanguage="Slovak"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Spanish", "Nelson Álvarez Sáez", translatorLanguage="Spanish"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Spanish", u"A. Byrne", translatorLanguage="Spanish"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Spanish", u"Adolfo Jayme Barrientos", translatorLanguage="Spanish"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Spanish", u"Aiguanachein", translatorLanguage="Spanish"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Spanish", u"Alfredo Hernández", translatorLanguage="Spanish"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Spanish", u"Eduardo Alberto Calvo", translatorLanguage="Spanish"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Spanish", u"Hector A. Mantellini", translatorLanguage="Spanish"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Spanish", u"Javier Blanco", translatorLanguage="Spanish"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Spanish", u"Mariano Noguera", translatorLanguage="Spanish"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Spanish", u"Miguel A. Alvarado V.", translatorLanguage="Spanish"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Spanish", u"Rose", translatorLanguage="Spanish"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Spanish", u"Shaun Mallette", translatorLanguage="Spanish"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Spanish", u"Ubuntu", translatorLanguage="Spanish"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Spanish", u"Victor Rodriguez Cavaliere", translatorLanguage="Spanish"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Spanish", u"Yury Jajitzky", translatorLanguage="Spanish"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Spanish", u"emerling", translatorLanguage="Spanish"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Spanish", u"gustavoreyes", translatorLanguage="Spanish"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Turkish", u"kodadiirem", translatorLanguage="Turkish"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Turkish", u"oldumulenone", translatorLanguage="Turkish"))
		r.add(a.registerAuthor(_("Translator (%s)") % "Turkish", u"zeugma", translatorLanguage="Turkish"))

		self.active = True

	def disable(self):
		self.active = False

		del self._modules
		del self._authors
		del self._removers

def init(moduleManager):
	return OpenTeacherAuthorsModule(moduleManager)
