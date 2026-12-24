# -*- coding: utf-8 -*-
"""شعار الأمن العام لغلاف ملف الاستدلال المطبوع فقط."""

from __future__ import annotations

import base64
import mimetypes
from datetime import datetime
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
ASSETS_DIR = APP_DIR / "assets"
DOWNLOADS_DIR = Path.home() / "Downloads"

IMAGE_EXTS = {".svg", ".png", ".jpg", ".jpeg", ".webp"}
MIME_BY_EXT = {
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}
DEFAULT_STEMS = (
    "public_security_emblem",
    "public_security",
    "Public_Security",
)
CUSTOM_STEM = "public_security_custom"
APP_LOGO_NAMES = {
    "logo.png",
    "logo.jpg",
    "logo.jpeg",
    "logo.png.jpeg",
    "logo.jpg.jpeg",
    "app_icon.png",
    "traffic_logo.png",
    "apple-touch-icon.png",
    "icon-192.png",
    "icon-512.png",
    "bayyinah_logo.jpg",
    "bayyinah_logo.png",
}


def _is_app_logo(path: Path) -> bool:
    return path.name.lower() in {name.lower() for name in APP_LOGO_NAMES}


def _looks_like_public_security(path: Path) -> bool:
    if not path.is_file() or path.suffix.lower() not in IMAGE_EXTS:
        return False
    if _is_app_logo(path):
        return False
    name = path.name.lower()
    stem = path.stem.lower()
    markers = (
        "public_security",
        "public-security",
        "publicsecurity",
        "security_emblem",
        "الأمن",
        "الامن",
        "امن_عام",
        "الأمن_العام",
    )
    return any(marker in name or marker in stem for marker in markers)


def _first_existing(paths: list[Path]) -> Path | None:
    for path in paths:
        if path.is_file() and not _is_app_logo(path):
            return path
    return None


def find_default_emblem_path() -> Path | None:
    preferred: list[Path] = []
    for folder in (ASSETS_DIR, APP_DIR):
        for stem in DEFAULT_STEMS:
            for ext in (".svg", ".png", ".jpg", ".jpeg", ".webp"):
                preferred.append(folder / f"{stem}{ext}")
    found = _first_existing(preferred)
    if found is not None:
        return found
    for folder in (ASSETS_DIR, APP_DIR):
        if not folder.is_dir():
            continue
        matches = sorted(
            (path for path in folder.iterdir() if _looks_like_public_security(path)),
            key=lambda item: item.stat().st_mtime,
            reverse=True,
        )
        if matches:
            return matches[0]
    return _find_downloads_emblem()


def _find_downloads_emblem() -> Path | None:
    if not DOWNLOADS_DIR.is_dir():
        return None
    today = datetime.now().date()
    named: list[Path] = []
    newest_today: list[Path] = []
    for path in DOWNLOADS_DIR.iterdir():
        if not path.is_file() or path.suffix.lower() not in IMAGE_EXTS:
            continue
        if _is_app_logo(path):
            continue
        try:
            mtime = datetime.fromtimestamp(path.stat().st_mtime)
        except OSError:
            continue
        if _looks_like_public_security(path):
            named.append(path)
        if mtime.date() == today:
            newest_today.append(path)
    named.sort(key=lambda item: item.stat().st_mtime, reverse=True)
    if named:
        return named[0]
    svg_today = [path for path in newest_today if path.suffix.lower() == ".svg"]
    svg_today.sort(key=lambda item: item.stat().st_mtime, reverse=True)
    if svg_today:
        return svg_today[0]
    newest_today.sort(key=lambda item: item.stat().st_mtime, reverse=True)
    return newest_today[0] if newest_today else None


def find_custom_emblem_path() -> Path | None:
    if not ASSETS_DIR.is_dir():
        return None
    matches = sorted(
        (
            path
            for path in ASSETS_DIR.iterdir()
            if path.is_file()
            and path.stem == CUSTOM_STEM
            and path.suffix.lower() in IMAGE_EXTS
        ),
        key=lambda item: item.stat().st_mtime,
        reverse=True,
    )
    return matches[0] if matches else None


def file_to_data_uri(path: Path) -> str:
    raw = path.read_bytes()
    mime = MIME_BY_EXT.get(path.suffix.lower()) or mimetypes.guess_type(path.name)[0] or "image/png"
    encoded = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def bytes_to_data_uri(raw: bytes, filename: str = "", mime: str = "") -> str:
    suffix = Path(filename or "").suffix.lower()
    resolved_mime = mime or MIME_BY_EXT.get(suffix) or "image/png"
    if suffix == ".svg":
        resolved_mime = "image/svg+xml"
    encoded = base64.b64encode(raw).decode("ascii")
    return f"data:{resolved_mime};base64,{encoded}"


def ensure_default_emblem_in_assets() -> Path | None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    current = None
    for ext in (".svg", ".png", ".jpg", ".jpeg", ".webp"):
        candidate = ASSETS_DIR / f"public_security_emblem{ext}"
        if candidate.is_file():
            current = candidate
            break
    source = find_default_emblem_path()
    if source is None:
        return current
    if current is not None and current.resolve() == source.resolve():
        return current
    dest = ASSETS_DIR / f"public_security_emblem{source.suffix.lower()}"
    if source.resolve() != dest.resolve():
        dest.write_bytes(source.read_bytes())
    return dest if dest.is_file() else source


def save_uploaded_emblem(raw: bytes, filename: str, mime: str = "") -> str:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    suffix = Path(filename or "").suffix.lower()
    if suffix not in IMAGE_EXTS:
        suffix = {
            "image/svg+xml": ".svg",
            "image/png": ".png",
            "image/jpeg": ".jpg",
            "image/webp": ".webp",
        }.get(mime or "", ".png")
    for old in ASSETS_DIR.glob(f"{CUSTOM_STEM}.*"):
        if old.is_file():
            old.unlink()
    dest = ASSETS_DIR / f"{CUSTOM_STEM}{suffix}"
    dest.write_bytes(raw)
    return bytes_to_data_uri(raw, dest.name, mime)


def default_emblem_data_uri() -> str:
    path = ensure_default_emblem_in_assets()
    if path is None or not path.is_file():
        return ""
    try:
        return file_to_data_uri(path)
    except OSError:
        return ""


def custom_emblem_data_uri() -> str:
    path = find_custom_emblem_path()
    if path is None:
        return ""
    try:
        return file_to_data_uri(path)
    except OSError:
        return ""


def resolve_print_logo_data_uri(settings: dict | None = None) -> str:
    settings = settings or {}
    uploaded = str(settings.get("logo_data_uri") or "").strip()
    if uploaded.startswith("data:image"):
        return uploaded
    custom = custom_emblem_data_uri()
    if custom:
        return custom
    return default_emblem_data_uri()
