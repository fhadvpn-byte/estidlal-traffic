# -*- coding: utf-8 -*-
"""لوحة توقيع لمسي ثنائية الاتجاه للجوال والكمبيوتر."""

from __future__ import annotations

from pathlib import Path

import streamlit as st

_FRONTEND = Path(__file__).resolve().parent.parent / "signature_pad_frontend"
_HTML = (_FRONTEND / "index.html").read_text(encoding="utf-8")
_CSS = (_FRONTEND / "pad.css").read_text(encoding="utf-8")
_JS = (_FRONTEND / "pad.js").read_text(encoding="utf-8")

_SIGNATURE_PAD = st.components.v2.component(
    "estidlal_signature_pad",
    html=_HTML,
    css=_CSS,
    js=_JS,
)


def signature_pad(*, key: str, existing: str = "") -> str | None:
    """يعرض لوحة التوقيع ويعيد صورة PNG شفافة عند ضغط اعتماد التوقيع."""
    result = _SIGNATURE_PAD(
        key=key,
        data={"existing": existing or ""},
        on_approved_change=lambda: None,
    )
    approved = getattr(result, "approved", None)
    if isinstance(approved, str) and approved.startswith("data:image/png"):
        return approved
    return None
