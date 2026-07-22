from strings.en import STRINGS as EN_STRINGS

LANGUAGES = {
    "en": EN_STRINGS,
}


def get_string(key: str, lang: str = "en") -> str:
    lang_pack = LANGUAGES.get(lang, EN_STRINGS)
    return lang_pack.get(key, EN_STRINGS.get(key, key))
