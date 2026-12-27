# -*- coding: utf-8 -*-
"""شعار استدلال لواجهة التطبيق فقط، دون المساس بغلاف الطباعة الرسمي."""

from __future__ import annotations

import base64
import io
from pathlib import Path

from PIL import Image

APP_DIR = Path(__file__).resolve().parent
APP_TITLE = "استدلال — منظومة محاضر الاستدلال المروري"
APP_VERSION = "1.0.0"
ASSETS_DIR = APP_DIR / "assets"
APP_ICON_PATH = ASSETS_DIR / "app_icon.png"
STATIC_ICON_PATH = APP_DIR / "static" / "app_icon.png"

_LOGO_NAMES = (
    "logo.png",
    "logo.jpg",
    "logo.jpeg",
    "logo.png.jpeg",
    "logo.jpg.jpeg",
)


def find_logo_path() -> Path | None:
    folders = (APP_DIR, ASSETS_DIR)
    for folder in folders:
        for name in _LOGO_NAMES:
            candidate = folder / name
            if not candidate.is_file():
                continue
            try:
                with Image.open(candidate) as probe:
                    probe.verify()
                return candidate
            except Exception:
                continue
    return None


def load_logo_image() -> Image.Image | None:
    path = find_logo_path()
    if path is None:
        return None
    try:
        with Image.open(path) as source:
            image = source.convert("RGBA")
            image.load()
        return image
    except Exception:
        return None


def _square_icon(image: Image.Image, size: int) -> Image.Image:
    canvas = Image.new("RGBA", (size, size), (15, 37, 55, 255))
    fitted = image.copy()
    fitted.thumbnail((size, size), Image.Resampling.LANCZOS)
    left = (size - fitted.width) // 2
    top = (size - fitted.height) // 2
    canvas.paste(fitted, (left, top), fitted)
    return canvas


def ensure_app_icon(image: Image.Image | None) -> Path | None:
    if image is None:
        return APP_ICON_PATH if APP_ICON_PATH.is_file() else None
    try:
        ASSETS_DIR.mkdir(parents=True, exist_ok=True)
        icon = _square_icon(image, 192)
        icon.save(APP_ICON_PATH, format="PNG")
        STATIC_ICON_PATH.parent.mkdir(parents=True, exist_ok=True)
        icon.save(STATIC_ICON_PATH, format="PNG")
        return APP_ICON_PATH
    except Exception:
        return APP_ICON_PATH if APP_ICON_PATH.is_file() else None


def logo_data_uri(image: Image.Image | None) -> str:
    if image is None:
        return ""
    try:
        preview = image.copy()
        preview.thumbnail((288, 288), Image.Resampling.LANCZOS)
        buffer = io.BytesIO()
        preview.save(buffer, format="PNG")
        encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
        return f"data:image/png;base64,{encoded}"
    except Exception:
        return ""


def prepare_app_branding() -> dict:
    image = load_logo_image()
    icon_path = ensure_app_icon(image)
    page_icon: object
    if image is not None:
        page_icon = image
    elif icon_path is not None:
        page_icon = str(icon_path)
    else:
        page_icon = "🛡️"
    return {
        "image": image,
        "page_icon": page_icon,
        "data_uri": logo_data_uri(image),
        "icon_path": str(icon_path) if icon_path else "",
    }


def hero_html(data_uri: str) -> str:
    logo = ""
    if data_uri:
        logo = (
            f'<img class="estidlal-hero-logo" src="{data_uri}" '
            f'alt="شعار استدلال" width="72" height="72">'
        )
    return f"""
    <div class="estidlal-hero" dir="rtl">
      {logo}
      <div class="estidlal-hero-text">
        <div class="estidlal-hero-title">{APP_TITLE}</div>
        <div class="estidlal-hero-sub">منظومة محاضر الاستدلال المروري</div>
      </div>
    </div>
    """


