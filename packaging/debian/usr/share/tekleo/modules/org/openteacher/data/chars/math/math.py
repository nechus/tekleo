#!/usr/bin/env python3
# -*- coding: utf-8 -*-

class MathModule(object):
	def __init__(self, moduleManager, *args, **kwargs):
		super(MathModule, self).__init__(*args, **kwargs)
		self._mm = moduleManager

		self.type = "chars"
		self.uses = (
			self._mm.mods(type="translator"),
		)
		self.filesWithTranslations = ("math.py",)
		self.priorities = {
			"default": 150,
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
			(u"=", u"<", u">", u"π", u"%", u"∠"),
			(u"±", u"∓", u"×", u"÷", u"≠", u"≈"),
			(u"≡", u"≅", u"≤", u"≥", u"≪", u"≫"),
			(u"∞", u"√", u"∛", u"∜", u"∑", u"∏"),
			(u"∫", u"∬", u"∮", u"∂", u"∇", u"∆"),
			(u"∈", u"∉", u"⊂", u"⊃", u"⊆", u"⊇"),
			(u"∪", u"∩", u"∅", u"∀", u"∃", u"∄"),
			(u"⇒", u"⇔", u"→", u"←", u"↔", u"°"),
			(u"²", u"³", u"¹", u"⁰", u"½", u"¼"),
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
		self.name = _("Math")

	def disable(self):
		self.active = False

		del self._modules
		del self.name
		del self.data

def init(moduleManager):
	return MathModule(moduleManager)
