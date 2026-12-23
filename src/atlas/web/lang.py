"""The language a page is being built in. Every sentence is written once in each, as t(english, chinese)."""

from __future__ import annotations

LANGS = ("zh", "en")                                  # Chinese is the first language and keeps the root addresses
HREFLANG = {"zh": "zh-Hant-TW", "en": "en"}
_now = "zh"


def use(lang: str) -> None:
    """Build in `lang` from here on."""
    global _now
    if lang not in LANGS:
        raise ValueError(f"unknown language {lang!r}")
    _now = lang


def now() -> str:
    return _now


def t[T](en: T, zh: T) -> T:
    """The words in the language being built."""
    return zh if _now == "zh" else en


def join(names: list[str]) -> str:
    """'A, B and C', or 'A、B、C'."""
    if _now == "zh":
        return "、".join(names)
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"
