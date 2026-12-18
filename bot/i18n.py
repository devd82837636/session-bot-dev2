from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List

from .config import config

log = logging.getLogger(__name__)

LOCALES_DIR = Path(__file__).parent / "locales"
FALLBACK = "en"
RTL_LANGS = {"ar", "fa", "ur", "he"}
_CACHE: Dict[str, Dict[str, str]] = {}


def available() -> List[str]:
    return sorted(path.stem for path in LOCALES_DIR.glob("*.json"))


def is_rtl(lang: str | None) -> bool:
    return (lang or "") in RTL_LANGS


def _load(lang: str) -> Dict[str, str]:
    if lang in _CACHE:
        return _CACHE[lang]
    path = LOCALES_DIR / f"{lang}.json"
    data: Dict[str, str] = {}
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as error:
            log.warning("Locale %s load fail: %s", lang, error)
    _CACHE[lang] = data
    return data


def normalize(lang: str | None) -> str:
    if not lang:
        return FALLBACK
    lang = lang.lower().replace("_", "-").split("-")[0]
    if lang == "hinglish":
        return "hinglish"
    return lang if (LOCALES_DIR / f"{lang}.json").exists() else FALLBACK


def native_name(lang: str) -> str:
    return _load(lang).get("__name__", lang)


def t(key: str, lang: str | None = None, **kwargs: Any) -> str:
    lang = normalize(lang) if lang else config.default_lang
    value = _load(lang).get(key)
    if value is None:
        value = _load(FALLBACK).get(key, key)
    try:
        text = value.format(**kwargs)
    except (KeyError, IndexError):
        text = value
    if is_rtl(lang):
        text = "\u200f" + text + "\u200f"
    return text
