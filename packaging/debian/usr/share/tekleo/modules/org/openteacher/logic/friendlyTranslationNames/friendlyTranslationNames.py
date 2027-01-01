#!/usr/bin/env python3
# -*- coding: utf-8 -*-

class KeyAsDefaultDict(dict):
	def __missing__(self, key):
		return key

class FriendlyTranslationNamesModule(object):
	def __init__(self, moduleManager, *args, **kwargs):
		super(FriendlyTranslationNamesModule, self).__init__(*args, **kwargs)
		self._mm = moduleManager

		self.type = "friendlyTranslationNames"
		self.requires = (
			self._mm.mods(type="translator"),
		)
		self.filesWithTranslations = ("friendlyTranslationNames.py",)

	@property
	def friendlyNames(self):
		translator = self._modules.default("active", type="translator")
		codes = translator.availableLanguages()


		lang_names = {
			"c": "English",
			"en": "English",
			"es": "Español",
			"ca": "Català",
			"mn": "Монгол хэл",
			"tk": "Türkmençe",
			"ky": "Кыргызча",
			"hy": "Հայերեն",
			"ka": "ქართული",
			"pis": "Solomon Aelan Pijin",
			"fj": "Vosa Vakaviti",
			"to": "Lea Faka-Tonga",
			"bi": "Bislama",
			"sm": "Gagana Sāmoa",
			"mi": "Te reo Māori",
			"tpi": "Tok Pisin",
			"mg": "Malagasy",
			"xh": "isiXhosa",
			"zu": "isiZulu",
			"ceb": "Sinugbuanong Binisaya",
			"ilo": "Ilokano",
			"fil": "Filipino",
			"jv": "Basa Jawa",
			"su": "Basa Sunda",
			"uz": "Oʻzbekcha",
			"az": "Azərbaycan dili",
			"kk": "Қазақ тілі",
			"fa": "فارسی",
			"ps": "پښتو",
			"sd": "سنڌي",
			"ckb": "کوردی (سۆرانی)",
			"vi": "Tiếng Việt",
			"ko": "한국어",
			"th": "ไทย",
			"my": "မြန်မာဘာသာ",
			"km": "ភាសាខ្មែរ",
			"te": "తెలుగు",
			"ta": "தமிழ்",
			"kn": "ಕನ್ನಡ",
			"ml": "മലയാളം",
			"or": "ଓଡ଼ିଆ",
			"bn": "বাংলা",
			"as": "অসমীয়া",
			"pa": "ਪੰਜਾਬੀ",
			"gu": "ગુજરાતી",
			"hi": "हिन्दी",
			"mr": "मराठी",
			"ne": "नेपाली",
			"mai": "मैथिली",
			"eu": "Euskara",
			"gn": "Avañe’ẽ",
			"qu": "Runasimi (quechua sureño)",
			"de": "Deutsch",
			"fr": "Français",
			"ro": "Română",
			"it": "Italiano",
			"pt": "Português",
			"nl": "Nederlands",
			"ru": "Русский",
			"sv": "Svenska",
			"da": "Dansk",
			"no": "Norsk",
			"nb": "Norsk bokmål",
			"is": "Íslenska",
			"fi": "Suomi",
			"ga": "Gaeilge",
			"gd": "Gàidhlig",
			"cy": "Cymraeg",
			"bg": "Български",
			"be": "Беларуская",
			"sq": "Shqip",
			"bs": "Bosanski",
			"tt": "Татарча",
			"et": "Eesti",
			"lv": "Latviešu",
			"lt": "Lietuvių",
			"pl": "Polski",
			"cs": "Čeština",
			"sk": "Slovenčina",
			"hu": "Magyar",
			"tr": "Türkçe",
			"ar": "العربية",
			"ja": "日本語",
			"kl": "Kalaallisut",
			"ko": "한국어",
			"zh": "中文",
			"af": "Afrikaans",
			"ay": "Aymara",
			"am": "አማርኛ",
			"ha": "Hausa",
			"ht": "Kreyòl ayisyen",
			"ig": "Igbo",
			"yo": "Yoruba",
			"om": "Afaan Oromoo",
			"el": "Ελληνικά",
			"ms": "Bahasa Melayu",
			"id": "Bahasa Indonesia",
			"si": "සිංහල",
			"sr": "Српски (ћирилица)",
			"hr": "Hrvatski",
			"mk": "Македонски",
			"mt": "Malti",
			"uk": "Українська",
			"ur": "اردو",
		}
		region_names = {
			"US": "United States",
			"GB": "United Kingdom",
			"CA": "Canada",
			"AU": "Australia",
			"NZ": "New Zealand",
			"ES": "España",
			"MX": "México",
			"AR": "Argentina",
			"CL": "Chile",
			"CO": "Colombia",
			"PE": "Perú",
			"DE": "Deutschland",
			"AT": "Österreich",
			"CH": "Schweiz",
			"FR": "France",
			"BE": "België / Belgique",
			"NL": "Nederland",
			"PT": "Portugal",
			"BR": "Brasil",
			"CN": "China",
			"TW": "Taiwan",
		}

		languages = KeyAsDefaultDict()
		for code in codes:
			clean_code = code.split(".")[0]
			parts = clean_code.split("_")
			base_key = parts[0].lower()
			region_key = parts[1].upper() if len(parts) > 1 and parts[1] else ""
			lang_names.setdefault("sw", "Kiswahili")
			base_name = lang_names.get(base_key) or ("English" if base_key == "c" else base_key.capitalize())
			if region_key:
				languages[code] = f"{base_name} ({region_names.get(region_key, region_key)})"
			else:
				languages[code] = base_name
		return languages

	def enable(self):
		self._modules = set(self._mm.mods(type="modules")).pop()
		self.active = True

	def disable(self):
		self.active = False
		del self._modules

def init(moduleManager):
	return FriendlyTranslationNamesModule(moduleManager)
