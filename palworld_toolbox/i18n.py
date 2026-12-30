"""Locale detection, persistence, and string lookup for Palworld Toolbox."""

from __future__ import annotations

import json
import locale
import os
from pathlib import Path
from typing import Any, Dict, Mapping, Optional

from .paths import config_path, locales_dir

SUPPORTED_LOCALES = ("zh-CN", "ja", "en")
DEFAULT_LOCALE = "en"
SYSTEM_PREFERENCE = "system"

_current_locale = DEFAULT_LOCALE
_preference = SYSTEM_PREFERENCE
_catalogs: Dict[str, Dict[str, str]] = {}
_initialized = False


def normalize_locale(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    text = str(raw).strip().replace("_", "-")
    if not text:
        return None
    lowered = text.lower()
    if lowered in {"system", "auto"}:
        return SYSTEM_PREFERENCE
    if lowered.startswith("zh"):
        return "zh-CN"
    if lowered.startswith("ja"):
        return "ja"
    if lowered.startswith("en"):
        return "en"
    return None


def detect_system_locale() -> str:
    candidates = []
    if os.name == "nt":
        try:
            import ctypes

            lang_id = int(ctypes.windll.kernel32.GetUserDefaultUILanguage())
            primary = lang_id & 0x3FF
            if primary == 0x04:
                candidates.append("zh-CN")
            elif primary == 0x11:
                candidates.append("ja")
            elif primary == 0x09:
                candidates.append("en")
        except Exception:
            pass
    for getter in (locale.getlocale, locale.getdefaultlocale):
        try:
            value = getter()[0]
        except Exception:
            value = None
        if value:
            candidates.append(value)
    env_lang = os.environ.get("LANG") or os.environ.get("LC_ALL") or ""
    if env_lang:
        candidates.append(env_lang)
    for item in candidates:
        mapped = normalize_locale(item)
        if mapped in SUPPORTED_LOCALES:
            return mapped
    return DEFAULT_LOCALE


def _load_config() -> Dict[str, Any]:
    path = config_path()
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except Exception:
        return {}


def _save_config_locale(pref: str) -> None:
    path = config_path()
    data = _load_config()
    data["locale"] = pref
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass


def ensure_initialized(explicit: Optional[str] = None) -> str:
    global _initialized, _preference, _current_locale
    if explicit is not None:
        return set_locale(explicit, persist=False)
    if _initialized:
        return _current_locale
    saved = normalize_locale(_load_config().get("locale"))
    _preference = saved or SYSTEM_PREFERENCE
    if _preference == SYSTEM_PREFERENCE:
        _current_locale = detect_system_locale()
    else:
        _current_locale = _preference
    _initialized = True
    return _current_locale


def current_locale() -> str:
    ensure_initialized()
    return _current_locale


def current_preference() -> str:
    ensure_initialized()
    return _preference


def set_locale(choice: str, *, persist: bool = True) -> str:
    global _initialized, _preference, _current_locale
    normalized = normalize_locale(choice) or SYSTEM_PREFERENCE
    _preference = normalized
    if normalized == SYSTEM_PREFERENCE:
        _current_locale = detect_system_locale()
    else:
        _current_locale = normalized
    _initialized = True
    if persist:
        _save_config_locale(_preference)
    return _current_locale


def _load_catalog(code: str) -> Dict[str, str]:
    if code in _catalogs:
        return _catalogs[code]
    path: Path = locales_dir() / f"{code}.json"
    data: Dict[str, str] = {}
    if path.is_file():
        raw = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            data = {str(k): str(v) for k, v in raw.items()}
    _catalogs[code] = data
    return data


def load_strings(code: Optional[str] = None) -> Dict[str, str]:
    locale_code = code or current_locale()
    strings = dict(_load_catalog("en"))
    if locale_code != "en":
        strings.update(_load_catalog(locale_code))
    return strings


def t(key: str, **kwargs: Any) -> str:
    strings = load_strings()
    template = strings.get(key, key)
    if kwargs:
        try:
            return template.format(**kwargs)
        except Exception:
            return template
    return template


def pick_localized(mapping: Mapping[str, str], code: Optional[str] = None) -> str:
    locale_code = code or current_locale()
    if locale_code in mapping and mapping[locale_code]:
        return mapping[locale_code]
    if "en" in mapping and mapping["en"]:
        return mapping["en"]
    for val in mapping.values():
        if val:
            return val
    return ""
