# -*- coding: utf-8 -*-
"""تطبيع صيغ الطريق إلى التذكير الرسمي: طريق رئيسي / طريق فرعي."""

from __future__ import annotations

from typing import Any

_ROAD_TERM_REPLACEMENTS = (
    ("الطريق الرئيسية", "الطريق الرئيسي"),
    ("الطريق الرئيسة", "الطريق الرئيسي"),
    ("طريق رئيسية", "طريق رئيسي"),
    ("طريق رئيسة", "طريق رئيسي"),
    ("الطريق الفرعية", "الطريق الفرعي"),
    ("طريق فرعية", "طريق فرعي"),
    ("الطريق الترابية", "الطريق الترابي"),
    ("طريق ترابية", "طريق ترابي"),
    ("تقاطع فرعية", "تقاطع فرعي"),
)


def normalize_road_terms(value: Any) -> Any:
    if isinstance(value, str):
        text = value
        for old, new in _ROAD_TERM_REPLACEMENTS:
            if old in text:
                text = text.replace(old, new)
        return text
    if isinstance(value, list):
        return [normalize_road_terms(item) for item in value]
    if isinstance(value, tuple):
        return tuple(normalize_road_terms(item) for item in value)
    if isinstance(value, dict):
        return {key: normalize_road_terms(item) for key, item in value.items()}
    return value


def _contains_legacy_road_terms(value: Any) -> bool:
    if isinstance(value, str):
        return any(old in value for old, _new in _ROAD_TERM_REPLACEMENTS)
    if isinstance(value, (list, tuple)):
        return any(_contains_legacy_road_terms(item) for item in value)
    if isinstance(value, dict):
        return any(_contains_legacy_road_terms(item) for item in value.values())
    return False


def _skip_session_key(key: Any) -> bool:
    name = str(key or "")
    low = name.lower()
    if name.startswith("FormSubmitter") or "formsubmitter" in low:
        return True
    if "btn" in low or "button" in low:
        return True
    return False


def _mapping_items(mapping: Any) -> list[tuple[Any, Any]]:
    if hasattr(mapping, "to_dict"):
        try:
            snapshot = mapping.to_dict()
            if isinstance(snapshot, dict):
                return list(snapshot.items())
        except Exception:
            pass
    if hasattr(mapping, "items"):
        return list(mapping.items())
    return []


def normalize_road_terms_in_mapping(mapping: Any) -> None:
    if mapping is None:
        return
    for key, value in _mapping_items(mapping):
        if _skip_session_key(key):
            continue
        if not isinstance(value, (str, list, tuple, dict)):
            continue
        if not _contains_legacy_road_terms(value):
            continue
        try:
            mapping[key] = normalize_road_terms(value)
        except Exception:
            continue