def sidebar_brand_html(data_uri: str) -> str:
    logo = ""
    if data_uri:
        logo = (
            f'<img class="estidlal-side-logo" src="{data_uri}" '
            f'alt="شعار استدلال" width="56" height="56">'
        )
    return f"""
    <div class="estidlal-side-brand" dir="rtl">
      {logo}
      <div class="estidlal-side-text">
        <div class="estidlal-side-title">استدلال</div>
        <div class="estidlal-side-sub">{APP_TITLE}</div>
        <div class="estidlal-side-ver">الإصدار {APP_VERSION}</div>
      </div>
    </div>
    """


BRAND_CSS = """
<style id="estidlal-brand-css">
.estidlal-hero {
    display: flex;
    flex-direction: row;
    align-items: center;
    gap: 16px;
    background: #0F2537;
    border: 1px solid #64748B;
    border-radius: 18px;
    padding: 14px 18px;
    margin: 0 0 12px 0;
    box-shadow: 0 8px 22px rgba(15, 37, 55, 0.28);
    direction: rtl;
    text-align: right;
}
.estidlal-hero-logo {
    width: 72px;
    height: 72px;
    object-fit: cover;
    border-radius: 16px;
    border: 1px solid #64748B;
    box-shadow: 0 4px 12px rgba(15, 37, 55, 0.35);
    flex: 0 0 72px;
}
html body [data-testid="stMarkdownContainer"] .estidlal-hero-title,
html body [data-testid="stMarkdownContainer"] .estidlal-hero-sub,
html body [data-testid="stMarkdownContainer"] .estidlal-side-title,
html body [data-testid="stMarkdownContainer"] .estidlal-side-sub,
html body [data-testid="stMarkdownContainer"] .estidlal-side-ver,
.estidlal-hero-title,
.estidlal-hero-sub,
.estidlal-side-title,
.estidlal-side-sub,
.estidlal-side-ver {
    color: #F8FAFC !important;
    -webkit-text-fill-color: #F8FAFC !important;
}
.estidlal-hero-title {
    font-size: 1.35rem;
    font-weight: 800;
    line-height: 1.45;
    direction: rtl;
    text-align: right;
}
html body [data-testid="stMarkdownContainer"] .estidlal-hero-sub,
.estidlal-hero-sub {
    font-size: 0.92rem;
    font-weight: 600;
    color: #CBD5E1 !important;
    -webkit-text-fill-color: #CBD5E1 !important;
    direction: rtl;
    text-align: right;
}
.estidlal-hero-text,
.estidlal-side-text {
    min-width: 0;
    flex: 1 1 auto;
    direction: rtl;
    text-align: right;
}
@media screen and (max-width: 768px) {
    .estidlal-hero {
        gap: 12px;
        padding: 12px 14px;
        align-items: center;
    }
    .estidlal-hero-logo {
        width: 56px;
        height: 56px;
        flex: 0 0 56px;
        border-radius: 14px;
    }
    .estidlal-hero-title {
        font-size: 1.02rem;
        line-height: 1.4;
    }
    .estidlal-hero-sub {
        font-size: 0.82rem;
        line-height: 1.35;
    }
}
.estidlal-side-brand {
    display: flex;
    flex-direction: row;
    align-items: center;
    gap: 10px;
    background: #1B3B5A;
    border: 1px solid #64748B;
    border-radius: 14px;
    padding: 10px;
    margin: 0 0 12px 0;
}
.estidlal-side-logo {
    width: 56px;
    height: 56px;
    object-fit: cover;
    border-radius: 12px;
    border: 1px solid #64748B;
    flex: 0 0 56px;
}
.estidlal-side-title {
    font-size: 1.05rem;
    font-weight: 800;
}
.estidlal-side-sub,
.estidlal-side-ver {
    font-size: 0.75rem;
    line-height: 1.35;
    color: #E2E8F0 !important;
    -webkit-text-fill-color: #E2E8F0 !important;
}
</style>
"""
