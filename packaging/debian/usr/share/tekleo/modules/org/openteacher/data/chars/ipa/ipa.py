#!/usr/bin/env python3
# -*- coding: utf-8 -*-

class IpaModule(object):
	def __init__(self, moduleManager, *args, **kwargs):
		super(IpaModule, self).__init__(*args, **kwargs)
		self._mm = moduleManager

		self.type = "chars"
		self.uses = (
			self._mm.mods(type="translator"),
		)
		self.filesWithTranslations = ("ipa.py",)
		self.priorities = {
			"default": 140,
		}

	def enable(self):
		self._modules = set(self._mm.mods(type="modules")).pop()
		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			pass
		else:
			translator.languageChanged.handle(self._retranslate)
		self._retranslate()

		self.data = (
			(u"ˈ", u"ˌ", u"ː", u"ɪ", u"ʊ", u"ə"),
			(u"ɜ", u"æ", u"ɑ", u"ɔ", u"ʌ", u"ɒ"),
			(u"θ", u"ð", u"ʃ", u"ʒ", u"ŋ", u"ɹ"),
			(u"j", u"w", u"i", u"u", u"e", u"o"),
			(u"a", u"ɛ", u"ɪə", u"eə", u"ʊə", u"aɪ"),
			(u"aʊ", u"ɔɪ", u"eɪ", u"oʊ", u"tʃ", u"dʒ"),
		)
		self.active = True

	def _retranslate(self):
		try:
			translator = self._modules.default("active", type="translator")
		except IndexError:
			_, ngettext = str, lambda a, b, n: a if n == 1 else b
		else:
			_, ngettext = translator.gettextFunctions(
				self._mm.resourcePath("translations")
			)
		self.name = _("English Phonetics")

	def disable(self):
		self.active = False

		del self._modules
		del self.name
		del self.data

def init(moduleManager):
	return IpaModule(moduleManager)
