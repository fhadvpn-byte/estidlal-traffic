import html
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
from PIL import Image
import io
import base64
import hashlib
import hmac
import importlib
import os
import sys
import json
import re
import math
import secrets
import tempfile
import time
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path

from estidlal_branding import (
    BRAND_CSS,
    hero_html,
    prepare_app_branding,
    sidebar_brand_html,
)
from road_terms import normalize_road_terms, normalize_road_terms_in_mapping

# Streamlit Cloud may rerun app.py while an older module stays imported.
_APP_ROOT = str(Path(__file__).resolve().parent)
if _APP_ROOT not in sys.path:
    sys.path.insert(0, _APP_ROOT)

_OPINION_EXPORTS = (
    "SINGLE_RATIO_FULL",
    "SINGLE_RATIO_NONE",
    "companion_opinion_paragraphs",
    "liability_case_kind",
)


def _load_opinion_engine():
    import opinion_engine as module

    missing = [name for name in _OPINION_EXPORTS if not hasattr(module, name)]
    if missing:
        module = importlib.reload(module)
    return module


_opinion_engine = _load_opinion_engine()
SINGLE_RATIO_FULL = _opinion_engine.SINGLE_RATIO_FULL
SINGLE_RATIO_NONE = _opinion_engine.SINGLE_RATIO_NONE
companion_opinion_paragraphs = _opinion_engine.companion_opinion_paragraphs
liability_case_kind = _opinion_engine.liability_case_kind

_DOSSIER_EXPORTS = (
    "PARTY_TEXT_FIELDS",
    "VEHICLE_TEXT_FIELDS",
    "as_text",
    "coerce_party_row",
    "coerce_vehicle_row",
    "commit_and_save_dossier",
    "flush_widgets_to_session_state",
    "load_dossier_into_session",
    "persist_dossier_to_sqlite",
    "register_flush_hook",
    "rerun_app",
    "sync_dependent_engines",
    "apply_deferred_session_updates",
    "sync_casualty_counts_if_health_changed",
    "casualty_count_mismatch_note",
)


def _load_dossier_sync():
    import dossier_sync as module

    missing = [name for name in _DOSSIER_EXPORTS if not hasattr(module, name)]
    if missing:
        module = importlib.reload(module)
    return module


def _fallback_sync_casualty_counts_if_health_changed(ss=None, *, force=False):
    return False


def _fallback_casualty_count_mismatch_note(ss=None):
    return ""


_dossier_sync = _load_dossier_sync()
PARTY_TEXT_FIELDS = _dossier_sync.PARTY_TEXT_FIELDS
VEHICLE_TEXT_FIELDS = _dossier_sync.VEHICLE_TEXT_FIELDS
as_text = _dossier_sync.as_text
coerce_party_row = _dossier_sync.coerce_party_row
coerce_vehicle_row = _dossier_sync.coerce_vehicle_row
commit_and_save_dossier = _dossier_sync.commit_and_save_dossier
flush_widgets_to_session_state = _dossier_sync.flush_widgets_to_session_state
load_dossier_into_session = _dossier_sync.load_dossier_into_session
persist_dossier_to_sqlite = _dossier_sync.persist_dossier_to_sqlite
register_flush_hook = _dossier_sync.register_flush_hook
rerun_app = _dossier_sync.rerun_app
sync_dependent_engines = _dossier_sync.sync_dependent_engines
apply_deferred_session_updates = _dossier_sync.apply_deferred_session_updates
sync_casualty_counts_if_health_changed = getattr(
    _dossier_sync,
    "sync_casualty_counts_if_health_changed",
    _fallback_sync_casualty_counts_if_health_changed,
)
casualty_count_mismatch_note = getattr(
    _dossier_sync,
    "casualty_count_mismatch_note",
    _fallback_casualty_count_mismatch_note,
)

_ESTIDLAL_BRAND = prepare_app_branding()
logo_img = _ESTIDLAL_BRAND["page_icon"]
st.set_page_config(
    page_title="استدلال — منظومة محاضر الاستدلال المروري",
    page_icon=logo_img,
    layout="wide",
    initial_sidebar_state="expanded",
)
apply_deferred_session_updates()

_ESTIDLAL_BLACK_TEXT_CSS = """
<style id="estidlal-black-text">
[data-testid="stWidgetLabel"],
[data-testid="stWidgetLabel"] *,
[data-testid="stMarkdownContainer"],
[data-testid="stMarkdownContainer"] *,
label, p, span, div, h1, h2, h3, h4, h5, h6, li, td, th,
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input,
[data-testid="stSelectbox"] div,
[data-testid="stSelectbox"] span,
[data-testid="stMultiSelect"] div,
[data-testid="stMultiSelect"] span,
[data-testid="stDataFrame"],
[data-testid="stDataEditor"],
[data-testid="stTable"] {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
}
input::placeholder, textarea::placeholder {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    opacity: 1 !important;
}
[data-baseweb="popover"],
[data-baseweb="popover"] *,
[data-baseweb="menu"],
[role="listbox"],
[role="option"],
[role="option"] * {
    background-color: #ffffff !important;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
}
[data-baseweb="input"],
[data-baseweb="textarea"],
[data-baseweb="select"] {
    background-color: #ffffff !important;
}
.stButton > button, .stButton > button *,
.stDownloadButton > button, .stDownloadButton > button *,
button[kind="primary"], button[kind="primary"] * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}
[data-testid="stPopover"] > div > button,
[data-testid="stPopover"] > button,
[data-testid="stPopoverButton"],
[data-testid="stPopover"] > div > button *,
[data-testid="stPopover"] > button *,
[data-testid="stPopoverButton"] * {
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    border: 1.5px solid #94A3B8 !important;
}
[data-testid="stSidebar"] {
    color: #ffffff !important;
}
[data-testid="stSidebar"] input,
[data-testid="stSidebar"] textarea,
[data-testid="stSidebar"] [data-baseweb="select"] {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    background-color: #ffffff !important;
}
html body [data-testid="stMain"] [data-testid="stWidgetLabel"],
html body [data-testid="stMain"] [data-testid="stWidgetLabel"] *,
html body [data-testid="stMain"] label,
html body [data-testid="stMain"] p,
html body [data-testid="stMain"] li,
html body [data-testid="stMain"] td,
html body [data-testid="stMain"] th,
html body [data-testid="stSelectbox"] [data-baseweb="select"],
html body [data-testid="stSelectbox"] [data-baseweb="select"] span,
html body [data-testid="stSelectbox"] [data-baseweb="select"] div,
html body [data-testid="stMultiSelect"] [data-baseweb="select"] span,
html body [data-baseweb="popover"] li,
html body [data-baseweb="popover"] li *,
html body [role="option"],
html body [role="option"] *,
html body [data-testid="stDataFrame"],
html body [data-testid="stDataEditor"],
html body [data-testid="stTable"],
html body [data-testid="stTextInput"] input,
html body [data-testid="stTextArea"] textarea,
html body [data-testid="stNumberInput"] input {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
}
html body .st-key-p1_saher_status [data-baseweb="select"],
html body .st-key-p1_saher_status [data-baseweb="select"] *,
html body .st-key-p1_saher_notes input,
html body .st-key-p1_saher_notes [data-testid="stTextInput"] input,
html body .st-key-p1_scene_geometry [data-baseweb="select"],
html body .st-key-p1_scene_geometry [data-baseweb="select"] *,
html body .st-key-p1_road_surface [data-baseweb="select"],
html body .st-key-p1_road_surface [data-baseweb="select"] *,
html body .st-key-p1_vehicles_position [data-baseweb="select"],
html body .st-key-p1_vehicles_position [data-baseweb="select"] *,
html body .st-key-p1_scene_clues [data-baseweb="select"],
html body .st-key-p1_scene_clues [data-baseweb="select"] *,
html body .st-key-narrative_travel_direction [data-baseweb="select"],
html body .st-key-narrative_travel_direction [data-baseweb="select"] *,
html body .st-key-narrative_maneuver_type [data-baseweb="select"],
html body .st-key-narrative_maneuver_type [data-baseweb="select"] *,
html body .st-key-narrative_impact_point [data-baseweb="select"],
html body .st-key-narrative_impact_point [data-baseweb="select"] *,
html body .st-key-p1_inspection_notes textarea,
html body .st-key-p1_inspection_style,
html body .st-key-p1_inspection_style *,
html body .st-key-p1_response_minutes input,
html body .st-key-p1_response_minutes [data-testid="stNumberInput"] input,
html body .st-key-p1_vehicles_arrival [data-baseweb="select"],
html body .st-key-p1_vehicles_arrival [data-baseweb="select"] *,
html body .st-key-p1_casualty_arrival [data-baseweb="select"],
html body .st-key-p1_casualty_arrival [data-baseweb="select"] * {
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
}
.dt-field-label {
    font-size: 13.5px;
    font-weight: 700;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    margin: 0 0 4px 0;
    text-align: right;
}
[class*="st-key-dt_box_"] [data-testid="stHorizontalBlock"] {
    display: flex !important;
    flex-direction: row !important;
    flex-wrap: nowrap !important;
    align-items: center !important;
    background: #FFFFFF !important;
    border: 1.5px solid #94A3B8 !important;
    border-radius: 10px !important;
    padding: 2px 10px 2px 4px !important;
    min-height: 44px !important;
    gap: 6px !important;
}
[class*="st-key-dt_box_"] [data-testid="stTextInput"] input,
[class*="st-key-dt_box_"] [data-testid="stTextInput"] [data-baseweb="input"],
[class*="st-key-dt_box_"] [data-testid="stTextInput"] [data-baseweb="base-input"] {
    border: none !important;
    box-shadow: none !important;
    background: transparent !important;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    font-weight: 700 !important;
    text-align: right !important;
}
[class*="st-key-dt_box_"] [data-testid="stPopover"] button,
[class*="st-key-dt_box_"] [data-testid="stPopover"] > div > button,
[class*="st-key-dt_box_"] [data-testid="stPopoverButton"] {
    width: 42px !important;
    min-width: 42px !important;
    height: 42px !important;
    min-height: 42px !important;
    padding: 0 !important;
    border-radius: 8px !important;
    background: #0F2537 !important;
    background-color: #0F2537 !important;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
    border: none !important;
    box-shadow: none !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
}
[class*="st-key-dt_box_"] [data-testid="stPopover"] button *,
[class*="st-key-dt_box_"] [data-testid="stPopover"] > div > button *,
[class*="st-key-dt_box_"] [data-testid="stPopoverButton"] * {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
    background: transparent !important;
}
[class*="st-key-dt_box_"] [data-testid="stPopover"] button [data-testid="stMarkdownContainer"],
[class*="st-key-dt_box_"] [data-testid="stPopover"] button [data-testid="stMarkdownContainer"] * {
    display: none !important;
    width: 0 !important;
    height: 0 !important;
    overflow: hidden !important;
}
[class*="st-key-dt_box_"] [data-testid="stPopover"] button div[aria-hidden="true"] {
    display: none !important;
}
[class*="st-key-dt_box_"] [data-testid="stPopover"] button [data-testid="stIconMaterial"] {
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    width: 20px !important;
    height: 20px !important;
    font-family: "Material Symbols Rounded" !important;
    font-weight: 400 !important;
    font-style: normal !important;
    font-size: 20px !important;
    line-height: 1 !important;
    letter-spacing: normal !important;
    text-transform: none !important;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}
[class*="st-key-dt_box_"] [data-testid="stPopover"] [data-baseweb="popover"],
[class*="st-key-dt_box_"] [data-testid="stPopover"] [data-baseweb="popover"] * {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
}
html body [data-baseweb="popover"],
html body [data-baseweb="popover"] li,
html body [data-baseweb="menu"],
html body ul[role="listbox"],
html body [role="option"] {
    background-color: #ffffff !important;
}
html body [data-baseweb="tag"],
html body [data-baseweb="tag"] span,
html body span[data-baseweb="tag"],
html body span[data-baseweb="tag"] * {
    background-color: #ffffff !important;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
}
html body .stButton > button,
html body .stButton > button *,
html body .stDownloadButton > button,
html body .stDownloadButton > button *,
html body button[kind="primary"],
html body button[kind="primary"] *,
html body [data-testid="stMain"] .estidlal-unified-header,
html body [data-testid="stMain"] .estidlal-unified-header *,
html body [data-testid="stMain"] .estidlal-status-pill,
html body [data-testid="stMain"] .estidlal-status-pill *,
html body [data-testid="stSidebar"],
html body [data-testid="stSidebar"] h1,
html body [data-testid="stSidebar"] h2,
html body [data-testid="stSidebar"] h3,
html body [data-testid="stSidebar"] p,
html body [data-testid="stSidebar"] span,
html body [data-testid="stSidebar"] label,
html body div[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked),
html body div[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}
html body div[data-testid="stRadio"] label[data-baseweb="radio"] {
    background-color: #ffffff !important;
    color: #000000 !important;
}
html body div[data-testid="stRadio"] label[data-baseweb="radio"] * {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
}
html body div[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) {
    background-color: #0F2537 !important;
}
html body [data-testid="stSidebar"] input,
html body [data-testid="stSidebar"] textarea,
html body [data-testid="stSidebar"] [data-baseweb="select"],
html body [data-testid="stSidebar"] [data-baseweb="select"] span,
html body [data-testid="stSidebar"] [data-baseweb="select"] div {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    background-color: #ffffff !important;
}
html body [data-testid="stSegmentedControl"] button,
html body [data-testid="stSegmentedControl"] button * {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
}
html body .stTabs [aria-selected="true"],
html body .stTabs [aria-selected="true"] *,
html body [data-testid="stFileUploaderDropzone"] button,
html body [data-testid="stFileUploaderDropzone"] button * {
    color: #ffffff !important;
    -webkit-text-fill-color: #ffffff !important;
}
/* القوائم المنسدلة والنوافذ المنبثقة في جذر الصفحة */
div[data-baseweb="popover"],
div[data-baseweb="menu"],
ul[data-testid="stSelectboxVirtualDropdown"],
ul[role="listbox"] {
    background-color: #FFFFFF !important;
    color: #000000 !important;
}
/* جميع الخيارات داخل القائمة المنسدلة باللون الأسود الصريح */
div[data-baseweb="popover"] li,
div[data-baseweb="popover"] [role="option"],
div[data-baseweb="popover"] [role="option"] *,
ul[data-testid="stSelectboxVirtualDropdown"] li,
ul[data-testid="stSelectboxVirtualDropdown"] li *,
div[data-baseweb="menu"] li,
div[data-baseweb="menu"] li * {
    color: #000000 !important;
    background-color: #FFFFFF !important;
    font-weight: 600 !important;
    opacity: 1 !important;
}
/* عند التمرير أو التحديد: خلفية سماوية فاتحة مع بقاء النص أسود صريحاً */
div[data-baseweb="popover"] [role="option"]:hover,
div[data-baseweb="popover"] [role="option"]:hover *,
div[data-baseweb="popover"] [role="option"][aria-selected="true"],
div[data-baseweb="popover"] [role="option"][aria-selected="true"] *,
ul[data-testid="stSelectboxVirtualDropdown"] li:hover,
ul[data-testid="stSelectboxVirtualDropdown"] li:hover * {
    background-color: #DBEAFE !important;
    color: #000000 !important;
}
/* النصوص والحقول داخل نوافذ التاريخ الهجري والوقت المنبثقة */
div[data-testid="stPopoverBody"],
div[data-testid="stPopoverBody"] label,
div[data-testid="stPopoverBody"] p,
div[data-testid="stPopoverBody"] span {
    background-color: #FFFFFF !important;
    color: #000000 !important;
}
div[data-testid="stPopoverBody"] .stButton > button,
div[data-testid="stPopoverBody"] .stButton > button * {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
}
div[data-testid="stSelectboxVirtualDropdown"],
div[data-testid="stMultiSelectVirtualDropdown"],
div[data-testid="stSelectboxVirtualDropdown"] [role="listbox"],
div[data-testid="stMultiSelectVirtualDropdown"] [role="listbox"],
div[role="listbox"] {
    background-color: #FFFFFF !important;
    color: #000000 !important;
}
div[data-testid="stSelectboxVirtualDropdown"] [role="option"],
div[data-testid="stSelectboxVirtualDropdown"] [role="option"] *,
div[data-testid="stMultiSelectVirtualDropdown"] [role="option"],
div[data-testid="stMultiSelectVirtualDropdown"] [role="option"] *,
div[role="listbox"] [role="option"],
div[role="listbox"] [role="option"] * {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    background-color: #FFFFFF !important;
    font-weight: 600 !important;
    opacity: 1 !important;
}
div[data-testid="stSelectboxVirtualDropdown"] [role="option"]:hover,
div[data-testid="stSelectboxVirtualDropdown"] [role="option"]:hover *,
div[data-testid="stSelectboxVirtualDropdown"] [role="option"][aria-selected="true"],
div[data-testid="stSelectboxVirtualDropdown"] [role="option"][aria-selected="true"] *,
div[data-testid="stMultiSelectVirtualDropdown"] [role="option"]:hover,
div[data-testid="stMultiSelectVirtualDropdown"] [role="option"]:hover *,
div[data-testid="stMultiSelectVirtualDropdown"] [role="option"][aria-selected="true"],
div[data-testid="stMultiSelectVirtualDropdown"] [role="option"][aria-selected="true"] *,
div[role="listbox"] [role="option"]:hover,
div[role="listbox"] [role="option"]:hover *,
div[role="listbox"] [role="option"][aria-selected="true"],
div[role="listbox"] [role="option"][aria-selected="true"] * {
    background-color: #DBEAFE !important;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
}
html body [data-testid="stMain"] .stButton > button,
html body [data-testid="stMain"] .stButton > button *,
html body [data-testid="stMain"] .stDownloadButton > button,
html body [data-testid="stMain"] .stDownloadButton > button *,
html body [data-testid="stMain"] [data-testid="stFormSubmitButton"] button,
html body [data-testid="stMain"] [data-testid="stFormSubmitButton"] button *,
html body [data-testid="stMain"] [data-testid="stBaseButton-primary"],
html body [data-testid="stMain"] [data-testid="stBaseButton-primary"] *,
html body [data-testid="stMain"] [data-testid="stBaseButton-secondary"],
html body [data-testid="stMain"] [data-testid="stBaseButton-secondary"] *,
html body [data-testid="stMain"] [data-testid="stBaseButton-primaryFormSubmit"],
html body [data-testid="stMain"] [data-testid="stBaseButton-primaryFormSubmit"] *,
html body [data-testid="stMain"] [data-testid="stBaseButton-secondaryFormSubmit"],
html body [data-testid="stMain"] [data-testid="stBaseButton-secondaryFormSubmit"] * {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}
html body [data-testid="stMain"] .stButton > button,
html body [data-testid="stMain"] .stDownloadButton > button,
html body [data-testid="stMain"] [data-testid="stFormSubmitButton"] button,
html body [data-testid="stMain"] [data-testid="stBaseButton-primary"],
html body [data-testid="stMain"] [data-testid="stBaseButton-secondary"],
html body [data-testid="stMain"] [data-testid="stBaseButton-primaryFormSubmit"],
html body [data-testid="stMain"] [data-testid="stBaseButton-secondaryFormSubmit"] {
    background: #0F2537 !important;
    background-color: #0F2537 !important;
}
html body .st-key-generate_unified_inspection button,
html body .st-key-generate_unified_inspection button *,
html body [data-testid="stMain"] .st-key-generate_unified_inspection button,
html body [data-testid="stMain"] .st-key-generate_unified_inspection button * {
    background: #0F2537 !important;
    background-color: #0F2537 !important;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}
/* نص الشريط الكحلي يبقى فاتحاً فوق الخلفية الداكنة رغم قاعدة النص الأسود */
html body [data-testid="stMarkdownContainer"] .estidlal-hero,
html body [data-testid="stMarkdownContainer"] .estidlal-hero-text,
html body [data-testid="stMarkdownContainer"] .estidlal-hero-title,
html body [data-testid="stMarkdownContainer"] .estidlal-hero-sub,
html body [data-testid="stMarkdownContainer"] .estidlal-side-brand,
html body [data-testid="stMarkdownContainer"] .estidlal-side-text,
html body [data-testid="stMarkdownContainer"] .estidlal-side-title,
html body [data-testid="stMarkdownContainer"] .estidlal-side-sub,
html body [data-testid="stMarkdownContainer"] .estidlal-side-ver,
html body .estidlal-hero-title,
html body .estidlal-hero-sub,
html body .estidlal-side-title,
html body .estidlal-side-sub,
html body .estidlal-side-ver {
    color: #F8FAFC !important;
    -webkit-text-fill-color: #F8FAFC !important;
}
html body [data-testid="stMarkdownContainer"] .estidlal-hero-sub,
html body .estidlal-hero-sub {
    color: #CBD5E1 !important;
    -webkit-text-fill-color: #CBD5E1 !important;
}
html body [data-testid="stMarkdownContainer"] .estidlal-side-sub,
html body [data-testid="stMarkdownContainer"] .estidlal-side-ver,
html body .estidlal-side-sub,
html body .estidlal-side-ver {
    color: #E2E8F0 !important;
    -webkit-text-fill-color: #E2E8F0 !important;
}
html body [data-testid="stMarkdownContainer"] .estidlal-hero,
html body [data-testid="stMarkdownContainer"] .estidlal-hero-text,
html body [data-testid="stMarkdownContainer"] .estidlal-hero-title,
html body [data-testid="stMarkdownContainer"] .estidlal-hero-sub,
html body .estidlal-hero,
html body .estidlal-hero-text,
html body .estidlal-hero-title,
html body .estidlal-hero-sub {
    direction: rtl !important;
    text-align: right !important;
}
</style>
"""
st.markdown(_ESTIDLAL_BLACK_TEXT_CSS, unsafe_allow_html=True)

# === DEPARTMENTS_CONFIG (multi-tenant PIN login) ===
DEPARTMENTS_CONFIG = {
    "ardah": {
        "name": "قسم مرور محافظة العارضة",
        "pin": "4411",
        "default_region": "إدارة مرور منطقة جازان",
        "default_dept": "قسم مرور محافظة العارضة",
        "manager_title": "مدير قسم مرور محافظة العارضة",
    },
    "taif": {
        "name": "إدارة مرور محافظة الطائف",
        "pin": "2030",
        "default_region": "إدارة مرور منطقة مكة المكرمة",
        "default_dept": "إدارة مرور محافظة الطائف - شعبة الحوادث",
        "manager_title": "مدير شعبة الحوادث / مدير القسم",
    },
    "ahad_masarihah": {
        "name": "شعبة مرور أحد المسارحة",
        "pin": "9999",
        "default_region": "إدارة مرور منطقة جازان",
        "default_dept": "شعبة مرور أحد المسارحة",
        "manager_title": "مدير شعبة مرور أحد المسارحة",
        "manager_report_title": "مدير شعبة مرور أحد المسارحة",
    },
}
# سر توقيع جلسة الدخول (ليس PIN) — يُفضَّل من البيئة، وإلا ثابت محلي مستقر.
_BAYYINAH_AUTH_SECRET = (
    os.environ.get("BAYYINAH_AUTH_SECRET")
    or os.environ.get("ESTIDLAL_AUTH_SECRET")
    or "bayyinah-stable-local-auth-secret-v1-not-a-pin"
)
_APP_DIR = Path(__file__).resolve().parent
_PIN_SECRET_KEYS = {
    "ardah": ("PIN_ARDAH", "ARDAH_PIN"),
    "taif": ("PIN_TAIF", "TAIF_PIN"),
    "ahad_masarihah": ("PIN_AHAD_MASARIHAH", "AHAD_PIN"),
}


def _safe_secret(*names: str) -> str:
    """يقرأ سراً اختيارياً من st.secrets أو البيئة دون إسقاط التطبيق إن غاب الملف."""
    for name in names:
        key = str(name or "").strip()
        if not key:
            continue
        try:
            if key in st.secrets:
                value = str(st.secrets[key] or "").strip()
                if value:
                    return value
        except Exception:
            pass
        env_value = str(os.environ.get(key) or "").strip()
        if env_value:
            return env_value
    return ""


def _apply_runtime_secrets() -> None:
    """يحمّل الأسرار الاختيارية بعد set_page_config ويبقي القيم الافتراضية إن لم تُضبط."""
    global _BAYYINAH_AUTH_SECRET
    auth_secret = _safe_secret("ESTIDLAL_AUTH_SECRET", "BAYYINAH_AUTH_SECRET")
    if auth_secret:
        _BAYYINAH_AUTH_SECRET = auth_secret
    groq_key = _safe_secret("GROQ_API_KEY")
    if groq_key and not str(os.environ.get("GROQ_API_KEY") or "").strip():
        os.environ["GROQ_API_KEY"] = groq_key
    for dept_id, secret_names in _PIN_SECRET_KEYS.items():
        pin_value = _safe_secret(*secret_names)
        if pin_value and dept_id in DEPARTMENTS_CONFIG:
            DEPARTMENTS_CONFIG[dept_id]["pin"] = pin_value


_apply_runtime_secrets()
KSA_TZ = timezone(timedelta(hours=3))
_AUTH_SESSION_KEYS = frozenset({
    "active_dept_id",
    "browser_cid",
    "_auth_verified_ok",
    "_session_sid",
})

def _fmt_ratio_rtl(opt):
    import re as _re
    s = str(opt or "")
    if "|" in s and "الطرف الأول" in s and "الطرف الثاني" in s:
        p_a, p_b = s.split("|", 1)
        s1, s2 = (p_a, p_b) if "الطرف الأول" in p_a else (p_b, p_a)
        m1, m2 = _re.search(r"\d+", s1), _re.search(r"\d+", s2)
        if m1 and m2:
            return f"\u200fالطرف الأول ({m1.group(0)}%)  |  الطرف الثاني ({m2.group(0)}%)\u200f"
    return f"\u200f{s}\u200f"

def _tenant_root(dept_id: str | None = None) -> Path:
    """ardah يحتفظ بجذر المشروع (مسارات قديمة)؛ الطائف وغيره تحت workspace_{id}/."""
    dept = str(dept_id or st.session_state.get("active_dept_id") or "ardah").strip() or "ardah"
    if dept == "ardah":
        return _APP_DIR
    root = _APP_DIR / f"workspace_{dept}"
    try:
        root.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    return root


def get_dept_archive_db_path(dept_id: str | None = None) -> Path:
    """ملف SQLite مستقل لكل قسم. العارضة تبقى على مساراتها القديمة بلا نقل أرشيف."""
    dept = str(dept_id or "ardah").strip() or "ardah"
    if dept == "ardah":
        return _APP_DIR / "estidlal_records.db"
    return _tenant_root(dept) / f"estidlal_{dept}.db"


def _reserve_ahad_login_pin() -> None:
    """الرمز 9999 حصري لشعبة أحد المسارحة. أي صلاحية قديمة تستخدمه تنتقل إلى 8888."""
    reserved = "9999"
    replacement = "8888"
    for dept_id, cfg in DEPARTMENTS_CONFIG.items():
        if dept_id == "ahad_masarihah":
            cfg["pin"] = reserved
            continue
        if str(cfg.get("pin") or "") == reserved:
            cfg["pin"] = replacement


def _upsert_department_row(db_path: Path, dept_id: str, cfg: dict) -> None:
    import sqlite3

    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS departments (
                dept_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                pin TEXT NOT NULL,
                default_region TEXT NOT NULL,
                default_dept TEXT NOT NULL,
                manager_title TEXT NOT NULL,
                archive_db TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            INSERT INTO departments (
                dept_id, name, pin, default_region, default_dept, manager_title, archive_db
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(dept_id) DO UPDATE SET
                name = excluded.name,
                pin = excluded.pin,
                default_region = excluded.default_region,
                default_dept = excluded.default_dept,
                manager_title = excluded.manager_title,
                archive_db = excluded.archive_db
            """,
            (
                dept_id,
                str(cfg.get("name") or dept_id),
                str(cfg.get("pin") or ""),
                str(cfg.get("default_region") or ""),
                str(cfg.get("default_dept") or ""),
                str(cfg.get("manager_report_title") or cfg.get("manager_title") or ""),
                str(get_dept_archive_db_path(dept_id)),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def sync_department_databases() -> None:
    """يدرج الأقسام في SQLite عند التشغيل دون مسح أرشيف قائم."""
    _reserve_ahad_login_pin()
    registry = _APP_DIR / ".estidlal_departments.db"
    try:
        for dept_id, cfg in DEPARTMENTS_CONFIG.items():
            _upsert_department_row(registry, dept_id, cfg)
            if dept_id != "ardah":
                _upsert_department_row(get_dept_archive_db_path(dept_id), dept_id, cfg)
    except Exception:
        pass


def _select_images_dir(dept_id: str | None = None):
    dept = str(dept_id or st.session_state.get("active_dept_id") or "ardah").strip() or "ardah"
    if dept == "ardah":
        candidates = (
            Path.cwd() / "saved_accident_images",
            Path(tempfile.gettempdir()) / "bayyinah_images",
        )
    else:
        candidates = (
            _tenant_root(dept) / "saved_accident_images",
            Path(tempfile.gettempdir()) / f"bayyinah_images_{dept}",
        )
    for folder in candidates:
        try:
            folder.mkdir(parents=True, exist_ok=True)
            probe = folder / ".bayyinah_write_probe"
            probe.write_bytes(b"")
            probe.unlink()
            return folder
        except OSError:
            continue
    return candidates[-1]

SAVED_IMAGES_DIR = _select_images_dir("ardah")
ARABIC_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoKufiArabic-Regular.ttf",
]
GROQ_VISION_MODELS = (
    "meta-llama/llama-4-scout-17b-16e-instruct",
    "meta-llama/llama-4-maverick-17b-128e-instruct",
)

def gregorian_to_hijri_str(gregorian_date):
    year = int(gregorian_date.year)
    month = int(gregorian_date.month)
    day = int(gregorian_date.day)
    if month < 3:
        year -= 1
        month += 12
    century = math.floor(year / 100)
    gregorian_shift = 2 - century + math.floor(century / 4)
    julian_day = math.floor(365.25 * (year + 4716)) + math.floor(30.6001 * (month + 1)) + day + gregorian_shift - 1524
    lunar = julian_day - 1948440 + 10632
    cycles = math.floor((lunar - 1) / 10631)
    lunar = lunar - 10631 * cycles + 354
    jump = (math.floor((10985 - lunar) / 5316) * math.floor((50 * lunar) / 17719)) + (math.floor(lunar / 5670) * math.floor((43 * lunar) / 15238))
    lunar = lunar - (math.floor((30 - jump) / 15) * math.floor((17719 * jump) / 50)) - (math.floor(jump / 16) * math.floor((15238 * jump) / 43)) + 29
    hijri_month = math.floor((24 * lunar) / 709)
    hijri_day = lunar - math.floor((709 * hijri_month) / 24)
    hijri_year = 30 * cycles + jump - 30
    return f"{int(hijri_year):04d}/{int(hijri_month):02d}/{int(hijri_day):02d}"

def get_today_hijri():
    return gregorian_to_hijri_str(datetime.now(KSA_TZ).date())

HIJRI_MONTHS = {
    1: "محرم",
    2: "صفر",
    3: "ربيع الأول",
    4: "ربيع الآخر",
    5: "جمادى الأولى",
    6: "جمادى الآخرة",
    7: "رجب",
    8: "شعبان",
    9: "رمضان",
    10: "شوال",
    11: "ذو القعدة",
    12: "ذو الحجة",
}
HIJRI_YEAR_MIN = 1430
HIJRI_YEAR_MAX = 1455

def get_today_hijri_parts() -> tuple[int, int, int]:
    today = datetime.now(KSA_TZ).date()
    try:
        from hijri_converter import Gregorian as ConverterGregorian
        today_hijri = ConverterGregorian(today.year, today.month, today.day).to_hijri()
        return int(today_hijri.year), int(today_hijri.month), int(today_hijri.day)
    except Exception:
        pass
    try:
        from hijridate import Gregorian
        today_hijri = Gregorian(today.year, today.month, today.day).to_hijri()
        return int(today_hijri.year), int(today_hijri.month), int(today_hijri.day)
    except Exception:
        year, month, day = get_today_hijri().split("/")
        return int(year), int(month), int(day)

def parse_hijri_string(raw: str) -> tuple[int, int, int] | None:
    if not raw:
        return None
    digits_trans = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
    cleaned = raw.strip().translate(digits_trans)
    if re.fullmatch(r"\d{8}", cleaned):
        year, month, day = int(cleaned[:4]), int(cleaned[4:6]), int(cleaned[6:8])
        if HIJRI_YEAR_MIN <= year <= HIJRI_YEAR_MAX and 1 <= month <= 12 and 1 <= day <= 30:
            return year, month, day
    parts = [part for part in re.split(r"[/\-\.\s]+", cleaned) if part.isdigit()]
    if len(parts) == 3:
        first, second, third = int(parts[0]), int(parts[1]), int(parts[2])
        if first >= 1400:
            year, month, day = first, second, third
        elif third >= 1400:
            day, month, year = first, second, third
        else:
            return None
        if HIJRI_YEAR_MIN <= year <= HIJRI_YEAR_MAX and 1 <= month <= 12 and 1 <= day <= 30:
            return year, month, day
    return None



from datetime_inputs import (
    default_report_date_text,
    default_report_time_text,
    parse_time_string,
    render_hijri_date_input,
    render_time_input,
)

def get_dept_staff_path(dept_id: str | None = None) -> Path:
    dept = str(dept_id or st.session_state.get("active_dept_id") or "ardah").strip() or "ardah"
    if dept == "ardah":
        return _APP_DIR / ".bayyinah_dept_staff.json"
    return _tenant_root(dept) / ".bayyinah_dept_staff.json"


def get_dept_staff_storage_key(dept_id: str | None = None) -> str:
    dept = str(dept_id or st.session_state.get("active_dept_id") or "ardah").strip() or "ardah"
    return f"bayyinah_dept_staff_{dept}"


DEPT_STAFF_PATH = get_dept_staff_path("ardah")
DEPT_STAFF_STORAGE_KEY = "bayyinah_dept_staff_ardah"
RANKS_LIST = [
    "جندي", "جندي أول", "عريف", "وكيل رقيب", "رقيب", "رقيب أول", "رئيس رقباء",
    "ملازم", "ملازم أول", "نقيب", "رائد", "مقدم", "عقيد", "عميد",
]
ROLE_RANK_DEFAULTS = {
    "officer_1_rank": "عريف",
    "officer_2_rank": "رقيب",
    "manager_rank": "رئيس رقباء",
}
MANUAL_OFFICER_OPTION = "✍️ كتابة / تعديل اسم يدوياً..."


def default_dept_staff_for(dept_id: str | None = None) -> dict:
    dept = str(dept_id or st.session_state.get("active_dept_id") or "ardah").strip() or "ardah"
    cfg = DEPARTMENTS_CONFIG.get(dept) or DEPARTMENTS_CONFIG["ardah"]
    return {
        "dept_region": cfg["default_region"],
        "dept_section": cfg["default_dept"],
        "manager_title": cfg["manager_title"],
        "officer_name": "",
        "officer_rank": "",
        "supervisor_name": "",
        "supervisor_rank": "",
        "officer_report_title": "ضابط الخفر",
        "supervisor_report_title": "رئيس الحوادث",
        "director_name": "",
        "director_rank": "",
        "manager_report_title": str(cfg.get("manager_report_title") or "مدير القسم"),
        "show_mubasher": True,
        "show_mushrif": True,
        "show_mudir": True,
        "saved_officers": [],
    }


DEFAULT_DEPT_STAFF = default_dept_staff_for("ardah")
SIDEBAR_FIELD_MAP = (
    ("dept_region", "p1_dept_region"),
    ("dept_section", "p1_dept_branch"),
    ("manager_title", "manager_title"),
    ("officer_name", "officer_1_name"),
    ("officer_rank", "officer_1_rank"),
    ("officer_report_title", "officer_report_title"),
    ("supervisor_name", "officer_2_name"),
    ("supervisor_rank", "officer_2_rank"),
    ("supervisor_report_title", "supervisor_report_title"),
    ("director_name", "manager_name"),
    ("director_rank", "manager_rank"),
    ("manager_report_title", "manager_report_title"),
)
SIDEBAR_SESSION_KEYS = {widget_key for _storage_key, widget_key in SIDEBAR_FIELD_MAP}
SIGNER_SHOW_KEYS = ("show_mubasher", "show_mushrif", "show_mudir")
PARTY_SMART_DEFAULTS = {
    "المشاركة": "سائق",
    "الحالة": "سليم",
    "التأهيل": "مؤهل للقيادة",
}
VEHICLE_SMART_DEFAULTS = {
    "نوع الترخيص": "خصوصي",
    "التأمين": "ساري",
    "ملكية المركبة": "السائق هو المالك",
}

def load_permanent_dept_staff() -> dict:
    dept_id = str(st.session_state.get("active_dept_id") or "ardah").strip() or "ardah"
    cache_key = f"_perm_dept_staff_{dept_id}"
    if cache_key not in st.session_state:
        disk_data = {}
        staff_path = get_dept_staff_path(dept_id)
        if staff_path.exists():
            try:
                disk_data = json.loads(staff_path.read_text(encoding="utf-8"))
            except Exception:
                disk_data = {}
        if not isinstance(disk_data, dict):
            disk_data = {}
        seeded = {**default_dept_staff_for(dept_id), **disk_data}
        if not str(seeded.get("manager_title") or "").strip():
            seeded["manager_title"] = default_dept_staff_for(dept_id)["manager_title"]
        officer_title = str(seeded.get("officer_report_title") or "").strip()
        if (not officer_title) or officer_title in {"مباشر الحوادث", "مباشر الحادث"}:
            seeded["officer_report_title"] = "ضابط الخفر"
        supervisor_title = str(seeded.get("supervisor_report_title") or "").strip()
        if (not supervisor_title) or supervisor_title in {"مشرف الحوادث", "رئيس وحدة الحوادث"}:
            seeded["supervisor_report_title"] = "رئيس الحوادث"
        seeded["manager_report_title"] = _clean_manager_report_title(
            seeded.get("manager_report_title"),
            seeded.get("manager_title"),
        )
        for show_key in ("show_mubasher", "show_mushrif", "show_mudir"):
            if show_key not in seeded:
                seeded[show_key] = True
            else:
                seeded[show_key] = bool(seeded.get(show_key))
        st.session_state[cache_key] = seeded
        st.session_state["_perm_dept_staff"] = seeded
    else:
        st.session_state["_perm_dept_staff"] = st.session_state[cache_key]
    return st.session_state["_perm_dept_staff"]

def save_permanent_dept_staff(data: dict) -> bool:
    dept_id = str(st.session_state.get("active_dept_id") or "ardah").strip() or "ardah"
    st.session_state["_perm_dept_staff"] = dict(data)
    st.session_state[f"_perm_dept_staff_{dept_id}"] = dict(data)
    try:
        staff_path = get_dept_staff_path(dept_id)
        staff_path.parent.mkdir(parents=True, exist_ok=True)
        staff_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return True
    except Exception as error:
        st.error(f"تعذر حفظ الإعدادات الثابتة على القرص: {error}")
        return False

def capture_sidebar_before_reset():
    """يحفظ آخر قيم القائمة قبل مسح الجلسة حتى لا تضيع مع حادث جديد أو مسح الحقول."""
    if not any(widget_key in st.session_state for _storage_key, widget_key in SIDEBAR_FIELD_MAP):
        return
    data = load_permanent_dept_staff()
    for storage_key, widget_key in SIDEBAR_FIELD_MAP:
        if widget_key in st.session_state:
            data[storage_key] = str(st.session_state.get(widget_key) or "")
    for show_key in SIGNER_SHOW_KEYS:
        if show_key in st.session_state:
            data[show_key] = bool(st.session_state.get(show_key))
    save_permanent_dept_staff(data)

def _mirror_dept_staff_local_storage(data: dict):
    payload = json.dumps(data, ensure_ascii=False)
    storage_key = get_dept_staff_storage_key()
    components.html(
        "<script>(function(){try{var w=window.parent;if(w&&w.localStorage){w.localStorage.setItem(%s,%s);}}catch(e){}})();</script>"
        % (json.dumps(storage_key), json.dumps(payload)),
        height=0,
        width=0,
    )

def _clean_saved_officers(presets) -> list:
    cleaned = []
    seen = set()
    for item in presets or []:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        if not name:
            continue
        rank = str(item.get("rank") or "").strip()
        if rank not in RANKS_LIST:
            rank = ""
        label = f"{rank} / {name}" if rank else name
        if label in seen:
            continue
        seen.add(label)
        cleaned.append({"name": name, "rank": rank, "label": label})
    return cleaned

def _ensure_role_rank(rank_key: str) -> str:
    default_rank = ROLE_RANK_DEFAULTS[rank_key]
    current = st.session_state.get(rank_key)
    if current is None or str(current).strip() not in RANKS_LIST:
        st.session_state[rank_key] = default_rank
    return default_rank

def _clean_report_title(value, default: str) -> str:
    text = str(value or "").strip()
    text = text.rstrip("/").strip()
    return text or default


def _clean_manager_report_title(value, manager_title=None) -> str:
    """مسمى مدير القسم داخل البطاقة، بلا شرطة مائلة زائدة في الافتراضي."""
    fallback = str(manager_title or "").replace("/", " ")
    fallback = re.sub(r"\s+", " ", fallback).strip() or "مدير القسم"
    text = str(value or "").strip()
    if not text:
        text = fallback
    text = text.replace("/", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text or "مدير القسم"




def render_signatory_card(
    card_key: str,
    title: str,
    name_key: str,
    rank_key: str,
    presets,
    on_commit,
    report_title_key: str | None = None,
    report_title_default: str = "",
    show_key: str | None = None,
):
    """بطاقة صفة واحدة: قائمة اسم محفوظة، والكتابة اليدوية تظهر عند طلبها فقط."""
    default_rank = _ensure_role_rank(rank_key)
    if name_key not in st.session_state or st.session_state.get(name_key) is None:
        st.session_state[name_key] = ""
    if show_key and show_key not in st.session_state:
        st.session_state[show_key] = True
    if report_title_key:
        current_title = _clean_report_title(
            st.session_state.get(report_title_key),
            report_title_default,
        )
        if str(st.session_state.get(report_title_key) or "") != current_title:
            st.session_state[report_title_key] = current_title
    saved = _clean_saved_officers(presets)
    options = [item["label"] for item in saved] + [MANUAL_OFFICER_OPTION]
    pick_key = f"{name_key}_source"
    current_name = str(st.session_state.get(name_key) or "").strip()
    current_rank = str(st.session_state.get(rank_key) or "").strip()
    if pick_key not in st.session_state or st.session_state.get(pick_key) not in options:
        match = ""
        for item in saved:
            if item["name"] != current_name:
                continue
            match = item["label"]
            if item["rank"] == current_rank:
                break
        st.session_state[pick_key] = match or MANUAL_OFFICER_OPTION

    def _on_pick():
        picked = st.session_state.get(pick_key)
        for item in saved:
            if item["label"] != picked:
                continue
            st.session_state[name_key] = item["name"]
            st.session_state[rank_key] = item["rank"] if item["rank"] in RANKS_LIST else default_rank
            break
        on_commit()

    with st.container(key=card_key):
        if show_key:
            if show_key in st.session_state:
                st.checkbox("إظهار في التقرير", key=show_key)
            else:
                st.checkbox("إظهار في التقرير", value=True, key=show_key)
        st.markdown(
            f'<div class="officer-role-card"><div class="officer-role-title">{html.escape(title)}</div></div>',
            unsafe_allow_html=True,
        )
        picked_label = st.selectbox("الاسم", options=options, key=pick_key, on_change=_on_pick)
        if picked_label != MANUAL_OFFICER_OPTION:
            for item in saved:
                if item["label"] == picked_label and st.session_state.get(name_key) != item["name"]:
                    st.session_state[name_key] = item["name"]
                    break
        else:
            st.text_input(
                "كتابة الاسم",
                key=name_key,
                on_change=on_commit,
                placeholder="اكتب الاسم المعتمد",
            )
        if report_title_key:
            st.text_input(
                "المسمى في التقرير",
                key=report_title_key,
                on_change=on_commit,
            )
        st.selectbox("الرتبة", options=list(RANKS_LIST), key=rank_key, on_change=on_commit)

def render_persistent_sidebar_settings():
    """إعدادات القسم والمنسوبين: ملف محلي + localStorage، ولا يمسحها حادث جديد."""
    data = load_permanent_dept_staff()
    force = bool(st.session_state.pop("_restore_perm_sidebar", False))
    staff_path = get_dept_staff_path()
    file_exists = staff_path.exists()
    seed_flag = f"_perm_sidebar_seeded_{st.session_state.get('active_dept_id') or 'ardah'}"
    if force and file_exists:
        for storage_key, widget_key in SIDEBAR_FIELD_MAP:
            st.session_state[widget_key] = str(data.get(storage_key, "") or "")
        for show_key in SIGNER_SHOW_KEYS:
            st.session_state[show_key] = bool(data.get(show_key, True))
        st.session_state[seed_flag] = True
        st.session_state["_perm_sidebar_seeded"] = True
    elif not st.session_state.get(seed_flag):
        for storage_key, widget_key in SIDEBAR_FIELD_MAP:
            stored = str(data.get(storage_key, "") or "")
            current = str(st.session_state.get(widget_key) or "").strip()
            if file_exists or not current:
                st.session_state[widget_key] = stored
        for show_key in SIGNER_SHOW_KEYS:
            if show_key not in st.session_state:
                st.session_state[show_key] = bool(data.get(show_key, True))
        st.session_state[seed_flag] = True
        st.session_state["_perm_sidebar_seeded"] = True
    def _commit_sidebar_settings():
        current = load_permanent_dept_staff()
        for storage_key, widget_key in SIDEBAR_FIELD_MAP:
            current[storage_key] = str(st.session_state.get(widget_key, "") or "")
        for show_key in SIGNER_SHOW_KEYS:
            current[show_key] = bool(st.session_state.get(show_key, True))
        presets = [item for item in list(current.get("saved_officers") or []) if isinstance(item, dict)]
        for name_field, rank_field in (
            ("officer_name", "officer_rank"),
            ("supervisor_name", "supervisor_rank"),
            ("director_name", "director_rank"),
        ):
            name = str(current.get(name_field) or "").strip()
            rank = str(current.get(rank_field) or "").strip()
            if name and not any(item.get("name") == name and item.get("rank") == rank for item in presets):
                presets.append({"name": name, "rank": rank})
        current["saved_officers"] = presets
        if save_permanent_dept_staff(current):
            _mirror_dept_staff_local_storage(current)
            try:
                from database import get_settings, save_settings

                saved = get_settings()
                saved["investigator_name"] = str(current.get("officer_name") or "")
                saved["investigator_rank"] = str(current.get("officer_rank") or saved.get("investigator_rank") or "")
                saved["unit_head_name"] = str(current.get("supervisor_name") or "")
                saved["unit_head_rank"] = str(current.get("supervisor_rank") or saved.get("unit_head_rank") or "")
                saved["director_name"] = str(current.get("director_name") or "")
                saved["director_rank"] = str(current.get("director_rank") or saved.get("director_rank") or "")
                save_settings(saved)
            except Exception:
                pass
            st.toast("تم حفظ الإعدادات الثابتة", icon="💾")
            st.session_state["_sidebar_save_ok"] = True

    def _noop_commit():
        return None

    manager_title_default = str(
        data.get("manager_title")
        or default_dept_staff_for().get("manager_title")
        or "مدير القسم / الشعبة"
    )
    if "manager_title" not in st.session_state or not str(st.session_state.get("manager_title") or "").strip():
        st.session_state["manager_title"] = manager_title_default

    with st.container(key="glow-dept"):
        st.header("⚙️ الإعدادات الثابتة للقسم")
        dept_region = st.text_input("إدارة مرور منطقة", key="p1_dept_region")
        dept_branch = st.text_input("القسم / الشعبة", key="p1_dept_branch")
    with st.container(key="glow-officers"):
        st.subheader("👮‍♂️ بيانات معدي التقرير المعتمدين")
        presets = data.get("saved_officers") or []
        for rank_key in ROLE_RANK_DEFAULTS:
            _ensure_role_rank(rank_key)
        if "officer_report_title" not in st.session_state or not str(st.session_state.get("officer_report_title") or "").strip():
            st.session_state["officer_report_title"] = str(
                data.get("officer_report_title") or "ضابط الخفر"
            ).strip() or "ضابط الخفر"
        if str(st.session_state.get("officer_report_title") or "").strip() in {"مباشر الحوادث", "مباشر الحادث"}:
            st.session_state["officer_report_title"] = "ضابط الخفر"
        if "supervisor_report_title" not in st.session_state or not str(st.session_state.get("supervisor_report_title") or "").strip():
            st.session_state["supervisor_report_title"] = str(
                data.get("supervisor_report_title") or "رئيس الحوادث"
            ).strip() or "رئيس الحوادث"
        if str(st.session_state.get("supervisor_report_title") or "").strip() in {"مشرف الحوادث", "رئيس وحدة الحوادث"}:
            st.session_state["supervisor_report_title"] = "رئيس الحوادث"
        current_manager_title = str(st.session_state.get("manager_report_title") or "").strip()
        if current_manager_title in {"", "مدير شعبة المرور", "مدير القسم / الشعبة"}:
            current_manager_title = "مدير القسم"
            st.session_state["manager_report_title"] = current_manager_title
        if (not current_manager_title) or ("/" in current_manager_title):
            manager_title_inside = _clean_manager_report_title(
                current_manager_title or data.get("manager_report_title"),
                st.session_state.get("manager_title") or data.get("manager_title"),
            )
            st.session_state["manager_report_title"] = manager_title_inside
        else:
            manager_title_inside = current_manager_title
        for show_key in SIGNER_SHOW_KEYS:
            if show_key not in st.session_state:
                st.session_state[show_key] = bool(data.get(show_key, True))
        render_signatory_card(
            "officer_role_mubasher",
            "1️⃣ ضابط الخفر",
            "officer_1_name",
            "officer_1_rank",
            presets,
            _noop_commit,
            report_title_key="officer_report_title",
            report_title_default="ضابط الخفر",
            show_key="show_mubasher",
        )
        render_signatory_card(
            "officer_role_supervisor",
            "2️⃣ رئيس الحوادث",
            "officer_2_name",
            "officer_2_rank",
            presets,
            _noop_commit,
            report_title_key="supervisor_report_title",
            report_title_default="رئيس الحوادث",
            show_key="show_mushrif",
        )
        render_signatory_card(
            "officer_role_manager",
            "3️⃣ مدير القسم",
            "manager_name",
            "manager_rank",
            presets,
            _noop_commit,
            report_title_key="manager_report_title",
            report_title_default=manager_title_inside,
            show_key="show_mudir",
        )
        officer_1_name = str(st.session_state.get("officer_1_name") or "")
        officer_1_rank = str(st.session_state.get("officer_1_rank") or "")
        officer_2_name = str(st.session_state.get("officer_2_name") or "")
        officer_2_rank = str(st.session_state.get("officer_2_rank") or "")
        manager_name = str(st.session_state.get("manager_name") or "")
        manager_rank = str(st.session_state.get("manager_rank") or "")
    if st.button("💾 حفظ الإعدادات الثابتة", key="_sidebar_save_perm_settings", use_container_width=True):
        _commit_sidebar_settings()
    if st.session_state.pop("_sidebar_save_ok", False):
        st.success("تم حفظ إعدادات القسم والمنسوبين بنجاح.")
    return (
        dept_region,
        dept_branch,
        officer_1_name,
        officer_1_rank,
        officer_2_name,
        officer_2_rank,
        manager_name,
        manager_rank,
    )

def fill_smart_table_defaults(df, defaults_map: dict):
    """استبدال القيم الفارغة أو None بالخيار الافتراضي القياسي لكل عمود."""
    if df is None or df.empty:
        return df
    df_clean = df.copy()
    for col_name, default_val in defaults_map.items():
        if col_name not in df_clean.columns:
            df_clean[col_name] = default_val
        else:
            df_clean[col_name] = df_clean[col_name].apply(
                lambda v: default_val if (v is None or str(v).strip() == "" or str(v).strip().lower() in ("none", "nan")) else v
            )
    return df_clean



def _ensure_selected_article_parties(selected_ids=None) -> dict:
    """خريطة طرف لكل مادة مختارة: p1 / p2 / both."""
    ids = list(selected_ids if selected_ids is not None else (st.session_state.get("selected_articles") or []))
    raw = st.session_state.get("selected_article_parties")
    if not isinstance(raw, dict):
        raw = {}
    cleaned = {}
    for aid in ids:
        val = str(raw.get(aid) or "both").strip().lower()
        if val not in {"p1", "p2", "both"}:
            val = "both"
        cleaned[aid] = val
    st.session_state.selected_article_parties = cleaned
    return cleaned




def _normalize_liability_seen_key(text: str) -> str:
    """تطبيع نص بند لتحديد المسؤولية لمقارنة التكرار (strip + توحيد المسافات)."""
    return re.sub(r"\s+", " ", str(text or "").strip())


def _liability_fingerprint(text: str) -> str:
    """بصمة تكرار: النص الكامل أو (الإسناد + متن النص الرسمي)."""
    ln = _normalize_liability_seen_key(text)
    if not ln:
        return ""
    m = re.match(r"^(.*?)،\s*والتي تنص على:\s*\(\s*(.*?)\s*\)\.?\s*$", ln, flags=re.S)
    if m:
        cite = _normalize_liability_seen_key(m.group(1))
        body = _normalize_liability_seen_key(m.group(2))
        return f"{cite}||{body}"
    return ln


def _dedupe_liability_lines(lines, *, article_ids=None) -> list[str]:
    """امنع تكرار البنود عبر تتبع المعرفات والنصوص المطبوعة بعد التطبيع."""
    out: list[str] = []
    seen: set[str] = set()
    aliases = globals().get("_TRAFFIC_ARTICLE_ID_ALIASES") or {}
    for raw_id in list(article_ids or []):
        aid = str(aliases.get(str(raw_id or "").strip(), str(raw_id or "").strip()) or "").strip()
        if aid:
            seen.add(f"id:{aid}")
            seen.add(f"id:{raw_id}")
    for raw in list(lines or []):
        ln = str(raw or "").strip()
        if not ln or "|" in ln:
            continue
        fp = _liability_fingerprint(ln)
        if not fp or fp in seen:
            continue
        seen.add(fp)
        norm = _normalize_liability_seen_key(ln)
        if norm:
            seen.add(norm)
        out.append(ln)
    return out


def sync_party_conviction_lines_from_selection(selected_ids=None) -> None:
    """اربط المواد المختارة مباشرة بأسباب تحديد المسؤولية حسب طرف كل مادة."""
    raw_ids = list(selected_ids if selected_ids is not None else (st.session_state.get("selected_articles") or []))
    try:
        ids = list(expand_article_ids(raw_ids))
    except Exception:
        ids = list(raw_ids)
    # حافظ على طرف المادة القديمة المدمجة لأبنائها
    base_parties = _ensure_selected_article_parties(raw_ids)
    parties = dict(base_parties)
    expand_map = globals().get("LEGACY_COMBINED_ARTICLE_EXPAND") or {}
    for raw, group in expand_map.items():
        if raw in base_parties:
            for gid in group:
                parties.setdefault(gid, base_parties.get(raw, "both"))
    parties = {k: v for k, v in parties.items() if k in set(ids) or k in set(raw_ids)}
    art_map = globals().get("TRAFFIC_LAW_BY_ID") or {}
    aliases = globals().get("_TRAFFIC_ARTICLE_ID_ALIASES") or {}

    def _lines_for(side: str) -> list[str]:
        out = []
        seen_ids: set[str] = set()
        seen_text: set[str] = set()
        for raw in ids:
            aid = aliases.get(raw, raw)
            if not aid or aid in seen_ids:
                continue
            seen_ids.add(aid)
            side_code = parties.get(raw) or parties.get(aid) or "both"
            if side == "p1" and side_code not in {"p1", "both"}:
                continue
            if side == "p2" and side_code not in {"p2", "both"}:
                continue
            art = art_map.get(aid) if isinstance(art_map, dict) else None
            if not isinstance(art, dict):
                continue
            if aid in ANIMAL_ARTICLE_IDS and not _session_accident_is_stray_animal():
                continue
            line = _literal_statute_line_for_article(art)
            if not line:
                continue
            try:
                parts = list(split_pipe_conviction_text(line))
            except Exception:
                parts = [line]
            for part in parts:
                part = str(part or "").strip()
                if not part or "|" in part:
                    continue
                fp = _liability_fingerprint(part)
                if not fp or fp in seen_text:
                    continue
                seen_text.add(fp)
                seen_text.add(_normalize_liability_seen_key(part))
                out.append(part)
        return out

    # لا تستبدل نصاً يدوياً بالكامل إن وُجدت أسطر غير نظامية؛ احرص على بنود المواد المختارة
    # saved_articles_p1 / saved_articles_p2 = قوائم بنود أسباب كل طرف بعد إزالة التكرار
    for field_id, side in (("p1_reasons", "p1"), ("p2_reasons", "p2")):
        wanted = _lines_for(side)
        try:
            current = _read_tab3_saved_text(field_id)
        except Exception:
            current = str(st.session_state.get(field_id) or "")
        current_lines = [ln.strip() for ln in str(current or "").splitlines() if ln.strip()]
        # أزل بنود تحديد المسؤولية القديمة المعروفة لأي مادة ثم أعد المطلوب لهذا الطرف
        known = set()
        known_fp = set()
        for raw in list(art_map.keys()) if isinstance(art_map, dict) else []:
            art = art_map.get(raw)
            if isinstance(art, dict):
                ln = _literal_statute_line_for_article(art)
                if ln:
                    known.add(ln)
                    known.add(_normalize_liability_seen_key(ln))
                    known_fp.add(_liability_fingerprint(ln))
                    try:
                        for part in split_pipe_conviction_text(ln):
                            known.add(part)
                            known.add(_normalize_liability_seen_key(part))
                            known_fp.add(_liability_fingerprint(part))
                    except Exception:
                        pass
        kept_manual = []
        for ln in current_lines:
            n = _normalize_liability_seen_key(ln)
            fp = _liability_fingerprint(ln)
            if ln in known or n in known or (fp and fp in known_fp):
                continue
            kept_manual.append(ln)
        merged = _dedupe_liability_lines(list(kept_manual) + list(wanted), article_ids=ids)
        # خزّن أيضاً كقائمة مواد محفوظة لكل طرف لمنع التكرار لاحقاً
        st.session_state[f"saved_articles_{side}"] = list(merged)
        joined = "\n".join(merged)
        if joined != str(current or "").strip():
            try:
                manual = _tab3_text_is_manual(field_id)
            except Exception:
                manual = False
            try:
                _write_tab3_saved_text(field_id, joined, mark_manual=manual)
            except Exception:
                st.session_state[field_id] = joined
    st.session_state.pop("liability_html", None)
    st.session_state.pop(SAVED_OPINION_TEXT, None)


def render_traffic_law_engine_ui():
    """واجهة محرك المواد: أقسام أفقية + اختيار تراكمي + طرف + إزالة."""
    st.subheader("📚 محرك المواد النظامية وفروعها")

    if not isinstance(st.session_state.get("selected_articles"), list):
        stored = list(get_form_value("selected_articles") or [])
    else:
        stored = list(st.session_state.get("selected_articles") or [])
    migrated = []
    for article_id in stored:
        article_id = _TRAFFIC_ARTICLE_ID_ALIASES.get(article_id, article_id)
        if article_id in TRAFFIC_LAW_BY_ID and article_id not in migrated:
            migrated.append(article_id)
    st.session_state.selected_articles = migrated
    _ensure_selected_article_parties(migrated)

    section_labels = [row["label"] for row in LAW_UI_SECTIONS]
    label_to_id = {row["label"]: row["id"] for row in LAW_UI_SECTIONS}
    if "law_ui_section_label" not in st.session_state:
        st.session_state.law_ui_section_label = section_labels[0]
    if st.session_state.law_ui_section_label not in label_to_id:
        st.session_state.law_ui_section_label = section_labels[0]

    chosen_label = st.radio(
        "أقسام المواد النظامية",
        options=section_labels,
        horizontal=True,
        key="law_ui_section_label",
        label_visibility="collapsed",
    )
    section_id = label_to_id.get(chosen_label, "search")

    search_q = ""
    if section_id == "search":
        search_q = st.text_input(
            "ابحث في المواد والجداول (تقاطع، فرعي، قف، دوار، إشارة…)",
            key="law_ui_search_query",
            placeholder="مثال: أفضلية / قف / جدول 4 / فرعي",
        )
    else:
        search_q = st.text_input(
            "تصفية داخل القسم الحالي",
            key=f"law_ui_filter_{section_id}",
            placeholder="اكتب للتصفية داخل هذا القسم",
        )

    section_articles = articles_for_ui_section(section_id, query=search_q)
    section_ids = [a["id"] for a in section_articles if a.get("id") in TRAFFIC_LAW_BY_ID]
    widget_key = f"law_section_multiselect_{section_id}"

    # مزامنة قيمة ويدجت القسم مع الاختيار التراكمي دون فقدان الأقسام الأخرى
    desired_widget = [aid for aid in st.session_state.selected_articles if aid in section_ids]
    if widget_key not in st.session_state:
        st.session_state[widget_key] = desired_widget
    else:
        # حدّث إن تغيّر المصدر التراكمي (إزالة من الأسفل مثلاً)
        cur_widget = list(st.session_state.get(widget_key) or [])
        if set(cur_widget) != set(desired_widget) and st.session_state.get("_law_force_section_sync") == section_id:
            st.session_state[widget_key] = desired_widget
            st.session_state.pop("_law_force_section_sync", None)
        elif any(x not in section_ids for x in cur_widget):
            st.session_state[widget_key] = [x for x in cur_widget if x in section_ids]

    picked = st.multiselect(
        f"مواد القسم: {chosen_label}",
        options=section_ids,
        format_func=lambda article_id: TRAFFIC_LAW_BY_ID.get(article_id, {}).get("label", article_id),
        key=widget_key,
        placeholder="اختر مادة نظامية",
        wrap=True,
    )

    master = list(st.session_state.get("selected_articles") or [])
    section_set = set(section_ids)
    picked_set = set(picked)
    master = [aid for aid in master if aid not in section_set or aid in picked_set]
    for aid in picked:
        if aid not in master:
            master.append(aid)
    st.session_state.selected_articles = master
    parties = _ensure_selected_article_parties(master)

    st.markdown("### ✅ المواد النظامية المختارة على الحادث")
    if not master:
        st.caption("لا توجد مواد مختارة بعد. اختر من القسم أعلاه؛ الاختيار تراكمي بين الأقسام.")
    else:
        for aid in master:
            art = TRAFFIC_LAW_BY_ID.get(aid) or {}
            full_line = _literal_statute_line_for_article(art) if isinstance(art, dict) else ""
            if not full_line:
                full_line = str(art.get("compactConviction") or art.get("label") or aid)
            c_txt, c_party, c_del = st.columns([6.2, 2.3, 0.8])
            with c_txt:
                st.markdown(f"**{art.get('label') or aid}**")
                st.caption(full_line)
            with c_party:
                if _session_liability_case_kind() == "single":
                    party_opts = ["الطرف الأول"]
                    inv = {"p1": "الطرف الأول", "p2": "الطرف الأول", "both": "الطرف الأول"}
                    cur = "الطرف الأول"
                    parties[aid] = "p1"
                    if st.session_state.get(f"law_party_select_{aid}") not in party_opts:
                        st.session_state[f"law_party_select_{aid}"] = "الطرف الأول"
                else:
                    party_opts = ["الطرف الأول", "الطرف الثاني", "مشترك"]
                    inv = {"p1": "الطرف الأول", "p2": "الطرف الثاني", "both": "مشترك"}
                    cur = inv.get(parties.get(aid, "both"), "مشترك")
                new_label = st.selectbox(
                    "الطرف",
                    options=party_opts,
                    index=party_opts.index(cur) if cur in party_opts else 0,
                    key=f"law_party_select_{aid}",
                    label_visibility="collapsed",
                )
                parties[aid] = {"الطرف الأول": "p1", "الطرف الثاني": "p2", "مشترك": "both"}.get(new_label, "p1")
            with c_del:
                if st.button("✖", key=f"law_remove_{aid}", help="إزالة المادة", use_container_width=True):
                    st.session_state.selected_articles = [x for x in master if x != aid]
                    st.session_state.selected_article_parties = {
                        k: v for k, v in parties.items() if k != aid
                    }
                    st.session_state["_law_force_section_sync"] = section_id
                    # نظّف ويدجت القسم الحالي
                    if widget_key in st.session_state:
                        st.session_state[widget_key] = [
                            x for x in list(st.session_state.get(widget_key) or []) if x != aid
                        ]
                    st.rerun()
        st.session_state.selected_article_parties = parties

    selected_law_ids = list(st.session_state.get("selected_articles") or [])
    sync_liability_reasons_to_selected_articles(selected_law_ids)
    try:
        sync_party_conviction_lines_from_selection(selected_law_ids)
    except Exception:
        pass
    render_legal_articles_inserter(
        [TRAFFIC_LAW_BY_ID[article_id] for article_id in selected_law_ids if article_id in TRAFFIC_LAW_BY_ID],
        p1_reasons_key="p1_reasons",
        p2_reasons_key="p2_reasons",
    )
    return selected_law_ids


def render_legal_articles_inserter(selected_articles: list, p1_reasons_key: str = "p1_reasons", p2_reasons_key: str = "p2_reasons"):
    """إدراج النص النظامي الحرفي للمواد المختارة في أسباب الطرف الأول أو الثاني."""
    if not selected_articles:
        return

    def _normalize_article_obj(item):
        if isinstance(item, dict):
            return item
        # تسامح مع تمرير id أو code بالخطأ
        art_map = globals().get("TRAFFIC_LAW_BY_ID") or {}
        key = str(item or "").strip()
        if key in art_map:
            return art_map[key]
        for art in art_map.values():
            if isinstance(art, dict) and str(art.get("code") or "").strip() == key:
                return art
            if isinstance(art, dict) and str(art.get("id") or "").strip() == key:
                return art
        return None

    def _append_articles(target_key: str):
        if target_key in TAB3_LOCKED_TEXT_BY_ID:
            existing = _read_tab3_saved_text(target_key)
        else:
            existing = str(st.session_state.get(target_key, "") or "").strip()
        existing_lines = [ln.strip() for ln in existing.splitlines() if ln.strip()]
        try:
            expanded = list(expand_article_ids(selected_articles))
        except Exception:
            expanded = list(selected_articles or [])
        seen_ids: set[str] = set()
        for raw in expanded:
            art = _normalize_article_obj(raw)
            if not isinstance(art, dict):
                continue
            aid = str(art.get("id") or "").strip()
            if aid and aid in seen_ids:
                continue
            if aid:
                seen_ids.add(aid)
            line = _literal_statute_line_for_article(art)
            if not line:
                continue
            try:
                parts = list(split_pipe_conviction_text(line))
            except Exception:
                parts = [line]
            for part in parts:
                part = str(part or "").strip()
                if part and "|" not in part:
                    existing_lines.append(part)
        existing_lines = _dedupe_liability_lines(existing_lines, article_ids=list(seen_ids))
        joined = "\n".join(existing_lines)
        if target_key in TAB3_LOCKED_TEXT_BY_ID:
            _write_tab3_saved_text(target_key, joined, mark_manual=True)
            _bump_tab3_text_rev(target_key)
        else:
            st.session_state[target_key] = joined

    single_vehicle = _session_liability_case_kind() == "single"
    if single_vehicle:
        if st.button("➕ إدراج المواد المختارة في أسباب تحديد المسؤولية ونسبتها لقائد المركبة", key="btn_ins_art_p1", use_container_width=True):
            _append_articles(p1_reasons_key)
            try:
                apply_full_accident_narrative(force=True)
            except Exception:
                st.session_state["_pending_full_narrative_force"] = True
            st.rerun()
    else:
        ins_c1, ins_c2 = st.columns(2)
        with ins_c1:
            if st.button("➕ إدراج المواد المختارة في أسباب تحديد المسؤولية ونسبتها للطرف الأول", key="btn_ins_art_p1", use_container_width=True):
                _append_articles(p1_reasons_key)
                try:
                    apply_full_accident_narrative(force=True)
                except Exception:
                    st.session_state["_pending_full_narrative_force"] = True
                st.rerun()
        with ins_c2:
            if st.button("➕ إدراج المواد المختارة في أسباب تحديد المسؤولية ونسبتها للطرف الثاني", key="btn_ins_art_p2", use_container_width=True):
                _append_articles(p2_reasons_key)
                try:
                    apply_full_accident_narrative(force=True)
                except Exception:
                    st.session_state["_pending_full_narrative_force"] = True
                st.rerun()

SAVED_PROCEDURES_TEXT = "saved_procedures_text"
PROCEDURES_IS_MANUAL = "procedures_is_manual"
PROCEDURES_REV = "procedures_rev"
PROC_TA_VER = "proc_ta_ver"
PREV_SELECTED_PROCS = "prev_selected_procs"
# مفاتيح واجهة المستخدم المطلوبة لآلية القفل الثابتة
ACTIONS_FINAL_TEXT = "actions_final_text"
ACTIONS_TEXTAREA_WIDGET = "actions_textarea_widget"
ACTIONS_MANUAL_LOCKED = "actions_manual_locked"
PREV_ACTIONS_SELECTION = "_prev_actions_selection"
PROCEDURES_PERSIST_KEYS = (
    SAVED_PROCEDURES_TEXT,
    PROCEDURES_IS_MANUAL,
    PROCEDURES_REV,
    PROC_TA_VER,
    PREV_SELECTED_PROCS,
    ACTIONS_FINAL_TEXT,
    ACTIONS_MANUAL_LOCKED,
    PREV_ACTIONS_SELECTION,
)


def _ensure_procedures_defaults() -> None:
    st.session_state.setdefault(SAVED_PROCEDURES_TEXT, "")
    st.session_state.setdefault(PROCEDURES_IS_MANUAL, False)
    st.session_state.setdefault(PROCEDURES_REV, 0)
    st.session_state.setdefault(PROC_TA_VER, int(st.session_state.get(PROCEDURES_REV) or 0))
    st.session_state.setdefault(PREV_SELECTED_PROCS, [])
    st.session_state.setdefault(ACTIONS_FINAL_TEXT, "")
    st.session_state.setdefault(ACTIONS_MANUAL_LOCKED, False)
    st.session_state.setdefault(PREV_ACTIONS_SELECTION, [])
    # ترحيل النص القديم من actions_taken_editor إن وُجد
    if _is_blank_form_value(st.session_state.get(SAVED_PROCEDURES_TEXT)):
        legacy = st.session_state.get("actions_taken_editor")
        if not _is_blank_form_value(legacy):
            st.session_state[SAVED_PROCEDURES_TEXT] = str(legacy)
    # مواءمة الأسماء الجديدة ↔ القديمة
    if _is_blank_form_value(st.session_state.get(ACTIONS_FINAL_TEXT)) and not _is_blank_form_value(
        st.session_state.get(SAVED_PROCEDURES_TEXT)
    ):
        st.session_state[ACTIONS_FINAL_TEXT] = str(st.session_state.get(SAVED_PROCEDURES_TEXT) or "")
    elif not _is_blank_form_value(st.session_state.get(ACTIONS_FINAL_TEXT)) and _is_blank_form_value(
        st.session_state.get(SAVED_PROCEDURES_TEXT)
    ):
        st.session_state[SAVED_PROCEDURES_TEXT] = str(st.session_state.get(ACTIONS_FINAL_TEXT) or "")
    # قفل يدوي موحّد
    locked = bool(st.session_state.get(ACTIONS_MANUAL_LOCKED)) or bool(
        st.session_state.get(PROCEDURES_IS_MANUAL)
    )
    st.session_state[ACTIONS_MANUAL_LOCKED] = locked
    st.session_state[PROCEDURES_IS_MANUAL] = locked
    # بصمة الاختيارات
    if not isinstance(st.session_state.get(PREV_SELECTED_PROCS), list):
        st.session_state[PREV_SELECTED_PROCS] = []
    if not isinstance(st.session_state.get(PREV_ACTIONS_SELECTION), list):
        st.session_state[PREV_ACTIONS_SELECTION] = list(st.session_state.get(PREV_SELECTED_PROCS) or [])
    # لا نغيّر مفتاح الودجت — ثابت actions_textarea_widget
    try:
        ver = int(st.session_state.get(PROC_TA_VER) or 0)
    except (TypeError, ValueError):
        ver = 0
    try:
        rev = int(st.session_state.get(PROCEDURES_REV) or 0)
    except (TypeError, ValueError):
        rev = 0
    synced = max(ver, rev)
    st.session_state[PROC_TA_VER] = synced
    st.session_state[PROCEDURES_REV] = synced




def _bump_procedures_rev() -> None:
    """للتوافق فقط — لا يغيّر مفتاح الودجت الثابت."""
    try:
        new_ver = int(st.session_state.get(PROC_TA_VER) or st.session_state.get(PROCEDURES_REV) or 0) + 1
    except (TypeError, ValueError):
        new_ver = 1
    st.session_state[PROC_TA_VER] = new_ver
    st.session_state[PROCEDURES_REV] = new_ver


def _procedures_is_manual() -> bool:
    return bool(st.session_state.get(ACTIONS_MANUAL_LOCKED)) or bool(
        st.session_state.get(PROCEDURES_IS_MANUAL)
    )


def _dedupe_procedure_bodies(bodies) -> list:
    """أزل الأسطر المتطابقة قبل الترقيم مع الإبقاء على الترتيب."""
    out = []
    seen = set()
    for body in bodies or []:
        clean = str(body or "").strip()
        clean = re.sub(r"^\d+\s*[-–—.)]\s*", "", clean).strip()
        if not clean:
            continue
        key = re.sub(r"\s+", " ", clean)
        if key in seen:
            continue
        seen.add(key)
        out.append(clean)
    return out


def _build_procedures_text_from_selection(selected_keys=None) -> str:
    """ابنِ نص الإجراءات من المفاتيح المختارة مع إزالة التكرار قبل الترقيم."""
    if selected_keys is None:
        selected_keys = [
            key for key in (st.session_state.get("selected_actions_multi") or [])
            if "ACTIONS_SCENARIOS" in globals() and key in ACTIONS_SCENARIOS
        ]
    else:
        selected_keys = [
            key for key in selected_keys
            if "ACTIONS_SCENARIOS" in globals() and key in ACTIONS_SCENARIOS
        ]
    if not selected_keys:
        return ""
    try:
        deaths_count = int(st.session_state.get("p1_acc_deaths") or 0)
    except (TypeError, ValueError):
        deaths_count = 0
    bodies = []
    for key in selected_keys:
        if "action_scenario_text" in globals():
            text = action_scenario_text(key, deaths_count)
        else:
            text = ACTIONS_SCENARIOS[key]
            try:
                num = int(str(key).strip().split(".", 1)[0].strip())
            except (TypeError, ValueError):
                num = -1
            if 20 <= num <= 26 and deaths_count >= 2:
                text = (
                    str(text)
                    .replace("جثمان المتوفى", "جثامين المتوفين")
                    .replace("للمتوفى", "للمتوفين")
                    .replace("المتوفى", "المتوفين")
                )
        for part in str(text or "").splitlines():
            bodies.append(part)
    deduped = _dedupe_procedure_bodies(bodies)
    lines = []
    for idx, body in enumerate(deduped, start=1):
        lines.append(f"{idx}- {body}")
    return "\n".join(lines)


def _write_saved_procedures(
    text: str,
    *,
    mark_manual: bool | None = None,
    bump_rev: bool = False,
    sync_widget: bool = True,
) -> None:
    if (
        mark_manual is False
        and st.session_state.get("_persisted_actions_locked")
        and not st.session_state.get("_allow_actions_template_write")
    ):
        return
    cleaned = str(text or "")
    st.session_state[SAVED_PROCEDURES_TEXT] = cleaned
    st.session_state[ACTIONS_FINAL_TEXT] = cleaned
    # مرآة للتوافق مع المسارات القديمة
    st.session_state["actions_taken_editor"] = cleaned
    try:
        st.session_state["final_actions_html"] = build_final_actions_html(cleaned)
    except Exception:
        st.session_state["final_actions_html"] = ""
    if mark_manual is True:
        st.session_state[PROCEDURES_IS_MANUAL] = True
        st.session_state[ACTIONS_MANUAL_LOCKED] = True
    elif mark_manual is False:
        st.session_state[PROCEDURES_IS_MANUAL] = False
        st.session_state[ACTIONS_MANUAL_LOCKED] = False
    if sync_widget:
        # حدّث الودجت الثابت قبل الرسم فقط — لا تستخدم value= مع key=
        st.session_state[ACTIONS_TEXTAREA_WIDGET] = cleaned
    if bump_rev:
        _bump_procedures_rev()
    st.session_state["_persisted_actions_final_text"] = cleaned
    if mark_manual is True:
        st.session_state["_persisted_actions_locked"] = True
    elif mark_manual is False:
        st.session_state["_persisted_actions_locked"] = False
    try:
        deaths_count = int(st.session_state.get("p1_acc_deaths") or 0)
    except (TypeError, ValueError):
        deaths_count = 0
    st.session_state["_actions_plural_deaths_sig"] = deaths_count


def _sync_actions_widget_into_final(*, lock_if_changed: bool = False) -> str:
    """انسخ قيمة ودجت الإجراءات إلى النص المعتمد للتقرير (قبل A4 / عند مغادرة التبويب)."""
    _ensure_procedures_defaults()
    widget_val = st.session_state.get(ACTIONS_TEXTAREA_WIDGET)
    if widget_val is None:
        # ترحيل من مفتاح الودجت القديم المتغيّر إن وُجد
        for k, v in list(st.session_state.items()):
            if str(k).startswith("procedures_ta_") and not _is_blank_form_value(v):
                widget_val = v
                st.session_state[ACTIONS_TEXTAREA_WIDGET] = str(v)
                break
    if widget_val is None:
        return str(
            st.session_state.get(ACTIONS_FINAL_TEXT)
            or st.session_state.get(SAVED_PROCEDURES_TEXT)
            or ""
        )
    text = str(widget_val)
    prev = str(
        st.session_state.get(ACTIONS_FINAL_TEXT)
        or st.session_state.get(SAVED_PROCEDURES_TEXT)
        or ""
    )
    if text != prev:
        _write_saved_procedures(
            text,
            mark_manual=True if (lock_if_changed or _procedures_is_manual()) else None,
            bump_rev=False,
            sync_widget=False,
        )
    else:
        # ثبّت المرايا حتى لو تطابق النص
        st.session_state[ACTIONS_FINAL_TEXT] = text
        st.session_state[SAVED_PROCEDURES_TEXT] = text
        st.session_state["actions_taken_editor"] = text
        try:
            st.session_state["final_actions_html"] = build_final_actions_html(text)
        except Exception:
            pass
    return text


def _on_actions_textarea_change() -> None:
    """on_change: اعتماد الكتابة فوراً في النص النهائي مع تفعيل القفل اليدوي."""
    _write_saved_procedures(
        st.session_state.get(ACTIONS_TEXTAREA_WIDGET, ""),
        mark_manual=True,
        bump_rev=False,
        sync_widget=False,
    )
    try:
        sync_permanent_form_data(reason="procedures_onchange")
    except Exception:
        pass


def _on_actions_save_click() -> None:
    """on_click لزر حفظ النص — يعتمد الودجت ويقفل للطباعة."""
    _write_saved_procedures(
        st.session_state.get(ACTIONS_TEXTAREA_WIDGET, ""),
        mark_manual=True,
        bump_rev=False,
        sync_widget=False,
    )
    st.session_state["_actions_save_toast"] = True
    try:
        sync_permanent_form_data(reason="procedures_save")
    except Exception:
        pass


def _on_actions_restore_click() -> None:
    """on_click لاستعادة القالب التلقائي من البنود المختارة مع تصفير القفل."""
    st.session_state["_allow_actions_template_write"] = True
    restored = _build_procedures_text_from_selection()
    _write_saved_procedures(restored, mark_manual=False, bump_rev=False, sync_widget=True)
    st.session_state["_allow_actions_template_write"] = False
    st.session_state["_persisted_actions_locked"] = False
    sel = [
        key
        for key in (st.session_state.get("selected_actions_multi") or [])
        if "ACTIONS_SCENARIOS" in globals() and key in ACTIONS_SCENARIOS
    ]
    st.session_state[PREV_SELECTED_PROCS] = list(sel)
    st.session_state[PREV_ACTIONS_SELECTION] = list(sel)
    try:
        sync_permanent_form_data(reason="procedures_restore")
    except Exception:
        pass


def _write_actions_editor(cur_acts):
    """كتابة من مزامنة الإصابات/الوفيات — مع دمج ذكي إن is_manual."""
    if "ACTIONS_SCENARIOS" not in globals():
        st.session_state["_pending_actions_text"] = True
        return
    _ensure_procedures_defaults()
    new_keys = [
        key for key in (cur_acts or [])
        if key in ACTIONS_SCENARIOS
    ]
    prev_keys = list(
        st.session_state.get(PREV_ACTIONS_SELECTION)
        or st.session_state.get(PREV_SELECTED_PROCS)
        or []
    )
    if tuple(prev_keys) == tuple(new_keys):
        return
    if _procedures_is_manual():
        current = str(
            st.session_state.get(ACTIONS_FINAL_TEXT)
            or st.session_state.get(SAVED_PROCEDURES_TEXT)
            or ""
        )
        merged = _smart_merge_procedures_text(prev_keys, new_keys, current)
        if merged != current:
            _write_saved_procedures(merged, mark_manual=True, bump_rev=False, sync_widget=True)
    else:
        text = _build_procedures_text_from_selection(new_keys)
        _write_saved_procedures(text, mark_manual=False, bump_rev=False, sync_widget=True)
    st.session_state[PREV_SELECTED_PROCS] = list(new_keys)
    st.session_state[PREV_ACTIONS_SELECTION] = list(new_keys)

_VEHICLE_ORDINALS_AR = {
    1: "الأولى",
    2: "الثانية",
    3: "الثالثة",
    4: "الرابعة",
    5: "الخامسة",
    6: "السادسة",
    7: "السابعة",
    8: "الثامنة",
    9: "التاسعة",
    10: "العاشرة",
}

def _clean_title_fragment(value) -> str:
    if value is None:
        return ""
    try:
        missing = pd.isna(value)
        if bool(missing) and getattr(missing, "shape", None) is None:
            return ""
    except (TypeError, ValueError):
        pass
    text = str(value).strip()
    if text.lower() in ("none", "nan", "<na>"):
        return ""
    return text

def _party_row_for_index(parties, party_index: int):
    rows = list(parties or [])
    label = None
    try:
        label = _PARTY_LABELS.get(party_index)
    except Exception:
        label = None
    if not label:
        label = f"الطرف {party_index}" if party_index > 2 else ("الطرف الأول" if party_index == 1 else "الطرف الثاني")
    for row in rows:
        if not isinstance(row, dict):
            continue
        if _clean_title_fragment(row.get("الطرف")) == label:
            return row
    if 0 <= party_index - 1 < len(rows) and isinstance(rows[party_index - 1], dict):
        return rows[party_index - 1]
    return {}

def _driver_name_for_party_index(parties, party_index: int) -> str:
    row = _party_row_for_index(parties, party_index)
    role = _clean_title_fragment(row.get("المشاركة")) if row else ""
    if row and not _is_non_driver_role(role):
        name = _clean_title_fragment(row.get("الاسم"))
        if name:
            return name
    # احتياطي: السائق رقم n من قائمة السائقين فقط
    drivers = []
    for item in parties or []:
        if not isinstance(item, dict):
            continue
        if _is_non_driver_role(item.get("المشاركة")):
            continue
        drivers.append(item)
    if 0 <= party_index - 1 < len(drivers):
        return _clean_title_fragment(drivers[party_index - 1].get("الاسم"))
    return ""

def _vehicle_type_for_party_index(vehicles, party_index: int) -> str:
    rows = list(vehicles or [])
    want = _PARTY_LABELS.get(int(party_index) or 1, f"الطرف {party_index}") if "_PARTY_LABELS" in globals() else ""
    if want:
        for r in rows:
            if isinstance(r, dict) and _clean_title_fragment(r.get("الطرف")) == want:
                return _clean_title_fragment(r.get("نوع المركبة"))
    if 0 <= party_index - 1 < len(rows) and isinstance(rows[party_index - 1], dict):
        return _clean_title_fragment(rows[party_index - 1].get("نوع المركبة"))
    return ""

def build_driver_party_title(party_index: int, parties=None, vehicles=None) -> str:
    """صيغة صفة الطرف: قائد المركبة الأولى (النوع) / الاسم — بدون زوائد إن نقص الاسم أو النوع."""
    ordinal = _VEHICLE_ORDINALS_AR.get(int(party_index) or 1, str(party_index))
    parties = parties if parties is not None else (st.session_state.get("parties") or [])
    vehicles = vehicles if vehicles is not None else (st.session_state.get("vehicles") or [])
    party_row = _party_row_for_index(parties, int(party_index) or 1) or {}
    single_vehicle = _session_liability_case_kind(parties, vehicles) == "single"
    if _is_pedestrian_party(party_row):
        name = _clean_party_text(party_row.get("الاسم"))
        base = "الطرف الثاني — المشاة" if int(party_index or 1) != 1 else "المشاة"
        return f"{base} / {name}" if name else base
    if _is_fleeing_unknown_party(party_row):
        base = "قائد المركبة (مجهول / هارب)" if single_vehicle else f"قائد المركبة {ordinal} (مجهول / هارب)"
        name = _clean_party_text(party_row.get("الاسم")) or FLEEING_UNKNOWN_NAME
        return f"{base} / {name}"
    base = "قائد المركبة" if single_vehicle else f"قائد المركبة {ordinal}"
    name = _driver_name_for_party_index(parties, party_index)
    veh_type = _vehicle_type_for_party_index(vehicles, party_index)
    if name and veh_type:
        return f"{base} ({veh_type}) / {name}"
    if name:
        return f"{base} / {name}"
    return base

def _is_auto_managed_party_title(current: str, party_index: int) -> bool:
    text = _clean_title_fragment(current)
    ordinal = _VEHICLE_ORDINALS_AR.get(int(party_index) or 1, str(party_index))
    base = f"قائد المركبة {ordinal}"
    defaults = {
        1: {
            "",
            "قائد المركبة الأولى (الطرف الأول)",
            "قائد المركبة الأولى",
            DEFAULT_REPORT_STATE.get("p1_title_input", "قائد المركبة الأولى (الطرف الأول)"),
        },
        2: {
            "",
            "قائد المركبة الثانية (الطرف الثاني)",
            "قائد المركبة الثانية",
            DEFAULT_REPORT_STATE.get("p2_role_select", "قائد المركبة الثانية (الطرف الثاني)"),
        },
    }
    if text in defaults.get(party_index, {""}):
        return True
    last_auto = _clean_title_fragment(st.session_state.get(f"_last_auto_party_title_{party_index}"))
    if last_auto and text == last_auto:
        return True
    if text.startswith(base) or text.startswith("قائد المركبة"):
        return True
    return False

def refresh_party_role_titles(
    parties=None,
    vehicles=None,
    force: bool = False,
    update_widget_state: bool = True,
):
    """تحديث صفات الأطراف في الجلسة فور تعديل/اعتماد جداول الأطراف والمركبات.

    عند update_widget_state=False (معاينة/طباعة A4 بعد رسم الحقول): يُحسب قاموس المسميات فقط
    دون أي كتابة على مفاتيح الودجات مثل p1_title_input / p2_role_select / p2_custom_title.
    """
    parties = parties if parties is not None else (st.session_state.get("parties") or [])
    vehicles = vehicles if vehicles is not None else (st.session_state.get("vehicles") or [])
    titles = {}
    max_n = max(len(parties or []), len(vehicles or []), 2)
    for idx in range(1, min(max_n, 10) + 1):
        title = build_driver_party_title(idx, parties=parties, vehicles=vehicles)
        titles[idx] = title
        if update_widget_state:
            st.session_state[f"party_role_title_{idx}"] = title
            st.session_state[f"_last_auto_party_title_{idx}"] = title
    if not update_widget_state:
        # مسار القراءة فقط بعد رسم الودجات — لا تلمس session_state للودجات
        return titles
    t1 = titles.get(1) or build_driver_party_title(1, parties=parties, vehicles=vehicles)
    t2 = titles.get(2) or build_driver_party_title(2, parties=parties, vehicles=vehicles)
    cur1 = str(st.session_state.get("p1_title_input") or "")
    if force or _is_auto_managed_party_title(cur1, 1):
        st.session_state["p1_title_input"] = t1
    cur2_select = str(st.session_state.get("p2_role_select") or "")
    pedestrian = "عابر الطريق (المشاة)"
    bike = "قائد الدراجة النارية / الهوائية"
    custom = "تحديد صفة مخصصة"
    if cur2_select in (pedestrian, bike, custom):
        pass
    elif force or _is_auto_managed_party_title(cur2_select, 2):
        st.session_state["p2_role_select"] = t2
    if st.session_state.get("p2_role_select") == custom:
        cur_custom = str(st.session_state.get("p2_custom_title") or "")
        if force or _is_auto_managed_party_title(cur_custom, 2) or cur_custom in ("", "الطرف الثاني"):
            st.session_state["p2_custom_title"] = t2
    return titles

# رأي المسؤولية المحفوظ (A4) + ترحيل صياغة إعفاء 0% القديمة
SAVED_OPINION_TEXT = "saved_opinion_text"
_OLD_ZERO_RATIO_ART50_PHRASE = "لقاء استيفاء المادة (50)"
_OLD_ZERO_RATIO_OPINION_RE = re.compile(
    # (.*) جشعة مع تراجع حتى ") عن الحادث" لدعم صفة فيها أقواس مثل (سيدان)
    r"عدم مسؤولية\s*\((.*)\)\s*عن الحادث\s*\(نسبة المسؤولية\s*0%\s*\)،?\s*"
    r"ويُعفى قائد المركبة من المسؤولية لقاء استيفاء المادة\s*\(\s*50\s*\)\s*من نظام المرور\.?",
    re.UNICODE,
)




def _liability_party_first_line(ordinal, pct, party_info) -> str:
    if int(pct) > 0:
        party_first_line = (
            f"{ordinal}: تقع مسؤولية الحادث على {party_info} بنسبة ({pct}%)؛ "
            f"وذلك للمخالفات النظامية الآتية:"
        )
    else:
        party_first_line = (
            f"{ordinal}: لا تقع مسؤولية في الحادث على {party_info} (بنسبة 0%)، "
            f"وتُخلى مسؤوليته من الحادث لعدم ثبوت خطأ أو إهمال من جانبه."
        )
    return party_first_line


def _liability_zero_ratio_body(party_info) -> str:
    return (
        f"لا تقع مسؤولية في الحادث على {party_info} (بنسبة 0%)، "
        f"وتُخلى مسؤوليته من الحادث لعدم ثبوت خطأ أو إهمال من جانبه."
    )


def _migrate_old_zero_ratio_opinion_text(text: str) -> str:
    """رحّل صياغة الإعفاء القديمة (المادة 50) إلى صيغة لا تقع مسؤولية 0%."""
    raw = str(text or "")
    if not raw or _OLD_ZERO_RATIO_ART50_PHRASE not in raw:
        return raw
    updated = _OLD_ZERO_RATIO_OPINION_RE.sub(
        r"لا تقع مسؤولية في الحادث على \1 (بنسبة 0%)، وتُخلى مسؤوليته من الحادث لعدم ثبوت خطأ أو إهمال من جانبه.",
        raw,
    )
    updated = updated.replace(
        "ويُعفى قائد المركبة من المسؤولية لقاء استيفاء المادة (50) من نظام المرور.",
        "لا تقع مسؤولية في الحادث على قائد المركبة (بنسبة 0%)، وتُخلى مسؤوليته من الحادث لعدم ثبوت خطأ أو إهمال من جانبه.",
    )
    updated = updated.replace(
        "لقاء استيفاء المادة (50) من نظام المرور",
        "وتُخلى مسؤوليته من الحادث لعدم ثبوت خطأ أو إهمال من جانبه",
    )
    return updated


_OLD_LIABILITY_CONVICTED_HEADING_RE = re.compile(
    r"(?:<strong>)?(أولاً|ثانياً):(?:</strong>)?\s*"
    r"تقع مسؤولية الحادث على (.+?) بنسبة \((\d+)%\)؛ لمخالفته الأحكام النظامية الآتية:",
    re.UNICODE,
)
_PREV_LIABILITY_CONVICTED_HEADING_RE = re.compile(
    r"(?:<strong>)?(أولاً|ثانياً):(?:</strong>)?\s*"
    r"تحديد المسؤولية بنسبة \((\d+)%\) على (.+?)؛ "
    r"وذلك للمخالفات النظامية الآتية:",
    re.UNICODE,
)
_OLD_LIABILITY_INNOCENT_HEADING_RE = re.compile(
    r"(?:<strong>)?(أولاً|ثانياً):(?:</strong>)?\s*"
    r"يُعفى (.+?) من أي مسؤولية تجاه الحادث المروري\s*"
    r"استناداً إلى المادة \(60\) من نظام المرور والفقرة \(60/2\) من لائحته التنفيذية\.",
    re.UNICODE,
)
_PREV_LIABILITY_INNOCENT_HEADING_RE = re.compile(
    r"(?:<strong>)?(أولاً|ثانياً):(?:</strong>)?\s*"
    r"تحديد المسؤولية بنسبة \(0%\) على (.+?)، "
    r"وإخلاء مسؤوليته من الحادث لعدم ثبوت خطأ أو إهمال من جانبه\.",
    re.UNICODE,
)


def _migrate_liability_print_formulas(text: str) -> str:
    """رحّل ديباجة الرأي وأسطر الأطراف القديمة إلى الصيغ الحرفية المطبوعة."""
    raw = str(text or "")
    if not raw:
        return raw
    updated = _migrate_old_zero_ratio_opinion_text(raw)
    updated = updated.replace(
        "تتحدد المسؤولية على النحو الآتي:",
        "تتحدد مسؤولية الحادث على النحو الآتي:",
    )

    def _conv_repl(match):
        ordinal = match.group(1)
        party_info = html.unescape(match.group(2))
        pct = int(match.group(3) or 0)
        return html.escape(_liability_party_first_line(ordinal, pct, party_info)) if "<" in raw else (
            _liability_party_first_line(ordinal, pct, party_info)
        )

    def _inn_repl(match):
        ordinal = match.group(1)
        party_info = html.unescape(match.group(2))
        line = _liability_party_first_line(ordinal, 0, party_info)
        return html.escape(line) if "<" in raw else line

    def _prev_conv_repl(match):
        ordinal = match.group(1)
        pct = int(match.group(2) or 0)
        party_info = html.unescape(match.group(3))
        return html.escape(_liability_party_first_line(ordinal, pct, party_info)) if "<" in raw else (
            _liability_party_first_line(ordinal, pct, party_info)
        )

    def _prev_inn_repl(match):
        ordinal = match.group(1)
        party_info = html.unescape(match.group(2))
        line = _liability_party_first_line(ordinal, 0, party_info)
        return html.escape(line) if "<" in raw else line

    updated = _OLD_LIABILITY_CONVICTED_HEADING_RE.sub(_conv_repl, updated)
    updated = _PREV_LIABILITY_CONVICTED_HEADING_RE.sub(_prev_conv_repl, updated)
    updated = _OLD_LIABILITY_INNOCENT_HEADING_RE.sub(_inn_repl, updated)
    updated = _PREV_LIABILITY_INNOCENT_HEADING_RE.sub(_prev_inn_repl, updated)

    def _prev_zero_body_repl(match):
        party_info = html.unescape(match.group(1))
        body = _liability_zero_ratio_body(party_info)
        return html.escape(body) if "<" in raw else body

    updated = re.sub(
        r"تحديد المسؤولية بنسبة \(0%\) على (.+?)، "
        r"وإخلاء مسؤوليته من الحادث لعدم ثبوت خطأ أو إهمال من جانبه\.",
        _prev_zero_body_repl,
        updated,
    )
    # صيغة يُعفى بلا ترقيم أولاً/ثانياً
    def _bare_inn_repl(match):
        party_info = html.unescape(match.group(1))
        body = _liability_zero_ratio_body(party_info)
        return html.escape(body) if "<" in raw else body

    updated = re.sub(
        r"يُعفى (.+?) من أي مسؤولية تجاه الحادث المروري\s*"
        r"استناداً إلى المادة \(60\) من نظام المرور والفقرة \(60/2\) من لائحته التنفيذية\.",
        _bare_inn_repl,
        updated,
    )
    return updated


def _refresh_saved_opinion_text(html_out: str) -> str:
    """حدّث liability_html وsaved_opinion_text بعد ترحيل الصياغة القديمة."""
    migrated = _migrate_liability_print_formulas(html_out)
    st.session_state["liability_html"] = migrated
    st.session_state[SAVED_OPINION_TEXT] = migrated
    return migrated


def _migrate_saved_opinion_texts_in_session() -> None:
    """حدّث saved_opinion_text / liability_html القديمين في الجلسة والظل."""
    for key in (SAVED_OPINION_TEXT, "liability_html", "legal_opinion"):
        if key not in st.session_state:
            continue
        cur = st.session_state.get(key)
        if not isinstance(cur, str) or not cur:
            continue
        migrated = _migrate_liability_print_formulas(cur)
        if migrated != cur:
            st.session_state[key] = migrated
    # مزامنة المرآة
    opinion = st.session_state.get(SAVED_OPINION_TEXT) or st.session_state.get("liability_html")
    if isinstance(opinion, str) and opinion:
        st.session_state[SAVED_OPINION_TEXT] = opinion
        st.session_state["liability_html"] = opinion
    shadow = st.session_state.get("_PERMANENT_FORM_DATA_")
    if isinstance(shadow, dict):
        changed = False
        for key in (SAVED_OPINION_TEXT, "liability_html", "legal_opinion"):
            cur = shadow.get(key)
            if not isinstance(cur, str) or not cur:
                continue
            migrated = _migrate_liability_print_formulas(cur)
            if migrated != cur:
                shadow[key] = migrated
                changed = True
        if changed:
            st.session_state["_PERMANENT_FORM_DATA_"] = shadow


# خيارات الحقوق الخاصة والعامة (صفحة 3 / A4)
RIGHTS_BOTH_PUBLIC_PRIVATE = "قيام الحقين العام والخاص معاً (إصابات / وفاة / مخالفة جسيمة)"
RIGHTS_PUBLIC_LAPSE_PRIVATE_STANDS = "انقضاء الحق العام لوفاة المتسبب، وقيام الحق الخاص"
RIGHTS_PUBLIC_LAPSE_NO_PRIVATE = "انقضاء الحق العام لوفاة المتسبب، ولا يوجد حق خاص"
RIGHTS_CUSTOM_OPTION = "تحديد حقوق مخصصة"
RIGHTS_STATUS_OPTIONS = (
    "انقضاء الحق الخاص بالتنازل والصلح، ولا يوجد حق عام",
    "قيام الحق الخاص فقط بالتنازل والصلح",
    "قيام الحق الخاص فقط (مطالبة تأمينية / تقدير)",
    "قيام الحق الخاص فقط (إحالة للمحكمة المرورية)",
    RIGHTS_BOTH_PUBLIC_PRIVATE,
    "قيام الحق العام فقط (مع التنازل عن الحق الخاص)",
    "قيام حق مالي لجهة عامة / خاصة (تلفيات ممتلكات)",
    RIGHTS_PUBLIC_LAPSE_PRIVATE_STANDS,
    RIGHTS_PUBLIC_LAPSE_NO_PRIVATE,
    RIGHTS_CUSTOM_OPTION,
)
# لا تُستبدل تلقائياً بـ «قيام الحقين…» عند تغيّر الإصابات/الوفيات
RIGHTS_USER_LOCKED_OPTIONS = frozenset({
    RIGHTS_PUBLIC_LAPSE_PRIVATE_STANDS,
    RIGHTS_PUBLIC_LAPSE_NO_PRIVATE,
    RIGHTS_CUSTOM_OPTION,
})


def sync_cross_page_smart_links(
    injuries_count: int,
    deaths_count: int,
    veh1_type: str = "",
    veh2_type: str = "",
    p1_title_key: str = "p1_title_input",
    sketch_leg1_key: str = None,
    sketch_leg2_key: str = None,
):
    v1 = str(veh1_type or "").strip()
    v2 = str(veh2_type or "").strip()
    refresh_party_role_titles(force=False)
    if v1 and v1.lower() != "none":
        if sketch_leg1_key and st.session_state.get(sketch_leg1_key, "") in ("", "المركبة الأولى", "المركبة الأولى (الطرف الأول)"):
            st.session_state[sketch_leg1_key] = f"المركبة الأولى ({v1})"
    if v2 and v2.lower() != "none":
        if sketch_leg2_key and st.session_state.get(sketch_leg2_key, "") in ("", "المركبة الثانية", "المركبة الثانية (الطرف الثاني)"):
            st.session_state[sketch_leg2_key] = f"المركبة الثانية ({v2})"
    prev_sig = st.session_state.get("_last_casualty_sig", (0, 0))
    curr_sig = (int(injuries_count or 0), int(deaths_count or 0))
    if curr_sig != prev_sig:
        st.session_state["_last_casualty_sig"] = curr_sig
        deaths_n = curr_sig[1]
        injuries_n = curr_sig[0]
        # لا تُعد فرض «قيام الحقين…» إن اختار المستخدم انقضاء الحق العام لوفاة المتسبب أو حقوقاً مخصصة
        cur_rights = str(st.session_state.get("rights_sel") or st.session_state.get("_persisted_rights_status") or "")
        rights_locked = cur_rights in RIGHTS_USER_LOCKED_OPTIONS
        nature_held = bool(str(st.session_state.get("_persisted_accident_classification") or "").strip())
        rights_held = bool(str(st.session_state.get("_persisted_rights_status") or "").strip())
        actions_held = bool(st.session_state.get("_persisted_actions_locked")) or _procedures_is_manual()
        if deaths_n > 0:
            if not nature_held:
                st.session_state["acc_nature_sel"] = "حادث مروري جسيم (وفاة)"
            if not rights_locked and not rights_held:
                st.session_state["rights_sel"] = RIGHTS_BOTH_PUBLIC_PRIVATE
                st.session_state["rights_status"] = RIGHTS_BOTH_PUBLIC_PRIVATE
            if not actions_held:
                death_key = "5. حادث وفاة (إيداع الجثمان وتوقيف وإحالة للنيابة العامة)"
                cur_acts = list(st.session_state.get("selected_actions_multi", []))
                if death_key not in cur_acts:
                    cur_acts = [a for a in cur_acts if not str(a).startswith("1. صلح")] + [death_key]
                    st.session_state["selected_actions_multi"] = cur_acts
                _write_actions_editor(cur_acts)
        elif injuries_n > 0:
            if not nature_held:
                st.session_state["acc_nature_sel"] = "حادث مروري جسيم (إصابات)"
            if not rights_locked and not rights_held:
                st.session_state["rights_sel"] = RIGHTS_BOTH_PUBLIC_PRIVATE
                st.session_state["rights_status"] = RIGHTS_BOTH_PUBLIC_PRIVATE
            if not actions_held:
                inj_key = "4. حادث إصابات (إسعاف وطلب تقارير طبية)"
                cur_acts = list(st.session_state.get("selected_actions_multi", []))
                if inj_key not in cur_acts:
                    cur_acts = [a for a in cur_acts if not str(a).startswith("1. صلح")] + [inj_key]
                    st.session_state["selected_actions_multi"] = cur_acts
                _write_actions_editor(cur_acts)

def flush_pending_casualty_actions():
    if not st.session_state.pop("_pending_actions_text", False):
        return
    if "ACTIONS_SCENARIOS" not in globals():
        st.session_state["_pending_actions_text"] = True
        return
    cur_acts = list(st.session_state.get("selected_actions_multi") or [])
    _write_actions_editor(cur_acts)

def _blank_parties():
    return [
        {"الطرف": "الطرف الأول", "الاسم": "", "الهوية": "", "الجنسية": "", "الجوال": "", "العمر": "", "المشاركة": "", "الحالة": "", "التأهيل": ""},
        {"الطرف": "الطرف الثاني", "الاسم": "", "الهوية": "", "الجنسية": "", "الجوال": "", "العمر": "", "المشاركة": "", "الحالة": "", "التأهيل": ""},
    ]

def _blank_vehicles():
    return [
        {
            "الطرف": "الطرف الأول",
            "نوع المركبة": "",
            "رقم اللوحة": "",
            "الرقم التسلسلي": "",
            "الموديل": "",
            "نوع الترخيص": "",
            "التأمين": "",
            "وثيقة التأمين": "",
            "ملكية المركبة": "السائق هو المالك",
            "owner_name": "",
            "owner_id": "",
            "auth_status": "",
        },
        {
            "الطرف": "الطرف الثاني",
            "نوع المركبة": "",
            "رقم اللوحة": "",
            "الرقم التسلسلي": "",
            "الموديل": "",
            "نوع الترخيص": "",
            "التأمين": "",
            "وثيقة التأمين": "",
            "ملكية المركبة": "السائق هو المالك",
            "owner_name": "",
            "owner_id": "",
            "auth_status": "",
        },
    ]

def get_browser_cid() -> str:
    cid = str(st.session_state.get("browser_cid") or "").strip()
    if cid:
        return cid
    try:
        cid = str(st.query_params.get("cid") or "").strip()
    except Exception:
        cid = ""
    if not cid:
        try:
            from database import get_active_session
            row = get_active_session(str(st.query_params.get("s") or "").strip())
            cid = str((row or {}).get("cid") or "").strip()
        except Exception:
            cid = ""
    if not cid:
        cid = "local"
    st.session_state["browser_cid"] = cid
    return cid


def get_p1_autosave_path(
    dept_id: str | None = None,
    cid: str | None = None,
    *,
    for_write: bool = False,
) -> Path:
    dept = str(dept_id or st.session_state.get("active_dept_id") or "ardah").strip() or "ardah"
    browser = str(cid or get_browser_cid() or "local").strip() or "local"
    safe_cid = re.sub(r"[^A-Za-z0-9_-]", "", browser)[:48] or "local"
    named = _tenant_root(dept) / f".p1_autosave_draft_{dept}_{safe_cid}.json"
    if for_write:
        return named
    if dept == "ardah":
        legacy = _APP_DIR / ".p1_autosave_draft.json"
        if not named.exists() and legacy.exists():
            return legacy
    return named


P1_AUTOSAVE_PATH = _APP_DIR / ".p1_autosave_draft.json"
PAGE1_STATIC_KEYS = {
    "p1_hdr_number": "",
    "p1_hdr_date": "",
    "p1_hdr_attachments": "",
    "p1_hdr_subject": "تقرير حادث مروري",
    "p1_acc_number": "",
    "p1_acc_day": "",
    "p1_acc_month": "",
    "p1_acc_year": "1448",
    "p1_acc_date": "",
    "p1_acc_time": "",
    "p1_acc_location": "",
    "p1_acc_type": "تصادم",
    "p1_acc_injuries": 0,
    "p1_acc_deaths": 0,
    "p1_acc_weather": "صحو",
    "p1_acc_cause": "",
    "p1_road_speed": 0,
    "p1_parties_count": 2,
    "p1_dept_region": "",
    "p1_dept_branch": "",
    "hijri_date": "",
    "hijri_manual_date": "",
    "p1_parties_records": _blank_parties(),
    "p1_vehicles_records": _blank_vehicles(),
}
DELETED_VEHICLE_LABELS_KEY = "_manual_deleted_vehicles_v2"
_VEHICLE_CORE_FIELDS = ("نوع المركبة", "رقم اللوحة", "الرقم التسلسلي")
PAGE1_EXTRA_SYNC_KEYS = (
    "p1_acc_type_choice",
    "p1_acc_weather_choice",
    "p1_acc_lighting",
    "p1_report_date",
    "p1_report_time",
    "p1_dispatch_time",
    "p1_response_minutes",
    "p1_vehicles_arrival",
    "p1_casualty_arrival",
    "p1_file_open_date",
    "p1_report_source",
    "p1_inspection_notes",
    "p1_scene_geometry",
    "p1_road_surface",
    "p1_vehicles_position",
    "p1_scene_clues",
    "p1_inspection_style",
    "p1_road_speed",
    "p1_saher_status",
    "p1_saher_notes",
    DELETED_VEHICLE_LABELS_KEY,
)
_PARTY_LABELS = {
    1: "الطرف الأول",
    2: "الطرف الثاني",
    3: "الطرف الثالث",
    4: "الطرف الرابع",
    5: "الطرف الخامس",
    6: "الطرف السادس",
    7: "الطرف السابع",
    8: "الطرف الثامن",
    9: "الطرف التاسع",
    10: "الطرف العاشر",
}

def get_dynamic_party_keys(max_parties: int = 10) -> dict:
    dyn_keys = {}
    for i in range(1, max_parties + 1):
        dyn_keys[f"p1_party_name_{i}"] = ""
        dyn_keys[f"p1_party_id_{i}"] = ""
        dyn_keys[f"p1_party_role_{i}"] = "سائق"
        dyn_keys[f"p1_party_health_{i}"] = "سليم"
        dyn_keys[f"p1_party_qual_{i}"] = "مؤهل للقيادة"
        dyn_keys[f"p1_veh_type_{i}"] = ""
        dyn_keys[f"p1_veh_plate_{i}"] = ""
        dyn_keys[f"p1_veh_serial_{i}"] = ""
        dyn_keys[f"p1_veh_reg_{i}"] = "خصوصي"
        dyn_keys[f"p1_veh_ins_{i}"] = "ساري"
        dyn_keys[f"p1_veh_own_{i}"] = "السائق هو المالك"
    return dyn_keys

ALL_PAGE1_DEFAULTS = {**PAGE1_STATIC_KEYS, **get_dynamic_party_keys(10)}
_PARTY_TABLE_COLUMNS = [
    ("الطرف", "الأطراف"),
    ("الاسم", "الاسم"),
    ("الهوية", "الهوية / الإقامة"),
    ("الجنسية", "الجنسية"),
    ("الجوال", "الجوال"),
    ("العمر", "العمر"),
    ("المشاركة", "نوع المشاركة"),
    ("الحالة", "الحالة الصحية"),
    ("التأهيل", "تأهيل للقيادة"),
]
_VEHICLE_TABLE_COLUMNS = [
    ("الطرف", "الأطراف"),
    ("نوع المركبة", "نوع المركبة"),
    ("الموديل", "الموديل"),
    ("رقم اللوحة", "رقم اللوحة"),
    ("الرقم التسلسلي", "الرقم التسلسلي"),
    ("نوع الترخيص", "نوع الترخيص"),
    ("التأمين", "التأمين"),
    ("وثيقة التأمين", "وثيقة التأمين"),
    ("ملكية المركبة", "ملكية المركبة"),
]
MAIN_TAB_OPTIONS = [
    "1 — الغلاف وفتح الملف",
    "2 — رسم الكروكي",
    "3 — البلاغ والمعاينة",
    "4 — التحقيق والإقرارات",
    "5 — الرأي والمسؤولية",
    "6 — طباعة الملف",
]
_LEGACY_TAB_MAP = {
    "1️⃣ الغلاف وفتح الملف": MAIN_TAB_OPTIONS[0],
    "2️⃣ رسم الكروكي": MAIN_TAB_OPTIONS[1],
    "3️⃣ البلاغ والانتقال والمعاينة": MAIN_TAB_OPTIONS[2],
    "4️⃣ التحقيق والإقرارات": MAIN_TAB_OPTIONS[3],
    "5️⃣ الرأي والمسؤولية والإحالة": MAIN_TAB_OPTIONS[4],
    "6️⃣ طباعة ملف الاستدلال": MAIN_TAB_OPTIONS[5],
    "1️⃣ البيانات والأطراف": MAIN_TAB_OPTIONS[0],
    "2️⃣ الموقع واستوديو الكروكي": MAIN_TAB_OPTIONS[1],
    "3️⃣ الوصف والمسؤولية والإجراءات": MAIN_TAB_OPTIONS[4],
    "4️⃣ الغلاف والاستجواب والإجراءات": MAIN_TAB_OPTIONS[0],
    "4️⃣ المرفقات والطباعة النهائية (A4)": MAIN_TAB_OPTIONS[0],
    "5️⃣ الغلاف والاستجواب والإجراءات": MAIN_TAB_OPTIONS[0],
    "5️⃣ طباعة ملف الاستدلال الرسمي": MAIN_TAB_OPTIONS[5],
    "6️⃣ طباعة ملف الاستدلال الرسمي": MAIN_TAB_OPTIONS[5],
}


def _normalize_active_tab() -> None:
    current = str(st.session_state.get("active_tab") or "").strip()
    if current in MAIN_TAB_OPTIONS:
        return
    mapped = _LEGACY_TAB_MAP.get(current)
    if mapped in MAIN_TAB_OPTIONS:
        st.session_state.active_tab = mapped
        return
    if current:
        st.session_state.active_tab = MAIN_TAB_OPTIONS[0]
        return
    st.session_state.active_tab = MAIN_TAB_OPTIONS[0]

def _clone_page1_value(value):
    if isinstance(value, list):
        return [dict(item) if isinstance(item, dict) else item for item in value]
    if isinstance(value, dict):
        return dict(value)
    return value

QUALIFICATION_EXEMPT = "➖ لا يُطالب برخصة"
QUALIFICATION_FLEEING = "غير معروف (هروب)"
QUALIFICATION_UNKNOWN = "غير معروف"
QUALIFICATION_EXPIRED = "رخصة منتهية"
EXPIRED_LICENSE_OFFICIAL_LINE = (
    "المادة (33) من نظام المرور والفقرة (9) من جدول المخالفات رقم (3) الملحق بالنظام، "
    "والتي تنص على: ( القيادة برخصة قيادة صلاحيتها منتهية )."
)
EXPIRED_LICENSE_DECEASED_LINE = (
    "علماً بأن المخالفات المرورية الإدارية تسقط عن المتوفى بموجب المادة (79/2) من نظام المرور، "
    "دون إخلال بما يتقرر للحقوق الخاصة شرعاً ونظاماً."
)
OWNERSHIP_DRIVER_IS_OWNER = "السائق هو المالك"
OWNERSHIP_DRIVER_NOT_OWNER = "السائق غير المالك"
OWNERSHIP_OPTIONS = [OWNERSHIP_DRIVER_IS_OWNER, OWNERSHIP_DRIVER_NOT_OWNER]
OWNER_AUTH_NONE = "بدون تفويض نظامي"
OWNER_AUTH_YES = "بتفويض"
OWNER_AUTH_OPTIONS = [OWNER_AUTH_NONE, OWNER_AUTH_YES]
PERSISTED_VEHICLE_OWNERSHIP = "_persisted_vehicle_ownership"
INSURANCE_OWNER_DRIVER_LINE = (
    "المادة (8/ج) من نظام المرور والفقرة (3) من جدول المخالفات رقم (1) الملحق بالنظام، "
    "والتي تنص على: ( يلزم كل مالك مركبة بالتأمين على مركبته، وتحدد اللائحة الأحكام المنظمة لذلك )، "
    "وذلك بصفته مالكاً للمركبة لعدم وجود تأمين سارٍ لها."
)
QUALIFICATION_OPTIONS = [
    "مؤهل للقيادة",
    QUALIFICATION_EXPIRED,
    "غير مؤهل للقيادة",
    QUALIFICATION_FLEEING,
    QUALIFICATION_UNKNOWN,
    QUALIFICATION_EXEMPT,
]
HEALTH_OPTIONS = ["", "سليم", "مصاب", "متوفي", "غير معروف"]
VEHICLE_REG_OPTIONS = ["", "خصوصي", "نقل خاص", "نقل عام", "دراجة آلية", "غير معروف", "لا ينطبق"]
VEHICLE_INS_OPTIONS = ["", "ساري", "مؤمنة", "غير مؤمنة", "غير معروف", "لا ينطبق"]
NON_DRIVER_ROLES = {"راكب", "مرافق", "مشاة", "غير سائق", "شاهد", "صاحب ممتلكات"}
FLEEING_UNKNOWN_NAME = "لاذ بالفرار من موقع الحادث"
FLEEING_UNKNOWN_VEHICLE_TYPE = "غير معروف (مركبة هاربة)"
FLEEING_DAMAGE_TEXT = "غير معروفة لفرار المركبة من موقع الحادث"
FLEEING_CARD_BODY = "سائق مجهول | لاذ بالفرار من موقع الحادث"
PEDESTRIAN_CARD_BODY = "مشاة | لا يُطالب برخصة قيادة"
FLEEING_DEATH_ACTION_KEY = (
    "29. التعميم عن المركبة الهاربة وإيداع جثمان المتوفى"
)
FLEEING_DEATH_ACTION_TEXT = (
    "التعميم عن المركبة الهاربة للبحث والتحري ومراجعة الكاميرات الأمنية بمحيط الموقع، "
    "وإيداع جثمان المتوفى ثلاجة الموتى بالمستشفى لاستكمال الإجراءات النظامية"
)
VEHICLE_DELIVERY_ACTION_NUMBERS = frozenset({27, 28})

def _clean_party_text(value) -> str:
    if value is None:
        return ""
    try:
        missing = pd.isna(value)
        if bool(missing) and getattr(missing, "shape", None) is None:
            return ""
    except (TypeError, ValueError):
        pass
    text = str(value).strip()
    if text.lower() in ("none", "nan", "<na>"):
        return ""
    return text

def _is_non_driver_role(role) -> bool:
    text = _clean_party_text(role)
    if not text:
        return False
    if text in NON_DRIVER_ROLES:
        return True
    lowered = text.replace("أ", "ا")
    if "راكب" in text or "مرافق" in text or "مشاة" in text or "عابر" in text:
        return True
    if "شاهد" in text or "ممتلكات" in text:
        return True
    if "غير سائق" in text or "غير سائق" in lowered:
        return True
    if text == "سائق" or text.startswith("سائق") or "قائد" in text:
        return False
    return False


def _is_pedestrian_party(party) -> bool:
    if not isinstance(party, dict):
        return False
    role = _clean_party_text(party.get("المشاركة"))
    return ("مشاة" in role) or ("عابر" in role)


def _is_blank_vehicle_row(veh) -> bool:
    """صف مركبة بلا بيانات أساسية (يتجاهل افتراضات الترخيص/التأمين مثل خصوصي/ساري)."""
    if not isinstance(veh, dict):
        return True
    return not any(_clean_party_text(veh.get(key)) for key in _VEHICLE_CORE_FIELDS)


def _get_deleted_vehicle_labels() -> set[str]:
    raw = st.session_state.get(DELETED_VEHICLE_LABELS_KEY) or []
    if isinstance(raw, set):
        raw = list(raw)
    if not isinstance(raw, (list, tuple)):
        return set()
    return {_clean_party_text(item) for item in raw if _clean_party_text(item)}


_ARABIC_ORDINAL_ALIASES = {
    "1": 1, "اول": 1, "أول": 1, "الاول": 1, "الأول": 1, "طرف اول": 1, "طرف أول": 1, "الطرف الاول": 1, "الطرف الأول": 1,
    "2": 2, "ثاني": 2, "ثانى": 2, "الثاني": 2, "الثانى": 2, "طرف ثاني": 2, "طرف ثانى": 2, "الطرف الثاني": 2, "الطرف الثانى": 2,
    "3": 3, "ثالث": 3, "الثالث": 3, "الطرف الثالث": 3,
    "4": 4, "رابع": 4, "الرابع": 4, "الطرف الرابع": 4,
    "5": 5, "خامس": 5, "الخامس": 5, "الطرف الخامس": 5,
    "6": 6, "سادس": 6, "السادس": 6, "الطرف السادس": 6,
    "7": 7, "سابع": 7, "السابع": 7, "الطرف السابع": 7,
    "8": 8, "ثامن": 8, "الثامن": 8, "الطرف الثامن": 8,
    "9": 9, "تاسع": 9, "التاسع": 9, "الطرف التاسع": 9,
    "10": 10, "عاشر": 10, "العاشر": 10, "الطرف العاشر": 10,
}


def _canonical_party_label(raw, fallback_index: int | None = None) -> str:
    txt = _clean_party_text(raw)
    if txt:
        t = re.sub(r"\s+", " ", re.sub(r"[‎‏‪-‮]", "", txt).translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))).strip()
        idx = _ARABIC_ORDINAL_ALIASES.get(t)
        if idx is None:
            m = re.fullmatch(r"(?:الطرف|طرف)?\s*(\d{1,2})", t)
            if m:
                idx = int(m.group(1))
        if idx is not None and idx >= 1:
            return _PARTY_LABELS.get(idx, f"الطرف {idx}")
        return t
    if fallback_index is not None and int(fallback_index) >= 1:
        return _PARTY_LABELS.get(int(fallback_index), f"الطرف {int(fallback_index)}")
    return ""


def _normalize_party_labels_list(rows) -> list[dict]:
    out, used = [], set()
    for idx, item in enumerate(rows or [], start=1):
        if not isinstance(item, dict):
            continue
        row = dict(item)
        raw_lbl = _clean_party_text(row.get("الطرف"))
        role = _clean_party_text(row.get("المشاركة"))
        has_any = any(_clean_party_text(v) for k, v in row.items() if k not in ("الطرف", "المشاركة", "الحالة", "التأهيل"))
        if raw_lbl:
            lbl = _canonical_party_label(raw_lbl, fallback_index=idx)
            row["الطرف"] = lbl
            if not _is_non_driver_role(role):
                used.add(lbl)
        elif has_any or idx <= 2 or role:
            c = idx
            lbl = _canonical_party_label("", fallback_index=c)
            while not _is_non_driver_role(role) and lbl in used and c < 20:
                c += 1
                lbl = _canonical_party_label("", fallback_index=c)
            row["الطرف"] = lbl
            if not _is_non_driver_role(role):
                used.add(lbl)
        out.append(row)
    return out


def _set_deleted_vehicle_labels(labels) -> None:
    st.session_state[DELETED_VEHICLE_LABELS_KEY] = sorted({_canonical_party_label(x) for x in (labels or []) if _clean_party_text(x)})


def _prune_deleted_vehicle_labels(parties) -> set[str]:
    deleted = {_canonical_party_label(x) for x in _get_deleted_vehicle_labels() if _clean_party_text(x)}
    if not deleted:
        return set()
    keep = set()
    for lbl in deleted:
        p = _party_by_label(parties, lbl)
        if p and not _is_non_driver_role(p.get("المشاركة")):
            keep.add(lbl)
    if keep != deleted:
        _set_deleted_vehicle_labels(keep)
    return keep


def _mark_missing_driver_vehicles_as_deleted(parties, vehicle_rows, rendered_labels=None) -> set[str]:
    norm_parties = _normalize_party_labels_list(parties)
    deleted = _prune_deleted_vehicle_labels(norm_parties)
    valid_vehs = [v for v in (vehicle_rows or []) if isinstance(v, dict)]
    driver_cnt = sum(1 for p in norm_parties if isinstance(p, dict) and _canonical_party_label(p.get("الطرف")) and not _is_non_driver_role(p.get("المشاركة")))
    nonblank_cnt = sum(1 for v in valid_vehs if not _is_blank_vehicle_row(v))
    if nonblank_cnt >= driver_cnt and driver_cnt > 0:
        deleted.clear()
        _set_deleted_vehicle_labels(deleted)
        return deleted
    present = {_canonical_party_label(v.get("الطرف")) for v in valid_vehs if _clean_party_text(v.get("الطرف"))}
    deleted.difference_update(present)
    if rendered_labels is not None:
        r_clean = [_canonical_party_label(x) for x in rendered_labels if _clean_party_text(x)]
        if len(valid_vehs) < len(r_clean):
            r_set = set(r_clean)
            for p in norm_parties:
                lbl = _canonical_party_label(p.get("الطرف"))
                if lbl and not _is_non_driver_role(p.get("المشاركة")) and lbl in r_set and lbl not in present:
                    deleted.add(lbl)
    _set_deleted_vehicle_labels(deleted)
    return deleted


def _is_fleeing_unknown_party(party) -> bool:
    """سائق/طرف مجهول أو لاذ بالفرار من الموقع."""
    if not isinstance(party, dict):
        return False
    name = _clean_party_text(party.get("الاسم"))
    identity = _clean_party_text(party.get("الهوية"))
    qual = _clean_party_text(party.get("التأهيل"))
    if "فرار" in name or "مجهول" in name:
        return True
    if identity == "غير معروف":
        return True
    if qual == QUALIFICATION_FLEEING or "هروب" in qual:
        return True
    return False




def _non_vehicle_party_labels(parties) -> set[str]:
    """أطراف بلا مركبة في الجدول/التقرير: مشاة وركاب ومرافقون وغير السائقين."""
    labels = set()
    for party in parties or []:
        if not isinstance(party, dict):
            continue
        if _is_non_driver_role(party.get("المشاركة")):
            label = _clean_party_text(party.get("الطرف"))
            if label:
                labels.add(label)
    return labels


def _party_by_label(parties, label: str):
    wanted = _clean_party_text(label)
    for party in parties or []:
        if not isinstance(party, dict):
            continue
        if _clean_party_text(party.get("الطرف")) == wanted:
            return party
    return None


def _deliverable_vehicle_parties(parties, vehicles=None) -> list:
    """أطراف لديهم مركبة قابلة للتسليم (ليسوا مشاة/ركاباً ولا هاربين مجهولين)."""
    out = []
    excluded = _non_vehicle_party_labels(parties)
    for party in parties or []:
        if not isinstance(party, dict):
            continue
        label = _clean_party_text(party.get("الطرف"))
        if not label or label in excluded:
            continue
        if _is_fleeing_unknown_party(party):
            continue
        out.append(party)
    return out


def normalize_driving_qualification(val, role=None):
    if _is_non_driver_role(role):
        return QUALIFICATION_EXEMPT
    if val is None:
        return "مؤهل للقيادة"
    text = str(val).strip()
    if not text or text.lower() in ("none", "nan", "<na>"):
        return "مؤهل للقيادة"
    if text == QUALIFICATION_FLEEING or "هروب" in text:
        return QUALIFICATION_FLEEING
    if text == QUALIFICATION_UNKNOWN:
        return QUALIFICATION_UNKNOWN
    if "لا يُطالب" in text or "لا يطالب" in text or text == QUALIFICATION_EXEMPT:
        # راكب/مشاة فقط يحتفظون بالإعفاء؛ السائق لا يبقى على هذا الخيار
        if role is not None and not _is_non_driver_role(role):
            return "مؤهل للقيادة"
        return QUALIFICATION_EXEMPT
    if "منته" in text and "رخص" in text:
        return QUALIFICATION_EXPIRED
    if text == "غير مؤهل للقيادة" or (text.startswith("غير") and "مؤهل" in text):
        return "غير مؤهل للقيادة"
    if "غير" in text and "مؤهل" in text:
        return "غير مؤهل للقيادة"
    if text in QUALIFICATION_OPTIONS:
        return text
    return "مؤهل للقيادة"

def _sanitize_party_row(row) -> dict:
    item = dict(row) if isinstance(row, dict) else {}
    item["الاسم"] = _clean_party_text(item.get("الاسم", ""))
    item["الهوية"] = as_text(item.get("الهوية", ""))
    item["الجوال"] = as_text(item.get("الجوال", ""))
    item["العمر"] = as_text(item.get("العمر", ""))
    item["الجنسية"] = as_text(item.get("الجنسية", ""))
    item["الطرف"] = _clean_party_text(item.get("الطرف", "")) or str(item.get("الطرف") or "")
    role = _clean_party_text(item.get("المشاركة", ""))
    item["المشاركة"] = role
    health = _clean_party_text(item.get("الحالة", ""))
    item["الحالة"] = health if health else "سليم"
    current_qual = item.get("التأهيل", "")
    # عند الاعتماد: الراكب/المشاة/غير السائق → إعفاء حتى لو فارغ أو «مؤهل للقيادة»
    if _is_non_driver_role(role):
        normalized = QUALIFICATION_EXEMPT
    else:
        normalized = normalize_driving_qualification(current_qual, role=role)
    item["التأهيل"] = normalized
    return item

def _normalize_party_qualification_rows(rows):
    cleaned = []
    changed = False
    for row in rows or []:
        original = dict(row) if isinstance(row, dict) else {}
        item = _sanitize_party_row(original)
        if (
            _clean_party_text(original.get("التأهيل", "")) != item.get("التأهيل", "")
            or _clean_party_text(original.get("الاسم", "")) != item.get("الاسم", "")
            or _clean_party_text(original.get("الهوية", "")) != item.get("الهوية", "")
            or (_clean_party_text(original.get("الحالة", "")) or "سليم") != item.get("الحالة", "")
            or _clean_party_text(original.get("المشاركة", "")) != item.get("المشاركة", "")
        ):
            changed = True
        cleaned.append(item)
    return cleaned, changed

def _session_liability_case_kind(parties=None, vehicles=None) -> str:
    parties = parties if parties is not None else (st.session_state.get("parties") or [])
    vehicles = vehicles if vehicles is not None else (st.session_state.get("vehicles") or [])
    try:
        return liability_case_kind(parties, vehicles)
    except Exception:
        return "multi"


def _party_rows_for_liability(rows):
    """أطراف توزيع نسب الخطأ: السائقون، والمشاة في حادث الدهس. يُستبعد المرافق والراكب والشاهد وصاحب الممتلكات."""
    kind = _session_liability_case_kind(rows, st.session_state.get("vehicles") or [])
    out = []
    for row in rows or []:
        item = _sanitize_party_row(row)
        role = item.get("المشاركة")
        if _is_companion_role(role) or "شاهد" in str(role or "") or "ممتلكات" in str(role or ""):
            continue
        if _is_pedestrian_party(item):
            if kind == "pedestrian":
                out.append(item)
            continue
        if _is_non_driver_role(role):
            continue
        if not (_clean_party_text(item.get("الاسم")) or _clean_party_text(item.get("الهوية")) or _clean_party_text(role)):
            continue
        out.append(item)
    return out

def _unqualified_driver_parties(rows):
    return [
        item for item in _party_rows_for_liability(rows)
        if item.get("التأهيل") == "غير مؤهل للقيادة" and not _is_pedestrian_party(item)
    ]

def _is_unqualified_driver_party(party) -> bool:
    """سائق فعلي حالته غير مؤهل للقيادة فقط — ليس راكباً/مشاة وليس مؤهلاً."""
    if not party:
        return False
    item = _sanitize_party_row(party)
    role = item.get("المشاركة") or ""
    qual = item.get("التأهيل") or ""
    if _is_non_driver_role(role):
        return False
    if qual == QUALIFICATION_EXEMPT or "لا يُطالب" in str(qual) or "لا يطالب" in str(qual):
        # الإعفاء خاص بغير السائق؛ لا يُعامل كمخالفة رخصة قيادة
        return False
    return qual == "غير مؤهل للقيادة"

def _is_expired_license_driver(party) -> bool:
    """سائق برخصة منتهية فقط — ليس راكباً ولا غير مؤهل."""
    if not party or not isinstance(party, dict):
        return False
    item = _sanitize_party_row(party)
    if _is_non_driver_role(item.get("المشاركة")):
        return False
    return item.get("التأهيل") == QUALIFICATION_EXPIRED


def _is_qualified_driver_party(party) -> bool:
    if not party:
        return False
    item = _sanitize_party_row(party)
    if _is_non_driver_role(item.get("المشاركة")):
        return False
    return item.get("التأهيل") == "مؤهل للقيادة"

def _resolve_party_for_liability_slot(party_title: str, party_index: int = None, parties=None) -> dict:
    """ربط صفة الطرف في التقرير بصف الطرف الفعلي (الاسم/المشاركة/التأهيل) لا برقم مجرد."""
    parties = list(parties if parties is not None else (st.session_state.get("parties") or []))
    title = str(party_title or "").strip()
    # 1) مطابقة بالاسم داخل صفة التقرير
    named_matches = []
    for row in parties:
        item = _sanitize_party_row(row)
        name = (item.get("الاسم") or "").strip()
        if name and name in title:
            named_matches.append(item)
    if len(named_matches) == 1:
        return named_matches[0]
    if len(named_matches) > 1:
        # فضّل السائق غير المؤهل إن وُجد ضمن المطابقات، وإلا أول سائق
        for item in named_matches:
            if _is_unqualified_driver_party(item):
                return item
        for item in named_matches:
            if not _is_non_driver_role(item.get("المشاركة")):
                return item
        return named_matches[0]
    # 2) مطابقة صفة الجلسة التلقائية
    if party_index:
        auto = str(st.session_state.get(f"party_role_title_{party_index}") or "").strip()
        if auto and (auto == title or title in auto or auto in title):
            row = _party_row_for_index(parties, int(party_index))
            if row:
                return _sanitize_party_row(row)
        row = _party_row_for_index(parties, int(party_index))
        if row:
            return _sanitize_party_row(row)
    # 3) احتياطي عبر فهرس 1/2 من عناوين الجلسة
    for idx in (1, 2):
        auto = str(st.session_state.get(f"party_role_title_{idx}") or "").strip()
        p1_in = str(st.session_state.get("p1_title_input") or "").strip()
        p2_sel = str(st.session_state.get("p2_role_select") or "").strip()
        p2_custom = str(st.session_state.get("p2_custom_title") or "").strip()
        candidates = {auto, p1_in if idx == 1 else "", p2_sel if idx == 2 else "", p2_custom if idx == 2 else ""}
        if title and title in candidates:
            row = _party_row_for_index(parties, idx)
            if row:
                return _sanitize_party_row(row)
    return {}



def _reason_line_is_expired_license(raw: str) -> bool:
    """سطر مخالفة الرخصة المنتهية فقط — لا يطابق عدم حمل الرخصة ولا المادة (32)."""
    text = str(raw or "")
    if "صلاحيتها منتهية" in text or QUALIFICATION_EXPIRED in text:
        return True
    if "عدم الحمل" in text or "دون حمل" in text or "حمل الرخصة" in text:
        return False
    return bool(
        re.search(r"المادة\s*\(\s*33\s*\)", text)
        and "جدول" in text
        and re.search(r"\(\s*9\s*\)", text)
    )


def _reason_line_is_speed_excess(raw: str) -> bool:
    text = str(raw or "")
    return "المادة (68)" in text and ("كلم/ساعة" in text or "8/1" in text or "8/2" in text)

def _render_party_role_cards(rows):
    cards = []
    for item in rows or []:
        party = _sanitize_party_row(item)
        label = html.escape(party.get("الطرف") or "طرف")
        name = html.escape(party.get("الاسم") or "—")
        role = party.get("المشاركة") or ""
        qual = party.get("التأهيل") or ""
        if _is_fleeing_unknown_party(party):
            accent = "#b45309"
            glow = "rgba(245,158,11,0.28)"
            body = FLEEING_CARD_BODY
            role_label = "سائق"
        elif _is_pedestrian_party(party) or (
            (_is_non_driver_role(role) or qual == QUALIFICATION_EXEMPT)
            and ("مشاة" in role or "عابر" in role)
        ):
            accent = "#64748b"
            glow = "rgba(100,116,139,0.18)"
            body = PEDESTRIAN_CARD_BODY
            role_label = "مشاة"
        elif _is_non_driver_role(role) or qual == QUALIFICATION_EXEMPT:
            accent = "#64748b"
            glow = "rgba(100,116,139,0.18)"
            body = "💺 راكب | لا يُطالب برخصة قيادة"
            role_label = html.escape(role or "راكب")
        elif qual == QUALIFICATION_EXPIRED:
            accent = "#b45309"
            glow = "rgba(245,158,11,0.28)"
            body = "رخصة منتهية"
            role_label = "سائق"
        elif qual == "غير مؤهل للقيادة":
            accent = "#dc2626"
            glow = "rgba(245,158,11,0.28)"
            body = "⚠️ سائق | غير مؤهل للقيادة"
            role_label = "سائق"
        elif qual == QUALIFICATION_UNKNOWN:
            accent = "#b45309"
            glow = "rgba(245,158,11,0.22)"
            body = "سائق | غير معروف"
            role_label = "سائق"
        else:
            accent = "#0891b2"
            glow = "rgba(14,165,233,0.22)"
            body = "🚗 سائق | مؤهل للقيادة"
            role_label = "سائق"
        cards.append(
            f'<div style="flex:1 1 210px; min-width:200px; max-width:320px; padding:12px 14px; '
            f'border-radius:14px; border:1px solid rgba(148,163,184,0.35); '
            f'background:linear-gradient(145deg, rgba(15,23,42,0.04), rgba(14,165,233,0.10)); '
            f'box-shadow:0 8px 24px {glow}; backdrop-filter:blur(8px);">'
            f'<div style="font-size:11px; color:#64748b; font-weight:700; margin-bottom:4px;">{label} · {role_label}</div>'
            f'<div style="font-size:13px; font-weight:800; color:{accent}; line-height:1.45;">{body}</div>'
            f'<div style="font-size:11px; color:#475569; margin-top:6px;">{name}</div>'
            f"</div>"
        )
    if not cards:
        return
    st.markdown(
        '<div style="display:flex; flex-wrap:wrap; gap:12px; margin:10px 0 6px 0; '
        'padding:12px; border-radius:16px; '
        'background:linear-gradient(120deg, rgba(14,165,233,0.08), rgba(37,99,235,0.06)); '
        'border:1px solid rgba(59,130,246,0.18);">'
        + "".join(cards)
        + "</div>",
        unsafe_allow_html=True,
    )



def _blank_vehicle_row_for_label(label: str) -> dict:
    return {
        "الطرف": label,
        "نوع المركبة": "",
        "رقم اللوحة": "",
        "الرقم التسلسلي": "",
        "نوع الترخيص": "",
        "التأمين": "",
        "ملكية المركبة": OWNERSHIP_DRIVER_IS_OWNER,
    }


def _normalize_vehicle_ownership(value) -> str:
    text = str(value or "").strip()
    if text == OWNERSHIP_DRIVER_NOT_OWNER or "غير المالك" in text:
        return OWNERSHIP_DRIVER_NOT_OWNER
    return OWNERSHIP_DRIVER_IS_OWNER


def _vehicle_is_uninsured(veh) -> bool:
    if not isinstance(veh, dict):
        return False
    ins = str(veh.get("التأمين") or "").strip()
    return any(token in ins for token in ("غير مؤمن", "غير مؤمنة", "منته"))


def _vehicle_driver_is_owner(veh) -> bool:
    if not isinstance(veh, dict):
        return True
    return _normalize_vehicle_ownership(veh.get("ملكية المركبة")) == OWNERSHIP_DRIVER_IS_OWNER


def _vehicle_for_liability_slot(party_index: int):
    try:
        idx = int(party_index or 0)
    except (TypeError, ValueError):
        idx = 0
    vehicles = [v for v in (st.session_state.get("vehicles") or []) if isinstance(v, dict)]
    if idx <= 0:
        return {}
    want = _PARTY_LABELS.get(idx, f"الطرف {idx}")
    for veh in vehicles:
        label = _canonical_party_label(veh.get("الطرف")) or str(veh.get("الطرف") or "").strip()
        if label == want:
            return veh
    if idx - 1 < len(vehicles):
        return vehicles[idx - 1]
    return {}


def _ownership_entry_for_vehicle(veh, party_index: int = 0) -> dict:
    saved = st.session_state.get(PERSISTED_VEHICLE_OWNERSHIP)
    if not isinstance(saved, dict):
        saved = {}
    label = ""
    if isinstance(veh, dict):
        label = _canonical_party_label(veh.get("الطرف")) or str(veh.get("الطرف") or "").strip()
    if not label and party_index:
        label = _PARTY_LABELS.get(int(party_index), f"الطرف {int(party_index)}")
    entry = dict(saved.get(label) or {}) if label else {}
    ownership = _normalize_vehicle_ownership(
        (veh or {}).get("ملكية المركبة") if isinstance(veh, dict) else entry.get("ownership")
    )
    auth = str(entry.get("authorization") or OWNER_AUTH_NONE).strip()
    if auth not in OWNER_AUTH_OPTIONS:
        auth = OWNER_AUTH_NONE
    return {
        "ownership": ownership,
        "owner_name": str(entry.get("owner_name") or "").strip(),
        "owner_id": str(entry.get("owner_id") or "").strip(),
        "authorization": auth,
        "label": label,
    }


def _remember_vehicle_ownership_rows(vehicles) -> None:
    saved = dict(st.session_state.get(PERSISTED_VEHICLE_OWNERSHIP) or {})
    if not isinstance(saved, dict):
        saved = {}
    for index, veh in enumerate(vehicles or [], start=1):
        if not isinstance(veh, dict):
            continue
        label = _canonical_party_label(veh.get("الطرف")) or _PARTY_LABELS.get(index, f"الطرف {index}")
        if not label:
            continue
        prev = dict(saved.get(label) or {})
        ownership = _normalize_vehicle_ownership(veh.get("ملكية المركبة") or prev.get("ownership"))
        veh["ملكية المركبة"] = ownership
        if ownership == OWNERSHIP_DRIVER_IS_OWNER:
            saved[label] = {
                "ownership": ownership,
                "owner_name": "",
                "owner_id": "",
                "authorization": OWNER_AUTH_NONE,
            }
            continue
        saved[label] = {
            "ownership": ownership,
            "owner_name": str(prev.get("owner_name") or "").strip(),
            "owner_id": str(prev.get("owner_id") or "").strip(),
            "authorization": (
                prev.get("authorization")
                if prev.get("authorization") in OWNER_AUTH_OPTIONS
                else OWNER_AUTH_NONE
            ),
        }
    st.session_state[PERSISTED_VEHICLE_OWNERSHIP] = saved


def _reason_line_is_insurance_8c(raw: str) -> bool:
    text = str(raw or "")
    if "حكم ملكية وتأمين المركبة" in text:
        return True
    if "بصفته مالكاً للمركبة" in text:
        return True
    if "عدم وجود تأمين سارٍ" in text:
        return True
    # المادة (8/ج) مخصّصة للتأمين؛ أي إسناد لها يُعامل كبند تأمين
    if re.search(r"المادة\s*\(\s*8\s*/\s*ج\s*\)|(?<!\d)8/ج(?!\d)", text):
        return True
    return False


def _insurance_owner_solidarity_text(party_index: int, *, unqualified: bool = False) -> str:
    veh = _vehicle_for_liability_slot(party_index)
    if not _vehicle_is_uninsured(veh) or _vehicle_driver_is_owner(veh):
        return ""
    entry = _ownership_entry_for_vehicle(veh, party_index)
    ordinal = _VEHICLE_ORDINALS_AR.get(int(party_index) or 1, str(party_index))
    owner_name = str(entry.get("owner_name") or "").strip()
    owner_bit = f" {owner_name}" if owner_name else ""
    art77 = (
        " ومع الإشارة للمادة (77) والفقرة (77/2) إذا كان السائق غير مؤهل للقيادة بدون رخصة"
        if unqualified
        else ""
    )
    return (
        f"حكم ملكية وتأمين المركبة {ordinal}: حيث إن قائد المركبة ليس مالكاً لها والمركبة غير مؤمّنة وقت الحادث، "
        f"فتثبت مخالفة عدم وجود تأمين سارٍ للمركبة على مالك المركبة{owner_bit} بموجب المادة (8/ج) من نظام المرور "
        "التي تنص على: ( يلزم كل مالك مركبة بالتأمين على مركبته، وتحدد اللائحة الأحكام المنظمة لذلك ) "
        "والفقرة (3) من جدول المخالفات رقم (1) الملحق بالنظام، مع قيام مسؤولية وتضامن مالك المركبة مع سائقها "
        "فيما يترتب على الحادث من التزامات وحقوق استناداً للمادة (17) والفقرة (1/17) من اللائحة التنفيذية لنظام المرور"
        f"{art77}، وفق ما تقرره المحكمة المختصة."
    )




def _align_vehicles_to_non_pedestrian_parties(parties, vehicles, *, respect_deletions: bool = True) -> list:
    # _v3_passenger_driver_remap_ok
    norm_parties = _normalize_party_labels_list(parties)
    excluded = {_canonical_party_label(x) for x in _non_vehicle_party_labels(norm_parties) if _clean_party_text(x)}
    deleted = _prune_deleted_vehicle_labels(norm_parties) if respect_deletions else set()
    driver_labels = []
    for p in norm_parties:
        lbl = _canonical_party_label(p.get("الطرف"))
        if lbl and lbl not in excluded and lbl not in driver_labels:
            driver_labels.append(lbl)
    valid_vehs = [v for v in (vehicles or []) if isinstance(v, dict)]
    by_label, unmatched = {}, []
    for veh in valid_vehs:
        raw_lbl = _clean_party_text(veh.get("الطرف"))
        c_lbl = _canonical_party_label(raw_lbl) if raw_lbl else ""
        if c_lbl and c_lbl in driver_labels:
            if c_lbl not in by_label or (_is_blank_vehicle_row(by_label[c_lbl]) and not _is_blank_vehicle_row(veh)):
                by_label[c_lbl] = dict(veh)
            elif not _is_blank_vehicle_row(veh):
                unmatched.append((c_lbl, dict(veh)))
        elif not _is_blank_vehicle_row(veh):
            # لا تحذف مركبة معبأة فعلياً إذا كتب المستخدم (الطرف الثاني) وكان الطرف الثاني راكباً والسائق الفعلي هو الطرف الثالث
            unmatched.append((c_lbl, dict(veh)))
        elif not c_lbl:
            unmatched.append((c_lbl, dict(veh)))
    rem_drivers = [lbl for lbl in driver_labels if lbl not in by_label]
    extra_vehs = []
    for c_lbl, v_copy in unmatched:
        has_data = not _is_blank_vehicle_row(v_copy)
        if not has_data and not c_lbl:
            continue
        if rem_drivers:
            t_lbl = rem_drivers.pop(0)
            v_copy["الطرف"] = t_lbl
            by_label[t_lbl] = v_copy
        elif has_data and (c_lbl not in excluded) and (bool(c_lbl) or len(valid_vehs) > len(norm_parties)):
            nxt = len(driver_labels) + len(extra_vehs) + 1
            e_lbl = c_lbl or _PARTY_LABELS.get(nxt, f"الطرف {nxt}")
            while e_lbl in driver_labels or e_lbl in excluded or any(ev.get("الطرف") == e_lbl for ev in extra_vehs):
                nxt += 1
                e_lbl = _PARTY_LABELS.get(nxt, f"الطرف {nxt}")
            v_copy["الطرف"] = e_lbl
            deleted.discard(e_lbl)
            extra_vehs.append(v_copy)
    aligned, del_changed = [], False
    for lbl in driver_labels:
        if lbl in by_label:
            if lbl in deleted:
                deleted.discard(lbl)
                del_changed = True
            row = dict(by_label[lbl])
            row["الطرف"] = lbl
            aligned.append(row)
        elif respect_deletions and lbl in deleted:
            continue
        else:
            aligned.append(_blank_vehicle_row_for_label(lbl))
    if del_changed or extra_vehs:
        _set_deleted_vehicle_labels(deleted)
    aligned.extend(extra_vehs)
    return aligned


def _filter_report_vehicle_records(parties, vehicles) -> list:
    """سجلات مركبات التقرير: سائقون فقط + صفوف ذات بيانات أساسية غير فارغة."""
    aligned = _align_vehicles_to_non_pedestrian_parties(parties, vehicles, respect_deletions=True)
    return [row for row in aligned if not _is_blank_vehicle_row(row)]


def _apply_fleeing_unknown_fill(party_index: int = 1) -> None:
    """تعبئة سريعة لطرف ومركبته كسائق/مركبة مجهولة هاربة."""
    try:
        idx = int(party_index or 1)
    except (TypeError, ValueError):
        idx = 1
    idx = max(1, idx)
    label = _PARTY_LABELS.get(idx, f"الطرف {idx}")
    parties = [dict(p) for p in (st.session_state.get("parties") or []) if isinstance(p, dict)]
    if not parties:
        parties = _blank_parties()
    # وسّع القائمة إن لزم
    while len(parties) < idx:
        n = len(parties) + 1
        parties.append({
            "الطرف": _PARTY_LABELS.get(n, f"الطرف {n}"),
            "الاسم": "",
            "الهوية": "",
            "المشاركة": "سائق",
            "الحالة": "سليم",
            "التأهيل": "مؤهل للقيادة",
        })
    target = None
    target_i = None
    for i, party in enumerate(parties):
        if _clean_party_text(party.get("الطرف")) == label or i == idx - 1:
            target = party
            target_i = i
            break
    if target is None:
        target = {
            "الطرف": label,
            "الاسم": "",
            "الهوية": "",
            "المشاركة": "سائق",
            "الحالة": "سليم",
            "التأهيل": "مؤهل للقيادة",
        }
        parties.append(target)
        target_i = len(parties) - 1
    target["الطرف"] = label
    target["الاسم"] = FLEEING_UNKNOWN_NAME
    target["الهوية"] = "غير معروف"
    target["المشاركة"] = "سائق"
    target["الحالة"] = "غير معروف"
    target["التأهيل"] = QUALIFICATION_FLEEING
    parties[target_i] = _sanitize_party_row(target)
    st.session_state.parties = parties
    st.session_state.p1_parties_records = _clone_page1_value(parties)

    vehicles = _align_vehicles_to_non_pedestrian_parties(
        parties,
        st.session_state.get("vehicles") or [],
    )
    found = False
    for veh in vehicles:
        if _clean_party_text(veh.get("الطرف")) == label:
            veh["نوع المركبة"] = FLEEING_UNKNOWN_VEHICLE_TYPE
            veh["رقم اللوحة"] = "غير معروف"
            veh["الرقم التسلسلي"] = "غير معروف"
            veh["نوع الترخيص"] = "غير معروف"
            veh["التأمين"] = "غير معروف"
            veh["ملكية المركبة"] = OWNERSHIP_DRIVER_IS_OWNER
            found = True
            break
    if not found:
        vehicles.append({
            "الطرف": label,
            "نوع المركبة": FLEEING_UNKNOWN_VEHICLE_TYPE,
            "رقم اللوحة": "غير معروف",
            "الرقم التسلسلي": "غير معروف",
            "نوع الترخيص": "غير معروف",
            "التأمين": "غير معروف",
            "ملكية المركبة": OWNERSHIP_DRIVER_IS_OWNER,
        })
    st.session_state.vehicles = vehicles
    st.session_state.p1_vehicles_records = _clone_page1_value(vehicles)
    try:
        _remember_vehicle_ownership_rows(vehicles)
    except Exception:
        pass
    # أعد تركيب محرري الجداول
    st.session_state.pop("p1_parties_editor", None)
    st.session_state.pop("p1_vehicles_editor", None)
    try:
        refresh_party_role_titles(parties=parties, vehicles=vehicles, force=True)
    except Exception:
        pass
    try:
        _mirror_page1_fields()
    except Exception:
        pass
    try:
        sync_page1_to_vault(extra_keys=list(PAGE1_EXTRA_SYNC_KEYS), write_disk=True)
    except Exception:
        pass


def _filter_actions_options_for_case(option_keys):
    """أخفِ خيارات تسليم المركبة إن لم تبقَ أطراف قابلة للتسليم (مشاة/هارب)."""
    parties = st.session_state.get("parties") or []
    vehicles = st.session_state.get("vehicles") or []
    deliverable = _deliverable_vehicle_parties(parties, vehicles)
    out = []
    for key in option_keys:
        num = _action_key_number(key)
        if num in VEHICLE_DELIVERY_ACTION_NUMBERS and not deliverable:
            continue
        out.append(key)
    return out



def build_final_actions_html(raw_text: str) -> str:
    """بنود الإجراءات: كل بند في <div class=\"action-item\"> مستقل لـ A4."""
    items = []
    for line in str(raw_text or "").splitlines():
        clean = line.strip()
        if not clean:
            continue
        items.append(f'<div class="action-item">{html.escape(clean)}</div>')
    return "".join(items)



def inject_rtl_tab_for_data_editors():
    """عكس اتجاه زر Tab داخل جداول st.data_editor ليتحرك من اليمين إلى اليسار (RTL)."""
    components.html(
        """
        <script>
        (function () {
            const parentWin = window.parent;
            if (!parentWin || !parentWin.document) return;
            // إخفاء الحاوية الوهمية للمكون حتى لا تضيف أي فراغ في الصفحة أو الطباعة
            if (window.frameElement) {
                const container = window.frameElement.closest('[data-testid="stElementContainer"], .element-container');
                if (container) {
                    container.style.cssText = "height:0!important;min-height:0!important;margin:0!important;padding:0!important;overflow:hidden!important;";
                }
            }
            // إزالة أي مستمع سابق لمنع التكرار عند تحديث Streamlit
            if (parentWin.__estidlalRtlTabHandler) {
                parentWin.removeEventListener("keydown", parentWin.__estidlalRtlTabHandler, true);
            }
            function isInsideDataEditor(el) {
                if (!el || typeof el.closest !== "function") return false;
                return Boolean(
                    el.closest('[data-testid="stDataFrame"]') ||
                    el.closest('.stDataFrame') ||
                    el.closest('#portal') ||
                    el.closest('[class*="gdg-"]') ||
                    el.closest('.dvn-scroller')
                );
            }
            function rtlTabHandler(e) {
                if (e.key !== "Tab" || e.__rtlTabFlipped) return;
                const activeEl = parentWin.document.activeElement;
                if (!isInsideDataEditor(e.target) && !isInsideDataEditor(activeEl)) {
                    return;
                }
                e.__rtlTabFlipped = true;
                const invertedShift = !e.shiftKey;
                try {
                    Object.defineProperty(e, "shiftKey", {
                        get: function () { return invertedShift; },
                        configurable: true
                    });
                    if (typeof e.getModifierState === "function") {
                        const origGetMod = e.getModifierState.bind(e);
                        Object.defineProperty(e, "getModifierState", {
                            value: function (keyArg) {
                                if (keyArg === "Shift") return invertedShift;
                                return origGetMod(keyArg);
                            },
                            configurable: true
                        });
                    }
                } catch (err) {
                    console.warn("RTL Tab override warning:", err);
                }
            }
            if (parentWin.__estidlalCommitCellHandler) {
                parentWin.removeEventListener("pointerdown", parentWin.__estidlalCommitCellHandler, true);
            }
            function commitOpenCellBeforeSubmit(e) {
                try {
                    const t = e.target;
                    if (!t || typeof t.closest !== "function") return;
                    if (isInsideDataEditor(t)) return;
                    const isActionBtn = Boolean(
                        t.closest('[data-testid="stFormSubmitButton"]') ||
                        t.closest('button') ||
                        t.closest('[role="radiogroup"]')
                    );
                    if (!isActionBtn) return;
                    const activeEl = parentWin.document.activeElement;
                    if (activeEl && (activeEl.tagName === "TEXTAREA" || activeEl.tagName === "INPUT") && isInsideDataEditor(activeEl)) {
                        activeEl.dispatchEvent(new parentWin.KeyboardEvent("keydown", {
                            key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true, cancelable: true
                        }));
                    }
                } catch (err) {}
            }
            parentWin.__estidlalCommitCellHandler = commitOpenCellBeforeSubmit;
            parentWin.addEventListener("pointerdown", commitOpenCellBeforeSubmit, true);
            parentWin.__estidlalRtlTabHandler = rtlTabHandler;
            parentWin.addEventListener("keydown", rtlTabHandler, true);
        })();
        </script>
        """,
        height=0,
        width=0,
    )

def _frame_records(frame):
    rows = []
    for row in frame.to_dict("records"):
        clean = {}
        for key, value in row.items():
            clean[str(key)] = as_text(value)
        rows.append(clean)
    return rows

def _records_from_dynamic_parties(vault):
    rows = []
    for i in range(1, 11):
        name = str(vault.get(f"p1_party_name_{i}") or "")
        id_no = str(vault.get(f"p1_party_id_{i}") or "")
        role = str(vault.get(f"p1_party_role_{i}") or "")
        health = str(vault.get(f"p1_party_health_{i}") or "")
        qual = str(vault.get(f"p1_party_qual_{i}") or "")
        meaningful = any((
            name.strip(),
            id_no.strip(),
            role.strip() and role != "سائق",
            health.strip() and health != "سليم",
            qual.strip() and qual not in (
                "مؤهل (رخصة سارية)",
                "مؤهل للقيادة",
                QUALIFICATION_EXPIRED,
                QUALIFICATION_EXEMPT,
                QUALIFICATION_FLEEING,
                QUALIFICATION_UNKNOWN,
                "➖ لا يُطالب برخصة",
            ),
        ))
        if meaningful:
            rows.append(_sanitize_party_row({
                "الطرف": _PARTY_LABELS.get(i, f"الطرف {i}"),
                "الاسم": name,
                "الهوية": id_no,
                "المشاركة": role,
                "الحالة": health,
                "التأهيل": qual,
            }))
    return rows

def _records_from_dynamic_vehicles(vault):
    rows = []
    for i in range(1, 11):
        veh_type = str(vault.get(f"p1_veh_type_{i}") or "")
        plate = str(vault.get(f"p1_veh_plate_{i}") or "")
        serial = str(vault.get(f"p1_veh_serial_{i}") or "")
        reg = str(vault.get(f"p1_veh_reg_{i}") or "")
        ins = str(vault.get(f"p1_veh_ins_{i}") or "")
        ownership = _normalize_vehicle_ownership(vault.get(f"p1_veh_own_{i}") or OWNERSHIP_DRIVER_IS_OWNER)
        meaningful = any((
            veh_type.strip(),
            plate.strip(),
            serial.strip(),
            reg.strip() and reg != "خصوصي",
            ins.strip() and ins != "ساري",
            ownership != OWNERSHIP_DRIVER_IS_OWNER,
        ))
        if meaningful:
            rows.append({
                "الطرف": _PARTY_LABELS.get(i, f"الطرف {i}"),
                "نوع المركبة": veh_type,
                "رقم اللوحة": plate,
                "الرقم التسلسلي": serial,
                "نوع الترخيص": reg,
                "التأمين": ins,
                "ملكية المركبة": ownership,
            })
    return rows

_HIJRI_TIME_VALUE_KEYS = frozenset({
    "hijri_date",
    "hijri_manual_date",
    "p1_acc_date",
    "p1_acc_time",
    "p1_report_date",
    "p1_report_time",
    "p1_dispatch_time",
    "p1_file_open_date",
    "est_close_date",
    "est_close_time",
    "est_decl_heirs_deed_date",
    "est_decl_heirs_agency_date",
})
_WIDGET_CONTROL_EXACT = frozenset({
    "_sidebar_save_perm_settings",
    "_dept_logout_btn",
    "_remove_aerial_sketch",
    "_top_cmd_save",
    "_top_cmd_print_build",
    "_top_cmd_reset",
    "btn_ins_art_p1",
    "btn_ins_art_p2",
    "taaddi_mode_auto",
    "flee_unknown_party1_btn",
    "restore_auto_liability_ratio",
    "procedures_save_btn",
    "procedures_restore_btn",
    "p1_parties_editor",
    "p1_vehicles_editor",
    "video_bulk_files",
    "mobile_gallery_uploader",
})
_WIDGET_CONTROL_PREFIXES = (
    "FormSubmitter",
    "law_remove_",
    "restore_auto_",
    "clear_text_",
    "regen_full_narrative_",
    "del_photo_",
    "clip_file_",
    "mobile_gallery_uploader",
    "video_bulk_files",
    "camera_input_",
    "procedures_save_",
    "procedures_restore_",
    "_top_cmd_",
    "_sidebar_save",
    "_bw_",
    "_bfu_",
    "_bclear_",
    "_bde_",
)
_PICKER_SUBKEY_SUFFIXES = (
    "_btn_today",
    "_btn_clear",
    "_sel_month_ui",
    "_sel_year_ui",
    "_manual_in",
    "_now_btn",
    "_clr_btn",
    "_apply_btn",
    "_sync_parts",
    "_pending_manual",
    "_pick_d",
    "_pick_m",
    "_pick_y",
    "_pop_h",
    "_pop_m",
    "_pop_p",
    "_date_pop",
    "_time_pop",
    "_btn_today_h",
    "_btn_match_h",
    "_btn_ok_h",
    "_btn_now_t",
    "_btn_match_t",
    "_btn_ok_t",
)


def _is_picker_subkey(key: str) -> bool:
    """أي مفتاح فرعي لمنتقي الهجري/الوقت عدا القيمة النصية النهائية."""
    name = str(key or "")
    if not name or name in _HIJRI_TIME_VALUE_KEYS:
        return False
    if name.startswith("hijri_date_") or name.startswith("p1_acc_time_"):
        return True
    if name.endswith(_PICKER_SUBKEY_SUFFIXES):
        return True
    tail = name.rsplit("_d_", 1)
    if len(tail) == 2 and tail[1].isdigit():
        return True
    if name.endswith(("_lux_y", "_lux_m", "_lux_d")):
        return True
    return False


def _is_widget_control_key(key: str) -> bool:
    """مفاتيح أزرار/رفع/كاميرا/جداول/تقويم — لا يجوز إسنادها في session_state أبداً."""
    name = str(key or "")
    if not name:
        return False
    if name in _HIJRI_TIME_VALUE_KEYS or name.startswith("_persisted_"):
        return False
    if name in _WIDGET_CONTROL_EXACT:
        return True
    if name.startswith(_WIDGET_CONTROL_PREFIXES):
        return True
    if _is_picker_subkey(name):
        return True
    low = name.lower()
    if name.endswith("_editor") or "data_editor" in low:
        return True
    markers = (
        "_btn", "btn", "button", "uploader", "download",
        "formsubmitter", "camera", "data_editor", "file_uploader", "camera_input",
    )
    return any(token in low for token in markers)


def _is_assignable_data_key(key: str) -> bool:
    """يُسمح بالإسناد الجماعي فقط لمفاتيح الظل أو القائمة البيضاء الصريحة."""
    name = str(key or "")
    if not name or _is_widget_control_key(name):
        return False
    if name.startswith("_persisted_"):
        return True
    data_keys = globals().get("EXPLICIT_DATA_KEYS")
    if isinstance(data_keys, (set, frozenset)):
        return name in data_keys
    return False


def _assign_session_if_allowed(key: str, value) -> bool:
    """إسناد محمي: القائمة البيضاء فقط. try/except لا يكفي وحده لأن Streamlit يرمي الخطأ لاحقاً عند st.button."""
    name = str(key or "")
    if not name or not _is_assignable_data_key(name):
        return False
    try:
        st.session_state[name] = value
        return True
    except Exception:
        return False


def _filter_loaded_mapping(data):
    """احذف مفاتيح الأزرار/الأدوات المتسربة من سجل محفوظ قبل أي كتابة في الجلسة."""
    if not isinstance(data, dict):
        return {}
    out = {}
    for raw_key, value in data.items():
        key = str(raw_key)
        if key == "page1_data" and isinstance(value, dict):
            out[key] = _filter_loaded_mapping(value)
            continue
        if _is_assignable_data_key(key):
            out[key] = value
    return out


def init_and_restore_page1_state():
    if "_p1_vault" not in st.session_state:
        loaded_draft = {}
        p1_path = get_p1_autosave_path()
        if p1_path.exists():
            try:
                loaded_draft = json.loads(p1_path.read_text(encoding="utf-8"))
            except Exception:
                loaded_draft = {}
        if not isinstance(loaded_draft, dict):
            loaded_draft = {}
        loaded_draft = normalize_road_terms(_filter_loaded_mapping(loaded_draft))
        st.session_state["_p1_loaded_keys"] = set(loaded_draft)
        st.session_state["_p1_vault"] = {**ALL_PAGE1_DEFAULTS, **loaded_draft}
    if st.session_state.get("_p1_pending_load") is not None:
        pending = st.session_state.pop("_p1_pending_load")
        if isinstance(pending, dict):
            pending = normalize_road_terms(_filter_loaded_mapping(pending))
            st.session_state["_p1_loaded_keys"] = set(pending)
            for key, value in pending.items():
                if key in SIDEBAR_SESSION_KEYS or not _is_assignable_data_key(key):
                    continue
                try:
                    cloned = _clone_page1_value(value)
                except Exception:
                    continue
                if "_p1_vault" not in st.session_state:
                    st.session_state["_p1_vault"] = dict(ALL_PAGE1_DEFAULTS)
                st.session_state["_p1_vault"][key] = cloned
                # رقم/موقع/سبب → saved_acc_* فقط؛ لا تستبدل مفتاح ودجت موجود
                if key in WIDGET_TO_SAVED_ACC:
                    _assign_session_if_allowed(WIDGET_TO_SAVED_ACC[key], cloned)
                    if key not in st.session_state:
                        _assign_session_if_allowed(key, _clone_page1_value(cloned))
                    continue
                if key not in st.session_state:
                    _assign_session_if_allowed(key, _clone_page1_value(cloned))
    for key, default_val in ALL_PAGE1_DEFAULTS.items():
        if key in SIDEBAR_SESSION_KEYS and key in st.session_state:
            continue
        if key not in st.session_state and _is_assignable_data_key(key):
            _assign_session_if_allowed(key, _clone_page1_value(st.session_state["_p1_vault"].get(key, default_val)))
    vault = st.session_state["_p1_vault"]
    for key in PAGE1_EXTRA_SYNC_KEYS:
        if key not in st.session_state and key in vault and vault.get(key) not in ("", None):
            if _is_assignable_data_key(key):
                _assign_session_if_allowed(key, vault.get(key))
    for count_key in ("p1_acc_injuries", "p1_acc_deaths", "p1_parties_count"):
        try:
            st.session_state[count_key] = max(0, int(st.session_state.get(count_key) or 0))
        except (TypeError, ValueError):
            st.session_state[count_key] = 0
    if not st.session_state.get("hijri_date") and st.session_state.get("p1_acc_date"):
        st.session_state.hijri_date = st.session_state.p1_acc_date
    def _saved_rows_win(rows):
        if not isinstance(rows, list):
            return False
        for row in rows:
            if not isinstance(row, dict):
                continue
            for key, value in row.items():
                if key == "الطرف":
                    continue
                if str(value or "").strip():
                    return True
        return False

    party_records = vault.get("p1_parties_records")
    if not _saved_rows_win(party_records):
        party_records = _records_from_dynamic_parties(vault) or party_records
    if not isinstance(party_records, list) or not party_records:
        party_records = _blank_parties()
    vehicle_records = vault.get("p1_vehicles_records")
    if not _saved_rows_win(vehicle_records):
        vehicle_records = _records_from_dynamic_vehicles(vault) or vehicle_records
    if not isinstance(vehicle_records, list) or not vehicle_records:
        vehicle_records = _blank_vehicles()
    st.session_state.pop("deleted_vehicle_party_labels", None)
    vault.pop("deleted_vehicle_party_labels", None)
    _fp_cnt = lambda rs: sum(1 for r in (rs or []) if isinstance(r, dict) and (_clean_party_text(r.get("الاسم")) or _clean_party_text(r.get("الهوية"))))
    _fv_cnt = lambda rs: sum(1 for r in (rs or []) if isinstance(r, dict) and not _is_blank_vehicle_row(r))
    if "parties" not in st.session_state or _fp_cnt(party_records) > _fp_cnt(st.session_state.get("parties")):
        st.session_state.parties = _clone_page1_value(party_records)
    if "vehicles" not in st.session_state or _fv_cnt(vehicle_records) > _fv_cnt(st.session_state.get("vehicles")):
        st.session_state.vehicles = _clone_page1_value(vehicle_records)

# مفاتيح بيانات منفصلة عن ودجات text_input — لا تُعيَّن على مفاتيح الودجت مباشرة
SAVED_ACC_NUMBER = "saved_acc_number"
SAVED_ACC_LOCATION = "saved_acc_location"
SAVED_ACC_CAUSE = "saved_acc_cause"
WIDGET_TO_SAVED_ACC = {
    "p1_acc_number": SAVED_ACC_NUMBER,
    "p1_acc_location": SAVED_ACC_LOCATION,
    "p1_acc_cause": SAVED_ACC_CAUSE,
}
PAGE1_CORE_TEXT_KEYS = (
    "p1_acc_number",
    "p1_acc_location",
    "p1_acc_cause",
    "hijri_date",
    "p1_acc_date",
    "p1_acc_time",
)
PAGE1_CORE_SAVED_KEYS = (
    SAVED_ACC_NUMBER,
    SAVED_ACC_LOCATION,
    SAVED_ACC_CAUSE,
    "hijri_date",
    "p1_acc_date",
    "p1_acc_time",
)


def _is_blank_p1_value(value) -> bool:
    if value is None:
        return True
    if isinstance(value, str) and not str(value).strip():
        return True
    if isinstance(value, (list, tuple, dict)) and len(value) == 0:
        return True
    return False


def _read_core_accident_value(widget_key: str):
    """اقرأ من saved_acc_* أولاً ثم الودجت."""
    saved_key = WIDGET_TO_SAVED_ACC.get(widget_key, widget_key)
    saved_val = st.session_state.get(saved_key)
    if not _is_blank_p1_value(saved_val):
        return saved_val
    return st.session_state.get(widget_key, "")


def sync_page1_to_vault(
    extra_keys: list = None,
    write_disk: bool = False,
    allow_blank_overwrite: bool = False,
):
    """يحدّث الخزنة في الذاكرة. الحفظ التلقائي لا يكتب "" فوق قيم موجودة."""
    if "_p1_vault" not in st.session_state:
        st.session_state["_p1_vault"] = dict(ALL_PAGE1_DEFAULTS)
    vault = st.session_state["_p1_vault"]
    # ادفع قيم الودجات إلى saved_acc_* حتى لو فارغة (تفريغ يدوي مقصود)
    for widget_key, saved_key in WIDGET_TO_SAVED_ACC.items():
        if widget_key in st.session_state:
            st.session_state[saved_key] = st.session_state.get(widget_key)
    keys_to_sync = list(ALL_PAGE1_DEFAULTS.keys()) + list(PAGE1_EXTRA_SYNC_KEYS) + list(extra_keys or [])
    for key in keys_to_sync:
        if key in WIDGET_TO_SAVED_ACC:
            # إن وُجد الودجت في الجلسة فقراءته هي المصدر حتى لو ""
            if key in st.session_state:
                new_val = st.session_state.get(key)
            else:
                new_val = _read_core_accident_value(key)
            old_val = vault.get(key)
            if (
                not allow_blank_overwrite
                and key not in st.session_state
                and _is_blank_p1_value(new_val)
                and not _is_blank_p1_value(old_val)
            ):
                # حماية التنقل بين التبويبات فقط — لا تمنع المسح اليدوي للطرف الأول
                continue
            vault[key] = _clone_page1_value(new_val)
            st.session_state[WIDGET_TO_SAVED_ACC[key]] = _clone_page1_value(new_val)
            continue
        if key not in st.session_state:
            continue
        new_val = st.session_state[key]
        old_val = vault.get(key)
        if (
            not allow_blank_overwrite
            and key in PAGE1_CORE_TEXT_KEYS
            and key not in st.session_state
            and _is_blank_p1_value(new_val)
            and not _is_blank_p1_value(old_val)
        ):
            continue
        vault[key] = _clone_page1_value(new_val)
    if not write_disk:
        return
    try:
        get_p1_autosave_path(for_write=True).write_text(
            json.dumps(st.session_state["_p1_vault"], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass


def ensure_core_accident_fields_from_vault() -> None:
    """أعد رقم/موقع/سبب إلى saved_acc_* فقط؛ ازرع الودجت بـ setdefault دون استبدال."""
    vault = st.session_state.get("_p1_vault")
    if not isinstance(vault, dict):
        vault = {}
    for widget_key, saved_key in WIDGET_TO_SAVED_ACC.items():
        # إن وُجد saved_* (حتى "") فهو تفريغ مقصود — لا تملأه من الخزنة
        if saved_key in st.session_state:
            if widget_key not in st.session_state and not _is_blank_p1_value(st.session_state.get(saved_key)):
                st.session_state[widget_key] = st.session_state.get(saved_key)
            continue
        candidates = (
            vault.get(widget_key),
            vault.get(saved_key),
            st.session_state.get("acc_loc_value") if widget_key == "p1_acc_location" else None,
        )
        best = next((c for c in candidates if not _is_blank_p1_value(c)), None)
        if best is not None:
            st.session_state[saved_key] = _clone_page1_value(best)
        if widget_key not in st.session_state and not _is_blank_p1_value(st.session_state.get(saved_key)):
            st.session_state[widget_key] = st.session_state.get(saved_key)
    for key in ("hijri_date", "p1_acc_date", "p1_acc_time"):
        vault_val = vault.get(key)
        # ازرع فقط عند غياب المفتاح تماماً — لا تستبدل تفريغاً يدوياً
        if key not in st.session_state and not _is_blank_p1_value(vault_val):
            st.session_state[key] = _clone_page1_value(vault_val)
    loc = str(_read_core_accident_value("p1_acc_location") or "").strip()
    if loc:
        st.session_state["acc_loc_value"] = loc
        st.session_state[SAVED_ACC_LOCATION] = loc


def _on_core_accident_field_change() -> None:
    """حفظ فوري عبر saved_acc_* (لا تعيين قسري على مفاتيح text_input)."""
    if "_p1_vault" not in st.session_state:
        st.session_state["_p1_vault"] = dict(ALL_PAGE1_DEFAULTS)
    for widget_key, saved_key in WIDGET_TO_SAVED_ACC.items():
        if widget_key in st.session_state:
            st.session_state[saved_key] = st.session_state.get(widget_key)
            st.session_state["_p1_vault"][widget_key] = _clone_page1_value(st.session_state.get(widget_key))
    loc = str(st.session_state.get(SAVED_ACC_LOCATION) or "").strip()
    if loc:
        st.session_state["acc_loc_value"] = loc
    try:
        get_p1_autosave_path(for_write=True).write_text(
            json.dumps(st.session_state["_p1_vault"], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass


def _mirror_page1_fields():
    hijri = str(st.session_state.get("hijri_date") or "")
    if hijri.strip():
        st.session_state["p1_acc_date"] = hijri
    parts = str(st.session_state.get("p1_acc_date") or hijri or "").split("/")
    if len(parts) == 3:
        st.session_state["p1_acc_year"] = parts[0]
        st.session_state["p1_acc_month"] = parts[1]
        st.session_state["p1_acc_day"] = parts[2]
    type_choice = st.session_state.get("p1_acc_type_choice")
    if type_choice:
        st.session_state["p1_acc_type"] = type_choice
    weather_choice = st.session_state.get("p1_acc_weather_choice")
    if weather_choice:
        st.session_state["p1_acc_weather"] = weather_choice
    party_rows = list(st.session_state.get("p1_parties_records") or [])
    vehicle_rows = list(st.session_state.get("p1_vehicles_records") or [])
    st.session_state["p1_parties_count"] = max(len(party_rows), len(vehicle_rows))
    for i in range(1, 11):
        party = party_rows[i - 1] if i <= len(party_rows) else None
        vehicle = vehicle_rows[i - 1] if i <= len(vehicle_rows) else None
        party_map = (
            ("p1_party_name_", "الاسم"),
            ("p1_party_id_", "الهوية"),
            ("p1_party_role_", "المشاركة"),
            ("p1_party_health_", "الحالة"),
            ("p1_party_qual_", "التأهيل"),
        )
        vehicle_map = (
            ("p1_veh_type_", "نوع المركبة"),
            ("p1_veh_plate_", "رقم اللوحة"),
            ("p1_veh_serial_", "الرقم التسلسلي"),
            ("p1_veh_reg_", "نوع الترخيص"),
            ("p1_veh_ins_", "التأمين"),
            ("p1_veh_own_", "ملكية المركبة"),
        )
        for prefix, column in party_map:
            key_name = f"{prefix}{i}"
            if party is None:
                st.session_state[key_name] = ALL_PAGE1_DEFAULTS[key_name]
            else:
                st.session_state[key_name] = str(party.get(column, "") or "")
        for prefix, column in vehicle_map:
            key_name = f"{prefix}{i}"
            if vehicle is None:
                st.session_state[key_name] = ALL_PAGE1_DEFAULTS[key_name]
            else:
                st.session_state[key_name] = str(vehicle.get(column, "") or "")

def export_page1_payload(extra_keys: list = None) -> dict:
    _mirror_page1_fields()
    sync_page1_to_vault(extra_keys=extra_keys, write_disk=False)
    return dict(st.session_state["_p1_vault"])

def queue_load_page1_payload(saved_dict: dict):
    if not isinstance(saved_dict, dict):
        return
    p1_data = saved_dict.get("page1_data", saved_dict)
    if not isinstance(p1_data, dict):
        p1_data = {}
    filtered = {
        key: p1_data[key]
        for key in ALL_PAGE1_DEFAULTS
        if key in p1_data and _is_assignable_data_key(key)
    }
    for key in PAGE1_EXTRA_SYNC_KEYS:
        if key in p1_data and _is_assignable_data_key(key):
            filtered[key] = p1_data[key]
    # تطابق مفاتيح البيانات: saved_acc_* + p1_acc_* للتوافق
    for widget_key, saved_key in WIDGET_TO_SAVED_ACC.items():
        top_saved = saved_dict.get(saved_key)
        top_widget = saved_dict.get(widget_key)
        best = top_saved if not _is_blank_p1_value(top_saved) else top_widget
        if not _is_blank_p1_value(best):
            if _is_assignable_data_key(widget_key):
                filtered[widget_key] = best
            _assign_session_if_allowed(saved_key, best)
    for key in ("hijri_date", "p1_acc_date", "p1_acc_time"):
        top_val = saved_dict.get(key)
        nested_val = filtered.get(key)
        if not _is_blank_p1_value(top_val) and _is_blank_p1_value(nested_val):
            filtered[key] = top_val
        elif key in saved_dict and key not in filtered and not _is_blank_p1_value(top_val):
            filtered[key] = top_val
    if filtered:
        st.session_state["_p1_pending_load"] = filtered

def reset_page1_payload():
    pending = {}
    for key, value in ALL_PAGE1_DEFAULTS.items():
        pending[key] = _clone_page1_value(value)
    st.session_state["_p1_pending_load"] = pending
    st.session_state.parties = _blank_parties()
    st.session_state.vehicles = _blank_vehicles()
    for key in (
        "p1_parties_editor",
        "p1_vehicles_editor",
        DELETED_VEHICLE_LABELS_KEY,
        "deleted_vehicle_party_labels",
        "_vehicles_eligible_sig",
        "_rendered_vehicle_labels",
        "p1_acc_type_choice",
        "p1_saher_status",
        "p1_saher_notes",
        "hijri_month_label",
        "hijri_year_label",
        "hijri_date_manual_in",
        "hijri_date_lux_y",
        "hijri_date_lux_m",
        "hijri_date_lux_d",
        "hijri_date_sel_month_ui",
        "hijri_date_sel_year_ui",
    ):
        st.session_state.pop(key, None)
    for day_num in range(1, 31):
        st.session_state.pop(f"hijri_date_d_{day_num}", None)
    p1_path = get_p1_autosave_path(for_write=True)
    if p1_path.exists():
        try:
            p1_path.unlink()
        except Exception:
            pass
    # امسح أيضاً المسودة القديمة المشتركة للعارضة عند التصفير المحلي
    legacy_p1 = _APP_DIR / ".p1_autosave_draft.json"
    if str(st.session_state.get("active_dept_id") or "ardah") == "ardah" and legacy_p1.exists():
        try:
            legacy_p1.unlink()
        except Exception:
            pass

def get_draft_file_path(
    dept_id: str | None = None,
    cid: str | None = None,
    *,
    for_write: bool = False,
) -> str:
    """مسودة معزولة بالقسم + معرف المتصفح؛ العارضة تقرأ المسودة القديمة إن لم توجد مسودة cid."""
    dept = str(dept_id or st.session_state.get("active_dept_id") or "ardah").strip() or "ardah"
    browser = str(cid or get_browser_cid() or "local").strip() or "local"
    safe_cid = re.sub(r"[^A-Za-z0-9_-]", "", browser)[:48] or "local"
    named = _tenant_root(dept) / f"draft_{dept}_{safe_cid}.json"
    if for_write:
        return str(named)
    if dept == "ardah":
        legacy = _APP_DIR / "bayyinah_autosave_draft.json"
        if not named.exists() and legacy.exists():
            return str(legacy)
    return str(named)


DRAFT_FILE_PATH = str(_APP_DIR / "bayyinah_autosave_draft.json")
DEFAULT_REPORT_STATE = {
    "accident_results": "",
    "technical_description": "",
    "legal_opinion": "",
    "liability_ratio_select": "100% الطرف الأول | 0% الطرف الثاني",
    "custom_p1_ratio": 75,
    "p1_title_input": "قائد المركبة الأولى (الطرف الأول)",
    "p2_role_select": "قائد المركبة الثانية (الطرف الثاني)",
    "p2_custom_title": "الطرف الثاني",
    "p1_reasons": "",
    "p2_reasons": "",
    "selected_articles": [],
    "selected_article_parties": {},
    "accident_nature": "حادث مروري اعتيادي (تلفيات مادية)",
    "rights_status": "انقضاء الحق الخاص بالتنازل والصلح، ولا يوجد حق عام",
    "acc_nature_sel": "حادث مروري اعتيادي (تلفيات مادية)",
    "acc_nature_custom": "حادث مروري اعتيادي",
    "rights_sel": "انقضاء الحق الخاص بالتنازل والصلح، ولا يوجد حق عام",
    "rights_custom": "",
    "selected_actions_multi": ["1. صلح وتنازل ميداني نهائي"],
    "actions_taken_editor": "",
    "extra_procedure": "",
    "has_video": "لا فيديو",
    "video_clip_count": 1,
    "video_clips": [],
    "video_source": "كاميرا مراقبة أمنية (CCTV)",
    "video_clarity": "واضح وموثق بختم زمني (تاريخ ووقت)",
    "video_timestamp": "",
    "video_findings": [],
    "video_custom_notes": "",
    "video_injected_text": "",
    "auto_analyze_video": False,
    "results_animal_loss_enabled": False,
    "results_animal_loss_text": "",
    "results_property_damage_enabled": False,
    "results_property_damage_text": "",
    "results_data_fingerprint": None,
    "show_page_numbers": False,
    "include_sketch": True,
    "include_aerial": True,
    "aerial_place": "below",
    "studio_layout_mode": "🖥️ عرض مزدوج: الكروكي التفاعلي وبجانبه خريطة التصوير الجوي",
    "report_media_mode": "كلاهما",
    "saved_satellite_state": {},
    "confirm_clear": False,
    "last_saved_time": "لم يتم الحفظ بعد",
}

# مفاتيح تبويب 3 الثابتة (مواد / قرائن / نسب / نصوص) — لا تُمسَح عند مغادرة التبويب
# حقول نص التبويب3 المقفلة: saved_*_text مصدر الحقيقة + *_is_manual + *_rev لمفتاح الودجت
TAB3_LOCKED_TEXT_SPECS = (
    {
        "id": "accident_results",
        "saved": "saved_accident_results_text",
        "manual": "accident_results_is_manual",
        "rev": "accident_results_rev",
    },
    {
        "id": "technical_description",
        "saved": "saved_technical_description_text",
        "manual": "technical_description_is_manual",
        "rev": "technical_description_rev",
    },
    {
        "id": "p1_reasons",
        "saved": "saved_p1_reasons_text",
        "manual": "p1_reasons_is_manual",
        "rev": "p1_reasons_rev",
        "mirrors": ("legal_opinion",),
    },
    {
        "id": "p2_reasons",
        "saved": "saved_p2_reasons_text",
        "manual": "p2_reasons_is_manual",
        "rev": "p2_reasons_rev",
    },
)
TAB3_LOCKED_TEXT_BY_ID = {spec["id"]: spec for spec in TAB3_LOCKED_TEXT_SPECS}
TAB3_LOCKED_SAVED_KEYS = tuple(spec["saved"] for spec in TAB3_LOCKED_TEXT_SPECS)
TAB3_LOCKED_MANUAL_KEYS = tuple(spec["manual"] for spec in TAB3_LOCKED_TEXT_SPECS)
TAB3_LOCKED_REV_KEYS = tuple(spec["rev"] for spec in TAB3_LOCKED_TEXT_SPECS)

# بنود إضافية لنتائج الحادث — مصدر الحقيقة saved_*؛ الودجات UI فقط
RESULTS_ANIMAL_DEFAULT = "نفوق حيوانات/مواشي أو حيوان أليف"
RESULTS_PROP_DEFAULT = "تلفيات ممتلكات عامة أو خاصة"
SAVED_HAS_ANIMALS = "saved_has_animals"
SAVED_ANIMALS_DESC = "saved_animals_desc"
SAVED_HAS_PROP = "saved_has_prop"
SAVED_PROP_DESC = "saved_prop_desc"
RESULTS_EXTRA_SAVED_KEYS = (
    SAVED_HAS_ANIMALS,
    SAVED_ANIMALS_DESC,
    SAVED_HAS_PROP,
    SAVED_PROP_DESC,
)
RESULTS_EXTRA_WIDGET_KEYS = (
    "results_animal_loss_enabled",
    "results_animal_loss_text",
    "results_property_damage_enabled",
    "results_property_damage_text",
)
_LAST_ANIMAL_RESULT_BODY = "_last_animal_result_body"
_LAST_PROP_RESULT_BODY = "_last_prop_result_body"

SAVED_LIABILITY_RATIO_SELECT = "saved_liability_ratio_select"
LIABILITY_RATIO_IS_MANUAL = "liability_ratio_is_manual"
LIABILITY_RATIO_RESTORE_FLAG = "_restore_liability_ratio_auto"

SPEED_SCOPE_NONE = "لا يوجد تجاوز سرعة مسجل"
SPEED_SCOPE_P1 = "الطرف الأول"
SPEED_SCOPE_P2 = "الطرف الثاني"
SPEED_SCOPE_BOTH = "كلاهما"
SPEED_SCOPE_OPTIONS = (SPEED_SCOPE_NONE, SPEED_SCOPE_P1, SPEED_SCOPE_P2, SPEED_SCOPE_BOTH)
SPEED_PROOF_STATEMENT = "حسب إفادته وإقراره"
SPEED_PROOF_INSPECTION = "حسب الرصد والمعاينة الفنية"
SPEED_PROOF_OPTIONS = (SPEED_PROOF_STATEMENT, SPEED_PROOF_INSPECTION)
TAADDI_ABSENT = "✅ انتفاء التعدي والتفريط (إثبات خلو القضية في خاتمة الرأي والمسؤولية)"
TAADDI_ESTABLISHED = "⚠️ ثبوت حالة تعدٍّ أو تفريط بموجب المادة (62) واللائحة (62/1)"
TAADDI_HIDDEN = "➖ عدم إظهار الخاتمة (للحوادث البسيطة العادية)"
TAADDI_MODE_OPTIONS = (TAADDI_ABSENT, TAADDI_ESTABLISHED, TAADDI_HIDDEN)
PERSISTED_SPEED_SCOPE = "_persisted_speed_party_scope"
PERSISTED_SPEED_P1_LIMIT = "_persisted_speed_p1_limit"
PERSISTED_SPEED_P1_ACTUAL = "_persisted_speed_p1_actual"
PERSISTED_SPEED_P1_PROOF = "_persisted_speed_p1_proof"
PERSISTED_SPEED_P2_LIMIT = "_persisted_speed_p2_limit"
PERSISTED_SPEED_P2_ACTUAL = "_persisted_speed_p2_actual"
PERSISTED_SPEED_P2_PROOF = "_persisted_speed_p2_proof"
PERSISTED_TAADDI_MODE = "_persisted_taaddi_mode"
PERSISTED_TAADDI_MODE_MANUAL = "_persisted_taaddi_mode_manual"
PERSISTED_TAADDI_TEXT = "_persisted_taaddi_conclusion"
PERSISTED_TAADDI_TEXT_MANUAL = "_persisted_taaddi_text_manual"
_SPEED_BANDS_8_1 = (
    (10, 20, 1, "تجاوز السرعة المحددة للطريق بأكثر من (10) كلم/ساعة إلى (20) كلم/ساعة"),
    (20, 30, 2, "تجاوز السرعة المحددة للطريق بأكثر من (20) كلم/ساعة إلى (30) كلم/ساعة"),
    (30, 40, 3, "تجاوز السرعة المحددة للطريق بأكثر من (30) كلم/ساعة إلى (40) كلم/ساعة"),
    (40, 50, 4, "تجاوز السرعة المحددة للطريق بأكثر من (40) كلم/ساعة إلى (50) كلم/ساعة"),
    (50, None, 5, "تجاوز السرعة المحددة للطريق بأكثر من (50) كلم/ساعة"),
)
_SPEED_BANDS_8_2 = (
    (5, 10, 1, "تجاوز السرعة المحددة للطريق بأكثر من (5) كلم/ساعة إلى (10) كلم/ساعة"),
    (10, 20, 2, "تجاوز السرعة المحددة للطريق بأكثر من (10) كلم/ساعة إلى (20) كلم/ساعة"),
    (20, 30, 3, "تجاوز السرعة المحددة للطريق بأكثر من (20) كلم/ساعة إلى (30) كلم/ساعة"),
    (30, None, 4, "تجاوز السرعة المحددة للطريق بأكثر من (30) كلم/ساعة"),
)

TAB3_PERMANENT_KEYS = (
    "selected_articles",
    "selected_article_parties",
    "accident_results",
    "technical_description",
    "legal_opinion",
    "liability_ratio_select",
    SAVED_LIABILITY_RATIO_SELECT,
    LIABILITY_RATIO_IS_MANUAL,
    "custom_p1_ratio",
    "p1_ratio",
    "p2_ratio",
    "p1_title_input",
    "p2_role_select",
    "p2_custom_title",
    "p2_title",
    "p1_reasons",
    "p2_reasons",
    *TAB3_LOCKED_SAVED_KEYS,
    *TAB3_LOCKED_MANUAL_KEYS,
    *TAB3_LOCKED_REV_KEYS,
    "liability_html",
    SAVED_OPINION_TEXT,
    "acc_nature_sel",
    "acc_nature_custom",
    "accident_nature",
    "rights_sel",
    "rights_custom",
    "rights_status",
    "selected_actions_multi",
    "actions_taken_editor",
    "final_actions_html",
    *PROCEDURES_PERSIST_KEYS,
    "extra_procedure",
    "has_video",
    "video_clip_count",
    "video_clips",
    "video_source",
    "video_clarity",
    "video_timestamp",
    "video_findings",
    "video_custom_notes",
    "video_injected_text",
    "auto_analyze_video",
    "results_animal_loss_enabled",
    "results_animal_loss_text",
    "results_property_damage_enabled",
    "results_property_damage_text",
    "saved_has_animals",
    "saved_animals_desc",
    "saved_has_prop",
    "saved_prop_desc",
    "results_data_fingerprint",
    "criminal_participating_agency",
    "criminal_escaped_vehicles",
    "criminal_shots_fired",
    "criminal_contraband_found",
    "law_selection_sig",
    "tab3_content_fingerprint",
    "_actions_plural_deaths_sig",
    "_persisted_accident_classification",
    "_persisted_rights_status",
    "_persisted_selected_actions",
    "_persisted_actions_final_text",
    "_persisted_actions_locked",
    "_persisted_accident_results",
    "_persisted_technical_description",
    "_persisted_liability_ratio",
    "_persisted_selected_articles",
    "_persisted_p1_reasons",
    "_persisted_p2_reasons",
    "_persisted_speed_party_scope",
    "_persisted_speed_p1_limit",
    "_persisted_speed_p1_actual",
    "_persisted_speed_p1_proof",
    "_persisted_speed_p2_limit",
    "_persisted_speed_p2_actual",
    "_persisted_speed_p2_proof",
    "_persisted_taaddi_mode",
    "_persisted_taaddi_mode_manual",
    "_persisted_taaddi_conclusion",
    "_persisted_taaddi_text_manual",
    "_persisted_video_doc",
    "_persisted_gallery_photos",
    "_persisted_sketch_state",
    PERSISTED_VEHICLE_OWNERSHIP,
)
def get_permanent_form_disk(dept_id: str | None = None) -> Path:
    dept = str(dept_id or st.session_state.get("active_dept_id") or "ardah").strip() or "ardah"
    if dept == "ardah":
        return _APP_DIR / ".bayyinah_persistence" / "permanent_form.json"
    return _tenant_root(dept) / ".bayyinah_persistence" / "permanent_form.json"


_PERMANENT_FORM_DISK = get_permanent_form_disk("ardah")


def _is_blank_form_value(value) -> bool:
    if value is None:
        return True
    if isinstance(value, str) and not value.strip():
        return True
    if isinstance(value, (list, tuple, dict)) and len(value) == 0:
        return True
    return False


def _clone_form_value(value):
    if isinstance(value, list):
        return [dict(item) if isinstance(item, dict) else item for item in value]
    if isinstance(value, dict):
        return dict(value)
    if isinstance(value, tuple):
        return tuple(value)
    return value


_TAB3_TEXT_GUARD = {
    "accident_results": ("_results_manual_locked", "_results_manual_cleared", "_persisted_results_text"),
    "technical_description": ("_how_manual_locked", "_how_manual_cleared", "_persisted_technical_description"),
    "p1_reasons": ("_p1_reasons_manual_locked", "_p1_reasons_manual_cleared", "_persisted_p1_reasons"),
    "p2_reasons": ("_p2_reasons_manual_locked", "_p2_reasons_manual_cleared", "_persisted_p2_reasons"),
}


def _tab3_guard_keys(field_id: str) -> tuple[str, str, str]:
    return _TAB3_TEXT_GUARD.get(field_id, ("", "", ""))


def _tab3_text_is_locked(field_id: str) -> bool:
    lock_key, _cleared_key, _text_key = _tab3_guard_keys(field_id)
    return bool(lock_key and st.session_state.get(lock_key))


def _tab3_text_is_cleared(field_id: str) -> bool:
    _lock_key, cleared_key, _text_key = _tab3_guard_keys(field_id)
    return bool(cleared_key and st.session_state.get(cleared_key))


def _ensure_tab3_locked_text_defaults() -> None:
    for spec in TAB3_LOCKED_TEXT_SPECS:
        st.session_state.setdefault(spec["manual"], False)
        st.session_state.setdefault(spec["rev"], 0)
        lock_key, cleared_key, _text_key = _tab3_guard_keys(spec["id"])
        if lock_key:
            st.session_state.setdefault(lock_key, False)
            st.session_state.setdefault(cleared_key, False)
        # التهيئة الأولية لا تُنشئ "" — الفراغ الصريح يبقى فقط بعد زر المسح
        if spec["saved"] not in st.session_state:
            if st.session_state.get(cleared_key):
                st.session_state[spec["saved"]] = ""
                continue
            legacy = st.session_state.get(spec["id"])
            if not _is_blank_form_value(legacy) and not st.session_state.get(lock_key):
                st.session_state[spec["saved"]] = str(legacy)


def _tab3_text_widget_key(field_id: str) -> str:
    rev = int(st.session_state.get(f"{field_id}_rev") or 0)
    return f"{field_id}_ta_{rev}"


def _read_tab3_saved_text(field_id: str) -> str:
    spec = TAB3_LOCKED_TEXT_BY_ID.get(field_id)
    if not spec:
        return str(st.session_state.get(field_id) or "")
    saved = st.session_state.get(spec["saved"])
    if saved is not None and str(saved) != "":
        return str(saved)
    if spec["saved"] in st.session_state:
        return str(saved or "")
    return str(st.session_state.get(field_id) or "")


def _write_tab3_saved_text(field_id: str, text: str, *, mark_manual: bool | None = None) -> None:
    spec = TAB3_LOCKED_TEXT_BY_ID.get(field_id)
    cleaned = str(text or "")
    if field_id in ("p1_reasons", "p2_reasons", "technical_description"):
        cleaned = cleaned.replace(
            "من اللائحة التنفيذية من نظام المرور ولائحته التنفيذية",
            "من اللائحة التنفيذية لنظام المرور",
        ).replace(
            "من اللائحة التنفيذية من نظام المرور",
            "من اللائحة التنفيذية لنظام المرور",
        )
    if not spec:
        st.session_state[field_id] = cleaned
        return
    st.session_state[spec["saved"]] = cleaned
    # مرآة للتوافق مع الكود القديم/الظل — ليست مفتاح ودجت
    st.session_state[field_id] = st.session_state[spec["saved"]]
    for mirror in spec.get("mirrors") or ():
        st.session_state[mirror] = st.session_state[spec["saved"]]
    if mark_manual is True:
        st.session_state[spec["manual"]] = True
    elif mark_manual is False:
        st.session_state[spec["manual"]] = False
    _lock_key, _cleared_key, shadow_key = _tab3_guard_keys(field_id)
    held = bool(st.session_state.get(_lock_key) or st.session_state.get(_cleared_key))
    if shadow_key:
        if _is_blank_form_value(cleaned) and not held:
            st.session_state.pop(shadow_key, None)
        else:
            st.session_state[shadow_key] = cleaned
    if field_id == "accident_results" and not held and _is_blank_form_value(cleaned):
        st.session_state.pop("_persisted_accident_results", None)


def _tab3_text_is_manual(field_id: str) -> bool:
    """قفل التوليد: تعديل لوحة المفاتيح أو مسح صريح فقط. التهيئة الفارغة ليست قفلاً."""
    if _tab3_text_is_locked(field_id) or _tab3_text_is_cleared(field_id):
        return True
    if field_id == "accident_results":
        return False
    spec = TAB3_LOCKED_TEXT_BY_ID.get(field_id)
    if not spec or not st.session_state.get(spec["manual"]):
        return False
    return not _is_blank_form_value(_read_tab3_saved_text(field_id))


def _make_tab3_text_on_change(field_id: str, widget_key: str):
    def _on_change() -> None:
        text = str(st.session_state.get(widget_key, "") or "")
        lock_key, cleared_key, text_key = _tab3_guard_keys(field_id)
        if lock_key:
            st.session_state[lock_key] = True
            st.session_state[cleared_key] = False
            st.session_state[text_key] = text
        _write_tab3_saved_text(field_id, text, mark_manual=True)
        try:
            sync_permanent_form_data(reason=f"tab3_text_{field_id}")
        except Exception:
            pass

    return _on_change


def _bump_tab3_text_rev(field_id: str) -> None:
    spec = TAB3_LOCKED_TEXT_BY_ID.get(field_id)
    if not spec:
        return
    try:
        st.session_state[spec["rev"]] = int(st.session_state.get(spec["rev"]) or 0) + 1
    except (TypeError, ValueError):
        st.session_state[spec["rev"]] = 1


def clear_tab3_locked_text(field_id: str) -> None:
    """فرّغ نص حقل التبويب3 بطلب صريح من زر المسح، ولا يُعاد توليده تلقائياً."""
    spec = TAB3_LOCKED_TEXT_BY_ID.get(field_id)
    if not spec:
        st.session_state[field_id] = ""
        return
    lock_key, cleared_key, text_key = _tab3_guard_keys(field_id)
    if cleared_key:
        st.session_state[cleared_key] = True
        st.session_state[lock_key] = False
        st.session_state[text_key] = ""
    _write_tab3_saved_text(field_id, "", mark_manual=True)
    _bump_tab3_text_rev(field_id)
    # أفرغ الظل الدائم حتى لا يعيد reinject النص القديم
    shadow = st.session_state.get("_PERMANENT_FORM_DATA_")
    if isinstance(shadow, dict):
        shadow[spec["saved"]] = ""
        shadow[field_id] = ""
        shadow[spec["manual"]] = True
        for mirror in spec.get("mirrors") or ():
            shadow[mirror] = ""
        st.session_state["_PERMANENT_FORM_DATA_"] = shadow
    try:
        sync_permanent_form_data(reason=f"clear_{field_id}")
    except Exception:
        pass


def render_tab3_locked_text_area(field_id: str, label: str, height: int = 110):
    """text_area مثبت: on_change يحفظ ويقفل؛ أزرار استعادة/مسح مستقلة لكل طرف."""
    _ensure_tab3_locked_text_defaults()
    spec = TAB3_LOCKED_TEXT_BY_ID[field_id]
    rev = int(st.session_state.get(spec["rev"]) or 0)
    widget_key = _tab3_text_widget_key(field_id)
    saved_now = _read_tab3_saved_text(field_id)
    if widget_key not in st.session_state:
        st.session_state[widget_key] = saved_now
    elif not _tab3_text_is_manual(field_id) and str(st.session_state.get(widget_key) or "") != saved_now:
        st.session_state[widget_key] = saved_now
    if field_id == "technical_description":
        head_l, head_m, head_r = st.columns([3.0, 2.0, 1.6])
    else:
        head_l, head_r = st.columns([3.4, 1.8])
        head_m = None
    with head_r:
        if _tab3_text_is_manual(field_id):
            st.caption("🔒 تعديل يدوي")
        btn_a, btn_b = st.columns(2)
        with btn_a:
            if st.button(
                "استعادة تلقائية",
                key=f"restore_auto_{field_id}_{rev}",
                use_container_width=True,
            ):
                lock_key, cleared_key, text_key = _tab3_guard_keys(field_id)
                st.session_state[spec["manual"]] = False
                if lock_key:
                    st.session_state[lock_key] = False
                    st.session_state[cleared_key] = False
                    st.session_state.pop(text_key, None)
                if field_id == "accident_results":
                    restored = _strip_results_lead_in(build_accident_results_text())
                    _write_tab3_saved_text(field_id, restored, mark_manual=False)
                    st.session_state.pop("results_data_fingerprint", None)
                    _bump_tab3_text_rev(field_id)
                elif field_id == "technical_description":
                    st.session_state.pop("tab3_content_fingerprint", None)
                    try:
                        apply_full_accident_narrative(force=True)
                    except Exception:
                        st.session_state["_pending_full_narrative_force"] = True
                else:
                    st.session_state.pop("tab3_content_fingerprint", None)
                    _bump_tab3_text_rev(field_id)
                st.rerun()
        with btn_b:
            if st.button(
                "🗑️ مسح النص",
                key=f"clear_text_{field_id}_{rev}",
                use_container_width=True,
            ):
                clear_tab3_locked_text(field_id)
                st.rerun()
    if head_m is not None:
        with head_m:
            if st.button(
                "🔄 توليد الصياغة الفنية الكاملة للحادث تلقائياً",
                key=f"regen_full_narrative_{rev}",
                use_container_width=True,
            ):
                try:
                    apply_full_accident_narrative(force=True)
                except Exception:
                    st.session_state["_pending_full_narrative_force"] = True
                st.rerun()
    with head_l:
        st.text_area(
            label,
            key=widget_key,
            height=height,
            on_change=_make_tab3_text_on_change(field_id, widget_key),
        )
    # حافظ على المرآة بعد الرسم. التهيئة الفارغة لا تُقفل، والمسح الصريح يبقى فارغاً.
    widget_val = st.session_state.get(widget_key, _read_tab3_saved_text(field_id))
    if (
        not _tab3_text_is_manual(field_id)
        and _is_blank_form_value(widget_val)
        and not _is_blank_form_value(_read_tab3_saved_text(field_id))
    ):
        widget_val = _read_tab3_saved_text(field_id)
    _write_tab3_saved_text(
        field_id,
        widget_val,
        mark_manual=True if _tab3_text_is_locked(field_id) or _tab3_text_is_cleared(field_id) else None,
    )
    return _read_tab3_saved_text(field_id)



def _clear_zero_ratio_liability_reasons(p1_ratio: int, p2_ratio: int) -> None:
    """إذا أصبحت نسبة أي طرف 0% امسح أسباب إدانته من الحقل والظل والتقرير."""
    changed = False
    for field_id, ratio in (("p1_reasons", p1_ratio), ("p2_reasons", p2_ratio)):
        if int(ratio or 0) > 0:
            continue
        current = str(_read_tab3_saved_text(field_id) or "")
        if current.strip():
            clear_tab3_locked_text(field_id)
            changed = True
        else:
            # نسبة 0% مسح مقصود، وليس تهيئة فارغة
            _lock_key, _cleared_key, _text_key = _tab3_guard_keys(field_id)
            if _cleared_key:
                st.session_state[_cleared_key] = True
                st.session_state[_lock_key] = False
                st.session_state[_text_key] = ""
            _write_tab3_saved_text(field_id, "", mark_manual=True)
            shadow = st.session_state.get("_PERMANENT_FORM_DATA_")
            spec = TAB3_LOCKED_TEXT_BY_ID.get(field_id)
            if isinstance(shadow, dict) and spec:
                if shadow.get(spec["saved"]) not in ("", None) or shadow.get(field_id) not in ("", None):
                    shadow[spec["saved"]] = ""
                    shadow[field_id] = ""
                    shadow[spec["manual"]] = True
                    st.session_state["_PERMANENT_FORM_DATA_"] = shadow
                    changed = True
    if changed:
        st.session_state.pop("liability_html", None)
        st.session_state.pop(SAVED_OPINION_TEXT, None)


def _sync_expired_license_reasons(p1_ratio=None, p2_ratio=None) -> None:
    """أدرج سطر الرخصة المنتهية في أسباب الطرف إن كانت نسبته أكبر من صفر، واحذفه عند العودة إلى مؤهل."""
    if p1_ratio is None:
        try:
            p1_ratio = int(st.session_state.get("p1_ratio") or 0)
        except (TypeError, ValueError):
            p1_ratio = 0
    if p2_ratio is None:
        try:
            p2_ratio = int(st.session_state.get("p2_ratio") or 0)
        except (TypeError, ValueError):
            p2_ratio = 0
    try:
        drivers = _party_rows_for_liability(st.session_state.get("parties") or [])
    except Exception:
        drivers = []
    for idx, ratio, field in ((1, int(p1_ratio or 0), "p1_reasons"), (2, int(p2_ratio or 0), "p2_reasons")):
        party = drivers[idx - 1] if idx - 1 < len(drivers) else None
        try:
            current = _read_tab3_saved_text(field)
        except Exception:
            current = str(st.session_state.get(field) or "")
        kept = [
            ln for ln in str(current or "").splitlines()
            if not _reason_line_is_expired_license(ln)
        ]
        expired = bool(party) and _is_expired_license_driver(party)
        if expired and ratio > 0:
            kept.append(EXPIRED_LICENSE_OFFICIAL_LINE)
        new_text = "\n".join(ln for ln in kept if str(ln).strip()).strip()
        widget_key = ""
        try:
            widget_key = _tab3_text_widget_key(field)
        except Exception:
            widget_key = ""
        widget_now = str(st.session_state.get(widget_key) or "") if widget_key else ""
        if new_text == str(current or "").strip() and (not widget_key or widget_now.strip() == new_text):
            continue
        try:
            _write_tab3_saved_text(field, new_text, mark_manual=None)
        except Exception:
            st.session_state[field] = new_text
        if widget_key:
            try:
                st.session_state[widget_key] = new_text
            except Exception:
                pass
        st.session_state.pop("liability_html", None)
        try:
            st.session_state.pop(SAVED_OPINION_TEXT, None)
        except Exception:
            pass


def _sync_insurance_8c_reasons(p1_ratio=None, p2_ratio=None) -> None:
    """أدرج 8/ج بصفته مالكاً فقط عند السائق المالك، واحذفها من مخالفات السائق غير المالك."""
    if p1_ratio is None:
        try:
            p1_ratio = int(st.session_state.get("p1_ratio") or 0)
        except (TypeError, ValueError):
            p1_ratio = 0
    if p2_ratio is None:
        try:
            p2_ratio = int(st.session_state.get("p2_ratio") or 0)
        except (TypeError, ValueError):
            p2_ratio = 0
    for idx, ratio, field in ((1, int(p1_ratio or 0), "p1_reasons"), (2, int(p2_ratio or 0), "p2_reasons")):
        veh = _vehicle_for_liability_slot(idx)
        try:
            current = _read_tab3_saved_text(field)
        except Exception:
            current = str(st.session_state.get(field) or "")
        kept = [
            ln for ln in str(current or "").splitlines()
            if not _reason_line_is_insurance_8c(ln)
        ]
        if _vehicle_is_uninsured(veh) and _vehicle_driver_is_owner(veh) and ratio > 0:
            kept.append(INSURANCE_OWNER_DRIVER_LINE)
        new_text = "\n".join(ln for ln in kept if str(ln).strip()).strip()
        widget_key = ""
        try:
            widget_key = _tab3_text_widget_key(field)
        except Exception:
            widget_key = ""
        widget_now = str(st.session_state.get(widget_key) or "") if widget_key else ""
        if new_text == str(current or "").strip() and (not widget_key or widget_now.strip() == new_text):
            continue
        try:
            _write_tab3_saved_text(field, new_text, mark_manual=None)
        except Exception:
            st.session_state[field] = new_text
        if widget_key:
            try:
                st.session_state[widget_key] = new_text
            except Exception:
                pass
        st.session_state.pop("liability_html", None)
        try:
            st.session_state.pop(SAVED_OPINION_TEXT, None)
        except Exception:
            pass


def _speed_int(value) -> int:
    try:
        if value is None or value == "":
            return 0
        return int(value)
    except (TypeError, ValueError):
        return 0


def _match_speed_band(limit, actual) -> dict | None:
    """شريحة جدول (8/1) للطرق 120 فأقل، وجدول (8/2) لطريق 140. الفرق = الفعلية − النظامية."""
    road = _speed_int(limit)
    driven = _speed_int(actual)
    if road <= 0 or driven <= 0:
        return None
    excess = driven - road
    if excess <= 0:
        return None
    table = "8/2" if road >= 140 else "8/1"
    bands = _SPEED_BANDS_8_2 if table == "8/2" else _SPEED_BANDS_8_1
    ceiling = 30 if table == "8/2" else 50
    found = None
    for low, high, para, body in bands:
        if excess > low and (high is None or excess <= high):
            found = (para, body)
            break
    return {
        "table": table,
        "para": None if found is None else found[0],
        "body": "" if found is None else found[1],
        "excess": excess,
        "limit": road,
        "actual": driven,
        "ceiling": ceiling,
        "over_ceiling": bool(found and excess > ceiling),
    }


def _speed_scope_slots() -> list[int]:
    scope = str(st.session_state.get(PERSISTED_SPEED_SCOPE) or SPEED_SCOPE_NONE)
    slots = []
    if scope in (SPEED_SCOPE_P1, SPEED_SCOPE_BOTH):
        slots.append(1)
    if scope in (SPEED_SCOPE_P2, SPEED_SCOPE_BOTH):
        slots.append(2)
    return slots


def _speed_slot_values(idx: int) -> tuple[int, int, str]:
    if int(idx) == 1:
        limit = st.session_state.get(PERSISTED_SPEED_P1_LIMIT)
        actual = st.session_state.get(PERSISTED_SPEED_P1_ACTUAL)
        proof = st.session_state.get(PERSISTED_SPEED_P1_PROOF) or SPEED_PROOF_STATEMENT
    else:
        limit = st.session_state.get(PERSISTED_SPEED_P2_LIMIT)
        actual = st.session_state.get(PERSISTED_SPEED_P2_ACTUAL)
        proof = st.session_state.get(PERSISTED_SPEED_P2_PROOF) or SPEED_PROOF_STATEMENT
    if proof not in SPEED_PROOF_OPTIONS:
        proof = SPEED_PROOF_STATEMENT
    return _speed_int(limit), _speed_int(actual), proof


def _speed_proof_phrase(proof: str) -> str:
    if proof == SPEED_PROOF_INSPECTION:
        return "حسب الرصد والمعاينة الفنية"
    return "حسب إفادته"


def _speed_actor(idx: int) -> str:
    return "قائد المركبة الأولى" if int(idx) == 1 else "قائد المركبة الثانية"


def _speed_violation_line_for_slot(idx: int) -> str:
    if int(idx) not in _speed_scope_slots():
        return ""
    limit, actual, proof = _speed_slot_values(idx)
    band = _match_speed_band(limit, actual)
    if not band or not band.get("para"):
        return ""
    return (
        f"المادة (68) الفقرة (8) من نظام المرور والفقرة ({band['para']}) من جدول المخالفات رقم ({band['table']}) الملحق بالنظام، "
        f"والتي تنص على: ( {band['body']} )؛ وذلك {_speed_proof_phrase(proof)} بقيادة مركبته بسرعة ({band['actual']}) كلم/ساعة "
        f"على طريق محددة سرعته النظامية بـ ({band['limit']}) كلم/ساعة."
    )


def _speed_records() -> list[dict]:
    rows = []
    for idx in _speed_scope_slots():
        limit, actual, proof = _speed_slot_values(idx)
        band = _match_speed_band(limit, actual)
        if not band:
            continue
        band = dict(band)
        band["idx"] = idx
        band["proof"] = proof
        rows.append(band)
    return rows


def _taaddi_conduct_triggers() -> list[str]:
    ids = {str(item) for item in (st.session_state.get("selected_articles") or [])}
    labels = []
    art_map = globals().get("TRAFFIC_LAW_BY_ID") or {}
    if isinstance(art_map, dict):
        for aid in ids:
            art = art_map.get(aid)
            if isinstance(art, dict):
                labels.append(str(art.get("label") or ""))
    blob = " ".join((
        str(st.session_state.get("p1_acc_cause") or ""),
        str(st.session_state.get(SAVED_ACC_CAUSE) or ""),
        " ".join(labels),
    ))
    found = []
    if "art_50_red_light" in ids or "ضوء أحمر" in blob or "إشارة حمراء" in blob:
        found.append("تجاوز إشارة المرور الضوئية أثناء الضوء الأحمر")
    if "art_53_wrong_way" in ids or "عكس السير" in blob or "الاتجاه المعاكس لحركة السير" in blob:
        found.append("قيادة المركبة بالاتجاه المعاكس لحركة السير")
    if "art_69_drifting" in ids or "تفحيط" in blob:
        found.append("ممارسة التفحيط أو الاستعراض بالمركبة")
    if any(token in blob for token in ("مسكر", "مخدر", "تحت تأثير")):
        found.append("قيادة المركبة تحت تأثير مسكر أو مخدر")
    return found


def _accident_is_casualty() -> bool:
    try:
        deaths = int(st.session_state.get("p1_acc_deaths") or 0)
    except (TypeError, ValueError):
        deaths = 0
    try:
        injuries = int(st.session_state.get("p1_acc_injuries") or 0)
    except (TypeError, ValueError):
        injuries = 0
    if deaths > 0 or injuries > 0:
        return True
    nature = str(
        st.session_state.get(PERSISTED_ACCIDENT_CLASSIFICATION)
        or st.session_state.get("accident_nature")
        or st.session_state.get("acc_nature_sel")
        or ""
    )
    return any(token in nature for token in ("وفاة", "إصاب", "دهس", "جسيم"))


def _speed_over_ceiling() -> bool:
    return any(bool(row.get("over_ceiling")) for row in _speed_records())


def _suggest_taaddi_mode() -> str:
    if _speed_over_ceiling() or _taaddi_conduct_triggers():
        return TAADDI_ESTABLISHED
    if _accident_is_casualty():
        return TAADDI_ABSENT
    return TAADDI_HIDDEN


def _road_ceiling_phrase(table: str) -> tuple[str, int]:
    if table == "8/2":
        return "الطرق المحددة سرعتها بـ (140 كلم/ساعة)", 30
    return "الطرق المحددة سرعتها بـ (120 كلم/ساعة فأقل)", 50


def _build_taaddi_conclusion(mode: str | None = None) -> str:
    mode = str(mode if mode is not None else st.session_state.get(PERSISTED_TAADDI_MODE) or "")
    if mode == TAADDI_HIDDEN:
        return ""
    records = [row for row in _speed_records() if row.get("para")]
    if mode == TAADDI_ESTABLISHED:
        bits = []
        for row in records:
            if not row.get("over_ceiling"):
                continue
            road, ceiling = _road_ceiling_phrase(row["table"])
            bits.append(
                f"تجاوز السرعة من {_speed_actor(row['idx'])} بواقع ({row['excess']}) كلم/ساعة فوق سرعة الطريق المحددة بـ ({row['limit']}) كلم/ساعة، "
                f"وهو ما زاد على ({ceiling}) كلم/ساعة في {road}"
            )
        bits.extend(_taaddi_conduct_triggers())
        reason = "، و".join(bits) or "ثبوت إحدى حالات التعدي أو التفريط المنصوص عليها نظاماً"
        return (
            "التكييف النظامي للتعدي والتفريط (المادة 62): وبفحص وقائع الحادث استناداً إلى المادة (62) من نظام المرور والفقرة (62/1) من لائحته التنفيذية، "
            f"تبيّن ثبوت حالة تعدٍّ أو تفريط موجبة للوصف الجنائي المشدد في هذه القضية؛ وذلك لـ{reason}."
        )
    under = [row for row in records if not row.get("over_ceiling")]
    if under and len(under) == len(records):
        clauses = []
        for row in under:
            road, ceiling = _road_ceiling_phrase(row["table"])
            admitted = (
                "الثابت بالرصد والمعاينة الفنية على"
                if row.get("proof") == SPEED_PROOF_INSPECTION
                else "المقرّ به من"
            )
            clauses.append(
                f"مقدار تجاوز السرعة {admitted} {_speed_actor(row['idx'])} "
                f"(بواقع {row['excess']} كلم/ساعة فوق سرعة الطريق المحددة بـ {row['limit']} كلم/ساعة) "
                f"لم يتجاوز الحد النظامي الموجب للتعدي والتفريط في {road} وهو ما زاد على ({ceiling}) كلم/ساعة"
            )
        joined = "، و".join(clauses)
        return (
            "التكييف النظامي للتعدي والتفريط (المادة 62): وبفحص وقائع الحادث استناداً إلى المادة (62) من نظام المرور والفقرة (62/1) من لائحته التنفيذية، "
            "تبيّن انتفاء حالات التعدي أو التفريط الموجبة للوصف الجنائي المشدد في هذه القضية؛ إذ إن "
            f"{joined}، كما خلت الواقعة من سائر صور التعدي والتفريط المنصوص عليها نظاماً."
        )
    return (
        "التكييف النظامي للتعدي والتفريط (المادة 62): وبفحص وقائع الحادث ومعاينته الفنية استناداً إلى المادة (62) من نظام المرور والفقرة (62/1) من لائحته التنفيذية، "
        "تبيّن انتفاء حالات التعدي أو التفريط المنصوص عليها نظاماً في هذه القضية، وانحصار المسؤولية في نطاق الخطأ المروري وفق النسب الموضحة أعلاه."
    )


def _refresh_taaddi_autotext() -> None:
    if st.session_state.get(PERSISTED_TAADDI_TEXT_MANUAL):
        return
    mode = str(st.session_state.get(PERSISTED_TAADDI_MODE) or "")
    if mode == TAADDI_HIDDEN:
        return
    st.session_state[PERSISTED_TAADDI_TEXT] = _build_taaddi_conclusion(mode)


def _sync_speed_violation_reasons(p1_ratio=None, p2_ratio=None) -> None:
    """أدرج بند تجاوز السرعة في أسباب الطرف صاحب النسبة الأكبر من صفر، واحذفه عند إلغاء الرصد."""
    if p1_ratio is None:
        try:
            p1_ratio = int(st.session_state.get("p1_ratio") or 0)
        except (TypeError, ValueError):
            p1_ratio = 0
    if p2_ratio is None:
        try:
            p2_ratio = int(st.session_state.get("p2_ratio") or 0)
        except (TypeError, ValueError):
            p2_ratio = 0
    for idx, ratio, field in ((1, int(p1_ratio or 0), "p1_reasons"), (2, int(p2_ratio or 0), "p2_reasons")):
        try:
            current = _read_tab3_saved_text(field)
        except Exception:
            current = str(st.session_state.get(field) or "")
        kept = [ln for ln in str(current or "").splitlines() if not _reason_line_is_speed_excess(ln)]
        if ratio > 0:
            line = _speed_violation_line_for_slot(idx)
            if line:
                kept.append(line)
        new_text = "\n".join(ln for ln in kept if str(ln).strip()).strip()
        widget_key = ""
        try:
            widget_key = _tab3_text_widget_key(field)
        except Exception:
            widget_key = ""
        widget_now = str(st.session_state.get(widget_key) or "") if widget_key else ""
        if new_text == str(current or "").strip() and (not widget_key or widget_now.strip() == new_text):
            continue
        try:
            _write_tab3_saved_text(field, new_text, mark_manual=None)
        except Exception:
            st.session_state[field] = new_text
        if widget_key:
            try:
                st.session_state[widget_key] = new_text
            except Exception:
                pass
        st.session_state.pop("liability_html", None)
        try:
            st.session_state.pop(SAVED_OPINION_TEXT, None)
        except Exception:
            pass


def _persist_speed_inputs_from_widgets() -> None:
    ss = st.session_state
    mapping = (
        ("speed_scope_sel", PERSISTED_SPEED_SCOPE),
        ("speed_p1_limit", PERSISTED_SPEED_P1_LIMIT),
        ("speed_p1_actual", PERSISTED_SPEED_P1_ACTUAL),
        ("speed_p1_proof", PERSISTED_SPEED_P1_PROOF),
        ("speed_p2_limit", PERSISTED_SPEED_P2_LIMIT),
        ("speed_p2_actual", PERSISTED_SPEED_P2_ACTUAL),
        ("speed_p2_proof", PERSISTED_SPEED_P2_PROOF),
    )
    for widget, shadow in mapping:
        if widget in ss:
            ss[shadow] = ss.get(widget)


def _on_speed_inputs_change() -> None:
    _persist_speed_inputs_from_widgets()


def _on_taaddi_mode_change() -> None:
    st.session_state[PERSISTED_TAADDI_MODE] = st.session_state.get("taaddi_mode_sel")
    st.session_state[PERSISTED_TAADDI_MODE_MANUAL] = True


def _on_taaddi_text_change() -> None:
    st.session_state[PERSISTED_TAADDI_TEXT] = str(st.session_state.get("taaddi_conclusion_ta") or "")
    st.session_state[PERSISTED_TAADDI_TEXT_MANUAL] = True


def _prime_shadow_widget(widget: str, shadow: str, default):
    if widget not in st.session_state:
        stored = st.session_state.get(shadow, default)
        st.session_state[widget] = default if stored is None else stored


def _speed_slot_caption(idx: int) -> str:
    limit, actual, _proof = _speed_slot_values(idx)
    band = _match_speed_band(limit, actual)
    who = "الطرف الأول" if idx == 1 else "الطرف الثاني"
    if not band:
        return f"{who}: أدخل السرعة النظامية وسرعة المركبة لاحتساب الفرق."
    if not band.get("para"):
        return (
            f"{who}: الفرق {band['excess']} كم/س على طريق {band['limit']} كم/س — "
            "لم يبلغ أول شريحة في الجدول، فلا يُدرج بند سرعة."
        )
    ceiling_note = "بلغ سقف التعدي والتفريط" if band.get("over_ceiling") else f"دون سقف التعدي ({band['ceiling']} كم/س)"
    return (
        f"{who}: الفرق {band['excess']} كم/س — جدول ({band['table']}) — الفقرة ({band['para']}) — {ceiling_note}."
    )


def _render_speed_taaddi_card() -> None:
    """بطاقة ثابتة تحت أسباب تحديد المسؤولية. القيم في مفاتيح الظل لا في مفاتيح الودجات."""
    ss = st.session_state
    ss.setdefault(PERSISTED_SPEED_SCOPE, SPEED_SCOPE_NONE)
    ss.setdefault(PERSISTED_SPEED_P1_PROOF, SPEED_PROOF_STATEMENT)
    ss.setdefault(PERSISTED_SPEED_P2_PROOF, SPEED_PROOF_STATEMENT)
    if not ss.get(PERSISTED_TAADDI_MODE_MANUAL):
        ss[PERSISTED_TAADDI_MODE] = _suggest_taaddi_mode()
    elif ss.get(PERSISTED_TAADDI_MODE) not in TAADDI_MODE_OPTIONS:
        ss[PERSISTED_TAADDI_MODE] = TAADDI_ABSENT if _accident_is_casualty() else TAADDI_HIDDEN
    _refresh_taaddi_autotext()
    _prime_shadow_widget("speed_scope_sel", PERSISTED_SPEED_SCOPE, SPEED_SCOPE_NONE)
    if not ss.get(PERSISTED_TAADDI_MODE_MANUAL):
        ss["taaddi_mode_sel"] = ss.get(PERSISTED_TAADDI_MODE) or TAADDI_HIDDEN
    else:
        _prime_shadow_widget("taaddi_mode_sel", PERSISTED_TAADDI_MODE, ss.get(PERSISTED_TAADDI_MODE) or TAADDI_HIDDEN)
    with st.container(border=True):
        st.markdown("##### ⚖️ قاعدة السرعة والتكييف النظامي للتعدي والتفريط (المادة 62)")
        st.caption("جزء أ — إثبات السرعة المحددة والفعلية (اختياري لكل طرف)")
        speed_scope_options = list(SPEED_SCOPE_OPTIONS)
        if _session_liability_case_kind() == "single":
            speed_scope_options = [SPEED_SCOPE_NONE, SPEED_SCOPE_P1]
            if str(ss.get("speed_scope_sel") or "") not in speed_scope_options:
                ss["speed_scope_sel"] = SPEED_SCOPE_NONE
            if str(ss.get(PERSISTED_SPEED_SCOPE) or "") not in speed_scope_options:
                ss[PERSISTED_SPEED_SCOPE] = SPEED_SCOPE_NONE
        st.selectbox(
            "الطرف الذي سُجّل عليه تجاوز سرعة",
            options=speed_scope_options,
            key="speed_scope_sel",
            on_change=_on_speed_inputs_change,
        )
        scope = str(ss.get("speed_scope_sel") or SPEED_SCOPE_NONE)
        if scope in (SPEED_SCOPE_P1, SPEED_SCOPE_BOTH):
            _prime_shadow_widget("speed_p1_limit", PERSISTED_SPEED_P1_LIMIT, 0)
            _prime_shadow_widget("speed_p1_actual", PERSISTED_SPEED_P1_ACTUAL, 0)
            _prime_shadow_widget("speed_p1_proof", PERSISTED_SPEED_P1_PROOF, SPEED_PROOF_STATEMENT)
            c1, c2, c3 = st.columns(3)
            c1.number_input("سرعة طريق الطرف الأول (كم/س)", min_value=0, max_value=400, step=1, key="speed_p1_limit", on_change=_on_speed_inputs_change)
            c2.number_input("سرعة مركبة الطرف الأول (كم/س)", min_value=0, max_value=400, step=1, key="speed_p1_actual", on_change=_on_speed_inputs_change)
            c3.selectbox("مستند الإثبات — الطرف الأول", options=list(SPEED_PROOF_OPTIONS), key="speed_p1_proof", on_change=_on_speed_inputs_change)
            st.caption(_speed_slot_caption(1))
        if scope in (SPEED_SCOPE_P2, SPEED_SCOPE_BOTH) and _session_liability_case_kind() != "single":
            _prime_shadow_widget("speed_p2_limit", PERSISTED_SPEED_P2_LIMIT, 0)
            _prime_shadow_widget("speed_p2_actual", PERSISTED_SPEED_P2_ACTUAL, 0)
            _prime_shadow_widget("speed_p2_proof", PERSISTED_SPEED_P2_PROOF, SPEED_PROOF_STATEMENT)
            c1, c2, c3 = st.columns(3)
            c1.number_input("سرعة طريق الطرف الثاني (كم/س)", min_value=0, max_value=400, step=1, key="speed_p2_limit", on_change=_on_speed_inputs_change)
            c2.number_input("سرعة مركبة الطرف الثاني (كم/س)", min_value=0, max_value=400, step=1, key="speed_p2_actual", on_change=_on_speed_inputs_change)
            c3.selectbox("مستند الإثبات — الطرف الثاني", options=list(SPEED_PROOF_OPTIONS), key="speed_p2_proof", on_change=_on_speed_inputs_change)
            st.caption(_speed_slot_caption(2))
        st.caption("جزء ب — قاعدة خاتمة التعدي والتفريط (المادة 62 واللائحة 62/1)")
        mode_col, auto_col = st.columns([4, 1.2])
        mode_col.selectbox(
            "حالة التعدي والتفريط",
            options=list(TAADDI_MODE_OPTIONS),
            format_func=lambda key: str(key).replace(" أو ", " و "),
            key="taaddi_mode_sel",
            on_change=_on_taaddi_mode_change,
        )
        with auto_col:
            st.caption(" ")
            if st.button("اقتراح تلقائي", key="taaddi_mode_auto", use_container_width=True):
                ss[PERSISTED_TAADDI_MODE_MANUAL] = False
                ss[PERSISTED_TAADDI_TEXT_MANUAL] = False
                ss.pop("taaddi_mode_sel", None)
                ss.pop("taaddi_conclusion_ta", None)
                st.rerun()
        mode_now = str(ss.get("taaddi_mode_sel") or "")
        if mode_now != TAADDI_HIDDEN:
            if not ss.get(PERSISTED_TAADDI_TEXT_MANUAL):
                ss["taaddi_conclusion_ta"] = str(ss.get(PERSISTED_TAADDI_TEXT) or "")
            else:
                _prime_shadow_widget("taaddi_conclusion_ta", PERSISTED_TAADDI_TEXT, ss.get(PERSISTED_TAADDI_TEXT) or "")
            st.text_area(
                "خاتمة التكييف النظامي (تُطبع أسفل صندوق الرأي والمسؤولية)",
                key="taaddi_conclusion_ta",
                height=150,
                on_change=_on_taaddi_text_change,
            )
            if ss.get(PERSISTED_TAADDI_TEXT_MANUAL):
                st.caption("🔒 الخاتمة معدّلة يدوياً ولن تُستبدل حتى تضغط «اقتراح تلقائي».")
    _persist_speed_inputs_from_widgets()
    if "taaddi_mode_sel" in ss:
        ss[PERSISTED_TAADDI_MODE] = ss.get("taaddi_mode_sel")
    if "taaddi_conclusion_ta" in ss and ss.get(PERSISTED_TAADDI_TEXT_MANUAL):
        ss[PERSISTED_TAADDI_TEXT] = str(ss.get("taaddi_conclusion_ta") or "")


def _taaddi_closing_html() -> str:
    mode = str(st.session_state.get(PERSISTED_TAADDI_MODE) or "")
    if mode not in (TAADDI_ABSENT, TAADDI_ESTABLISHED):
        return ""
    if st.session_state.get(PERSISTED_TAADDI_TEXT_MANUAL):
        text = str(st.session_state.get(PERSISTED_TAADDI_TEXT) or "").strip()
    else:
        text = _build_taaddi_conclusion(mode).strip()
        st.session_state[PERSISTED_TAADDI_TEXT] = text
    if not text:
        return ""
    safe = html.escape(text).replace("\n", "<br>")
    return (
        "<hr class='liability-taaddi-rule' style='border:0;border-top:1px solid #94a3b8;margin:16px 0 10px;' />"
        f"<div class='liability-taaddi-close' style='font-size:13px;line-height:1.9;color:#1e293b;'>{safe}</div>"
    )


def _write_araq_speed_defaults() -> None:
    st.session_state[PERSISTED_SPEED_SCOPE] = SPEED_SCOPE_P2
    st.session_state[PERSISTED_SPEED_P2_LIMIT] = 80
    st.session_state[PERSISTED_SPEED_P2_ACTUAL] = 120
    st.session_state[PERSISTED_SPEED_P2_PROOF] = SPEED_PROOF_STATEMENT
    st.session_state[PERSISTED_TAADDI_MODE_MANUAL] = False
    st.session_state[PERSISTED_TAADDI_TEXT_MANUAL] = False
    st.session_state[PERSISTED_TAADDI_MODE] = TAADDI_ABSENT
    st.session_state[PERSISTED_TAADDI_TEXT] = _build_taaddi_conclusion(TAADDI_ABSENT)


def _maybe_apply_araq_speed_rule() -> None:
    """مرة واحدة على حادث طريق عرق الحالي إن لم تُضبط قاعدة السرعة بعد."""
    if st.session_state.get("_araq_speed_rule_once"):
        return
    number = str(
        st.session_state.get(SAVED_ACC_NUMBER)
        or st.session_state.get("p1_acc_number")
        or ""
    ).strip()
    if number != "6003519812":
        return
    st.session_state["_araq_speed_rule_once"] = True
    if st.session_state.get(PERSISTED_SPEED_SCOPE):
        return
    _write_araq_speed_defaults()
    try:
        _sync_speed_violation_reasons()
    except Exception:
        pass


def _set_tab3_generated_text(field_id: str, generated: str) -> bool:
    """ولّد إلى saved_* فقط إن لم يكن النص مقفولاً يدوياً."""
    if _tab3_text_is_manual(field_id):
        return False
    current = _read_tab3_saved_text(field_id)
    kept = _extract_marked_block(current)
    merged = _upsert_marked_block(str(generated or ""), kept)
    _write_tab3_saved_text(field_id, merged, mark_manual=False)
    return True


def compute_tab3_content_fingerprint() -> tuple:
    """بصمة المواد + القرائن + النسب — إعادة توليد كيفية الوقوع والرأي فقط عند تغيّرها."""
    articles = tuple(st.session_state.get("selected_articles") or [])
    try:
        findings = json.dumps(
            st.session_state.get("video_findings") or [],
            ensure_ascii=False,
            sort_keys=True,
            default=str,
        )
    except Exception:
        findings = str(st.session_state.get("video_findings") or [])
    evidence = (
        str(st.session_state.get("has_video") or ""),
        findings,
        str(st.session_state.get("video_injected_text") or ""),
        str(st.session_state.get("video_timestamp") or ""),
        str(st.session_state.get("video_custom_notes") or ""),
    )
    ratios = (
        str(st.session_state.get(SAVED_LIABILITY_RATIO_SELECT) or st.session_state.get("liability_ratio_select") or ""),
        int(st.session_state.get("p1_ratio") or 0),
        int(st.session_state.get("p2_ratio") or 0),
        bool(st.session_state.get(LIABILITY_RATIO_IS_MANUAL)),
    )
    return (articles, evidence, ratios)


def compute_results_data_fingerprint() -> tuple:
    """بصمة بيانات الأطراف/المركبات والبنود الإضافية لتوليد نتائج الحادث."""
    parties = st.session_state.get("parties") or []
    vehicles = st.session_state.get("vehicles") or []
    party_sig = tuple(
        (
            str(p.get("الطرف") or ""),
            str(p.get("الاسم") or ""),
            str(p.get("المشاركة") or ""),
            str(p.get("الحالة") or ""),
            str(st.session_state.get(f"party_role_title_{idx}") or ""),
        )
        for idx, p in enumerate(parties, start=1)
        if isinstance(p, dict)
    )
    vehicle_sig = tuple(
        (
            str(v.get("الطرف") or ""),
            str(v.get("نوع المركبة") or ""),
            str(v.get("رقم اللوحة") or ""),
            str(v.get("الرقم التسلسلي") or ""),
            str(v.get("التأمين") or ""),
            _normalize_vehicle_ownership(v.get("ملكية المركبة")),
        )
        for v in vehicles
        if isinstance(v, dict)
    )
    extras = (
        bool(st.session_state.get(SAVED_HAS_ANIMALS)),
        str(st.session_state.get(SAVED_ANIMALS_DESC) or "").strip(),
        bool(st.session_state.get(SAVED_HAS_PROP)),
        str(st.session_state.get(SAVED_PROP_DESC) or "").strip(),
    )
    companion_map = st.session_state.get(COMPANION_VEHICLE_MAP_KEY) or {}
    companion_sig = tuple(sorted((str(key), str(value)) for key, value in companion_map.items())) if isinstance(companion_map, dict) else ()
    return (party_sig, vehicle_sig, extras, companion_sig)


COMPANION_VEHICLE_MAP_KEY = "_persisted_companion_vehicles"


def _is_companion_role(role) -> bool:
    text = _clean_party_text(role)
    if not text or "مشاة" in text or "عابر" in text:
        return False
    return "مرافق" in text or "راكب" in text


def _actual_driver_vehicle_choices(parties=None) -> list:
    """المركبات الفعلية = صفوف السائقين فقط، بالترتيب، بلا ربط برقم صف الطرف."""
    parties = list(parties if parties is not None else (st.session_state.get("parties") or []))
    drivers = [p for p in parties if isinstance(p, dict) and not _is_non_driver_role(p.get("المشاركة"))]
    choices = []
    for index, _driver in enumerate(drivers, start=1):
        ordinal = _VEHICLE_ORDINALS_AR.get(index, str(index))
        choices.append((index, f"المركبة {ordinal}"))
    if not choices:
        choices.append((1, "المركبة الأولى"))
    return choices


def _remember_companion_vehicle(party_row: dict, ordinal: int, parties=None) -> None:
    saved = dict(st.session_state.get(COMPANION_VEHICLE_MAP_KEY) or {})
    label = _canonical_party_label((party_row or {}).get("الطرف")) or str((party_row or {}).get("الطرف") or "").strip()
    name = str((party_row or {}).get("الاسم") or "").strip()
    choices = _actual_driver_vehicle_choices(parties)
    valid = {number for number, _label in choices}
    try:
        number = int(ordinal)
    except (TypeError, ValueError):
        number = 1
    if number not in valid:
        number = 1 if 1 in valid else choices[0][0]
    if label:
        saved[label] = number
    if name:
        saved[name] = number
    st.session_state[COMPANION_VEHICLE_MAP_KEY] = saved
    if isinstance(party_row, dict):
        party_row["vehicle_index"] = max(0, number - 1)
        party_row["المركبة التابع لها"] = party_row["vehicle_index"]
    for bucket_key in ("parties", "p1_parties_records"):
        rows = st.session_state.get(bucket_key)
        if not isinstance(rows, list):
            continue
        for item in rows:
            if not isinstance(item, dict):
                continue
            same_label = label and _canonical_party_label(item.get("الطرف")) == label
            same_name = name and str(item.get("الاسم") or "").strip() == name
            if same_label or same_name:
                item["vehicle_index"] = max(0, number - 1)
                item["المركبة التابع لها"] = item["vehicle_index"]


def _lookup_companion_vehicle_ordinal(party_row: dict, parties=None) -> int:
    choices = _actual_driver_vehicle_choices(parties)
    valid = {number for number, _label in choices}
    saved = st.session_state.get(COMPANION_VEHICLE_MAP_KEY) or {}
    if not isinstance(saved, dict):
        saved = {}
    label = _canonical_party_label((party_row or {}).get("الطرف")) or str((party_row or {}).get("الطرف") or "").strip()
    name = str((party_row or {}).get("الاسم") or "").strip()
    raw = saved.get(label) if label else None
    if raw is None and name:
        raw = saved.get(name)
    try:
        number = int(raw)
    except (TypeError, ValueError):
        number = 1
    if number not in valid:
        number = 1 if 1 in valid else choices[0][0]
    return number


def _vehicle_ordinal_for_party_row(party_row: dict, parties=None) -> int:
    """رقم المركبة من السائقين فقط. المرافق يتبع مركبته المحفوظة، والمشاة بلا مركبة."""
    parties = list(parties if parties is not None else (st.session_state.get("parties") or []))
    role = str((party_row or {}).get("المشاركة") or "")
    if _is_pedestrian_party(party_row) or "مشاة" in role or "عابر" in role:
        return 0
    if _is_companion_role(role):
        return _lookup_companion_vehicle_ordinal(party_row, parties)
    party_label = _canonical_party_label((party_row or {}).get("الطرف")) or str((party_row or {}).get("الطرف") or "").strip()
    drivers = [p for p in parties if isinstance(p, dict) and not _is_non_driver_role(p.get("المشاركة"))]
    for index, driver in enumerate(drivers, start=1):
        if driver is party_row:
            return index
        driver_label = _canonical_party_label(driver.get("الطرف")) or str(driver.get("الطرف") or "").strip()
        if party_label and driver_label == party_label:
            return index
    return 1


def _party_result_role_name(party_index: int, party_row: dict) -> str:
    """صفة النتيجة من مركبة السائق أو مركبة المرافق المختارة، لا من رقم صف الطرف."""
    name = str(party_row.get("الاسم") or "").strip()
    participation = str(party_row.get("المشاركة") or "").strip()
    parties = list(st.session_state.get("parties") or [])
    if _is_pedestrian_party(party_row) or "مشاة" in participation or "عابر" in participation:
        return f"(مشاة) / {name}" if name else "(مشاة)"
    veh_ord = _vehicle_ordinal_for_party_row(party_row, parties)
    if veh_ord <= 0:
        return f"(مشاة) / {name}" if name else "(مشاة)"
    ord_ar = _VEHICLE_ORDINALS_AR.get(int(veh_ord) or 1, str(veh_ord))
    if _is_companion_role(participation):
        kind = "راكب" if "راكب" in participation and "مرافق" not in participation else "مرافق"
        role = f"{kind} المركبة {ord_ar}"
    else:
        party_label = _canonical_party_label(party_row.get("الطرف")) or str(party_row.get("الطرف") or "").strip()
        veh_type = ""
        for vehicle in (st.session_state.get("vehicles") or []):
            if isinstance(vehicle, dict) and _canonical_party_label(vehicle.get("الطرف")) == party_label:
                veh_type = _clean_title_fragment(vehicle.get("نوع المركبة"))
                break
        role = f"قائد المركبة {ord_ar}"
        if veh_type:
            role += f" ({veh_type})"
    if name and name not in role:
        return f"{role} / {name}"
    return role


def _touch_row_signature(rows, fields) -> str:
    bits = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        bits.append("|".join(str(row.get(field) or "") for field in fields))
    return "\n".join(bits)


def _reset_touch_keys(prefix: str, rows, fields) -> None:
    for index, row in enumerate(rows or []):
        if not isinstance(row, dict):
            continue
        for field in fields:
            st.session_state[f"{prefix}_{index}_{field}"] = str(row.get(field) or "")


def _touch_keys_missing(prefix: str, rows, fields) -> bool:
    for index, row in enumerate(rows or []):
        if not isinstance(row, dict):
            continue
        for field in fields:
            if f"{prefix}_{index}_{field}" not in st.session_state:
                return True
    return False


def _mark_casualty_counts_manual() -> None:
    st.session_state["_casualty_counts_manual"] = True


def _party_view_is_cards() -> bool:
    return str(st.session_state.get("p1_party_view_mode") or "📱 البطاقات") == "📱 البطاقات"


def _next_party_label(parties) -> str:
    used = {
        _canonical_party_label(row.get("الطرف"))
        for row in (parties or [])
        if isinstance(row, dict) and _clean_party_text(row.get("الطرف"))
    }
    for index in range(1, 21):
        label = _PARTY_LABELS.get(index, f"الطرف {index}")
        if label not in used:
            return label
    return f"الطرف {len(used) + 1}"


def _blank_party_row(label: str) -> dict:
    return {
        "الطرف": label,
        "الاسم": "",
        "الهوية": "",
        "الجنسية": "",
        "الجوال": "",
        "العمر": "",
        "المشاركة": "سائق",
        "الحالة": "سليم",
        "التأهيل": "مؤهل للقيادة",
    }


def _driver_labels(parties) -> list[str]:
    labels = []
    for row in parties or []:
        if not isinstance(row, dict) or _is_non_driver_role(row.get("المشاركة")):
            continue
        label = _canonical_party_label(row.get("الطرف"))
        if label and label not in labels:
            labels.append(label)
    return labels


def _reindex_companion_links(parties, previous_driver_labels: list[str] | None = None) -> list[dict]:
    current_drivers = _driver_labels(parties)
    previous = list(previous_driver_labels or current_drivers)
    saved = dict(st.session_state.get(COMPANION_VEHICLE_MAP_KEY) or {})
    updated = []
    for row in parties or []:
        if not isinstance(row, dict):
            continue
        item = dict(row)
        if _is_companion_role(item.get("المشاركة")):
            try:
                old_index = int(item.get("vehicle_index"))
            except (TypeError, ValueError):
                old_index = 0
            old_label = previous[old_index] if 0 <= old_index < len(previous) else ""
            if old_label and old_label in current_drivers:
                new_index = current_drivers.index(old_label)
            else:
                new_index = 0
            item["vehicle_index"] = new_index
            item["المركبة التابع لها"] = new_index
            ordinal = new_index + 1
            label = _canonical_party_label(item.get("الطرف")) or str(item.get("الطرف") or "").strip()
            name = str(item.get("الاسم") or "").strip()
            if label:
                saved[label] = ordinal
            if name:
                saved[name] = ordinal
        updated.append(item)
    st.session_state[COMPANION_VEHICLE_MAP_KEY] = saved
    return updated


def _commit_party_rows(rows, *, expand_index: int | None = None) -> None:
    previous_drivers = _driver_labels(st.session_state.get("parties") or [])
    normalized = _normalize_party_labels_list([dict(row) for row in (rows or []) if isinstance(row, dict)])
    normalized = _reindex_companion_links(normalized, previous_drivers)
    st.session_state.parties = normalized
    st.session_state.p1_parties_records = _clone_page1_value(normalized)
    st.session_state._live_parties_records = _clone_page1_value(normalized)
    aligned = _align_vehicles_to_non_pedestrian_parties(
        normalized,
        st.session_state.get("vehicles") or [],
        respect_deletions=True,
    )
    st.session_state.vehicles = aligned
    st.session_state.p1_vehicles_records = _clone_page1_value(aligned)
    st.session_state._live_vehicles_records = _clone_page1_value(aligned)
    vault = st.session_state.get("_p1_vault")
    if isinstance(vault, dict):
        vault["p1_parties_records"] = _clone_page1_value(normalized)
        vault["p1_vehicles_records"] = _clone_page1_value(aligned)
        vault["parties"] = _clone_page1_value(normalized)
        vault["vehicles"] = _clone_page1_value(aligned)
        st.session_state["_p1_vault"] = vault
    st.session_state.pop("p1_parties_editor", None)
    st.session_state.pop("p1_vehicles_editor", None)
    st.session_state.pop("_touch_party_sig", None)
    st.session_state.pop("_touch_vehicle_sig", None)
    if expand_index is not None:
        st.session_state["_party_card_expand"] = int(expand_index)


def _sync_touch_party_widgets_into_rows() -> None:
    fields = ("الاسم", "الهوية", "الجنسية", "الجوال", "العمر", "المشاركة", "الحالة", "التأهيل")
    rows = [dict(row) for row in (st.session_state.get("parties") or []) if isinstance(row, dict)]
    if not rows:
        return
    changed = False
    for index, row in enumerate(rows):
        for field in fields:
            key = f"touch_party_{index}_{field}"
            if key in st.session_state and str(row.get(field) or "") != str(st.session_state.get(key) or ""):
                row[field] = st.session_state.get(key)
                changed = True
    if changed:
        _commit_party_rows(rows)


def _add_party_row() -> None:
    _sync_touch_party_widgets_into_rows()
    rows = [dict(row) for row in (st.session_state.get("parties") or []) if isinstance(row, dict)]
    rows.append(_blank_party_row(_next_party_label(rows)))
    _commit_party_rows(rows, expand_index=len(rows) - 1)


def _delete_party_row(index: int) -> bool:
    _sync_touch_party_widgets_into_rows()
    rows = [dict(row) for row in (st.session_state.get("parties") or []) if isinstance(row, dict)]
    if len(rows) <= 1 or index < 0 or index >= len(rows):
        return False
    removed = rows.pop(index)
    removed_label = _canonical_party_label(removed.get("الطرف"))
    if removed_label and not _is_non_driver_role(removed.get("المشاركة")):
        vehicles = [
            dict(vehicle)
            for vehicle in (st.session_state.get("vehicles") or [])
            if isinstance(vehicle, dict) and _canonical_party_label(vehicle.get("الطرف")) != removed_label
        ]
        st.session_state.vehicles = vehicles
    _commit_party_rows(rows, expand_index=0)
    return True


def _single_vehicle_accident_selected() -> bool:
    accident_type = str(st.session_state.get("p1_acc_type_choice") or st.session_state.get("p1_acc_type") or "").strip()
    return accident_type in {"انقلاب", "اصطدام بجسم ثابت"}


def _extra_driver_indexes(parties) -> list[int]:
    indexes = []
    for index, row in enumerate(parties or []):
        if isinstance(row, dict) and not _is_non_driver_role(row.get("المشاركة")):
            indexes.append(index)
    return indexes[1:]


def _keep_first_driver_only() -> None:
    rows = [dict(row) for row in (st.session_state.get("parties") or []) if isinstance(row, dict)]
    extra = set(_extra_driver_indexes(rows))
    if not extra:
        return
    kept = [row for index, row in enumerate(rows) if index not in extra]
    removed_labels = {
        _canonical_party_label(rows[index].get("الطرف"))
        for index in extra
    }
    vehicles = [
        dict(vehicle)
        for vehicle in (st.session_state.get("vehicles") or [])
        if isinstance(vehicle, dict) and _canonical_party_label(vehicle.get("الطرف")) not in removed_labels
    ]
    st.session_state.vehicles = vehicles
    _commit_party_rows(kept or rows[:1], expand_index=0)


def _render_party_management_bar() -> None:
    with st.container(key="party_manage_bar"):
        add_col, view_col = st.columns([1.15, 1], gap="small")
        with add_col:
            st.button("➕ إضافة طرف جديد", key="p1_add_party_btn", width="stretch", on_click=_add_party_row)
        with view_col:
            if "p1_party_view_mode" not in st.session_state:
                st.session_state.p1_party_view_mode = "📱 البطاقات"
            st.radio(
                "طريقة العرض",
                ["📱 البطاقات", "📋 الجدول"],
                horizontal=True,
                key="p1_party_view_mode",
                label_visibility="collapsed",
            )
    parties = [row for row in (st.session_state.get("parties") or []) if isinstance(row, dict)]
    if _single_vehicle_accident_selected() and len(_driver_labels(parties)) > 1:
        st.caption("نوع الحادث يخص مركبة واحدة، ويوجد أكثر من سائق مسجّل.")
        if st.button(
            "ضبط الأطراف على مركبة واحدة (إبقاء السائق الأول وحذف السائقين الإضافيين)",
            key="p1_keep_first_driver_btn",
            width="stretch",
        ):
            _keep_first_driver_only()
            st.rerun()


def _party_card_title(index: int, row: dict) -> str:
    name = str(row.get("الاسم") or "").strip() or "بدون اسم"
    role = str(row.get("المشاركة") or "").strip() or "غير محدد"
    health = str(row.get("الحالة") or "").strip() or "غير محددة"
    return f"الطرف {index}: {name} — {role} | {health}"


def _vehicle_card_title(index: int, row: dict) -> str:
    kind = str(row.get("نوع المركبة") or "").strip() or "غير محدد"
    plate = str(row.get("رقم اللوحة") or "").strip() or "—"
    return f"المركبة {index}: {kind} — اللوحة ({plate})"


def _render_touch_party_cards() -> None:
    fields = ("الاسم", "الهوية", "الجنسية", "الجوال", "العمر", "المشاركة", "الحالة", "التأهيل")
    rows = [dict(row) for row in (st.session_state.get("parties") or []) if isinstance(row, dict)]
    signature = _touch_row_signature(rows, ("الطرف",) + fields)
    if st.session_state.get("_touch_party_sig") != signature or _touch_keys_missing("touch_party", rows, fields):
        _reset_touch_keys("touch_party", rows, fields)
        st.session_state["_touch_party_sig"] = signature
    expand_index = st.session_state.get("_party_card_expand", 0)
    with st.container(key="touch_party_cards"):
        st.markdown("##### بطاقات الأطراف")
        changed = False
        updated = []
        for index, row in enumerate(rows):
            title = _party_card_title(index + 1, row)
            expanded = index == 0 or index == expand_index
            with st.expander(title, expanded=expanded):
                row["الاسم"] = st.text_input("الاسم", key=f"touch_party_{index}_الاسم")
                row["الهوية"] = st.text_input("الهوية / الإقامة", key=f"touch_party_{index}_الهوية")
                row["الجنسية"] = st.text_input("الجنسية", key=f"touch_party_{index}_الجنسية")
                row["الجوال"] = st.text_input("الجوال", key=f"touch_party_{index}_الجوال")
                row["العمر"] = st.text_input("العمر", key=f"touch_party_{index}_العمر")
                role_options = ["", "سائق", "راكب", "مرافق", "مشاة"]
                if row.get("المشاركة") not in role_options:
                    role_options.append(str(row.get("المشاركة")))
                row["المشاركة"] = st.selectbox("نوع المشاركة", role_options, key=f"touch_party_{index}_المشاركة")
                health_options = list(HEALTH_OPTIONS)
                if row.get("الحالة") not in health_options:
                    health_options.append(str(row.get("الحالة")))
                row["الحالة"] = st.selectbox("الحالة الصحية", health_options, key=f"touch_party_{index}_الحالة")
                qual_options = list(QUALIFICATION_OPTIONS)
                if row.get("التأهيل") not in qual_options:
                    qual_options.append(str(row.get("التأهيل")))
                row["التأهيل"] = st.selectbox("تأهيل للقيادة", qual_options, key=f"touch_party_{index}_التأهيل")
                st.button(
                    "🗑️ حذف هذا الطرف",
                    key=f"p1_delete_party_{index}",
                    disabled=len(rows) <= 1,
                    width="stretch",
                    on_click=_delete_party_row,
                    args=(index,),
                )
            updated.append(row)
        new_sig = _touch_row_signature(updated, ("الطرف",) + fields)
        if new_sig != signature:
            changed = True
        if changed:
            _commit_party_rows(updated)
            st.session_state["_touch_party_sig"] = _touch_row_signature(updated, ("الطرف",) + fields)
            st.rerun()


def _render_touch_vehicle_cards() -> None:
    fields = ("نوع المركبة", "الموديل", "رقم اللوحة", "الرقم التسلسلي", "نوع الترخيص", "التأمين", "وثيقة التأمين", "ملكية المركبة")
    rows = [dict(row) for row in (st.session_state.get("vehicles") or []) if isinstance(row, dict)]
    signature = _touch_row_signature(rows, ("الطرف",) + fields)
    if st.session_state.get("_touch_vehicle_sig") != signature or _touch_keys_missing("touch_vehicle", rows, fields):
        _reset_touch_keys("touch_vehicle", rows, fields)
        st.session_state["_touch_vehicle_sig"] = signature
    with st.container(key="touch_vehicle_cards"):
        st.markdown("##### بطاقات المركبات")
        updated = []
        for index, row in enumerate(rows):
            title = _vehicle_card_title(index + 1, row)
            with st.expander(title, expanded=index == 0):
                row["نوع المركبة"] = st.text_input("نوع المركبة", key=f"touch_vehicle_{index}_نوع المركبة")
                row["الموديل"] = st.text_input("الموديل", key=f"touch_vehicle_{index}_الموديل")
                row["رقم اللوحة"] = st.text_input("رقم اللوحة", key=f"touch_vehicle_{index}_رقم اللوحة")
                row["الرقم التسلسلي"] = st.text_input("الرقم التسلسلي", key=f"touch_vehicle_{index}_الرقم التسلسلي")
                reg_options = list(VEHICLE_REG_OPTIONS)
                if row.get("نوع الترخيص") not in reg_options:
                    reg_options.append(str(row.get("نوع الترخيص")))
                row["نوع الترخيص"] = st.selectbox("نوع الترخيص", reg_options, key=f"touch_vehicle_{index}_نوع الترخيص")
                ins_options = list(VEHICLE_INS_OPTIONS)
                if row.get("التأمين") not in ins_options:
                    ins_options.append(str(row.get("التأمين")))
                row["التأمين"] = st.selectbox("التأمين", ins_options, key=f"touch_vehicle_{index}_التأمين")
                row["وثيقة التأمين"] = st.text_input("وثيقة التأمين", key=f"touch_vehicle_{index}_وثيقة التأمين")
                own_options = list(OWNERSHIP_OPTIONS)
                if row.get("ملكية المركبة") not in own_options:
                    own_options.append(str(row.get("ملكية المركبة")))
                row["ملكية المركبة"] = st.selectbox("ملكية المركبة", own_options, key=f"touch_vehicle_{index}_ملكية المركبة")
            updated.append(row)
        new_sig = _touch_row_signature(updated, ("الطرف",) + fields)
        if new_sig != signature:
            previous = {
                _canonical_party_label(item.get("الطرف")): item
                for item in (st.session_state.get("vehicles") or [])
                if isinstance(item, dict)
            }
            for row in updated:
                old = previous.get(_canonical_party_label(row.get("الطرف"))) or {}
                for key in ("owner_name", "owner_id", "auth_status", "اسم المالك", "هوية المالك", "حالة التفويض"):
                    if not str(row.get(key) or "").strip() and str(old.get(key) or "").strip():
                        row[key] = old.get(key)
            st.session_state.vehicles = updated
            st.session_state.p1_vehicles_records = _clone_page1_value(updated)
            st.session_state._live_vehicles_records = _clone_page1_value(updated)
            st.session_state["_touch_vehicle_sig"] = new_sig
            st.session_state.pop("p1_vehicles_editor", None)
            st.rerun()


def _render_companion_vehicle_pickers(rows) -> None:
    """قائمة المركبة التابعة لكل مرافق/راكب. القيمة في مفتاح دائم خارج ودجت الصفحة."""
    companions = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        if _is_companion_role(row.get("المشاركة")):
            companions.append(row)
    if not companions:
        return
    choices = _actual_driver_vehicle_choices(rows)
    labels = [label for _number, label in choices]
    by_label = {label: number for number, label in choices}
    with st.container(key="companion_vehicle_card"):
        st.markdown("##### المرافق تابع لأي مركبة؟")
        _render_companion_vehicle_picker_rows(rows, companions, choices, labels, by_label)


def _render_companion_vehicle_picker_rows(rows, companions, choices, labels, by_label) -> None:
    for row in companions:
        label = _canonical_party_label(row.get("الطرف")) or str(row.get("الطرف") or "طرف").strip()
        name = str(row.get("الاسم") or "").strip() or label
        ordinal = _lookup_companion_vehicle_ordinal(row, rows)
        current = next((text for number, text in choices if number == ordinal), labels[0])
        widget_key = "companion_vehicle_choice_" + re.sub(r"\s+", "_", label)
        if widget_key not in st.session_state or st.session_state.get(widget_key) not in labels:
            st.session_state[widget_key] = current if current in labels else labels[0]
        selected = st.selectbox(
            f"{name} — المرافق تابع لأي مركبة؟",
            options=labels,
            key=widget_key,
        )
        _remember_companion_vehicle(row, by_label.get(selected, 1), rows)


def _render_vehicle_owner_fields(vehicles) -> None:
    """حقول اختيارية لمالك المركبة عندما يكون السائق غير المالك — تُحفظ في مفتاح ظل دائم."""
    rows = [v for v in (vehicles or []) if isinstance(v, dict)]
    non_owners = []
    for index, veh in enumerate(rows, start=1):
        ownership = _normalize_vehicle_ownership(veh.get("ملكية المركبة"))
        if ownership == OWNERSHIP_DRIVER_NOT_OWNER:
            non_owners.append((index, veh))
    if not non_owners:
        _remember_vehicle_ownership_rows(rows)
        return
    with st.container(key="vehicle_owner_card"):
        _render_vehicle_owner_fields_body(vehicles, non_owners)


def _render_vehicle_owner_fields_body(vehicles, non_owners) -> None:
    rows = [v for v in (vehicles or []) if isinstance(v, dict)]
    st.markdown("##### بيانات مالك المركبة (اختياري — عندما يكون السائق غير المالك)")
    saved = dict(st.session_state.get(PERSISTED_VEHICLE_OWNERSHIP) or {})
    if not isinstance(saved, dict):
        saved = {}
    for index, veh in non_owners:
        label = _canonical_party_label(veh.get("الطرف")) or _PARTY_LABELS.get(index, f"الطرف {index}")
        entry = dict(saved.get(label) or {})
        safe = re.sub(r"\s+", "_", label) or str(index)
        name_key = f"veh_owner_name_{safe}"
        id_key = f"veh_owner_id_{safe}"
        auth_key = f"veh_owner_auth_{safe}"
        if name_key not in st.session_state:
            st.session_state[name_key] = str(entry.get("owner_name") or veh.get("owner_name") or "")
        if id_key not in st.session_state:
            st.session_state[id_key] = str(entry.get("owner_id") or veh.get("owner_id") or "")
        if auth_key not in st.session_state or st.session_state.get(auth_key) not in OWNER_AUTH_OPTIONS:
            auth_val = str(entry.get("auth_status") or entry.get("authorization") or veh.get("auth_status") or OWNER_AUTH_NONE)
            st.session_state[auth_key] = auth_val if auth_val in OWNER_AUTH_OPTIONS else OWNER_AUTH_NONE
        st.caption(f"{label} — السائق غير المالك")
        c1, c2, c3 = st.columns([1.4, 1.2, 1.2])
        with c1:
            owner_name = st.text_input(
                "اسم مالك المركبة (اختياري)",
                key=name_key,
            )
        with c2:
            owner_id = st.text_input(
                "هوية مالك المركبة (اختياري)",
                key=id_key,
            )
        with c3:
            authorization = st.selectbox(
                "حالة التفويض",
                options=OWNER_AUTH_OPTIONS,
                key=auth_key,
            )
        saved[label] = {
            "ownership": OWNERSHIP_DRIVER_NOT_OWNER,
            "owner_name": str(owner_name or "").strip(),
            "owner_id": str(owner_id or "").strip(),
            "authorization": authorization if authorization in OWNER_AUTH_OPTIONS else OWNER_AUTH_NONE,
        }
        veh["ملكية المركبة"] = OWNERSHIP_DRIVER_NOT_OWNER
        veh["owner_name"] = str(owner_name or "").strip()
        veh["owner_id"] = as_text(owner_id)
        veh["auth_status"] = authorization if authorization in OWNER_AUTH_OPTIONS else OWNER_AUTH_NONE
        veh["اسم المالك"] = veh["owner_name"]
        veh["هوية المالك"] = veh["owner_id"]
        veh["حالة التفويض"] = veh["auth_status"]
        saved[label]["auth_status"] = veh["auth_status"]
    for index, veh in enumerate(rows, start=1):
        label = _canonical_party_label(veh.get("الطرف")) or _PARTY_LABELS.get(index, f"الطرف {index}")
        ownership = _normalize_vehicle_ownership(veh.get("ملكية المركبة"))
        veh["ملكية المركبة"] = ownership
        if ownership == OWNERSHIP_DRIVER_IS_OWNER:
            saved[label] = {
                "ownership": ownership,
                "owner_name": "",
                "owner_id": "",
                "authorization": OWNER_AUTH_NONE,
                "auth_status": OWNER_AUTH_NONE,
            }
            veh["owner_name"] = ""
            veh["owner_id"] = ""
            veh["auth_status"] = OWNER_AUTH_NONE
        else:
            entry = dict(saved.get(label) or {})
            veh["owner_name"] = as_text(entry.get("owner_name") or veh.get("owner_name"))
            veh["owner_id"] = as_text(entry.get("owner_id") or veh.get("owner_id"))
            veh["auth_status"] = as_text(entry.get("auth_status") or entry.get("authorization") or veh.get("auth_status"))
    st.session_state[PERSISTED_VEHICLE_OWNERSHIP] = saved
    if isinstance(st.session_state.get("vehicles"), list):
        by_label = {
            _canonical_party_label(src.get("الطرف")): src
            for src in rows
            if isinstance(src, dict)
        }
        for dst in st.session_state.vehicles:
            if not isinstance(dst, dict):
                continue
            src = by_label.get(_canonical_party_label(dst.get("الطرف")))
            if not src:
                continue
            dst["ملكية المركبة"] = src.get("ملكية المركبة")
            dst["owner_name"] = src.get("owner_name") or ""
            dst["owner_id"] = src.get("owner_id") or ""
            dst["auth_status"] = src.get("auth_status") or ""


def _strip_results_lead_in(text: str) -> str:
    """احذف «نتج عن الحادث :» / «نتج عن الحادث:» من بداية نتائج الحادث."""
    lead_ins = ("نتج عن الحادث :", "نتج عن الحادث:")
    out_lines = []
    for line in str(text or "").split("\n"):
        stripped = line.strip()
        if stripped in lead_ins or stripped == "نتج عن الحادث":
            continue
        for prefix in lead_ins:
            if stripped.startswith(prefix):
                stripped = stripped[len(prefix):].lstrip(" \u00a0\t")
                line = stripped
                break
        out_lines.append(line)
    return "\n".join(out_lines).strip()


def _ensure_results_extras_defaults() -> None:
    """تهيئة saved_has_animals/desc وsaved_has_prop/desc مع ترحيل الودجات القديمة."""
    if SAVED_HAS_ANIMALS not in st.session_state:
        st.session_state[SAVED_HAS_ANIMALS] = bool(
            st.session_state.get("results_animal_loss_enabled") or False
        )
    if SAVED_ANIMALS_DESC not in st.session_state:
        st.session_state[SAVED_ANIMALS_DESC] = str(
            st.session_state.get("results_animal_loss_text") or ""
        )
    if SAVED_HAS_PROP not in st.session_state:
        st.session_state[SAVED_HAS_PROP] = bool(
            st.session_state.get("results_property_damage_enabled") or False
        )
    if SAVED_PROP_DESC not in st.session_state:
        st.session_state[SAVED_PROP_DESC] = str(
            st.session_state.get("results_property_damage_text") or ""
        )
    # بذر الودجات من saved_* قبل الرسم فقط إن غابت
    if "results_animal_loss_enabled" not in st.session_state:
        st.session_state["results_animal_loss_enabled"] = bool(
            st.session_state.get(SAVED_HAS_ANIMALS)
        )
    if "results_animal_loss_text" not in st.session_state:
        st.session_state["results_animal_loss_text"] = str(
            st.session_state.get(SAVED_ANIMALS_DESC) or ""
        )
    if "results_property_damage_enabled" not in st.session_state:
        st.session_state["results_property_damage_enabled"] = bool(
            st.session_state.get(SAVED_HAS_PROP)
        )
    if "results_property_damage_text" not in st.session_state:
        st.session_state["results_property_damage_text"] = str(
            st.session_state.get(SAVED_PROP_DESC) or ""
        )


def _sync_results_extras_widgets_to_saved() -> None:
    """انسخ ودجات البنود الإضافية → saved_*."""
    if "results_animal_loss_enabled" in st.session_state:
        st.session_state[SAVED_HAS_ANIMALS] = bool(
            st.session_state.get("results_animal_loss_enabled")
        )
    if "results_animal_loss_text" in st.session_state:
        st.session_state[SAVED_ANIMALS_DESC] = str(
            st.session_state.get("results_animal_loss_text") or ""
        )
    if "results_property_damage_enabled" in st.session_state:
        st.session_state[SAVED_HAS_PROP] = bool(
            st.session_state.get("results_property_damage_enabled")
        )
    if "results_property_damage_text" in st.session_state:
        st.session_state[SAVED_PROP_DESC] = str(
            st.session_state.get("results_property_damage_text") or ""
        )


def _normalize_result_item_body(line: str) -> str:
    s = str(line or "").strip()
    s = re.sub(r"^\d+\s*[-–—.)]\s*", "", s).strip()
    s = _strip_results_lead_in(s.rstrip(".")).strip()
    return s


def _parse_result_item_bodies(text: str) -> list[str]:
    bodies = []
    for raw in str(text or "").splitlines():
        body = _normalize_result_item_body(raw)
        if body:
            bodies.append(body)
    return bodies


def _format_result_item_bodies(bodies: list[str]) -> str:
    numbered = []
    for i, body in enumerate(bodies, start=1):
        clean = _normalize_result_item_body(body)
        if not clean:
            continue
        numbered.append(f"{i}- {clean}.")
    return "\n".join(numbered)


def _results_extra_match_set(kind: str, current_desc: str) -> set[str]:
    """أجسام البنود التي تُعدّ نفوقاً أو تلفيات ممتلكات (للتحديث/الحذف)."""
    if kind == "animal":
        defaults = {RESULTS_ANIMAL_DEFAULT}
        last_key = _LAST_ANIMAL_RESULT_BODY
    else:
        defaults = {RESULTS_PROP_DEFAULT}
        last_key = _LAST_PROP_RESULT_BODY
    bodies = set(defaults)
    last = st.session_state.get(last_key)
    if last:
        bodies.add(_normalize_result_item_body(str(last)))
    desc = _normalize_result_item_body(current_desc)
    if desc:
        bodies.add(desc)
    return {b for b in bodies if b}


def _looks_like_animal_result_line(body: str, match_set: set[str]) -> bool:
    b = _normalize_result_item_body(body)
    if not b:
        return False
    if b in match_set:
        return True
    if b.startswith("نفوق"):
        return True
    return ("حيوانات" in b) or ("مواشي" in b) or ("حيوان أليف" in b)


def _looks_like_prop_result_line(body: str, match_set: set[str]) -> bool:
    b = _normalize_result_item_body(body)
    if not b:
        return False
    if b in match_set:
        return True
    if b.startswith("تلفيات ممتلكات"):
        return True
    return ("ممتلكات" in b) and ("تلفيات" in b or "أتلاف" in b or "اتلاف" in b)


def _apply_results_extras_to_text(
    text: str,
    *,
    has_animals: bool,
    animals_desc: str,
    has_prop: bool,
    prop_desc: str,
) -> str:
    """إدراج/تحديث/حذف بنود النفوق والتلفيات داخل نص النتائج مع إعادة الترقيم."""
    # حافظ على كتلة القرائن المرئية إن وُجدت
    marked = ""
    try:
        marked = _extract_marked_block(text)
        base_text = _strip_marked_block(text)
    except Exception:
        base_text = str(text or "")
    animal_match = _results_extra_match_set("animal", animals_desc)
    prop_match = _results_extra_match_set("prop", prop_desc)
    kept = []
    for body in _parse_result_item_bodies(base_text):
        if body in ("[بداية القرائن المرئية]", "[نهاية القرائن المرئية]"):
            continue
        if _looks_like_animal_result_line(body, animal_match):
            continue
        if _looks_like_prop_result_line(body, prop_match):
            continue
        kept.append(body)
    if has_animals:
        animal_body = _normalize_result_item_body(animals_desc) or RESULTS_ANIMAL_DEFAULT
        kept.append(animal_body)
        st.session_state[_LAST_ANIMAL_RESULT_BODY] = animal_body
    else:
        st.session_state.pop(_LAST_ANIMAL_RESULT_BODY, None)
    if has_prop:
        prop_body = _normalize_result_item_body(prop_desc) or RESULTS_PROP_DEFAULT
        kept.append(prop_body)
        st.session_state[_LAST_PROP_RESULT_BODY] = prop_body
    else:
        st.session_state.pop(_LAST_PROP_RESULT_BODY, None)
    formatted = _format_result_item_bodies(kept)
    if marked:
        try:
            return _upsert_marked_block(formatted, marked)
        except Exception:
            return formatted
    return formatted


def patch_saved_results_extras(*, bump_rev: bool = True) -> bool:
    """حدّث saved_accident_results_text ببنود النفوق/التلفيات حتى مع is_manual."""
    _ensure_tab3_locked_text_defaults()
    _ensure_results_extras_defaults()
    has_animals = bool(st.session_state.get(SAVED_HAS_ANIMALS))
    animals_desc = str(st.session_state.get(SAVED_ANIMALS_DESC) or "")
    has_prop = bool(st.session_state.get(SAVED_HAS_PROP))
    prop_desc = str(st.session_state.get(SAVED_PROP_DESC) or "")
    current = _read_tab3_saved_text("accident_results")
    updated = _apply_results_extras_to_text(
        current,
        has_animals=has_animals,
        animals_desc=animals_desc,
        has_prop=has_prop,
        prop_desc=prop_desc,
    )
    if updated == current:
        return False
    # لا تلمس is_manual — الإدراج/التحديث/الحذف يعمل مع القفل اليدوي
    _write_tab3_saved_text("accident_results", updated, mark_manual=None)
    if bump_rev:
        _bump_tab3_text_rev("accident_results")
    return True


def _on_results_extras_change() -> None:
    """on_change: احفظ saved_* ثم رقّع نص النتائج وارفع rev."""
    _sync_results_extras_widgets_to_saved()
    patch_saved_results_extras(bump_rev=True)
    try:
        sync_permanent_form_data(reason="results_extras")
    except Exception:
        pass


def build_accident_results_text() -> str:
    """توليد نتائج الحادث من وفيات/إصابات الأطراف ثم تلفيات المركبات والبنود الإضافية."""
    _ensure_results_extras_defaults()
    lines = []
    parties = st.session_state.get("parties") or []
    for idx, party in enumerate(parties, start=1):
        if not isinstance(party, dict):
            continue
        health = str(party.get("الحالة") or party.get("الحالة الصحية") or party.get("health") or party.get("status") or party.get("injury") or "").strip()
        health_norm = health.replace("ى", "ي")
        label = _party_result_role_name(idx, party)
        if health_norm in ("متوفي", "وفاة") or "متوف" in health_norm:
            lines.append(f"وفاة {label}")
        elif health_norm in ("مصاب", "اصابة", "إصابة") or health_norm.startswith("مصاب"):
            lines.append(f"إصابة {label}")

    excluded_labels = _non_vehicle_party_labels(parties)
    vehicles = _filter_report_vehicle_records(parties, st.session_state.get("vehicles") or [])
    for idx, veh in enumerate(vehicles, start=1):
        if not isinstance(veh, dict):
            continue
        party_label = str(veh.get("الطرف") or f"الطرف {idx}").strip()
        if party_label in excluded_labels:
            continue
        party_row = _party_by_label(parties, party_label)
        if party_row and _is_fleeing_unknown_party(party_row):
            lines.append(FLEEING_DAMAGE_TEXT)
            continue
        if _is_blank_vehicle_row(veh):
            continue
        vtype = str(veh.get("نوع المركبة") or "").strip()
        plate = str(veh.get("رقم اللوحة") or "").strip()
        serial = str(veh.get("الرقم التسلسلي") or "").strip()
        item = f"تلفيات مركبة {party_label}"
        if vtype:
            item += f" ({vtype})"
        if plate:
            item += f" لوحة {plate}"
        if serial and not (vtype or plate):
            item += f" تسلسلي {serial}"
        lines.append(item)

    if st.session_state.get(SAVED_HAS_ANIMALS):
        text = str(st.session_state.get(SAVED_ANIMALS_DESC) or "").strip()
        lines.append(text or RESULTS_ANIMAL_DEFAULT)
    if st.session_state.get(SAVED_HAS_PROP):
        text = str(st.session_state.get(SAVED_PROP_DESC) or "").strip()
        lines.append(text or RESULTS_PROP_DEFAULT)

    if not lines:
        return ""
    numbered = []
    for i, line in enumerate(lines, start=1):
        clean = _strip_results_lead_in(line.rstrip(".")).strip()
        if not clean:
            continue
        numbered.append(f"{i}- {clean}.")
    return "\n".join(numbered)


def sync_permanent_form_data(reason: str = "manual") -> dict:
    """ينسخ مفاتيح التبويب 3 إلى الظل ويحفظها للقرص قبل rerun/تنقل/طباعة."""
    shadow = dict(st.session_state.get("_PERMANENT_FORM_DATA_") or {})
    for key in TAB3_PERMANENT_KEYS:
        if key in st.session_state:
            shadow[key] = _clone_form_value(st.session_state.get(key))
    shadow["_synced_reason"] = reason
    shadow["_synced_at"] = datetime.now(ZoneInfo("Asia/Riyadh")).strftime("%Y-%m-%d | %I:%M:%S %p")
    st.session_state["_PERMANENT_FORM_DATA_"] = shadow
    try:
        pf = get_permanent_form_disk()
        pf.parent.mkdir(parents=True, exist_ok=True)
        pf.write_text(
            json.dumps(shadow, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
    except OSError:
        pass
    return shadow


def reinject_permanent_form_data() -> int:
    """قبل رسم أدوات التبويب 3: أعد حقن المفاتيح الغائبة/الفارغة من الظل."""
    shadow = st.session_state.get("_PERMANENT_FORM_DATA_")
    if not isinstance(shadow, dict) or not shadow:
        pf = get_permanent_form_disk()
        if pf.is_file():
            try:
                shadow = json.loads(pf.read_text(encoding="utf-8"))
                if isinstance(shadow, dict):
                    st.session_state["_PERMANENT_FORM_DATA_"] = shadow
            except (OSError, json.JSONDecodeError, TypeError):
                shadow = {}
    if not isinstance(shadow, dict):
        return 0
    injected = 0
    locked_saved = set(TAB3_LOCKED_SAVED_KEYS)
    locked_ids = set(TAB3_LOCKED_TEXT_BY_ID.keys())
    for key in TAB3_PERMANENT_KEYS:
        if key not in shadow:
            continue
        stored = shadow.get(key)
        if _is_blank_form_value(stored):
            continue
        # نصوص مقفلة: لا تُعد الحقن إذا وُجد المفتاح أو وُسم يدوياً (المسح المقصود يبقى فارغاً)
        if key in locked_ids:
            spec = TAB3_LOCKED_TEXT_BY_ID[key]
            if st.session_state.get(spec["manual"]) or spec["saved"] in st.session_state or key in st.session_state:
                continue
        if key in locked_saved:
            if key in st.session_state:
                continue
            owner = next((sp for sp in TAB3_LOCKED_TEXT_SPECS if sp["saved"] == key), None)
            if owner and st.session_state.get(owner["manual"]):
                continue
        current = st.session_state.get(key) if key in st.session_state else None
        if key not in st.session_state or _is_blank_form_value(current):
            if not _is_assignable_data_key(key):
                continue
            try:
                if _assign_session_if_allowed(key, _clone_form_value(stored)):
                    injected += 1
            except Exception:
                continue
    return injected


def get_form_value(key: str, default=None):
    """قراءة من session مع fallback لظل _PERMANENT_FORM_DATA_ — نصوص التبويب3 من saved_*."""
    spec = TAB3_LOCKED_TEXT_BY_ID.get(key)
    if spec:
        # إن وُجد saved_* في الجلسة (حتى "") فهو المصدر — لا تُعد الملء من الظل بعد المسح اليدوي
        if spec["saved"] in st.session_state:
            return str(st.session_state.get(spec["saved"]) or "")
        if st.session_state.get(spec["manual"]):
            return str(st.session_state.get(spec["saved"]) or st.session_state.get(key) or "")
        saved_val = st.session_state.get(spec["saved"])
        if not _is_blank_form_value(saved_val):
            return saved_val
        shadow = st.session_state.get("_PERMANENT_FORM_DATA_")
        if isinstance(shadow, dict):
            sh_saved = shadow.get(spec["saved"])
            if not _is_blank_form_value(sh_saved):
                return sh_saved
            sh_legacy = shadow.get(key)
            if not _is_blank_form_value(sh_legacy):
                return sh_legacy
    # الإجراءات المتخذة: المصدر actions_final_text / saved_procedures_text حصراً
    if key in (
        SAVED_PROCEDURES_TEXT,
        ACTIONS_FINAL_TEXT,
        "actions_taken_editor",
        "final_actions_html",
        ACTIONS_TEXTAREA_WIDGET,
    ):
        if key != "final_actions_html":
            for cand in (
                st.session_state.get(ACTIONS_FINAL_TEXT),
                st.session_state.get(SAVED_PROCEDURES_TEXT),
                st.session_state.get(ACTIONS_TEXTAREA_WIDGET),
            ):
                if not _is_blank_form_value(cand):
                    return cand
            shadow = st.session_state.get("_PERMANENT_FORM_DATA_")
            if isinstance(shadow, dict):
                for sk in (ACTIONS_FINAL_TEXT, SAVED_PROCEDURES_TEXT, "actions_taken_editor"):
                    sh_proc = shadow.get(sk)
                    if not _is_blank_form_value(sh_proc):
                        return sh_proc
    if key in st.session_state and not _is_blank_form_value(st.session_state.get(key)):
        return st.session_state.get(key)
    shadow = st.session_state.get("_PERMANENT_FORM_DATA_")
    if isinstance(shadow, dict) and key in shadow and not _is_blank_form_value(shadow.get(key)):
        return shadow.get(key)
    if key in st.session_state:
        return st.session_state.get(key)
    mapped = _PERSISTED_FIELD_SOURCES.get(key)
    if mapped:
        persisted = st.session_state.get(mapped)
        if not _is_blank_form_value(persisted):
            return persisted
    return default


# مفاتيح ظل دائمة — ليست key لأي widget، لذلك لا يمسحها Streamlit عند مغادرة التبويب
PERSISTED_ACCIDENT_CLASSIFICATION = "_persisted_accident_classification"
PERSISTED_RIGHTS_STATUS = "_persisted_rights_status"
PERSISTED_SELECTED_ACTIONS = "_persisted_selected_actions"
PERSISTED_ACTIONS_FINAL_TEXT = "_persisted_actions_final_text"
PERSISTED_ACTIONS_LOCKED = "_persisted_actions_locked"
PERSISTED_ACCIDENT_RESULTS = "_persisted_accident_results"
PERSISTED_TECHNICAL_DESCRIPTION = "_persisted_technical_description"
PERSISTED_LIABILITY_RATIO = "_persisted_liability_ratio"
PERSISTED_SELECTED_ARTICLES = "_persisted_selected_articles"
PERSISTED_P1_REASONS = "_persisted_p1_reasons"
PERSISTED_P2_REASONS = "_persisted_p2_reasons"
PERSISTED_VIDEO_DOC = "_persisted_video_doc"
PERSISTED_GALLERY_PHOTOS = "_persisted_gallery_photos"
PERSISTED_SKETCH_STATE = "_persisted_sketch_state"
_PERSISTED_SHADOW_KEYS = (
    PERSISTED_ACCIDENT_CLASSIFICATION,
    PERSISTED_RIGHTS_STATUS,
    PERSISTED_SELECTED_ACTIONS,
    PERSISTED_ACTIONS_FINAL_TEXT,
    PERSISTED_ACTIONS_LOCKED,
    PERSISTED_ACCIDENT_RESULTS,
    PERSISTED_TECHNICAL_DESCRIPTION,
    PERSISTED_LIABILITY_RATIO,
    PERSISTED_SELECTED_ARTICLES,
    PERSISTED_P1_REASONS,
    PERSISTED_P2_REASONS,
    PERSISTED_VIDEO_DOC,
    PERSISTED_GALLERY_PHOTOS,
    PERSISTED_SKETCH_STATE,
)
_PERSISTED_FIELD_SOURCES = {
    "accident_nature": PERSISTED_ACCIDENT_CLASSIFICATION,
    "acc_nature_sel": PERSISTED_ACCIDENT_CLASSIFICATION,
    "rights_status": PERSISTED_RIGHTS_STATUS,
    "rights_sel": PERSISTED_RIGHTS_STATUS,
    "selected_actions_multi": PERSISTED_SELECTED_ACTIONS,
    ACTIONS_FINAL_TEXT: PERSISTED_ACTIONS_FINAL_TEXT,
    SAVED_PROCEDURES_TEXT: PERSISTED_ACTIONS_FINAL_TEXT,
    "actions_taken_editor": PERSISTED_ACTIONS_FINAL_TEXT,
    ACTIONS_TEXTAREA_WIDGET: PERSISTED_ACTIONS_FINAL_TEXT,
    "accident_results": PERSISTED_ACCIDENT_RESULTS,
    "technical_description": PERSISTED_TECHNICAL_DESCRIPTION,
    "p1_reasons": PERSISTED_P1_REASONS,
    "p2_reasons": PERSISTED_P2_REASONS,
    "liability_ratio_select": PERSISTED_LIABILITY_RATIO,
    SAVED_LIABILITY_RATIO_SELECT: PERSISTED_LIABILITY_RATIO,
    "selected_articles": PERSISTED_SELECTED_ARTICLES,
}
_PIN_EXACT_KEYS = frozenset({
    "acc_nature_sel", "acc_nature_custom", "accident_nature",
    "rights_sel", "rights_custom", "rights_status",
    "selected_actions_multi", "selected_articles", "selected_article_parties",
    ACTIONS_TEXTAREA_WIDGET, ACTIONS_FINAL_TEXT, ACTIONS_MANUAL_LOCKED,
    SAVED_PROCEDURES_TEXT, PROCEDURES_IS_MANUAL, "actions_taken_editor",
    "liability_ratio_select", SAVED_LIABILITY_RATIO_SELECT,
    "p1_title_input", "p2_role_select", "p2_custom_title", "p2_title",
    "has_video", "video_clip_count", "video_clips", "video_source", "video_clarity",
    "video_timestamp", "video_findings", "video_custom_notes", "video_injected_text",
    "auto_analyze_video", "include_sketch", "include_aerial", "report_media_mode",
    "aerial_place", "studio_layout_mode", "_studio_layout_mode",
    "gallery_photos", "accident_photos_data",
    "include_sketch_choice_tab4", "include_sketch_choice_tab5",
    "criminal_participating_agency", "criminal_escaped_vehicles",
    "criminal_shots_fired", "criminal_contraband_found",
    "technical_description", "accident_results", "p1_reasons", "p2_reasons",
    "parties", "vehicles", "active_tab", "liability_html",
})
EXPLICIT_DATA_KEYS = frozenset(
    key for key in (
        *ALL_PAGE1_DEFAULTS.keys(),
        *DEFAULT_REPORT_STATE.keys(),
        *TAB3_PERMANENT_KEYS,
        *PAGE1_EXTRA_SYNC_KEYS,
        *RESULTS_EXTRA_SAVED_KEYS,
        *PROCEDURES_PERSIST_KEYS,
        *_PIN_EXACT_KEYS,
        SAVED_ACC_NUMBER,
        SAVED_ACC_LOCATION,
        SAVED_ACC_CAUSE,
        "hijri_date",
        "hijri_manual_date",
        "p1_acc_date",
        "p1_acc_time",
        "parties",
        "vehicles",
        "active_tab",
        "last_saved_time",
        "last_saved_at",
        "acc_loc_value",
        "p1_ratio",
        "p2_ratio",
        COMPANION_VEHICLE_MAP_KEY,
        PERSISTED_VEHICLE_OWNERSHIP,
        DELETED_VEHICLE_LABELS_KEY,
        "_p1_vault",
        "page1_data",
        "_PERMANENT_FORM_DATA_",
        "officer_1_name",
        "officer_1_rank",
        "officer_2_name",
        "officer_2_rank",
        "manager_name",
        "manager_rank",
        "manager_title",
        "officer_report_title",
        "supervisor_report_title",
        "manager_report_title",
        "show_mubasher",
        "show_mushrif",
        "show_mudir",
        "aerial_data_url",
        "aerial_sketch_data_url",
        "sketch_data_url",
        "saved_asphalt_state",
        "_saved_asphalt_state",
        "_saved_satellite_state",
        "has_aerial_image",
        "has_sketch_image",
        "satellite_img_b64",
        "uploaded_ids",
        "processed_file_keys",
        "sig_base64",
        "sketch_road_name",
        "gallery_photos",
        "accident_photos_data",
        SAVED_OPINION_TEXT,
    )
    if key
    and key != "confirm_clear"
    and not _is_widget_control_key(key)
)
_SKETCH_SHADOW_FIELDS = (
    "include_sketch", "include_aerial", "report_media_mode",
    "_studio_layout_mode", "studio_layout_mode", "aerial_place",
    "saved_satellite_state", "_saved_satellite_state", "_omit_sketch_page",
    "include_sketch_choice_tab4", "include_sketch_choice_tab5",
)
_VIDEO_SHADOW_FIELDS = (
    "has_video", "video_clip_count", "video_clips", "video_source", "video_clarity",
    "video_timestamp", "video_findings", "video_custom_notes", "video_injected_text",
    "auto_analyze_video",
)
EXPLICIT_DATA_KEYS = EXPLICIT_DATA_KEYS | frozenset(
    key for key in (*_SKETCH_SHADOW_FIELDS, *_VIDEO_SHADOW_FIELDS)
    if key and not _is_widget_control_key(key)
)


def _actions_text_is_locked() -> bool:
    return bool(st.session_state.get(PERSISTED_ACTIONS_LOCKED)) or _procedures_is_manual()


def _pin_tab_widget_keys() -> None:
    """ثبّت القائمة البيضاء ومفاتيح الظل فقط. لا تمر على كل session_state لإعادة إسنادها."""
    for key in EXPLICIT_DATA_KEYS:
        if key in st.session_state:
            _assign_session_if_allowed(key, st.session_state.get(key))
    for key in tuple(st.session_state.keys()):
        name = str(key)
        if name.startswith("_persisted_") and _is_assignable_data_key(name):
            _assign_session_if_allowed(name, st.session_state.get(name))


def _capture_persisted_tab_fields() -> None:
    """انسخ آخر قيم ظاهرة إلى مفاتيح الظل. لا تستبدل نصاً مقفلاً إن كان ودجت الإجراءات غير معروض."""
    ss = st.session_state
    if "acc_nature_sel" in ss or "accident_nature" in ss:
        nature = str(ss.get("accident_nature") or ss.get("acc_nature_sel") or "").strip()
        if nature and nature != "تحديد تصنيف مخصص":
            ss[PERSISTED_ACCIDENT_CLASSIFICATION] = nature
        elif nature == "تحديد تصنيف مخصص":
            custom = str(ss.get("acc_nature_custom") or "").strip()
            ss[PERSISTED_ACCIDENT_CLASSIFICATION] = custom or nature
    if "rights_sel" in ss or "rights_status" in ss:
        rights = str(ss.get("rights_status") or ss.get("rights_sel") or "").strip()
        if rights == RIGHTS_CUSTOM_OPTION:
            rights = str(ss.get("rights_custom") or "").strip() or rights
        if rights:
            ss[PERSISTED_RIGHTS_STATUS] = rights
    if isinstance(ss.get("selected_actions_multi"), list) and "selected_actions_multi" in ss:
        ss[PERSISTED_SELECTED_ACTIONS] = list(ss.get("selected_actions_multi") or [])
    widget_open = ACTIONS_TEXTAREA_WIDGET in ss
    if widget_open or not ss.get(PERSISTED_ACTIONS_LOCKED):
        if ACTIONS_FINAL_TEXT in ss or SAVED_PROCEDURES_TEXT in ss:
            ss[PERSISTED_ACTIONS_FINAL_TEXT] = str(
                ss.get(ACTIONS_FINAL_TEXT) if ACTIONS_FINAL_TEXT in ss else ss.get(SAVED_PROCEDURES_TEXT) or ""
            )
    if ACTIONS_MANUAL_LOCKED in ss or PROCEDURES_IS_MANUAL in ss:
        ss[PERSISTED_ACTIONS_LOCKED] = bool(ss.get(ACTIONS_MANUAL_LOCKED) or ss.get(PROCEDURES_IS_MANUAL))
    for field_id, saved_key, legacy_key, shadow_key in (
        ("accident_results", "saved_accident_results_text", "accident_results", PERSISTED_ACCIDENT_RESULTS),
        ("technical_description", "saved_technical_description_text", "technical_description", PERSISTED_TECHNICAL_DESCRIPTION),
        ("p1_reasons", "saved_p1_reasons_text", "p1_reasons", PERSISTED_P1_REASONS),
        ("p2_reasons", "saved_p2_reasons_text", "p2_reasons", PERSISTED_P2_REASONS),
    ):
        if saved_key not in ss and legacy_key not in ss:
            continue
        text = str(ss.get(saved_key) if saved_key in ss else ss.get(legacy_key) or "")
        _lock_key, _cleared_key, text_key = _tab3_guard_keys(field_id)
        if ss.get(_cleared_key):
            ss[shadow_key] = ""
            if text_key:
                ss[text_key] = ""
        elif ss.get(_lock_key):
            held = str(ss.get(text_key) if text_key in ss else text)
            ss[shadow_key] = held
            if text_key:
                ss[text_key] = held
        elif text.strip():
            ss[shadow_key] = text
        else:
            ss.pop(shadow_key, None)
            if text_key and text_key != shadow_key:
                ss.pop(text_key, None)
    ratio = str(ss.get(SAVED_LIABILITY_RATIO_SELECT) or ss.get("liability_ratio_select") or "").strip()
    if ratio:
        ss[PERSISTED_LIABILITY_RATIO] = ratio
    if isinstance(ss.get("selected_articles"), list) and "selected_articles" in ss:
        ss[PERSISTED_SELECTED_ARTICLES] = list(ss.get("selected_articles") or [])
    video = dict(ss.get(PERSISTED_VIDEO_DOC) or {})
    for field in _VIDEO_SHADOW_FIELDS:
        if field in ss:
            value = ss.get(field)
            video[field] = list(value) if isinstance(value, list) else value
    if video:
        ss[PERSISTED_VIDEO_DOC] = video
    if isinstance(ss.get("gallery_photos"), list) and "gallery_photos" in ss:
        ss[PERSISTED_GALLERY_PHOTOS] = list(ss.get("gallery_photos") or [])
    sketch = dict(ss.get(PERSISTED_SKETCH_STATE) or {})
    for field in _SKETCH_SHADOW_FIELDS:
        if field in ss:
            sketch[field] = ss.get(field)
    if sketch:
        ss[PERSISTED_SKETCH_STATE] = sketch


def _restore_persisted_tab_fields() -> None:
    """أعد مفاتيح الودجات الغائبة من الظل قبل أن تُستبدل بقالب الصلح الافتراضي."""
    ss = st.session_state
    nature = str(ss.get(PERSISTED_ACCIDENT_CLASSIFICATION) or "").strip()
    if nature and "acc_nature_sel" not in ss:
        ss["acc_nature_sel"] = nature
    if nature and _is_blank_form_value(ss.get("accident_nature")):
        ss["accident_nature"] = nature
    rights = str(ss.get(PERSISTED_RIGHTS_STATUS) or "").strip()
    if rights and "rights_sel" not in ss:
        ss["rights_sel"] = rights
    if rights and _is_blank_form_value(ss.get("rights_status")):
        ss["rights_status"] = rights
    if "selected_actions_multi" not in ss and isinstance(ss.get(PERSISTED_SELECTED_ACTIONS), list):
        ss["selected_actions_multi"] = list(ss.get(PERSISTED_SELECTED_ACTIONS) or [])
    locked = bool(ss.get(PERSISTED_ACTIONS_LOCKED))
    persisted_text = ss.get(PERSISTED_ACTIONS_FINAL_TEXT)
    if locked:
        ss[ACTIONS_MANUAL_LOCKED] = True
        ss[PROCEDURES_IS_MANUAL] = True
        if persisted_text is not None and ACTIONS_TEXTAREA_WIDGET not in ss:
            text = str(persisted_text)
            ss[ACTIONS_FINAL_TEXT] = text
            ss[SAVED_PROCEDURES_TEXT] = text
            ss["actions_taken_editor"] = text
            ss[ACTIONS_TEXTAREA_WIDGET] = text
    elif persisted_text is not None and ACTIONS_TEXTAREA_WIDGET not in ss and _is_blank_form_value(ss.get(ACTIONS_FINAL_TEXT)):
        text = str(persisted_text)
        if text.strip():
            ss[ACTIONS_FINAL_TEXT] = text
            ss[SAVED_PROCEDURES_TEXT] = text
            ss["actions_taken_editor"] = text
            ss[ACTIONS_TEXTAREA_WIDGET] = text
    ratio = str(ss.get(PERSISTED_LIABILITY_RATIO) or "").strip()
    if ratio and "liability_ratio_select" not in ss:
        ss["liability_ratio_select"] = ratio
        ss[SAVED_LIABILITY_RATIO_SELECT] = ratio
    if "selected_articles" not in ss and isinstance(ss.get(PERSISTED_SELECTED_ARTICLES), list):
        ss["selected_articles"] = list(ss.get(PERSISTED_SELECTED_ARTICLES) or [])
    for field_id, saved_key, legacy_key, shadow_key in (
        ("accident_results", "saved_accident_results_text", "accident_results", PERSISTED_ACCIDENT_RESULTS),
        ("technical_description", "saved_technical_description_text", "technical_description", PERSISTED_TECHNICAL_DESCRIPTION),
        ("p1_reasons", "saved_p1_reasons_text", "p1_reasons", PERSISTED_P1_REASONS),
        ("p2_reasons", "saved_p2_reasons_text", "p2_reasons", PERSISTED_P2_REASONS),
    ):
        _lock_key, _cleared_key, text_key = _tab3_guard_keys(field_id)
        if ss.get(_cleared_key):
            if saved_key not in ss:
                ss[saved_key] = ""
                ss[legacy_key] = ""
            continue
        if ss.get(_lock_key):
            held = str(ss.get(text_key) or ss.get(shadow_key) or "")
            if saved_key not in ss or _is_blank_form_value(ss.get(saved_key)):
                ss[saved_key] = held
                ss[legacy_key] = held
            continue
        held = str(ss.get(shadow_key) or "")
        if held.strip() and saved_key not in ss:
            ss[saved_key] = held
            ss[legacy_key] = held
    video = ss.get(PERSISTED_VIDEO_DOC)
    if isinstance(video, dict):
        for field, value in video.items():
            if field not in ss and value is not None and _is_assignable_data_key(field):
                _assign_session_if_allowed(field, list(value) if isinstance(value, list) else value)
    if "gallery_photos" not in ss and isinstance(ss.get(PERSISTED_GALLERY_PHOTOS), list):
        _assign_session_if_allowed("gallery_photos", list(ss.get(PERSISTED_GALLERY_PHOTOS) or []))
        _assign_session_if_allowed("accident_photos_data", list(ss.get("gallery_photos") or []))
    sketch = ss.get(PERSISTED_SKETCH_STATE)
    if isinstance(sketch, dict):
        for field, value in sketch.items():
            if field not in ss and value is not None and _is_assignable_data_key(field):
                _assign_session_if_allowed(field, value)


def _hold_tab_fields_across_pages() -> None:
    _restore_persisted_tab_fields()
    _pin_tab_widget_keys()


def clear_permanent_form_data() -> None:
    st.session_state.pop("_PERMANENT_FORM_DATA_", None)
    try:
        pf = get_permanent_form_disk()
        if pf.is_file():
            pf.unlink()
    except OSError:
        pass


def init_and_load_state():
    if "state_initialized" in st.session_state:
        return
    draft_path = get_draft_file_path()
    if os.path.exists(draft_path):
        try:
            with open(draft_path, "r", encoding="utf-8") as draft_file:
                saved_data = json.load(draft_file)
            saved_data = _filter_loaded_mapping(saved_data)
            for key, default_val in DEFAULT_REPORT_STATE.items():
                if not _is_assignable_data_key(key):
                    continue
                _assign_session_if_allowed(key, saved_data.get(key, default_val))
            queue_load_page1_payload(saved_data)
            # استرجع الأطراف/المركبات المحفوظة يدوياً إن وُجدت
            if isinstance(saved_data.get("parties"), list):
                _assign_session_if_allowed("parties", saved_data.get("parties") or _blank_parties())
            if isinstance(saved_data.get("vehicles"), list):
                _assign_session_if_allowed("vehicles", saved_data.get("vehicles") or _blank_vehicles())
            # طبّق رقم/موقع/سبب على saved_acc_* فقط (لا تعيين قسري على ودجات text_input)
            for _widget_key, _saved_key in WIDGET_TO_SAVED_ACC.items():
                _top = saved_data.get(_saved_key, saved_data.get(_widget_key))
                if not _is_blank_p1_value(_top) and _is_blank_p1_value(st.session_state.get(_saved_key)):
                    _assign_session_if_allowed(_saved_key, _top)
            for _core_key in ("hijri_date", "p1_acc_date", "p1_acc_time"):
                _top = saved_data.get(_core_key)
                if not _is_blank_p1_value(_top) and _is_blank_p1_value(st.session_state.get(_core_key)):
                    _assign_session_if_allowed(_core_key, _top)
            if saved_data.get("last_saved_time"):
                _assign_session_if_allowed("last_saved_time", saved_data.get("last_saved_time"))
                _assign_session_if_allowed("last_saved_at", saved_data.get("last_saved_time"))
        except Exception:
            for key, default_val in DEFAULT_REPORT_STATE.items():
                if not _is_assignable_data_key(key):
                    continue
                try:
                    st.session_state.setdefault(key, default_val)
                except Exception:
                    continue
    else:
        for key, default_val in DEFAULT_REPORT_STATE.items():
            if not _is_assignable_data_key(key):
                continue
            try:
                st.session_state.setdefault(key, default_val)
            except Exception:
                continue
    if not isinstance(st.session_state.get("selected_articles"), list):
        st.session_state.selected_articles = []
    if not isinstance(st.session_state.get("selected_actions_multi"), list):
        st.session_state.selected_actions_multi = ["1. صلح وتنازل ميداني نهائي"]
    if not isinstance(st.session_state.get("video_findings"), list):
        st.session_state.video_findings = []
    for text_key in ("accident_results", "technical_description", "legal_opinion", "extra_procedure", "video_timestamp", "video_custom_notes", "p1_title_input", "p2_custom_title", "p1_reasons", "p2_reasons", "acc_nature_custom", "rights_custom", "actions_taken_editor"):
        if not isinstance(st.session_state.get(text_key), str):
            st.session_state[text_key] = ""
    if not isinstance(st.session_state.get("show_page_numbers"), bool):
        st.session_state.show_page_numbers = False
    if not isinstance(st.session_state.get("auto_analyze_video"), bool):
        st.session_state.auto_analyze_video = False
    _ensure_results_extras_defaults()
    _ensure_procedures_defaults()
    _migrate_saved_opinion_texts_in_session()
    if not isinstance(st.session_state.get(SAVED_HAS_ANIMALS), bool):
        st.session_state[SAVED_HAS_ANIMALS] = bool(st.session_state.get(SAVED_HAS_ANIMALS))
    if not isinstance(st.session_state.get(SAVED_HAS_PROP), bool):
        st.session_state[SAVED_HAS_PROP] = bool(st.session_state.get(SAVED_HAS_PROP))
    if not isinstance(st.session_state.get(SAVED_ANIMALS_DESC), str):
        st.session_state[SAVED_ANIMALS_DESC] = str(st.session_state.get(SAVED_ANIMALS_DESC) or "")
    if not isinstance(st.session_state.get(SAVED_PROP_DESC), str):
        st.session_state[SAVED_PROP_DESC] = str(st.session_state.get(SAVED_PROP_DESC) or "")
    if not isinstance(st.session_state.get("include_sketch"), bool):
        st.session_state.include_sketch = True
    if not isinstance(st.session_state.get("include_aerial"), bool):
        st.session_state.include_aerial = True
    if st.session_state.get("report_media_mode") not in ("كلاهما", "كروكي فقط", "جوي فقط"):
        st.session_state.report_media_mode = "كلاهما"
    if not isinstance(st.session_state.get("saved_satellite_state"), dict):
        st.session_state.saved_satellite_state = {}
    if not isinstance(st.session_state.get("aerial_sketch_data_url"), str):
        st.session_state.aerial_sketch_data_url = ""
    if not st.session_state.get("aerial_place"):
        st.session_state.aerial_place = "below"
    # مواءمة مفاتيح الجلسة القديمة مع المخزن الدائم
    if st.session_state.get("saved_satellite_state") and not st.session_state.get("_saved_satellite_state"):
        st.session_state["_saved_satellite_state"] = dict(st.session_state.get("saved_satellite_state") or {})
    if st.session_state.get("studio_layout_mode") and not st.session_state.get("_studio_layout_mode"):
        st.session_state["_studio_layout_mode"] = st.session_state.get("studio_layout_mode")
    _normalize_loaded_video_state()
    st.session_state.law_selection_sig = tuple(st.session_state.get("selected_articles") or [])
    st.session_state["state_initialized"] = True

def _extract_rows_from_editor_state(ed_val, base_rows):
    if isinstance(ed_val, pd.DataFrame):
        return _frame_records(ed_val)
    if isinstance(ed_val, dict) and any(k in ed_val for k in ("edited_rows", "added_rows", "deleted_rows")):
        ed, ad, dl = ed_val.get("edited_rows") or {}, ed_val.get("added_rows") or [], ed_val.get("deleted_rows") or []
        if not ed and not ad and not dl:
            return None
        rows = [dict(r) for r in (base_rows or []) if isinstance(r, dict)]
        for ik, patch in ed.items():
            if str(ik).isdigit() and int(ik) < len(rows) and isinstance(patch, dict):
                rows[int(ik)].update(patch)
        for di in sorted({int(i) for i in dl if str(i).isdigit()}, reverse=True):
            if di < len(rows):
                rows.pop(di)
        for ar in ad:
            if isinstance(ar, dict) and any(str(v or "").strip() for v in ar.values()):
                rows.append(dict(ar))
        return rows
    return None


def _flush_page1_editors_to_session() -> None:
    """اسحب آخر قيم محرري الأطراف/المركبات (DataFrame أو دلتا Streamlit) إلى الجلسة قبل الحفظ اليدوي."""
    ep = _extract_rows_from_editor_state(st.session_state.get("p1_parties_editor"), st.session_state.get("parties") or [])
    if ep is not None:
        rows, _ = _normalize_party_qualification_rows(_normalize_party_labels_list(ep))
        rows = _normalize_party_labels_list(rows)
        st.session_state.parties = rows
        st.session_state.p1_parties_records = _clone_page1_value(rows)
    ev = _extract_rows_from_editor_state(st.session_state.get("p1_vehicles_editor"), st.session_state.get("vehicles") or [])
    if ev is not None:
        p_now = _normalize_party_labels_list(st.session_state.get("parties") or [])
        _mark_missing_driver_vehicles_as_deleted(p_now, ev, rendered_labels=st.session_state.get("_rendered_vehicle_labels"))
        aligned = _align_vehicles_to_non_pedestrian_parties(p_now, ev, respect_deletions=True)
        ex_lbls = {_canonical_party_label(p.get("الطرف")) for p in p_now if isinstance(p, dict)}
        for _v in aligned:
            if isinstance(_v, dict) and not _is_blank_vehicle_row(_v):
                _vl = _canonical_party_label(_v.get("الطرف"))
                if _vl and _vl not in ex_lbls:
                    p_now.append(_sanitize_party_row({"الطرف": _vl, "الاسم": "", "الهوية": "", "المشاركة": "سائق", "الحالة": "سليم", "التأهيل": "مؤهل للقيادة"}))
                    ex_lbls.add(_vl)
        st.session_state.parties = p_now
        st.session_state.p1_parties_records = _clone_page1_value(p_now)
        st.session_state.vehicles = aligned
        st.session_state.p1_vehicles_records = _clone_page1_value(aligned)

# === تذكّر/استرجاع الكروكي والجوي (قبل مسارات الحفظ — Top-level) ===
SKETCH_DATA_URL_KEY = "sketch_data_url"
SKETCH_URI_PATH = SAVED_IMAGES_DIR / "adopted_sketch_uri.txt"
SKETCH_SVG_PATH = SAVED_IMAGES_DIR / "adopted_sketch.svg"
SKETCH_SCENE_PATH = SAVED_IMAGES_DIR / "adopted_sketch_scene.json"


def _sketch_store_paths():
    folder = SAVED_IMAGES_DIR
    return (
        folder / "adopted_sketch_uri.txt",
        folder / "adopted_sketch.svg",
        folder / "adopted_sketch_scene.json",
    )


def _active_draft_key() -> str:
    dept = str(st.session_state.get("active_dept_id") or "ardah").strip() or "ardah"
    cid = str(st.session_state.get("browser_cid") or get_browser_cid() or "local").strip() or "local"
    return f"{dept}:{cid}"


def _scene_json_text(scene) -> str:
    if isinstance(scene, str):
        return scene.strip()
    if isinstance(scene, dict) and scene:
        try:
            return json.dumps(scene, ensure_ascii=False)
        except (TypeError, ValueError):
            return ""
    return ""


def _parse_scene(raw):
    if isinstance(raw, dict):
        return dict(raw)
    text = str(raw or "").strip()
    if not text:
        return {}
    try:
        data = json.loads(text)
    except (TypeError, ValueError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def persist_kroky_media(image: str = "", svg: str = "", scene=None, case_id=None) -> None:
    """احفظ الكروكي في الجلسة والقرص ومسودة قاعدة البيانات والملف النشط."""
    image = str(image or st.session_state.get("sketch_data_url") or "").strip()
    svg = str(svg or st.session_state.get("sketch_svg") or "").strip()
    scene_obj = scene if scene is not None else (
        st.session_state.get("kroky_scene_json")
        or st.session_state.get("_saved_asphalt_state")
        or st.session_state.get("saved_asphalt_state")
        or {}
    )
    scene_text = _scene_json_text(scene_obj)
    if image.startswith("data:image/"):
        st.session_state["sketch_data_url"] = image
        st.session_state[SKETCH_DATA_URL_KEY] = image
    if "<svg" in svg.lower():
        st.session_state["sketch_svg"] = svg
    if isinstance(scene_obj, dict) and scene_obj:
        st.session_state["kroky_scene_json"] = dict(scene_obj)
        st.session_state["_saved_asphalt_state"] = dict(scene_obj)
        st.session_state["saved_asphalt_state"] = dict(scene_obj)
    uri_path, svg_path, scene_path = _sketch_store_paths()
    try:
        SAVED_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
        if image.startswith("data:image/"):
            uri_path.write_text(image, encoding="utf-8")
        if "<svg" in svg.lower():
            svg_path.write_text(svg, encoding="utf-8")
        if scene_text:
            scene_path.write_text(scene_text, encoding="utf-8")
    except OSError:
        pass
    resolved_id = case_id or st.session_state.get("active_record_id") or st.session_state.get("est_case_id")
    try:
        resolved_id = int(resolved_id) if resolved_id else None
    except (TypeError, ValueError):
        resolved_id = None
    try:
        from database import remember_session_case, save_active_draft, get_case, persist_sketch_copy, save_case

        save_active_draft(
            _active_draft_key(),
            case_id=resolved_id,
            sketch_data_url=image if image.startswith("data:image/") else "",
            sketch_svg=svg if "<svg" in svg.lower() else "",
            kroky_scene_json=scene_text,
        )
        sid = str(st.session_state.get("_session_sid") or "").strip()
        if sid and resolved_id:
            remember_session_case(sid, resolved_id)
        if resolved_id:
            payload = get_case(resolved_id) or {}
            sketch = dict(payload.get("sketch") or {})
            if image.startswith("data:image/"):
                sketch["image_data_uri"] = image
            if "<svg" in svg.lower():
                sketch["svg_markup"] = svg
            if scene_text:
                sketch["kroky_scene_json"] = scene_text
            payload["sketch"] = sketch
            save_case(persist_sketch_copy(payload), resolved_id)
    except Exception:
        pass
    if resolved_id:
        try:
            current = {str(key): str(value) for key, value in dict(st.query_params).items()}
            if current.get("case_id") != str(resolved_id):
                st.query_params["case_id"] = str(resolved_id)
        except Exception:
            pass


def hydrate_active_kroky() -> None:
    """أعد الكروكي بعد تحديث المتصفح قبل رسم التبويبات ومعاينة الطباعة."""
    image = str(st.session_state.get("sketch_data_url") or "").strip()
    svg = str(st.session_state.get("sketch_svg") or "").strip()
    scene = _parse_scene(st.session_state.get("kroky_scene_json") or st.session_state.get("_saved_asphalt_state"))
    try:
        draft_path = get_draft_file_path()
        if draft_path and os.path.exists(draft_path):
            with open(draft_path, "r", encoding="utf-8") as draft_file:
                draft_data = json.load(draft_file)
            if isinstance(draft_data, dict):
                if not image.startswith("data:image/"):
                    image = str(draft_data.get("sketch_data_url") or "").strip()
                if "<svg" not in svg.lower():
                    svg = str(draft_data.get("sketch_svg") or "").strip()
                if not scene:
                    scene = _parse_scene(draft_data.get("kroky_scene_json") or draft_data.get("kroky_state") or draft_data.get("saved_asphalt_state"))
    except Exception:
        pass
    uri_path, svg_path, scene_path = _sketch_store_paths()
    if not image.startswith("data:image/") and uri_path.is_file():
        try:
            image = uri_path.read_text(encoding="utf-8").strip()
        except OSError:
            image = ""
    if "<svg" not in svg.lower() and svg_path.is_file():
        try:
            svg = svg_path.read_text(encoding="utf-8").strip()
        except OSError:
            svg = ""
    if not scene and scene_path.is_file():
        try:
            scene = _parse_scene(scene_path.read_text(encoding="utf-8"))
        except OSError:
            scene = {}
    case_id = st.session_state.get("active_record_id") or st.session_state.get("est_case_id")
    if not case_id:
        try:
            case_id = str(st.query_params.get("case_id") or "").strip()
        except Exception:
            case_id = ""
    if not case_id:
        try:
            from database import session_last_case_id

            case_id = session_last_case_id(str(st.session_state.get("_session_sid") or st.query_params.get("s") or ""))
        except Exception:
            case_id = None
    try:
        from database import get_active_draft, get_case, restore_sketch_copy

        draft = get_active_draft(_active_draft_key()) or {}
        if not case_id and draft.get("case_id"):
            case_id = draft.get("case_id")
        if not image.startswith("data:image/"):
            image = str(draft.get("sketch_data_url") or "").strip()
        if "<svg" not in svg.lower():
            svg = str(draft.get("sketch_svg") or "").strip()
        if not scene:
            scene = _parse_scene(draft.get("kroky_scene_json"))
        if case_id:
            payload = restore_sketch_copy(get_case(int(case_id)) or {})
            sketch = payload.get("sketch") or {}
            if not image.startswith("data:image/"):
                image = str(sketch.get("image_data_uri") or "").strip()
            if "<svg" not in svg.lower():
                svg = str(sketch.get("svg_markup") or "").strip()
            if not scene:
                scene = _parse_scene(sketch.get("kroky_scene_json"))
            st.session_state["est_case_id"] = int(case_id)
            st.session_state["active_record_id"] = int(case_id)
    except Exception:
        pass
    if image.startswith("data:image/"):
        st.session_state["sketch_data_url"] = image
    if "<svg" in svg.lower():
        st.session_state["sketch_svg"] = svg
    if scene:
        st.session_state["kroky_scene_json"] = dict(scene)
        if not isinstance(st.session_state.get("_saved_asphalt_state"), dict) or not st.session_state.get("_saved_asphalt_state"):
            st.session_state["_saved_asphalt_state"] = dict(scene)
            st.session_state["saved_asphalt_state"] = dict(scene)
AERIAL_DATA_URL_KEY = "aerial_sketch_data_url"
AERIAL_URI_PATH = SAVED_IMAGES_DIR / "adopted_aerial_uri.txt"
AERIAL_STATE_PATH = SAVED_IMAGES_DIR / "adopted_aerial_state.json"
REPORT_MEDIA_MODE_PATH = SAVED_IMAGES_DIR / "report_media_mode.txt"
REPORT_MEDIA_OPTIONS = ("كلاهما", "كروكي فقط", "جوي فقط")
REPORT_MEDIA_MODE_KEY = "report_media_mode"
REPORT_MEDIA_MODE_UI_KEY = "report_media_mode_ui"

def _remember_sketch_data_url(data_uri: str, state_key: str = SKETCH_DATA_URL_KEY):
    image = str(data_uri or "").strip()
    if not image.startswith("data:image/"):
        return
    st.session_state[state_key] = image
    st.session_state[SKETCH_DATA_URL_KEY] = image
    persist_kroky_media(image=image)

def _load_remembered_sketch():
    current = str(st.session_state.get(SKETCH_DATA_URL_KEY) or "").strip()
    if current.startswith("data:image/"):
        return
    stored = ""
    uri_path, _svg_path, _scene_path = _sketch_store_paths()
    if uri_path.is_file():
        try:
            stored = uri_path.read_text(encoding="utf-8").strip()
        except OSError:
            stored = ""
    if stored.startswith("data:image/"):
        st.session_state[SKETCH_DATA_URL_KEY] = stored
        hydrate_active_kroky()
        return
    try:
        from database import get_case, restore_sketch_copy
        case_id = st.session_state.get("est_case_id")
        if case_id:
            payload = restore_sketch_copy(get_case(int(case_id)) or {})
            sketch = payload.get("sketch") or {}
            image = str(sketch.get("image_data_uri") or "").strip()
            svg = str(sketch.get("svg_markup") or "").strip()
            if image.startswith("data:image/"):
                st.session_state[SKETCH_DATA_URL_KEY] = image
            if "<svg" in svg.lower():
                st.session_state["sketch_svg"] = svg
    except Exception:
        pass


def _clear_remembered_sketch():
    for key in (
        SKETCH_DATA_URL_KEY,
        "sketch_svg",
        "kroky_scene_json",
        "kroky_state",
        "_saved_asphalt_state",
        "saved_asphalt_state",
        "_last_sketch_commit_ts",
    ):
        st.session_state.pop(key, None)
    uri_path, svg_path, scene_path = _sketch_store_paths()
    try:
        for path in (uri_path, svg_path, scene_path, SAVED_IMAGES_DIR / "adopted_sketch.png"):
            if path.is_file():
                path.unlink()
    except OSError:
        pass
    try:
        from database import clear_active_draft

        clear_active_draft(_active_draft_key())
    except Exception:
        pass


def _remember_aerial_data_url(data_uri: str, map_state=None):
    image = str(data_uri or "").strip()
    if not image.startswith("data:image/"):
        return
    st.session_state[AERIAL_DATA_URL_KEY] = image
    st.session_state["aerial_sketch_data_url"] = image
    st.session_state["include_aerial"] = True
    state = map_state if isinstance(map_state, dict) else {}
    st.session_state["_saved_satellite_state"] = dict(state)
    st.session_state["saved_satellite_state"] = dict(state)
    try:
        SAVED_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
        AERIAL_URI_PATH.write_text(image, encoding="utf-8")
        AERIAL_STATE_PATH.write_text(
            json.dumps({
                "state": state,
                "aerial_place": st.session_state.get("aerial_place", "below"),
                "studio_layout_mode": st.session_state.get("_studio_layout_mode")
                    or st.session_state.get("studio_layout_mode")
                    or "🖥️ عرض مزدوج: الكروكي التفاعلي وبجانبه خريطة التصوير الجوي",
                "report_media_mode": st.session_state.get("report_media_mode", "كلاهما"),
                "include_aerial": True,
            }, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except OSError:
        pass

def _load_remembered_aerial():
    current = str(st.session_state.get(AERIAL_DATA_URL_KEY) or st.session_state.get("aerial_sketch_data_url") or "").strip()
    restored_image = False
    if not current.startswith("data:image/") and AERIAL_URI_PATH.is_file():
        try:
            stored = AERIAL_URI_PATH.read_text(encoding="utf-8").strip()
        except OSError:
            stored = ""
        if stored.startswith("data:image/"):
            st.session_state[AERIAL_DATA_URL_KEY] = stored
            st.session_state["aerial_sketch_data_url"] = stored
            current = stored
            restored_image = True
    existing_state = st.session_state.get("_saved_satellite_state") or st.session_state.get("saved_satellite_state")
    need_meta = restored_image or not isinstance(existing_state, dict) or not existing_state
    if need_meta and AERIAL_STATE_PATH.is_file():
        try:
            meta = json.loads(AERIAL_STATE_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, TypeError):
            meta = {}
        if isinstance(meta, dict):
            state = meta.get("state") if isinstance(meta.get("state"), dict) else {}
            if state and (not isinstance(existing_state, dict) or not existing_state):
                st.session_state["_saved_satellite_state"] = dict(state)
                st.session_state["saved_satellite_state"] = dict(state)
            # لا ت overlapping مع ودجتات الجلسة بعد تهيئتها
            if restored_image or "aerial_place_choice" not in st.session_state:
                if meta.get("aerial_place") in ("below", "beside"):
                    st.session_state["aerial_place"] = meta.get("aerial_place")
                    st.session_state["aerial_place_choice"] = (
                        "بجانب الكروكي" if meta.get("aerial_place") == "beside" else "أسفل الكروكي"
                    )
            if restored_image or "_studio_layout_mode" not in st.session_state:
                layout = str(meta.get("studio_layout_mode") or "").strip()
                if layout:
                    st.session_state["studio_layout_mode"] = layout
                    st.session_state["_studio_layout_mode"] = layout
            if restored_image or "report_media_mode" not in st.session_state:
                mode = str(meta.get("report_media_mode") or "").strip()
                if mode in ("كلاهما", "كروكي فقط", "جوي فقط"):
                    st.session_state["report_media_mode"] = mode
                    st.session_state.pop("report_media_mode_ui", None)
            if restored_image and "include_aerial" in meta:
                st.session_state["include_aerial"] = bool(meta.get("include_aerial"))
    if current.startswith("data:image/") and st.session_state.get("include_aerial") is None:
        st.session_state["include_aerial"] = True
    # استرجاع وضع العرض من الملف الدائم إن لزم
    if st.session_state.get("report_media_mode") not in ("كلاهما", "كروكي فقط", "جوي فقط"):
        try:
            if REPORT_MEDIA_MODE_PATH.is_file():
                disk_mode = REPORT_MEDIA_MODE_PATH.read_text(encoding="utf-8").strip()
                if disk_mode in ("كلاهما", "كروكي فقط", "جوي فقط"):
                    st.session_state["report_media_mode"] = disk_mode
                    st.session_state.pop("report_media_mode_ui", None)
        except OSError:
            pass

def _clear_remembered_aerial():
    for key in (
        AERIAL_DATA_URL_KEY,
        "aerial_sketch_data_url",
        "_saved_satellite_state",
        "saved_satellite_state",
        "_last_aerial_commit_ts",
    ):
        st.session_state.pop(key, None)
    st.session_state["include_aerial"] = False
    try:
        for path in (AERIAL_URI_PATH, AERIAL_STATE_PATH):
            if path.is_file():
                path.unlink()
    except OSError:
        pass

# استرجاع مبكر للكروكي/الجوي قبل أي واجهة أو حفظ
try:
    _load_remembered_sketch()
except Exception:
    pass
try:
    _load_remembered_aerial()
except Exception:
    pass

def save_current_work():
    data_to_save = {}
    # مزامنة مفاتيح العرض/الجوي قبل الحفظ اليدوي فقط
    if st.session_state.get("_studio_layout_mode"):
        _assign_session_if_allowed("studio_layout_mode", st.session_state.get("_studio_layout_mode"))
    if isinstance(st.session_state.get("_saved_satellite_state"), dict):
        _assign_session_if_allowed("saved_satellite_state", dict(st.session_state.get("_saved_satellite_state") or {}))
    if st.session_state.get("aerial_place_choice"):
        _assign_session_if_allowed(
            "aerial_place",
            "beside" if str(st.session_state.get("aerial_place_choice")).startswith("بجانب") else "below",
        )
    media_mode = st.session_state.get("report_media_mode") or "كلاهما"
    if media_mode == "كروكي فقط":
        _assign_session_if_allowed("include_sketch", True)
        _assign_session_if_allowed("include_aerial", False)
    elif media_mode == "جوي فقط":
        _assign_session_if_allowed("include_sketch", False)
        _assign_session_if_allowed("include_aerial", True)
    else:
        _assign_session_if_allowed("include_sketch", True)
        _assign_session_if_allowed("include_aerial", True)
        _assign_session_if_allowed("report_media_mode", "كلاهما")
    for key in EXPLICIT_DATA_KEYS:
        if key in ("confirm_clear", "page1_data"):
            continue
        if key in st.session_state:
            try:
                json.dumps(st.session_state[key], ensure_ascii=False, default=str)
                data_to_save[key] = st.session_state[key]
            except Exception:
                continue
    for key in tuple(st.session_state.keys()):
        name = str(key)
        if not name.startswith("_persisted_") or name in data_to_save:
            continue
        if not _is_assignable_data_key(name):
            continue
        try:
            json.dumps(st.session_state.get(name), ensure_ascii=False, default=str)
            data_to_save[name] = st.session_state.get(name)
        except Exception:
            continue
    for secret_key_name in (
        "api_key_persist",
        "api_key_persistent",
        "widget_api_key_input",
        "api_key_input",
        "api_key_widget",
        "analysis_api_key",
    ):
        data_to_save.pop(secret_key_name, None)
    sketch_img_now = str(st.session_state.get("sketch_data_url") or "").strip()
    sketch_svg_now = str(st.session_state.get("sketch_svg") or "").strip()
    scene_now = st.session_state.get("kroky_scene_json") or st.session_state.get("_saved_asphalt_state") or {}
    if sketch_img_now.startswith("data:image/"):
        try:
            from database import _compress_data_uri
            data_to_save["sketch_data_url"] = _compress_data_uri(sketch_img_now)
        except Exception:
            data_to_save["sketch_data_url"] = sketch_img_now
    if "<svg" in sketch_svg_now.lower():
        data_to_save["sketch_svg"] = sketch_svg_now
    if scene_now:
        data_to_save["kroky_scene_json"] = scene_now
        data_to_save["kroky_state"] = scene_now
    ensure_core_accident_fields_from_vault()
    page1_payload = _filter_loaded_mapping(export_page1_payload())
    data_to_save["page1_data"] = page1_payload
    # مفاتيح البيانات saved_acc_* + توافق خلفي مع p1_acc_*
    for widget_key, saved_key in WIDGET_TO_SAVED_ACC.items():
        val = _read_core_accident_value(widget_key)
        if _is_blank_p1_value(val):
            val = page1_payload.get(widget_key)
        if not _is_blank_p1_value(val):
            if _is_assignable_data_key(saved_key):
                data_to_save[saved_key] = val
            if _is_assignable_data_key(widget_key):
                data_to_save[widget_key] = val
    for key in ("hijri_date", "p1_acc_date", "p1_acc_time"):
        val = st.session_state.get(key)
        if _is_blank_p1_value(val):
            val = page1_payload.get(key)
        if not _is_blank_p1_value(val):
            data_to_save[key] = val
    aerial_img = str(st.session_state.get("aerial_sketch_data_url") or st.session_state.get("aerial_data_url") or "")
    sat_state = st.session_state.get("saved_satellite_state") or st.session_state.get("_saved_satellite_state") or {}
    if aerial_img.startswith("data:image/"):
        _remember_aerial_data_url(aerial_img, sat_state if isinstance(sat_state, dict) else {})
        data_to_save["has_aerial_image"] = True
        data_to_save["satellite_img_b64"] = True
    else:
        data_to_save["has_aerial_image"] = False
        data_to_save["satellite_img_b64"] = False
    sketch_img = str(st.session_state.get("sketch_data_url") or "")
    if sketch_img.startswith("data:image/"):
        persist_kroky_media(
            image=sketch_img,
            svg=str(st.session_state.get("sketch_svg") or ""),
            scene=st.session_state.get("kroky_scene_json") or st.session_state.get("_saved_asphalt_state"),
        )
        data_to_save["has_sketch_image"] = True
    else:
        data_to_save["has_sketch_image"] = False
    asphalt_state = st.session_state.get("_saved_asphalt_state") or st.session_state.get("saved_asphalt_state") or {}
    if isinstance(asphalt_state, dict) and asphalt_state:
        st.session_state["_saved_asphalt_state"] = dict(asphalt_state)
        st.session_state["saved_asphalt_state"] = dict(asphalt_state)
        data_to_save["saved_asphalt_state"] = {
            k: v for k, v in asphalt_state.items() if k != "image"
        }
    data_to_save["report_media_mode"] = st.session_state.get("report_media_mode", "كلاهما")
    data_to_save["include_aerial"] = bool(st.session_state.get("include_aerial", True))
    data_to_save["include_sketch"] = bool(st.session_state.get("include_sketch", True))
    data_to_save["aerial_place"] = st.session_state.get("aerial_place", "below")
    data_to_save["studio_layout_mode"] = st.session_state.get("studio_layout_mode") or st.session_state.get("_studio_layout_mode")
    data_to_save["saved_satellite_state"] = sat_state if isinstance(sat_state, dict) else {}
    # أطراف/مركبات معتمدة في الجلسة + صفوف المركبات المحذوفة يدوياً
    data_to_save["parties"] = list(st.session_state.get("parties") or [])
    data_to_save["vehicles"] = list(st.session_state.get("vehicles") or [])
    data_to_save[DELETED_VEHICLE_LABELS_KEY] = list(_get_deleted_vehicle_labels())
    now_str = datetime.now(ZoneInfo("Asia/Riyadh")).strftime("%Y-%m-%d | %I:%M:%S %p")
    data_to_save["last_saved_time"] = now_str
    _assign_session_if_allowed("last_saved_time", now_str)
    _assign_session_if_allowed("last_saved_at", now_str)
    try:
        draft_path = get_draft_file_path(for_write=True)
        Path(draft_path).parent.mkdir(parents=True, exist_ok=True)
        with open(draft_path, "w", encoding="utf-8") as draft_file:
            json.dump(data_to_save, draft_file, ensure_ascii=False, indent=2, default=str)
        try:
            from database import get_case, persist_sketch_copy, save_case
            from estidlal_bridge import _sketch_svg, _sketch_uri
            case_id = st.session_state.get("est_case_id")
            if case_id:
                payload = get_case(int(case_id)) or {}
                sketch = dict(payload.get("sketch") or {})
                image = str(st.session_state.get("sketch_data_url") or _sketch_uri() or "").strip()
                svg = str(st.session_state.get("sketch_svg") or _sketch_svg() or "").strip()
                if image.startswith("data:image"):
                    sketch["image_data_uri"] = image
                if "<svg" in svg.lower():
                    sketch["svg_markup"] = svg
                payload["sketch"] = sketch
                save_case(persist_sketch_copy(payload), int(case_id))
        except Exception:
            pass
        return True
    except OSError as error:
        st.error(f"حدث خطأ أثناء حفظ المسودة: {error}")
        return False

def _coerce_text_columns(frame, columns):
    """ثبّت أعمدة الأرقام كنصوص فارغة بدل NaN أو الأعداد العشرية."""
    if frame is None or getattr(frame, "empty", True):
        return frame
    cleaned = frame.copy()
    for column in columns:
        if column not in cleaned.columns:
            cleaned[column] = ""
        cleaned[column] = cleaned[column].map(as_text)
    return cleaned


def _store_live_party_editor(frame) -> None:
    if frame is None or not hasattr(frame, "to_dict"):
        return
    rows, _ = _normalize_party_qualification_rows(_normalize_party_labels_list(_frame_records(frame)))
    rows = [coerce_party_row(row) for row in rows]
    st.session_state.parties = rows
    st.session_state.p1_parties_records = _clone_page1_value(rows)
    st.session_state._live_parties_records = _clone_page1_value(rows)


def _store_live_vehicle_editor(frame) -> None:
    if frame is None or not hasattr(frame, "to_dict"):
        return
    rows = [coerce_vehicle_row(row) for row in _frame_records(frame)]
    previous = {
        _canonical_party_label(item.get("الطرف")): item
        for item in (st.session_state.get("vehicles") or [])
        if isinstance(item, dict)
    }
    for row in rows:
        old = previous.get(_canonical_party_label(row.get("الطرف"))) or {}
        for key in ("owner_name", "owner_id", "auth_status", "اسم المالك", "هوية المالك", "حالة التفويض"):
            if not as_text(row.get(key)) and as_text(old.get(key)):
                row[key] = old.get(key)
    st.session_state.vehicles = rows
    st.session_state.p1_vehicles_records = _clone_page1_value(rows)
    st.session_state._live_vehicles_records = _clone_page1_value(rows)


def perform_manual_save(show_toast: bool = True) -> bool:
    """مسار الحفظ اليدوي الموحّد: مزامنة المحررات → ظل التبويب3 كاملاً → مسودة + خزنة محلية."""
    try:
        _capture_persisted_tab_fields()
        _flush_page1_editors_to_session()
        ensure_core_accident_fields_from_vault()
        _mirror_page1_fields()
        # الحفظ اليدوي يسمح بالفراغ المقصود؛ الحقول الأساسية تُحقن من الخزنة قبلها إن فُرغت بالتنقل
        sync_page1_to_vault(
            extra_keys=list(PAGE1_EXTRA_SYNC_KEYS),
            write_disk=True,
            allow_blank_overwrite=True,
        )
        # زر «حفظ واعتماد البيانات» يحفظ الظل كاملاً لا وقت فقط
        sync_permanent_form_data(reason="manual_save")
        ok = save_current_work()
        if ok:
            try:
                _save_estidlal_state()
            except Exception:
                pass
            try:
                import estidlal_persistence as _bp
                _bp.save_full_workspace(reason="manual_save")
            except Exception:
                pass
            st.session_state["_last_persisted_stamp"] = str(st.session_state.get("last_saved_at") or "")
            st.session_state["_save_success_banner"] = st.session_state.get("last_saved_time")
            if show_toast:
                st.toast("تم حفظ جميع بيانات التقرير والصفحات بنجاح", icon="💾")
        return bool(ok)
    except Exception as error:
        st.error(f"تعذر إتمام الحفظ اليدوي: {error}")
        return False


@st.cache_data(show_spinner=False)
def _estidlal_field_styles_markup() -> str:
    return """
    <style>
    div[data-baseweb="select"] > div,
    div[data-baseweb="input"] > div,
    div[data-baseweb="textarea"] > div,
    .stTextInput input,
    .stTextArea textarea,
    .stSelectbox div[role="button"] {
        background: #ffffff !important;
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        border: 1.5px solid #94A3B8 !important;
        border-radius: 10px !important;
        box-shadow: none !important;
    }
    div[data-testid="stMultiSelect"] div[data-baseweb="select"] > div,
    .stMultiSelect div[role="button"],
    .stMultiSelect div[data-baseweb="select"] > div {
        background: #ffffff !important;
        background-color: #ffffff !important;
        background-image: none !important;
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        border: 1px solid #94A3B8 !important;
        border-radius: 10px !important;
        box-shadow: none !important;
    }
    .save-bar-container,
    [class*="st-key-save-bar"] {
        background: linear-gradient(90deg, rgba(5, 45, 95, 0.95), rgba(10, 75, 145, 0.95));
        border: 1px solid #00e1ff;
        border-radius: 12px;
        padding: 12px 18px;
        margin-bottom: 18px;
        box-shadow: 0 4px 15px rgba(0, 225, 255, 0.25);
        direction: rtl;
    }
    .video-evidence-box,
    [class*="st-key-video-evidence"] {
        background: linear-gradient(135deg, rgba(6, 52, 108, 0.9), rgba(3, 33, 74, 0.95));
        border: 1.5px solid #00d4ff;
        border-radius: 14px;
        padding: 16px;
        margin: 15px 0;
        box-shadow: 0 0 18px rgba(0, 212, 255, 0.22);
        direction: rtl;
    }
    div[data-testid="stHorizontalBlock"] {
        align-items: flex-end !important;
    }
    div:has(> [data-testid="stElementContainer"] #hijri-lux-trigger) [data-testid="stPopover"] > button {
        min-height: 44px !important;
        height: 44px !important;
        max-height: 44px !important;
        margin-bottom: 0px !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
    }
    div[data-testid="stElementContainer"]:has(#hijri-lux-trigger):not(:has(button)):not(:has(input)) {
        margin-bottom: -12px !important;
        padding: 0 !important;
    }
    div[data-testid="stTextInput"] div[data-baseweb="input"],
    div[data-testid="stNumberInput"] div[data-baseweb="input"],
    div[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
    div[data-testid="stPopover"] > button {
        height: 44px !important;
        min-height: 44px !important;
        max-height: 44px !important;
        border-radius: 10px !important;
        border: 1.4px solid #94A3B8 !important;
        background-color: #ffffff !important;
        box-sizing: border-box !important;
        display: flex !important;
        align-items: center !important;
        margin: 0 !important;
    }
    div[data-testid="stWidgetLabel"] {
        min-height: 22px !important;
        margin-bottom: 6px !important;
    }
    /* وضوح الأزرار — نص أبيض على خلفية داكنة (واجهة فقط) */
    .stButton > button[kind="primary"],
    .stButton > button,
    button[kind="primary"],
    button[kind="secondary"],
    [data-testid="stBaseButton-primary"],
    [data-testid="stBaseButton-secondary"],
    [data-testid="stBaseButton-secondaryFormSubmit"],
    [data-testid="stBaseButton-primaryFormSubmit"] {
        font-weight: 800 !important;
        font-size: 15px !important;
        letter-spacing: 0.2px !important;
        color: #ffffff !important;
        -webkit-text-fill-color: #ffffff !important;
        text-shadow: 0 1px 2px rgba(0,0,0,0.45) !important;
    }
    button[kind="primary"] p,
    button[kind="primary"] span,
    button[kind="primary"] div,
    button[kind="secondary"] p,
    button[kind="secondary"] span,
    button[kind="secondary"] div,
    .stButton > button p,
    .stButton > button span,
    .stButton > button div {
        color: #ffffff !important;
        -webkit-text-fill-color: #ffffff !important;
        font-weight: 800 !important;
        text-shadow: 0 1px 2px rgba(0,0,0,0.45) !important;
    }
    
</style>
    """

def inject_estidlal_field_styles():
    st.markdown(_estidlal_field_styles_markup(), unsafe_allow_html=True)



@st.cache_data(show_spinner=False)
def _command_bar_css() -> str:
    return """
        <style>
        .estidlal-cmd-bar {
            background: linear-gradient(135deg, rgba(6, 18, 36, 0.96) 0%, rgba(12, 34, 62, 0.96) 100%);
            border: 1px solid rgba(56, 189, 248, 0.4);
            border-radius: 13px;
            padding: 8px 16px;
            margin-bottom: 8px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            direction: rtl;
            box-shadow: 0 6px 20px rgba(0, 0, 0, 0.35);
        }
        .estidlal-cmd-title {
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .estidlal-status-pill {
            font-size: 11.5px;
            font-weight: 700;
            color: #34d399;
            background: rgba(16, 185, 129, 0.14);
            border: 1px solid rgba(52, 211, 153, 0.35);
            padding: 2px 9px;
            border-radius: 999px;
        }
        
</style>
        """

def render_compact_command_header(on_save_callback=None, on_reset_callback=None, report_html: str = "", auto_print: bool = False):
    """ترويسة علوية واحدة: الشعار والعنوان يميناً، وشارة الحادث وأزرار الأوامر يساراً."""
    st.markdown(_command_bar_css(), unsafe_allow_html=True)
    acc_no = str(_read_core_accident_value("p1_acc_number") or "").strip()
    acc_badge = f"رقم الحادث: {acc_no}" if acc_no else "معاملة قيد الإعداد"
    saved_at = html.escape(str(st.session_state.get("last_saved_time") or "لم يتم الحفظ بعد"))
    logo_uri = str((_ESTIDLAL_BRAND or {}).get("data_uri") or "")
    logo_html = (
        f'<img class="estidlal-hero-logo" src="{logo_uri}" alt="شعار استدلال" width="56" height="56">'
        if logo_uri
        else ""
    )
    st.markdown(
        f"""
        <div class="estidlal-unified-header" dir="rtl">
            <div class="estidlal-unified-brand">
                {logo_html}
                <div>
                    <div class="estidlal-hero-title">استدلال — منظومة محاضر الاستدلال المروري</div>
                    <div class="estidlal-hero-sub">ملف إجراءات الاستدلال المروري</div>
                </div>
            </div>
            <div class="estidlal-unified-meta">
                <span class="estidlal-status-pill">● {html.escape(acc_badge)} · آخر حفظ: {saved_at}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.container(key="top_cmd_row"):
        col_save, col_print, col_new = st.columns(3)
        with col_save:
            if st.button("💾 حفظ", key="_top_cmd_save", width="stretch"):
                if callable(on_save_callback):
                    on_save_callback()
                else:
                    perform_manual_save(show_toast=True)
        with col_print:
            if st.button("🖨️ معاينة وطباعة", key="_top_cmd_print_estidlal", width="stretch"):
                commit_and_save_dossier("print_preview", persist_db=False)
                st.session_state["_open_estidlal_print_tab"] = True
                rerun_app()
        with col_new:
            if st.button("➕ جديد", key="_top_cmd_reset", width="stretch"):
                _clear_estidlal_saved_state()
                if callable(on_reset_callback):
                    on_reset_callback()
                    st.rerun()



def _sync_sketch_legend_from_asphalt_items(state, key_prefix: str = "legend_key_") -> None:
    """أضف مدلولات الحشائش / أثر الفرامل المستقل / أثر الدماء تلقائياً عند استخدامها في الكروكي."""
    if not isinstance(state, dict):
        return
    items = state.get("items") if isinstance(state.get("items"), list) else []
    type_labels = {
        "grass": "🌿 حشائش / أعشاب جانبية",
        "free_skid": "🛞 أثر فرامل مستقل",
        "blood": "🩸 أثر دماء",
    }
    present = []
    seen = set()
    for it in items:
        if not isinstance(it, dict):
            continue
        t = str(it.get("type") or "").strip()
        if t in type_labels and t not in seen:
            seen.add(t)
            present.append(type_labels[t])
    if not present:
        return
    existing = [str(st.session_state.get(f"{key_prefix}{i}") or "").strip() for i in range(1, 11)]
    for label in present:
        if any(label in txt or label.replace("🌿 ", "").replace("🛞 ", "").replace("🩸 ", "") in txt for txt in existing):
            continue
        placed = False
        for i in range(5, 11):
            key = f"{key_prefix}{i}"
            if not str(st.session_state.get(key) or "").strip():
                st.session_state[key] = f"{i} - {label}"
                existing[i - 1] = st.session_state[key]
                placed = True
                break
        if placed:
            continue
        for i in range(1, 11):
            key = f"{key_prefix}{i}"
            if not str(st.session_state.get(key) or "").strip():
                st.session_state[key] = f"{i} - {label}"
                break


def render_compact_sketch_legends(key_prefix: str = "sketch_legend_"):
    """عرض أول 4 مدلولات في عمودين متجاورين وطي المدلولات 5-10 لترتيب صفحة التخطيط."""
    st.markdown(
        "<div style='font-size:14.5px; font-weight:800; color:#e0f2fe; margin:8px 0 6px 0; text-align:right;'>📌 مدلولات ومفاتيح الرسم الكروكي</div>",
        unsafe_allow_html=True,
    )
    if _session_liability_case_kind() == "single":
        defaults = {
            1: "المركبة (قائد المركبة)",
            2: "موضع الانحراف أو الانقلاب أو الاصطدام",
            3: "اتجاه سير المركبة قبل الحادث",
            4: "موضع استقرار المركبة النهائي",
        }
    else:
        defaults = {
            1: "المركبة الأولى (الطرف الأول)",
            2: "المركبة الثانية (الطرف الثاني)",
            3: "نقطة الاصطدام والالتقاء (X)",
            4: "اتجاه سير المركبات قبل الحادث",
        }
    r1_c1, r1_c2 = st.columns(2)
    for idx, col in [(1, r1_c1), (2, r1_c2)]:
        key_name = f"{key_prefix}{idx}"
        st.session_state.setdefault(key_name, defaults.get(idx, ""))
        with col:
            st.text_input(f"مدلول رقم ({idx})", key=key_name)
    r2_c1, r2_c2 = st.columns(2)
    for idx, col in [(3, r2_c1), (4, r2_c2)]:
        key_name = f"{key_prefix}{idx}"
        st.session_state.setdefault(key_name, defaults.get(idx, ""))
        with col:
            st.text_input(f"مدلول رقم ({idx})", key=key_name)
    has_extra = any(str(st.session_state.get(f"{key_prefix}{i}", "")).strip() for i in range(5, 11))
    with st.expander("➕ إضافة مدلولات تفصيلية إضافية (من 5 إلى 10)", expanded=has_extra):
        for start_i in range(5, 11, 2):
            ec1, ec2 = st.columns(2)
            with ec1:
                st.text_input(f"مدلول رقم ({start_i})", key=f"{key_prefix}{start_i}")
            with ec2:
                st.text_input(f"مدلول رقم ({start_i + 1})", key=f"{key_prefix}{start_i + 1}")

OFFICIAL_A4_HIGH_CONTRAST_CSS = """
/* OFFICIAL_A4_HIGH_CONTRAST_CSS: سواد رسمي صريح وحدود حادة للمعاينة والطباعة */
.a4-sheet, .page, .report-page {
    color: #000000 !important;
    background: #ffffff !important;
    -webkit-print-color-adjust: exact !important;
    print-color-adjust: exact !important;
}
.a4-sheet table:not(.sign-table), .page table:not(.sign-table), .report-page table:not(.sign-table) {
    border-collapse: collapse !important;
    border: 1.5px solid #000000 !important;
    width: 100% !important;
}
.a4-sheet table:not(.sign-table) th, .page table:not(.sign-table) th, .report-page table:not(.sign-table) th {
    background-color: #dcefe4 !important;
    color: #000000 !important;
    font-weight: 800 !important;
    border: 1.1px solid #000000 !important;
    padding: 4px 6px !important;
}
.a4-sheet table:not(.sign-table) td, .page table:not(.sign-table) td, .report-page table:not(.sign-table) td {
    color: #000000 !important;
    font-weight: 600 !important;
    border: 1px solid #000000 !important;
    padding: 4px 6px !important;
}
.a4-sheet .section-title, .page .section-title, .report-page .section-title, .page .box-header {
    background-color: #dcefe4 !important;
    color: #000000 !important;
    font-weight: 800 !important;
    border: 1.3px solid #000000 !important;
}
.a4-sheet p, .page p, .a4-sheet span, .page span, .page div:not(.official-footer-col-center) {
    color: #000000;
}
.official-footer-line-primary,
.official-footer-line-secondary {
    border-top-color: #1b4332 !important;
}
.footer-col-center {
    color: #1b4332 !important;
}
.footer-page-num {
    display: none !important;
}
"""

register_flush_hook(_flush_page1_editors_to_session)
register_flush_hook(_capture_persisted_tab_fields)


def _quick_save_from_header():
    commit_and_save_dossier("header_archive", persist_db=True)
    perform_manual_save(show_toast=True)
    rerun_app()

VIDEO_MARKER_START = "[بداية القرائن المرئية]"
VIDEO_MARKER_END = "[نهاية القرائن المرئية]"
VIDEO_SOURCE_OPTIONS = [
    "كاميرا مراقبة أمنية (CCTV)",
    "كاميرا مركبة (داش كام - Dashcam)",
    "كاميرا منشأة تجارية / خاصة محيطة",
    "كاميرات الرصد الآلي / المدن الذكية",
    "تصوير هاتف محمول موثق",
]
VIDEO_CLARITY_OPTIONS = [
    "واضح وموثق بختم زمني (تاريخ ووقت)",
    "واضح الدقة (بدون ختم زمني ظاهر)",
    "متوسط الوضوح ولكن يُظهر آلية الاصطدام",
    "زاوية بعيدة تُظهر اتجاهات المركبات فقط",
]
VIDEO_FINDING_OPTIONS = [
    "رصد لحظة الاصطدام وزاوية الدخول بدقة",
    "ثبوت انحراف المركبة المتسببة بشكل مفاجئ على مسار الطرف الآخر",
    "تجاوز السرعة النظامية وعدم ظهور إضاءة المكابح قبل الاصطدام",
    "ثبوت قطع الإشارة الضوئية الحمراء بالصوت والصورة",
    "ثبوت السير عكس اتجاه الحركة المرورية",
    "رصد قرائن تدل على تعمد الصدم أو المطاردة والمضايقة (شبهة جنائية)",
    "رصد هروب المركبة المتسببة من مسرح الحادث عقب الاصطدام مباشرة",
    "ثبوت هوية السائق الفعلي وقت الاصطدام قبل محاولة الاستبدال",
    "تأكيد التوقف النظامي للمركبة المتضررة قبل تعرضها للصدم",
]
CRIMINAL_SUSPICION_MARKERS = ("تعمد", "مطاردة", "مضايقة")
CRIMINAL_SUSPICION_SENTENCE = (
    "وحيث إن المعطيات والقرائن المرئية رصدت شبهة تعمد أو مطاردة، فإن الواقعة تنتفي عنها الصفة المرورية البحتة، "
    "وتستوجب إحالة الأوراق والطرفين إلى مركز الشرطة المختص لاستكمال إجراءات الاستدلال الجنائي وتطبيق المقتضى النظامي."
)
VIDEO_CLIP_MIN = 1
VIDEO_CLIP_MAX = 10
VIDEO_HAS_OPTIONS = ["لا فيديو", "يوجد توثيق"]
VISION_MODEL_NAMES = (
    "meta-llama/llama-4-scout-17b-16e-instruct",
    "meta-llama/llama-4-maverick-17b-128e-instruct",
)
TEXT_MODEL_NAMES = (
    "llama-3.3-70b-versatile",
    "meta-llama/llama-4-scout",
    "llama-3.1-8b-instant",
    "qwen-qwq-32b",
)
HOW_SECTION = "===كيفية وقوع الحادث==="
RESULTS_SECTION = "===نتائج الحادث==="

def _blank_video_clip():
    return {
        "source": VIDEO_SOURCE_OPTIONS[0],
        "clarity": VIDEO_CLARITY_OPTIONS[0],
        "timestamp": "",
        "findings": [],
        "notes": "",
    }

def _normalize_video_clip(raw):
    clip = _blank_video_clip()
    if isinstance(raw, dict):
        if raw.get("source") in VIDEO_SOURCE_OPTIONS:
            clip["source"] = raw["source"]
        if raw.get("clarity") in VIDEO_CLARITY_OPTIONS:
            clip["clarity"] = raw["clarity"]
        clip["timestamp"] = str(raw.get("timestamp") or "").strip()
        findings = raw.get("findings") if isinstance(raw.get("findings"), list) else []
        clip["findings"] = [item for item in findings if item in VIDEO_FINDING_OPTIONS]
        clip["notes"] = str(raw.get("notes") or "").strip()
    return clip

def _clamp_clip_count(value):
    try:
        count = int(value)
    except (TypeError, ValueError):
        count = VIDEO_CLIP_MIN
    return max(VIDEO_CLIP_MIN, min(VIDEO_CLIP_MAX, count))

def _normalize_loaded_video_state():
    raw_has = str(st.session_state.get("has_video") or "")
    if raw_has in ("لا يوجد مقطع فيديو", "لا فيديو"):
        st.session_state.has_video = "لا فيديو"
    elif "توثيق" in raw_has or raw_has.startswith("نعم"):
        st.session_state.has_video = "يوجد توثيق"
    else:
        st.session_state.has_video = "لا فيديو"
    clips = st.session_state.get("video_clips")
    if not isinstance(clips, list) or not clips:
        legacy = _blank_video_clip()
        if st.session_state.get("video_source") in VIDEO_SOURCE_OPTIONS:
            legacy["source"] = st.session_state.video_source
        if st.session_state.get("video_clarity") in VIDEO_CLARITY_OPTIONS:
            legacy["clarity"] = st.session_state.video_clarity
        legacy["timestamp"] = str(st.session_state.get("video_timestamp") or "").strip()
        old_findings = st.session_state.get("video_findings")
        if isinstance(old_findings, list):
            legacy["findings"] = [item for item in old_findings if item in VIDEO_FINDING_OPTIONS]
        legacy["notes"] = str(st.session_state.get("video_custom_notes") or "").strip()
        clips = [legacy]
    clips = [_normalize_video_clip(item) for item in clips][:VIDEO_CLIP_MAX]
    if not clips:
        clips = [_blank_video_clip()]
    count = _clamp_clip_count(st.session_state.get("video_clip_count", len(clips)))
    while len(clips) < count:
        clips.append(_blank_video_clip())
    st.session_state.video_clips = clips[:count]
    st.session_state.video_clip_count = count

def _sync_video_clips(count):
    count = _clamp_clip_count(count)
    clips = [_normalize_video_clip(item) for item in (st.session_state.get("video_clips") or [])]
    while len(clips) < count:
        clips.append(_blank_video_clip())
    st.session_state.video_clips = clips[:count]
    return st.session_state.video_clips

def _store_clip_fields():
    count = _clamp_clip_count(st.session_state.get("video_clip_count"))
    clips = []
    for index in range(count):
        findings = st.session_state.get(f"clip_{index}_findings", [])
        if not isinstance(findings, list):
            findings = []
        clips.append(_normalize_video_clip({
            "source": st.session_state.get(f"clip_{index}_source"),
            "clarity": st.session_state.get(f"clip_{index}_clarity"),
            "timestamp": st.session_state.get(f"clip_{index}_timestamp", ""),
            "findings": findings,
            "notes": st.session_state.get(f"clip_{index}_notes", ""),
        }))
    st.session_state.video_clips = clips

def _active_video_clips():
    count = _clamp_clip_count(st.session_state.get("video_clip_count"))
    stored = _sync_video_clips(count)
    clips = []
    for index, clip in enumerate(stored):
        findings = st.session_state.get(f"clip_{index}_findings", clip["findings"])
        if not isinstance(findings, list):
            findings = []
        clips.append(_normalize_video_clip({
            "source": st.session_state.get(f"clip_{index}_source", clip["source"]),
            "clarity": st.session_state.get(f"clip_{index}_clarity", clip["clarity"]),
            "timestamp": st.session_state.get(f"clip_{index}_timestamp", clip["timestamp"]),
            "findings": findings,
            "notes": st.session_state.get(f"clip_{index}_notes", clip["notes"]),
        }))
    return clips

def _extract_marked_block(text):
    text = str(text or "")
    if VIDEO_MARKER_START in text and VIDEO_MARKER_END in text:
        return text.split(VIDEO_MARKER_START, 1)[1].split(VIDEO_MARKER_END, 1)[0].strip()
    return ""

def _strip_marked_block(text):
    text = str(text or "")
    if VIDEO_MARKER_START in text and VIDEO_MARKER_END in text:
        pre, rest = text.split(VIDEO_MARKER_START, 1)
        _, post = rest.split(VIDEO_MARKER_END, 1)
        return f"{pre.rstrip()}\n\n{post.lstrip()}".strip()
    return text.strip()

def _upsert_marked_block(text, block):
    base = _strip_marked_block(text)
    block = str(block or "").strip()
    if not block:
        return base
    marked = f"{VIDEO_MARKER_START}\n{block}\n{VIDEO_MARKER_END}"
    return f"{base}\n\n{marked}".strip() if base else marked

def _clip_shows_criminal_suspicion(clip):
    observations = " ".join(clip.get("findings") or [])
    observations = f"{observations} {clip.get('notes') or ''}"
    return any(marker in observations for marker in CRIMINAL_SUSPICION_MARKERS)

def _manual_evidence_blocks():
    clips = _active_video_clips()
    how_lines = []
    result_lines = []
    legal_lines = []
    for index, clip in enumerate(clips, start=1):
        findings = "، ".join(clip["findings"]) if clip["findings"] else "رصد آلية وحركة المركبات لحظة وقوع الحادث"
        time_clause = f" والموثق زمنياً عند ({clip['timestamp']})" if clip["timestamp"] else ""
        notes = f"؛ كما أظهر التسجيل أن ({clip['notes']})" if clip["notes"] else ""
        how_lines.append(
            f"المقطع ({index}): تعززت المعاينة الفنية بالاطلاع على التسجيل المرئي المستخرج من ({clip['source']}) "
            f"وهو ({clip['clarity']}){time_clause}، حيث أظهر المقطع: {findings}{notes}."
        )
        result_lines.append(f"{index}- ثبت من المقطع المرئي ({clip['source']}): {findings}.")
        legal_line = (
            f"المقطع ({index}): حُجية القرينة المرئية من ({clip['source']}) ({clip['clarity']}){time_clause}، "
            f"والمشاهدات المدونة: {findings}{notes}."
        )
        if _clip_shows_criminal_suspicion(clip):
            legal_line = f"{legal_line} {CRIMINAL_SUSPICION_SENTENCE}"
        legal_lines.append(legal_line)
    return "\n".join(how_lines), "\n".join(result_lines), "\n".join(legal_lines)

def _apply_marked_analysis(parsed):
    how_text = str((parsed or {}).get("technical_description") or "").strip()
    results_text = str((parsed or {}).get("accident_results") or "").strip()
    legal_text = str((parsed or {}).get("legal_opinion") or "").strip()
    if not how_text and not results_text and not legal_text:
        return False
    _ensure_tab3_locked_text_defaults()
    if how_text and not _tab3_text_is_manual("technical_description"):
        merged = _upsert_marked_block(_read_tab3_saved_text("technical_description"), how_text)
        _write_tab3_saved_text("technical_description", merged, mark_manual=False)
        _bump_tab3_text_rev("technical_description")
    if results_text and not _tab3_text_is_manual("accident_results"):
        merged = _upsert_marked_block(_read_tab3_saved_text("accident_results"), results_text)
        _write_tab3_saved_text("accident_results", merged, mark_manual=False)
        _bump_tab3_text_rev("accident_results")
    if legal_text and not _tab3_text_is_manual("p1_reasons"):
        merged = _upsert_marked_block(_read_tab3_saved_text("p1_reasons"), legal_text)
        _write_tab3_saved_text("p1_reasons", merged, mark_manual=False)
        _bump_tab3_text_rev("p1_reasons")
    st.session_state.video_injected_text = how_text or results_text or legal_text
    return True

def insert_manual_video_evidence():
    how_block, results_block, legal_block = _manual_evidence_blocks()
    _apply_marked_analysis({
        "technical_description": how_block,
        "accident_results": results_block,
        "legal_opinion": legal_block,
    })

def remove_manual_video_evidence():
    _ensure_tab3_locked_text_defaults()
    _write_tab3_saved_text(
        "technical_description",
        _strip_marked_block(_read_tab3_saved_text("technical_description")),
        mark_manual=None,
    )
    _write_tab3_saved_text(
        "accident_results",
        _strip_marked_block(_read_tab3_saved_text("accident_results")),
        mark_manual=None,
    )
    _write_tab3_saved_text(
        "p1_reasons",
        _strip_marked_block(_read_tab3_saved_text("p1_reasons")),
        mark_manual=None,
    )
    _bump_tab3_text_rev("technical_description")
    _bump_tab3_text_rev("accident_results")
    _bump_tab3_text_rev("p1_reasons")
    st.session_state.video_injected_text = ""

def _local_secrets_file():
    return Path(__file__).resolve().parent / ".streamlit" / "secrets.toml"

def _groq_key_from_local_file():
    path = _local_secrets_file()
    if not path.is_file():
        return ""
    try:
        import tomllib
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except Exception:
        return ""
    if not isinstance(data, dict) or "GROQ_API_KEY" not in data:
        return ""
    return str(data.get("GROQ_API_KEY") or "").strip()

def _groq_secret_key():
    secret_value = _safe_secret("GROQ_API_KEY")
    if secret_value:
        return secret_value
    return _groq_key_from_local_file()

def get_active_analysis_key():
    typed = str(st.session_state.get("api_key_persist") or "").strip()
    if typed:
        return typed
    return _groq_secret_key()

def _analysis_base_url(api_key):
    if api_key.startswith("xai-"):
        return "https://api.x.ai/v1"
    if api_key.startswith("sk-") and not api_key.startswith("gsk_"):
        return "https://api.openai.com/v1"
    return "https://api.groq.com/openai/v1"




def _upload_token(uploaded):
    if uploaded is None:
        return ""
    file_id = str(getattr(uploaded, "file_id", "") or "")
    name = str(getattr(uploaded, "name", "") or "")
    size = getattr(uploaded, "size", None)
    if size is None:
        try:
            size = len(uploaded.getvalue())
        except Exception:
            size = 0
    return f"{file_id}:{name}:{size}"

def _bulk_uploads():
    bulk = st.session_state.get("video_bulk_files") or []
    if bulk is None:
        return []
    if isinstance(bulk, list):
        return [item for item in bulk if item is not None]
    return [bulk]










def render_video_evidence_engine():
    with st.container(key="video-evidence"):
        st.subheader("🎥 محرك القرائن الرقمية والتوثيق المرئي")
        if st.session_state.get("has_video") not in VIDEO_HAS_OPTIONS:
            st.session_state.has_video = "لا فيديو"
        has_video = st.radio(
            "هل يتوفر توثيق مرئي للحادث؟",
            options=VIDEO_HAS_OPTIONS,
            key="has_video",
            horizontal=True
        )
        if has_video == "لا فيديو":
            st.info("ℹ️ لا يوجد تسجيل مرئي مرفق؛ يعتمد التقرير الفني والمسؤولية النظامية على الآثار المادية، والمعاينة الميدانية، وأقوال الأطراف.")
            return
        st.file_uploader(
            "رفع جماعي لعدة مقاطع (mp4/mov/avi/mkv)",
            type=["mp4", "mov", "avi", "mkv"],
            accept_multiple_files=True,
            key="video_bulk_files",
        )
        current = _clamp_clip_count(st.session_state.get("video_clip_count"))
        bulk_now = _bulk_uploads()
        bulk_signature = "|".join(_upload_token(item) for item in bulk_now)
        if bulk_now and bulk_signature != st.session_state.get("video_bulk_signature"):
            st.session_state.video_bulk_signature = bulk_signature
            grown = min(VIDEO_CLIP_MAX, max(current, len(bulk_now)))
            if grown != current:
                st.session_state.video_clip_count = grown
                _sync_video_clips(grown)
                current = grown
        add_col, remove_col = st.columns(2)
        with add_col:
            if st.button("➕ إضافة مقطع", width="stretch"):
                st.session_state.video_clip_count = min(VIDEO_CLIP_MAX, current + 1)
                _sync_video_clips(st.session_state.video_clip_count)
                st.rerun()
        with remove_col:
            if st.button("➖ إنقاص مقطع", width="stretch", disabled=current <= VIDEO_CLIP_MIN):
                st.session_state.video_clip_count = max(VIDEO_CLIP_MIN, current - 1)
                _sync_video_clips(st.session_state.video_clip_count)
                for index in range(st.session_state.video_clip_count, VIDEO_CLIP_MAX):
                    for suffix in ("source", "clarity", "timestamp", "findings", "notes"):
                        st.session_state.pop(f"clip_{index}_{suffix}", None)
                    st.session_state.pop(f"clip_file_{index}", None)
                st.rerun()
        count = st.number_input(
            "عدد المقاطع",
            min_value=VIDEO_CLIP_MIN,
            max_value=VIDEO_CLIP_MAX,
            step=1,
            key="video_clip_count",
            on_change=_store_clip_fields,
        )
        clips = _sync_video_clips(int(count))
        for index, clip in enumerate(clips):
            st.session_state.setdefault(f"clip_{index}_source", clip["source"])
            st.session_state.setdefault(f"clip_{index}_clarity", clip["clarity"])
            st.session_state.setdefault(f"clip_{index}_timestamp", clip["timestamp"])
            st.session_state.setdefault(f"clip_{index}_findings", list(clip["findings"]))
            st.session_state.setdefault(f"clip_{index}_notes", clip["notes"])
            if st.session_state.get(f"clip_{index}_source") not in VIDEO_SOURCE_OPTIONS:
                st.session_state[f"clip_{index}_source"] = VIDEO_SOURCE_OPTIONS[0]
            if st.session_state.get(f"clip_{index}_clarity") not in VIDEO_CLARITY_OPTIONS:
                st.session_state[f"clip_{index}_clarity"] = VIDEO_CLARITY_OPTIONS[0]
            stored_findings = st.session_state.get(f"clip_{index}_findings")
            if not isinstance(stored_findings, list):
                stored_findings = []
            st.session_state[f"clip_{index}_findings"] = [
                item for item in stored_findings if item in VIDEO_FINDING_OPTIONS
            ]
        clip_tabs = st.tabs([f"المقطع {index + 1}" for index in range(len(clips))])
        for index, tab in enumerate(clip_tabs):
            with tab:
                col_v1, col_v2, col_v3 = st.columns(3)
                with col_v1:
                    st.selectbox(
                        "مصدر المقطع",
                        options=VIDEO_SOURCE_OPTIONS,
                        key=f"clip_{index}_source",
                        on_change=_store_clip_fields,
                    )
                with col_v2:
                    st.selectbox(
                        "درجة الوضوح",
                        options=VIDEO_CLARITY_OPTIONS,
                        key=f"clip_{index}_clarity",
                        on_change=_store_clip_fields,
                    )
                with col_v3:
                    st.text_input(
                        "وقت اللقطة",
                        placeholder="اختياري: 00:45 / الساعة 10:15 م",
                        key=f"clip_{index}_timestamp",
                        on_change=_store_clip_fields,
                    )
                st.multiselect(
                    "مشاهدات فنية",
                    options=VIDEO_FINDING_OPTIONS,
                    format_func=lambda key: str(key).replace(" أو ", " و "),
                    key=f"clip_{index}_findings",
                    on_change=_store_clip_fields,
                    placeholder="اختر المشاهدات الفنية",
                    wrap=True,
                )
                st.text_area(
                    "تفاصيل الباحث",
                    placeholder="لون المركبة، حركة المشاة، حالة الطريق أثناء التصوير...",
                    key=f"clip_{index}_notes",
                    height=80,
                    on_change=_store_clip_fields,
                )
                uploaded_video = st.file_uploader(
                    "رفع اختياري لهذا المقطع (mp4/mov/avi/mkv)",
                    type=["mp4", "mov", "avi", "mkv"],
                    key=f"clip_file_{index}",
                )
                preview = uploaded_video if uploaded_video is not None else (
                    bulk_now[index] if index < len(bulk_now) else None
                )
                if preview is not None:
                    origin = "المقطع الخاص" if uploaded_video is not None else "الرفع الجماعي"
                    with st.expander(f"▶️ معاينة المقطع ({origin})", expanded=False):
                        st.video(preview)
        btn_insert, btn_remove = st.columns(2)
        with btn_insert:
            if st.button("إدراج وتحديث فقرة القرائن", width="stretch"):
                insert_manual_video_evidence()
                st.toast("تم تحديث القرائن في الكيفية والنتائج والرأي بين علامتي البداية والنهاية", icon="🎥")
        with btn_remove:
            if st.button("إزالة فقرات القرائن", width="stretch"):
                remove_manual_video_evidence()
                st.session_state.video_analysis_backend = ""
                st.toast("تمت إزالة فقرات القرائن المرئية من الحقول الثلاثة", icon="ℹ️")

def _accident_form_completely_empty() -> bool:
    number = str(st.session_state.get("p1_acc_number") or st.session_state.get(SAVED_ACC_NUMBER) or "").strip()
    location = str(st.session_state.get("p1_acc_location") or st.session_state.get(SAVED_ACC_LOCATION) or "").strip()
    cause = str(st.session_state.get("p1_acc_cause") or st.session_state.get(SAVED_ACC_CAUSE) or "").strip()
    how = str(st.session_state.get("saved_technical_description_text") or st.session_state.get("technical_description") or "").strip()
    parties = st.session_state.get("parties") or st.session_state.get("p1_parties_records") or []
    names = [str(row.get("الاسم") or "").strip() for row in parties if isinstance(row, dict)]
    return not number and not location and not cause and not how and not any(names)


def _seed_araq_accident_memory() -> None:
    """يملأ حادث طريق عرق في الذاكرة فقط، دون لمس active_tab ودون rerun ودون كتابة قرص."""
    hijri = "1448/06/20"
    acc_time = "08:00 م"
    cause = "عدم إعطاء الأفضلية للمركبات القادمة من طريق رئيسي في حالة تقاطعها مع طريق فرعي"
    how = ""
    p1_reasons = "\n".join((
        "المادة (50) من نظام المرور.",
        "المادة (50) والفقرة (50/4/10) والفقرة (16) جدول (4).",
        INSURANCE_OWNER_DRIVER_LINE,
    ))
    p2_reasons = "\n".join((
        "المادة (50) والفقرة (50/2/4) من اللائحة.",
    ))
    actions = (
        "1- تم إسعاف المصابين عبر الهلال الأحمر إلى المستشفى، ومخاطبة المستشفى لتزويدنا بالتقرير الطبي الأولي والنهائي موضحاً به مدة الشفاء.\n"
        "2- تمت معاينة الموقع ونقل الجثمان إلى ثلاجة الموتى بالمستشفى.\n"
        "3- تم عمل خطاب كشف طبي على الجثمان للمتوفى وإرفاقه بأوراق المعاملة.\n"
        "4- تم إشعار ذوي المتوفى وطلب صك حصر الورثة والوكالة الشرعية لاستكمال الإجراءات النظامية."
    )
    parties = [
        {"الطرف": "الطرف الأول", "الاسم": "يحي محمد علي خبراني", "الهوية": "", "المشاركة": "سائق", "الحالة": "متوفي", "التأهيل": "مؤهل للقيادة"},
        {"الطرف": "الطرف الثاني", "الاسم": "ابراهيم عبده بن محمد سفياني", "الهوية": "", "المشاركة": "سائق", "الحالة": "مصاب", "التأهيل": "مؤهل للقيادة"},
        {"الطرف": "الطرف الثالث", "الاسم": "معاذ محمد علي خبراني", "الهوية": "", "المشاركة": "مرافق", "الحالة": "مصاب", "التأهيل": QUALIFICATION_EXEMPT},
    ]
    st.session_state[COMPANION_VEHICLE_MAP_KEY] = {
        "الطرف الثالث": 1,
        "معاذ محمد علي خبراني": 1,
    }
    vehicles = [
        {
            "الطرف": "الطرف الأول",
            "نوع المركبة": "بكب غمارتين (هايلوكس) موديل 2008",
            "رقم اللوحة": "أ ب أ 7894",
            "الرقم التسلسلي": "",
            "نوع الترخيص": "خصوصي",
            "التأمين": "غير مؤمنة",
            "ملكية المركبة": OWNERSHIP_DRIVER_IS_OWNER,
        },
        {
            "الطرف": "الطرف الثاني",
            "نوع المركبة": "بكب غمارتين (هايلوكس) موديل 2014",
            "رقم اللوحة": "أ ن و 7074",
            "الرقم التسلسلي": "",
            "نوع الترخيص": "خصوصي",
            "التأمين": "غير مؤمنة",
            "ملكية المركبة": OWNERSHIP_DRIVER_NOT_OWNER,
        },
    ]
    st.session_state[PERSISTED_VEHICLE_OWNERSHIP] = {
        "الطرف الأول": {
            "ownership": OWNERSHIP_DRIVER_IS_OWNER,
            "owner_name": "",
            "owner_id": "",
            "authorization": OWNER_AUTH_NONE,
        },
        "الطرف الثاني": {
            "ownership": OWNERSHIP_DRIVER_NOT_OWNER,
            "owner_name": "",
            "owner_id": "",
            "authorization": OWNER_AUTH_NONE,
        },
    }
    article_ids = ["art_50_sub_to_main", "art_50_2_4_vehicle_control", "art_8_c"]
    ratio = "75% الطرف الأول | 25% الطرف الثاني"
    st.session_state.update({
        "p1_acc_number": "6003519812",
        SAVED_ACC_NUMBER: "6003519812",
        "p1_acc_location": "طريق عرق",
        SAVED_ACC_LOCATION: "طريق عرق",
        "acc_loc_value": "طريق عرق",
        "p1_acc_cause": cause,
        SAVED_ACC_CAUSE: cause,
        "p1_acc_type": "تصادم مركبتين",
        "p1_acc_type_choice": "تصادم مركبتين",
        "p1_acc_weather": "صحو",
        "p1_acc_weather_choice": "صحو",
        "p1_saher_status": "لا يوجد رصد آلي في موقع الحادث",
        "p1_saher_notes": "",
        "p1_acc_time": acc_time,
        "p1_acc_time_manual": acc_time,
        "p1_acc_time_h": "08",
        "p1_acc_time_m": "00",
        "p1_acc_time_p": "م",
        "hijri_date": hijri,
        "hijri_manual_date": hijri,
        "hijri_date_manual_in": hijri,
        "p1_acc_date": hijri,
        "p1_acc_year": "1448",
        "p1_acc_month": "06",
        "p1_acc_day": "20",
        "hijri_date_lux_y": 1448,
        "hijri_date_lux_m": 6,
        "hijri_date_lux_d": 20,
        "p1_acc_injuries": 2,
        "p1_acc_deaths": 1,
        "p1_parties_count": 3,
        "parties": parties,
        "vehicles": vehicles,
        "p1_parties_records": _clone_page1_value(parties),
        "p1_vehicles_records": _clone_page1_value(vehicles),
        "liability_ratio_select": ratio,
        SAVED_LIABILITY_RATIO_SELECT: ratio,
        "p1_ratio": 75,
        "p2_ratio": 25,
        "custom_p1_ratio": 75,
        "selected_articles": list(article_ids),
        "acc_nature_sel": "حادث مروري جسيم (وفاة)",
        "accident_nature": "حادث مروري جسيم (وفاة)",
        "rights_sel": RIGHTS_BOTH_PUBLIC_PRIVATE,
        "rights_status": RIGHTS_BOTH_PUBLIC_PRIVATE,
        "selected_actions_multi": [
            "5. حادث وفاة (إيداع الجثمان وتوقيف وإحالة للنيابة العامة)",
            "21. عمل خطاب كشف طبي على الجثمان للمتوفين",
            "23. إشعار ذوي المتوفى وطلب صك حصر الورثة والوكالة الشرعية",
            "27. تسليم المركبة لمالكها أو من ينوب عنه نظاماً",
        ],
        "_last_casualty_sig": (2, 1),
        "_liability_selected_articles_sig": tuple(article_ids),
    })
    for index, party in enumerate(parties, start=1):
        st.session_state[f"p1_party_name_{index}"] = party["الاسم"]
        st.session_state[f"p1_party_role_{index}"] = party["المشاركة"]
        st.session_state[f"p1_party_health_{index}"] = party["الحالة"]
        st.session_state[f"p1_party_qual_{index}"] = party["التأهيل"]
    for index, vehicle in enumerate(vehicles, start=1):
        st.session_state[f"p1_veh_type_{index}"] = vehicle["نوع المركبة"]
        st.session_state[f"p1_veh_plate_{index}"] = vehicle["رقم اللوحة"]
        st.session_state[f"p1_veh_reg_{index}"] = vehicle["نوع الترخيص"]
        st.session_state[f"p1_veh_ins_{index}"] = vehicle["التأمين"]
        st.session_state[f"p1_veh_own_{index}"] = vehicle.get("ملكية المركبة", OWNERSHIP_DRIVER_IS_OWNER)
    vault = st.session_state.get("_p1_vault")
    if not isinstance(vault, dict):
        vault = dict(ALL_PAGE1_DEFAULTS)
        st.session_state["_p1_vault"] = vault
    for key in (
        "p1_acc_number", "p1_acc_location", "p1_acc_cause", "p1_acc_type", "p1_acc_weather",
        "p1_acc_time", "hijri_date", "p1_acc_date", "p1_acc_year", "p1_acc_month", "p1_acc_day",
        "p1_acc_injuries", "p1_acc_deaths", "p1_parties_count", "p1_parties_records", "p1_vehicles_records",
    ):
        vault[key] = _clone_page1_value(st.session_state.get(key))
    _write_tab3_saved_text("technical_description", how, mark_manual=False)
    try:
        apply_full_accident_narrative(force=True, selected_article_ids=list(article_ids))
    except Exception:
        pass
    _write_tab3_saved_text("p1_reasons", p1_reasons, mark_manual=True)
    _write_tab3_saved_text("p2_reasons", p2_reasons, mark_manual=True)
    _write_araq_speed_defaults()
    st.session_state["_araq_speed_rule_once"] = True
    try:
        _sync_speed_violation_reasons(75, 25)
        p2_reasons = _read_tab3_saved_text("p2_reasons") or p2_reasons
    except Exception:
        pass
    try:
        _sync_insurance_8c_reasons(75, 25)
        p1_reasons = _read_tab3_saved_text("p1_reasons") or p1_reasons
        p2_reasons = _read_tab3_saved_text("p2_reasons") or p2_reasons
    except Exception:
        pass
    _write_saved_procedures(actions, mark_manual=True, bump_rev=False, sync_widget=True)
    _araq_actions = list(st.session_state.get("selected_actions_multi") or [])
    st.session_state[PREV_SELECTED_PROCS] = list(_araq_actions)
    st.session_state[PREV_ACTIONS_SELECTION] = list(_araq_actions)
    st.session_state["_procedures_once_append_done"] = True
    st.session_state[PERSISTED_ACCIDENT_CLASSIFICATION] = "حادث مروري جسيم (وفاة)"
    st.session_state[PERSISTED_RIGHTS_STATUS] = RIGHTS_BOTH_PUBLIC_PRIVATE
    st.session_state[PERSISTED_SELECTED_ACTIONS] = list(_araq_actions)
    st.session_state[PERSISTED_ACTIONS_FINAL_TEXT] = actions
    st.session_state[PERSISTED_ACTIONS_LOCKED] = True
    try:
        generated_results = _strip_results_lead_in(build_accident_results_text())
        if generated_results:
            _write_tab3_saved_text("accident_results", generated_results, mark_manual=False)
    except Exception:
        pass
    try:
        refresh_party_role_titles(parties=parties, vehicles=vehicles, force=True)
        p1_title = str(st.session_state.get("p1_title_input") or "قائد المركبة الأولى")
        p2_title = str(st.session_state.get("p2_role_select") or "قائد المركبة الثانية")
        liability_html = build_liability_section_html(p1_title, 75, p1_reasons, p2_title, 25, p2_reasons)
        st.session_state["liability_html"] = liability_html
        st.session_state[SAVED_OPINION_TEXT] = liability_html
        st.session_state["p2_title"] = p2_title
        st.session_state["tab3_content_fingerprint"] = compute_tab3_content_fingerprint()
        st.session_state["results_data_fingerprint"] = compute_results_data_fingerprint()
        st.session_state["law_selection_sig"] = tuple(article_ids)
    except Exception:
        pass
    try:
        _capture_persisted_tab_fields()
    except Exception:
        pass


def _maybe_seed_araq_accident_once() -> None:
    if "_araq_restored_once" in st.session_state:
        return
    st.session_state["_araq_restored_once"] = True
    if _accident_form_completely_empty():
        _seed_araq_accident_memory()


def _reset_new_accident():
    capture_sidebar_before_reset()
    keep_araq_once = "_araq_restored_once" in st.session_state
    keep_speed_rule = "_araq_speed_rule_once" in st.session_state
    preserved_auth = {
        key: st.session_state.get(key)
        for key in _AUTH_SESSION_KEYS
        if key in st.session_state
    }
    for draft_candidate in (get_draft_file_path(for_write=True), get_draft_file_path()):
        if os.path.exists(draft_candidate):
            try:
                os.remove(draft_candidate)
            except OSError:
                pass
    try:
        import estidlal_persistence as _bp
        _bp.clear_full_workspace()
    except Exception:
        pass
    try:
        _clear_estidlal_saved_state()
    except Exception:
        pass
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    for key, value in preserved_auth.items():
        if value is not None:
            st.session_state[key] = value
    if keep_araq_once:
        st.session_state["_araq_restored_once"] = True
    if keep_speed_rule:
        st.session_state["_araq_speed_rule_once"] = True
    st.session_state["_BAYYINAH_SKIP_AUTOSAVE_"] = True
    try:
        _clear_remembered_sketch()
    except Exception:
        pass
    st.session_state["_BAYYINAH_CLEAR_BROWSER_SKETCH_"] = True
    try:
        clear_permanent_form_data()
    except Exception:
        pass
    reset_page1_payload()
    st.session_state["_restore_perm_sidebar"] = True
    try:
        images_dir = _select_images_dir(st.session_state.get("active_dept_id"))
        for adopted_name in (
            "adopted_sketch.png",
            "adopted_sketch_uri.txt",
            "adopted_aerial_uri.txt",
            "adopted_aerial_state.json",
            "report_media_mode.txt",
        ):
            adopted = images_dir / adopted_name
            if adopted.is_file():
                adopted.unlink()
    except OSError:
        pass

def _absorb_groq_env():
    """فحص خفيف لملف .env داخل مجلد التطبيق فقط — بلا مسح جذور السيرفر."""
    if os.getenv("GROQ_API_KEY"):
        return
    env_path = _APP_DIR / ".env"
    if not env_path.is_file():
        return
    try:
        text = env_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.strip() != "GROQ_API_KEY":
            continue
        value = value.strip().strip('"').strip("'")
        if value:
            os.environ["GROQ_API_KEY"] = value
            return




def _is_liability_preamble_line(raw: str) -> bool:
    """ديباجة الصندوق أو أسطر تمهيدية لا تُدرج كبنود أ/ب/ج."""
    text = str(raw or "").strip().lstrip("-•*⚠️ ").strip()
    if not text:
        return True
    if text.startswith("بناءً على المعاينة الفنية"):
        return True
    if text.startswith("بعد المعاينة واستكمال إجراءات الاستدلال"):
        return True
    if text.startswith("تنبيه نظامي"):
        return True
    if text.startswith("وعليه يوصى"):
        return True
    # ديباجة المادة 60 المكررة داخل البنود
    if re.search(r"استناداً\s*إلى\s*المادة\s*\(\s*60\s*\)", text) and re.search(r"60\s*/\s*2", text):
        if "لعدم" not in text and "؛" not in text and "والتي تنص" not in text:
            return True
    if text.startswith("استناداً إلى") and "القرائن الفنية" in text:
        return True
    if text.startswith("تتحدد المسؤولية على النحو") or "تتحدد مسؤولية الحادث على النحو" in text:
        return True
    # سطر الطرف الأول في الرأي — قديم أو الصيغة المطبوعة الحالية
    if re.search(r"(?:أولاً|ثانياً)\s*:\s*تحديد المسؤولية بنسبة\s*\(", text):
        return True
    if "تحديد المسؤولية بنسبة" in text and (
        "وذلك للمخالفات النظامية الآتية" in text or "وإخلاء مسؤوليته من الحادث" in text
    ):
        return True
    if "تقع مسؤولية الحادث على" in text and (
        "لمخالفته الأحكام النظامية الآتية" in text or "وذلك للمخالفات النظامية الآتية" in text
    ):
        return True
    if "لا تقع مسؤولية في الحادث على" in text and "وتُخلى مسؤوليته من الحادث" in text:
        return True
    if "يُعفى" in text and "من أي مسؤولية تجاه الحادث المروري" in text:
        return True
    return False

def _admin_violation_lines_for_zero_ratio(
    party_title: str,
    reasons_text: str,
    selected_ids=None,
    party_index: int = None,
    party_row: dict = None,
) -> list:
    """مخالفة إدارية مستقلة — رخصة/تأمين/المادة 77؛ تسقط عن المتوفى وفق (79/2)."""
    parties = list(st.session_state.get("parties") or [])
    party = party_row or _resolve_party_for_liability_slot(party_title, party_index=party_index, parties=parties)
    display_name = (party.get("الاسم") if party else "") or party_title or "الطرف"
    title = html.escape(str(display_name))
    blob = str(reasons_text or "")
    ids = set(selected_ids or [])
    aliases = globals().get("_TRAFFIC_ARTICLE_ID_ALIASES") or {}
    for old_id, new_id in aliases.items():
        if old_id in ids:
            ids.add(new_id)

    role = (party.get("المشاركة") if party else "") or ""
    health = str((party or {}).get("الحالة") or "").strip().replace("ى", "ي")
    is_deceased = ("متوف" in health) or health in ("وفاة", "متوفي")
    is_non_driver = bool(party) and (
        _is_non_driver_role(role)
        or (party.get("التأهيل") == QUALIFICATION_EXEMPT)
    )
    is_unqualified_driver = _is_unqualified_driver_party(party)
    is_qualified_driver = _is_qualified_driver_party(party)

    try:
        slot_veh = _vehicle_for_liability_slot(int(party_index or 0))
    except Exception:
        slot_veh = {}
    if not slot_veh:
        try:
            plabel = str((party or {}).get("الطرف") or "").strip()
            for veh in list(st.session_state.get("vehicles") or []):
                if not isinstance(veh, dict):
                    continue
                vparty = str(veh.get("الطرف") or "").strip()
                if plabel and vparty == plabel:
                    slot_veh = veh
                    break
                if party_index:
                    want = "الطرف الأول" if int(party_index) == 1 else "الطرف الثاني"
                    if vparty == want or vparty == f"الطرف {int(party_index)}":
                        slot_veh = veh
                        break
        except Exception:
            slot_veh = {}
    ins_uninsured = _vehicle_is_uninsured(slot_veh)
    driver_is_owner = _vehicle_driver_is_owner(slot_veh)

    lines = []
    is_expired = bool(party) and _is_expired_license_driver(party) and not is_non_driver

    def _expired_admin_line() -> str:
        return (
            f"• ثبتت مخالفة إدارية مستقلة على ({title}) بالقيادة برخصة قيادة صلاحيتها منتهية "
            f"وفق المادة (33) من نظام المرور والفقرة (9) من جدول المخالفات رقم (3) الملحق به، "
            f"وهي مخالفة إدارية مستقلة لا علاقة سببية لها بوقوع الحادث وفق الفقرة (60/1) من اللائحة التنفيذية، "
            f"ولا تؤثر على إعفائه من مسؤولية الحادث (0%)."
        )

    if is_deceased:
        lines.append(
            f"• بالنسبة لـ({title}): تسقط المخالفات المرورية الإدارية بوفاة المخالف بموجب المادة (79/2) من نظام المرور، "
            "مع بقاء المسؤولية في الحقوق الخاصة وفق الوجه الشرعي والنظامي."
        )
        if is_expired:
            lines.append(_expired_admin_line())
        speed_line = _speed_violation_line_for_slot(int(party_index or 0))
        if speed_line:
            lines.append(f"• {speed_line}")
        return lines

    has_32 = bool(is_unqualified_driver and not is_non_driver and not is_qualified_driver)
    if has_32:
        lines.append(
            f"• ثبتت مخالفة إدارية مستقلة على ({title}) بقيادة المركبة قبل الحصول على رخصة القيادة اللازمة "
            f"وفق المادة (32) من نظام المرور والفقرة (11) من جدول المخالفات رقم (5) الملحق به، "
            f"وهي مخالفة إدارية مستقلة لا علاقة سببية لها بوقوع الحادث وفق الفقرة (60/1) من اللائحة التنفيذية، "
            f"ولا تؤثر على إعفائه من مسؤولية الحادث (0%)."
        )
        if "art_77" in ids or re.search(r"المادة\s*\(\s*77\s*\)", blob):
            lines.append(
                f"• يُشار إلى مسؤولية مالك المركبة أو المسؤول عن قيادتها أو حائزها وفق المادة (77) "
                f"(غرامة 1000–2000 ريال والتضامن في المسؤولية المادية وفقاً لتقدير المحكمة المختصة) "
                f"عند السماح لـ({title}) بقيادتها دون رخصة."
            )

    if not is_non_driver and party:
        has_8c = driver_is_owner and (
            "art_8_c" in ids
            or re.search(r"المادة\s*\(\s*8\s*/\s*ج\s*\)|8/ج", blob) is not None
            or ins_uninsured
        )
        if is_expired:
            lines.append(_expired_admin_line())
        speed_line = _speed_violation_line_for_slot(int(party_index or 0))
        if speed_line:
            lines.append(f"• {speed_line}")
        has_33 = (not has_32) and (not is_expired) and (
            "art_33" in ids
            or "art_33_carry" in ids
            or (
                re.search(r"المادة\s*\(\s*33\s*\)", blob) is not None
                and "صلاحيتها منتهية" not in blob
            )
        )
        if has_8c and ins_uninsured and driver_is_owner:
            lines.append(
                f"• ثبتت مخالفة إدارية مستقلة على ({title}) بعدم وجود تأمين سارٍ للمركبة "
                f"وفق المادة (8/ج) من نظام المرور والفقرة (3) من جدول المخالفات رقم (1) الملحق به، "
                f"وهي مخالفة إدارية مستقلة لا علاقة سببية لها بوقوع الحادث وفق الفقرة (60/1) من اللائحة التنفيذية، "
                f"ولا تؤثر على إعفائه من مسؤولية الحادث (0%)."
            )
        if has_33:
            lines.append(
                f"• ثبتت مخالفة إدارية مستقلة على ({title}) تتعلق برخصة القيادة وفق المادة (33) من نظام المرور "
                f"(انتهاء الصلاحية و/أو عدم الحمل مع الاعتداد بالرخصة الرقمية)، "
                f"وهي مخالفة إدارية مستقلة لا علاقة سببية لها بوقوع الحادث وفق الفقرة (60/1) من اللائحة التنفيذية، "
                f"ولا تؤثر على إعفائه من مسؤولية الحادث (0%)."
            )
    return lines

_LIABILITY_RATIO_CODE_SKIP = frozenset({
    "100", "75", "25", "0", "60", "60/1", "60/2", "60/3", "60/2/1", "60/2/2", "60/2/3",
})


def _extract_statute_codes_from_text(raw) -> list[str]:
    """استخراج أرقام المواد/الفقرات من نص عربي (للتنظيف فقط — لا لإقحام مواد في تحديد المسؤولية)."""
    rx_tbl = r"(?:الفقرة\s*\(\d+\)\s*من\s*)?جدول(?:\s+المخالفات)?(?:\s+رقم)?\s*\(?[0-9/]+\)?"
    s = re.sub(rx_tbl, " ", str(raw or ""))
    out: list[str] = []
    pat = r"(?:المادة|المادتان|المادتين|المواد|اللائحة|الفقرة)\s*((?:\s*(?:و|،|,)?\s*\(?\d+(?:/(?:[0-9]+|[أ-ي]))*\)?)+)"
    for m in re.finditer(pat, s):
        for k in re.findall(r"\d+(?:/(?:[0-9]+|[أ-ي]))*", m.group(1)):
            if k not in _LIABILITY_RATIO_CODE_SKIP and k not in out:
                out.append(k)
    for m in re.finditer(r"\b(\d+(?:/\d+){2,})\b", s):
        if m.group(1) not in _LIABILITY_RATIO_CODE_SKIP and m.group(1) not in out:
            out.append(m.group(1))
    return out


def _statute_codes_from_selected_articles(selected_ids=None) -> list[str]:
    try:
        if selected_ids is not None:
            selected_ids = expand_article_ids(selected_ids)
        else:
            selected_ids = expand_article_ids(st.session_state.get("selected_articles") or [])
    except Exception:
        pass
    """المصدر الحصري لمواد تحديد المسؤولية: statuteKeys (أو code فقط) للخيارات المحددة في القائمة."""
    ids = list(selected_ids if selected_ids is not None else (st.session_state.get("selected_articles") or []))
    art_map = globals().get("TRAFFIC_LAW_BY_ID") or {}
    if not art_map:
        raw = globals().get("TRAFFIC_LAW_ARTICLES") or []
        if isinstance(raw, dict):
            art_map = raw
        else:
            art_map = {
                str(x.get("id") or "").strip(): x
                for x in raw
                if isinstance(x, dict) and str(x.get("id") or "").strip()
            }
    out: list[str] = []
    for sid in ids:
        ks = str(sid or "").strip()
        alias_map = globals().get("_TRAFFIC_ARTICLE_ID_ALIASES") or {}
        ks = str(alias_map.get(ks, ks)).strip()
        art = art_map.get(ks) if isinstance(art_map, dict) else None
        if not isinstance(art, dict):
            continue
        keys = art.get("statuteKeys")
        if isinstance(keys, (list, tuple)) and keys:
            for key in keys:
                code = str(key or "").strip()
                if code and code not in _LIABILITY_RATIO_CODE_SKIP and code not in out:
                    out.append(code)
            continue
        # لا تمسح كل حقول الخيار (label/opinion) حتى لا تُقحم مواد مذكورة عرضاً
        for code in _extract_statute_codes_from_text(str(art.get("code") or "")):
            if code not in out:
                out.append(code)
    return out


def _prune_conviction_reasons_to_allowed(text: str, allowed_codes: set[str]) -> str:
    """احذف من نص أسباب تحديد المسؤولية الأسطر التي تسند مواداً لم تَعُد مختارة في القائمة."""
    allowed = set(allowed_codes or set())
    lines_out = []
    for line in str(text or "").splitlines():
        raw = str(line or "")
        codes = _extract_statute_codes_from_text(raw)
        if _reason_line_is_expired_license(raw) or _reason_line_is_speed_excess(raw):
            lines_out.append(raw)
            continue
        if not codes:
            lines_out.append(raw)
            continue
        disallowed = [c for c in codes if c not in allowed]
        if not disallowed:
            lines_out.append(raw)
            continue
        # أسطر إسناد مواد فقط: احذفها إن لم يبقَ أي كود مسموح
        allowed_in_line = [c for c in codes if c in allowed]
        if not allowed_in_line:
            continue
        lines_out.append(raw)
    return "\n".join(lines_out).strip()


def sync_liability_reasons_to_selected_articles(selected_ids=None) -> None:
    """عند تغيّر قائمة المواد: أزل من أسباب تحديد المسؤولية المخزّنة أي مواد لم تَعُد مختارة."""
    ids = list(selected_ids if selected_ids is not None else (st.session_state.get("selected_articles") or []))
    sig = tuple(ids)
    if st.session_state.get("_liability_selected_articles_sig") == sig:
        return
    allowed = set(_statute_codes_from_selected_articles(ids))
    for field_id in ("p1_reasons", "p2_reasons"):
        try:
            current = _read_tab3_saved_text(field_id)
        except Exception:
            current = str(st.session_state.get(field_id) or "")
        pruned = _strip_stray_animal_statute_text(_prune_conviction_reasons_to_allowed(current, allowed))
        if pruned != str(current or "").strip():
            try:
                manual = _tab3_text_is_manual(field_id)
            except Exception:
                manual = False
            try:
                _write_tab3_saved_text(field_id, pruned, mark_manual=manual)
            except Exception:
                st.session_state[field_id] = pruned
    # أعد بناء HTML الرأي من المصدر الحصري عند الدورة التالية
    st.session_state.pop("liability_html", None)
    st.session_state.pop(SAVED_OPINION_TEXT, None)
    st.session_state["_liability_selected_articles_sig"] = sig



def _accident_involves_pedestrians() -> bool:
    """هل الحادث دهس أو فيه طرف ماشٍ/مشاة؟"""
    acc_type = str(
        st.session_state.get("p1_acc_type_choice")
        or st.session_state.get("p1_acc_type")
        or ""
    ).strip()
    if "دهس" in acc_type or "مشاة" in acc_type or "ماشي" in acc_type or "ماشٍ" in acc_type:
        return True
    for p in list(st.session_state.get("parties") or []):
        if not isinstance(p, dict):
            continue
        if _is_pedestrian_party(p):
            return True
        role = str(p.get("المشاركة") or "")
        if any(x in role for x in ("مشاة", "عابر", "ماشي", "ماشٍ")):
            return True
    return False






def _literal_statute_line_for_article(art: dict) -> str:
    """سطر تحديد المسؤولية بالصيغة الإلزامية: [إسناد]، والتي تنص على: ( [نص رسمي] )."""
    if not isinstance(art, dict):
        return ""
    try:
        line = format_official_conviction_line(art)
    except Exception:
        line = ""
    if line:
        return str(line).strip()
    compact = str(art.get("compactConviction") or "").strip()
    if compact and "والتي تنص على:" in compact:
        return re.sub(r"\s+", " ", compact).strip()
    return ""


def _literal_conviction_texts(selected_ids=None) -> list[str]:
    """بنود تحديد المسؤولية حرفية للمواد التي اختارها المستخدم فقط (مع فصل المدمج القديم)."""
    raw_ids = list(selected_ids if selected_ids is not None else (st.session_state.get("selected_articles") or []))
    try:
        ids = list(expand_article_ids(raw_ids))
    except Exception:
        aliases = globals().get("_TRAFFIC_ARTICLE_ID_ALIASES") or {}
        ids = []
        for raw in raw_ids:
            aid = str(aliases.get(str(raw or "").strip(), str(raw or "").strip()) or "").strip()
            if aid and aid not in ids:
                ids.append(aid)
    art_map = globals().get("TRAFFIC_LAW_BY_ID") or {}
    out: list[str] = []
    seen_ids: set[str] = set()
    seen_text: set[str] = set()
    for aid in ids:
        if not aid or aid in seen_ids:
            continue
        seen_ids.add(aid)
        art = art_map.get(aid) if isinstance(art_map, dict) else None
        if not isinstance(art, dict):
            continue
        if aid in ANIMAL_ARTICLE_IDS and not _session_accident_is_stray_animal():
            continue
        line = _literal_statute_line_for_article(art)
        if not line:
            continue
        try:
            parts = list(split_pipe_conviction_text(line))
        except Exception:
            parts = [line]
        for part in parts:
            part = str(part or "").strip()
            if not part or "|" in part:
                continue
            fp = _liability_fingerprint(part)
            if not fp or fp in seen_text:
                continue
            seen_text.add(fp)
            seen_text.add(_normalize_liability_seen_key(part))
            out.append(part)
    return out




def _is_bare_statute_cite_line(text: str) -> bool:
    """سطر إسناد أصم: يذكر مادة/فقرة دون علة المخالفة."""
    t = str(text or "").strip()
    if not t:
        return False
    if _is_liability_preamble_line(t):
        return True
    has_cite = bool(re.search(r"(?:المادة|المادتان|المادتين|المواد|الفقرة|الفقرتان|الفقرات|اللائحة)\s*\(", t))
    if not has_cite:
        return False
    # مكتمل بالصيغة الإلزامية الجديدة أو أي تتمة نصية
    if "والتي تنص على:" in t:
        return False
    if "؛" in t or "والتي تنص" in t or re.search(r"[؛:]\s*ل", t):
        return False
    if re.search(r"(?:^|\s)لعدم\s", t) or re.search(r"(?:^|\s)ل(?:عدم|قياد|تجاوز|انحر|استعم)", t):
        return False
    # «استناداً إلى المادة...» بلا تتمة = أصم
    if t.startswith("استناداً إلى") or t.startswith("مخالفة المادة") or t.startswith("تطبيق المادة"):
        return True
    # إسناد فقط بلا فعل علة
    if has_cite and len(t) < 160 and "لعدم" not in t and "؛" not in t:
        return True
    return False


def _match_article_for_bare_cite(text: str):
    """اربط سطر إسناد أصم بأقرب مادة في TRAFFIC_LAW_ARTICLES."""
    codes = _extract_statute_codes_from_text(text)
    if not codes:
        return None
    art_map = globals().get("TRAFFIC_LAW_BY_ID") or {}
    articles = list(art_map.values()) if isinstance(art_map, dict) else list(globals().get("TRAFFIC_LAW_ARTICLES") or [])
    best, best_score = None, -1
    code_set = set(codes)
    for art in articles:
        if not isinstance(art, dict):
            continue
        keys = [str(k).strip() for k in (art.get("statuteKeys") or []) if str(k).strip()]
        if not keys:
            continue
        score = len(code_set.intersection(keys))
        # فضّل تطابقاً على فقرات دقيقة
        score += sum(2 for k in keys if k in code_set and "/" in k)
        if score > best_score:
            best, best_score = art, score
    return best if best_score > 0 else None


def _complete_bare_statute_line(text: str) -> str:
    """أكمل سطر الإسناد الأصم بنص نظامي كامل أو احذفه إن تعذّر."""
    art = _match_article_for_bare_cite(text)
    if not art:
        return ""
    return _literal_statute_line_for_article(art)


def _is_legacy_liability_conviction_line(text: str) -> bool:
    """بند قديم بأسلوب «؛ لعدم...» أو بلا صيغة «والتي تنص على»."""
    t = str(text or "").strip()
    if not t:
        return False
    if "والتي تنص على:" in t:
        return False
    if "؛ ل" in t or "؛ل" in t or "؛ لعدم" in t:
        return True
    if re.search(r"(?:المادة|المادتان|المواد|الفقرة).+ملحق بالنظام", t) and "والتي تنص على:" not in t:
        return True
    return False


def sanitize_liability_reason_lines(reasons_text: str) -> list[str]:
    """نظّف بنود الأسباب: احذف الديباجة، وحوّل الصيغة القديمة، وأكمل الأسطر الصمّاء."""
    out: list[str] = []
    seen: set[str] = set()
    for raw in str(reasons_text or "").splitlines():
        ln = str(raw or "").strip()
        ln = re.sub(r"^[-•*]+\s*", "", ln)
        ln = re.sub(r"^[أ-ي]\s*[.\)\-]\s*", "", ln)
        ln = re.sub(r"^\d+\s*[.\)\-]\s*", "", ln)
        # صحّح مرجع اللائحة القديم 8/4 → 8/1/4 في المسودات المخزّنة
        ln = re.sub(r"\(8/4\)", "(8/1/4)", ln)
        ln = re.sub(r"اللائحة\s*\(8/4\)", "اللائحة (8/1/4)", ln)
        ln = re.sub(r"الفقرة\s*\(8/4\)", "الفقرة (8/1/4)", ln)
        ln = ln.strip()
        if not ln or _is_liability_preamble_line(ln):
            continue
        if _is_legacy_liability_conviction_line(ln) or _is_bare_statute_cite_line(ln):
            completed = _complete_bare_statute_line(ln)
            if completed:
                ln = completed
            elif _is_bare_statute_cite_line(ln):
                continue
        if ln.startswith("مخالفة المادة") or ln.startswith("مخالفة الماد") or ln.startswith("استناداً إلى"):
            completed = _complete_bare_statute_line(ln)
            if completed:
                ln = completed
            elif _is_bare_statute_cite_line(ln) or ln.startswith("استناداً إلى"):
                continue
        ln = re.sub(r"\s+", " ", ln).strip()
        try:
            parts = list(split_pipe_conviction_text(ln))
        except Exception:
            parts = [ln]
        for part in parts:
            part = str(part or "").strip()
            if not part:
                continue
            # إن بقي إسناد مزدوج أو | أعد الشطر مرة أخرى
            if "|" in part or "الفقرتان" in part or "والفقرتان" in part:
                try:
                    sub_parts = list(split_pipe_conviction_text(part))
                except Exception:
                    sub_parts = [p.strip() for p in part.split("|") if p.strip()] or [part]
                for sub in sub_parts:
                    _append_sanitized_line(out, seen, sub)
                continue
            _append_sanitized_line(out, seen, part)
    return out


def _append_sanitized_line(out: list, seen: set, ln: str) -> None:
    ln = re.sub(r"\s+", " ", str(ln or "")).strip()
    if not ln:
        return
    # لا تُبقِ عنوان «والفقرتان» في بند مطبوع
    if "الفقرتان" in ln or "والفقرتان" in ln:
        try:
            fixed = list(split_pipe_conviction_text(ln))
        except Exception:
            fixed = []
        if fixed:
            for part in fixed:
                part = str(part or "").strip()
                if part and "الفقرتان" not in part and "والفقرتان" not in part:
                    _append_sanitized_line(out, seen, part)
            return
        return
    if "|" in ln:
        return
    if "والتي تنص على:" in ln:
        if not ln.endswith(").") and not ln.endswith(")"):
            ln = ln.rstrip(".") + "."
        if ln.endswith(")") and not ln.endswith(")."):
            ln = ln + "."
    elif not ln.endswith((".", "»", ")")):
        ln = ln + "."
    key = _normalize_liability_seen_key(ln)
    fp = _liability_fingerprint(ln)
    if key in seen or (fp and fp in seen):
        return
    seen.add(key)
    if fp:
        seen.add(fp)
    out.append(ln)




def sanitize_and_store_liability_reasons(field_id: str) -> str:
    """عند التحميل/الطباعة: نظّف المسودة المخزّنة للطرف إن احتوت ديباجة أو أسطر صمّاء."""
    if field_id not in ("p1_reasons", "p2_reasons"):
        return _read_tab3_saved_text(field_id)
    raw = _read_tab3_saved_text(field_id)
    cleaned_lines = sanitize_liability_reason_lines(raw)
    cleaned = "\n".join(cleaned_lines)
    if cleaned != str(raw or "").strip():
        manual = _tab3_text_is_manual(field_id)
        _write_tab3_saved_text(field_id, cleaned, mark_manual=True if manual else None)
        _bump_tab3_text_rev(field_id)
    return cleaned


def build_liability_section_html(p1_title, p1_ratio, p1_reasons, p2_title, p2_ratio, p2_reasons):
    # نظّف المسودات القديمة (ديباجة مكررة / إسناد أصم) ثم أزل التكرار نهائياً قبل البناء
    try:
        p1_reasons = "\n".join(
            _dedupe_liability_lines(sanitize_liability_reason_lines(p1_reasons))
        )
        p2_reasons = "\n".join(
            _dedupe_liability_lines(sanitize_liability_reason_lines(p2_reasons))
        )
    except Exception:
        p1_reasons = str(p1_reasons or "")
        p2_reasons = str(p2_reasons or "")
    # أولاً/ثانياً للأطراف فقط — مواد المدان تُرقَّم بحروف أ. ب. ج. مع إزاحة
    party_ords = ("أولاً", "ثانياً")
    letter_marks = (
        "أ", "ب", "ج", "د", "هـ", "و", "ز", "ح", "ط", "ي",
        "ك", "ل", "م", "ن", "س", "ع", "ف", "ص", "ق", "ر",
        "ش", "ت", "ث", "خ", "ذ", "ض", "ظ", "غ",
    )
    p1_ratio, p2_ratio = int(p1_ratio or 0), int(p2_ratio or 0)
    t1_def, t2_def = "قائد المركبة الأولى", "قائد المركبة الثانية"
    safe_p1_title = html.escape(str(p1_title or t1_def).strip())
    safe_p2_title = html.escape(str(p2_title or t2_def).strip())

    def _unlic(idx, t_str):
        ts = str(t_str or "").strip()
        drv = ts.split("/", 1)[1].strip() if "/" in ts else ts
        lbl = "الطرف الأول" if int(idx) == 1 else "الطرف الثاني"

        cand_rows = []
        p_main = st.session_state.get("parties")
        if isinstance(p_main, list):
            cand_rows.extend([r for r in p_main if isinstance(r, dict)])
        elif hasattr(p_main, "to_dict"):
            try:
                cand_rows.extend(p_main.to_dict("records"))
            except Exception:
                pass

        for k_s, v_s in list(st.session_state.items()):
            if k_s == "parties":
                continue
            if hasattr(v_s, "to_dict"):
                try:
                    recs = v_s.to_dict("records")
                    if recs and isinstance(recs[0], dict) and any(x in recs[0] for x in ("دليل القيادة", "الأهلية", "نوع المشاركة", "الاسم")):
                        cand_rows.extend(recs)
                except Exception:
                    pass
            elif isinstance(v_s, list) and v_s and isinstance(v_s[0], dict):
                if any(x in v_s[0] for x in ("دليل القيادة", "الأهلية", "نوع المشاركة", "الاسم")):
                    cand_rows.extend([r for r in v_s if isinstance(r, dict)])

        matched_row = None
        if drv:
            drv_tokens = [w for w in drv.split() if len(w) >= 3]
            for r in cand_rows:
                nm = str(r.get("الاسم") or r.get("اسم الطرف") or "").strip()
                if not nm:
                    continue
                if nm == drv or nm in drv or drv in nm or (len(drv_tokens) >= 2 and all(t in nm for t in drv_tokens[:2])):
                    matched_row = r
                    break

        if matched_row is None:
            for r in cand_rows:
                pl = str(r.get("الأطراف") or r.get("الطرف") or "").strip()
                if pl == lbl:
                    matched_row = r
                    break

        if isinstance(matched_row, dict):
            role_v = str(
                matched_row.get("المشاركة")
                or matched_row.get("نوع المشاركة")
                or matched_row.get("الصفة")
                or ""
            ).strip()
            qual_v = " ".join(
                str(matched_row.get(k) or "").strip()
                for k in ("التأهيل", "دليل القيادة", "الأهلية", "حالة الرخصة", "رخصة القيادة")
            ).strip()
            if any(x in role_v for x in ("راكب", "مشاة", "عابر")) or "لا يُطلب" in qual_v or "لا يطلب" in qual_v:
                return False
            if "غير مؤهل" in qual_v:
                return True
            if "مؤهل" in qual_v:
                return False

        for k_s, v_s in list(st.session_state.items()):
            if isinstance(v_s, dict) and "edited_rows" in v_s and isinstance(v_s["edited_rows"], dict):
                ed = v_s["edited_rows"].get(int(idx) - 1) or v_s["edited_rows"].get(str(int(idx) - 1))
                if isinstance(ed, dict):
                    role_ed = str(
                        ed.get("المشاركة") or ed.get("نوع المشاركة") or ed.get("الصفة") or ""
                    ).strip()
                    if any(x in role_ed for x in ("راكب", "مشاة", "عابر")):
                        return False
                    q_ed = str(
                        ed.get("التأهيل") or ed.get("دليل القيادة") or ed.get("الأهلية") or ""
                    ).strip()
                    if "غير مؤهل" in q_ed:
                        return True
                    if "مؤهل" in q_ed:
                        return False

        return False

    def _party_is_deceased(title_html: str, idx: int) -> bool:
        raw = html.unescape(str(title_html or ""))
        parties = list(st.session_state.get("parties") or [])
        row = None
        try:
            row = _resolve_party_for_liability_slot(raw, party_index=idx, parties=parties)
        except Exception:
            row = None
        if not isinstance(row, dict) and 0 <= idx - 1 < len(parties) and isinstance(parties[idx - 1], dict):
            row = parties[idx - 1]
        health = str((row or {}).get("الحالة") or "").strip().replace("ى", "ي")
        return ("متوف" in health) or health in ("وفاة", "متوفي")

    def _conviction_lis(
        reasons_text: str,
        unlic: bool,
        *,
        field_id: str = "",
        allow_article_fallback: bool = True,
        expired: bool = False,
        include_owner_insurance: bool = False,
    ) -> str:
        # المصدر: نص حقل الأسباب بعد التنظيف وإزالة التكرار (بدون ديباجة أو أسطر صمّاء)
        texts = _dedupe_liability_lines(sanitize_liability_reason_lines(reasons_text))
        if not texts:
            manual = bool(field_id) and _tab3_text_is_manual(field_id)
            saved_exists = bool(field_id) and (
                (TAB3_LOCKED_TEXT_BY_ID.get(field_id) or {}).get("saved") in st.session_state
            )
            if allow_article_fallback and not manual and not (
                saved_exists and not str(reasons_text or "").strip()
            ):
                texts = list(_literal_conviction_texts(st.session_state.get("selected_articles") or []))
                texts = _dedupe_liability_lines(sanitize_liability_reason_lines("\n".join(texts)))
        # مخالفات السائق الشخصية لا تتضمن 8/ج إلا إذا كان السائق هو المالك
        texts = [t for t in texts if not _reason_line_is_insurance_8c(t)]
        if unlic:
            art32 = (globals().get("TRAFFIC_LAW_BY_ID") or {}).get("art_32")
            lic_line = _literal_statute_line_for_article(art32) if isinstance(art32, dict) else (
                "المادة (32) من نظام المرور والفقرة (11) من جدول المخالفات رقم (5) الملحق بالنظام؛ "
                "لقيادة المركبة قبل الحصول على رخصة القيادة اللازمة."
            )
            if lic_line and not any("المادة (32)" in t for t in texts):
                texts.append(lic_line if lic_line.endswith(".") else lic_line + ".")
            texts = _dedupe_liability_lines(texts)
        if expired:
            if not any(_reason_line_is_expired_license(t) for t in texts):
                texts.append(EXPIRED_LICENSE_OFFICIAL_LINE)
            texts = _dedupe_liability_lines(texts)
        if include_owner_insurance:
            if not any(_reason_line_is_insurance_8c(t) for t in texts):
                texts.append(INSURANCE_OWNER_DRIVER_LINE)
            texts = _dedupe_liability_lines(texts)
        if field_id in ("p1_reasons", "p2_reasons"):
            speed_line = _speed_violation_line_for_slot(1 if field_id == "p1_reasons" else 2)
            if speed_line and not any(_reason_line_is_speed_excess(t) for t in texts):
                texts.append(speed_line)
                texts = _dedupe_liability_lines(texts)
        li = []
        for i, tx in enumerate(texts):
            letter = letter_marks[i] if i < len(letter_marks) else str(i + 1)
            li.append(
                f"<li class='liability-reason'><strong>{html.escape(letter)}.</strong> "
                f"{html.escape(tx)}</li>"
            )
        return f"<ul class='liability-reasons'>{''.join(li)}</ul>" if li else ""

    def _owner_solidarity_html(party_idx: int, unlic: bool) -> str:
        text = _insurance_owner_solidarity_text(int(party_idx or 0), unqualified=bool(unlic))
        if not text:
            return ""
        return (
            "<div class='liability-owner-solidarity' style='margin-top:10px;font-size:13.5px;line-height:1.9;'>"
            f"{html.escape(text)}"
            "</div>"
        )

    def _conv(ord_label, ts, ratio, unlic, reasons_text: str = "", party_idx: int = 1):
        """طرف مدان بنسبة >0: أولاً/ثانياً ثم بنود من حقل الأسباب."""
        field_id = "p1_reasons" if int(party_idx) == 1 else "p2_reasons"
        try:
            _slot_rows = _party_rows_for_liability(st.session_state.get("parties") or [])
            _slot_party = _slot_rows[int(party_idx) - 1] if int(party_idx) - 1 < len(_slot_rows) else None
        except Exception:
            _slot_party = None
        expired = _is_expired_license_driver(_slot_party)
        slot_veh = _vehicle_for_liability_slot(party_idx)
        include_owner_ins = (
            int(ratio or 0) > 0
            and _vehicle_is_uninsured(slot_veh)
            and _vehicle_driver_is_owner(slot_veh)
        )
        ul = _conviction_lis(
            reasons_text,
            unlic,
            field_id=field_id,
            allow_article_fallback=int(ratio or 0) > 0,
            expired=expired and int(ratio or 0) > 0,
            include_owner_insurance=include_owner_ins,
        )
        deceased_note = ""
        if _party_is_deceased(ts, party_idx):
            deceased_note = (
                "<div class='liability-admin-note liability-deceased-note'>"
                f"{html.escape(EXPIRED_LICENSE_DECEASED_LINE)}"
                "</div>"
            )
        solidarity = _owner_solidarity_html(party_idx, unlic)
        ordinal = ord_label
        pct = int(ratio or 0)
        party_info = html.unescape(str(ts or ""))
        if int(pct) > 0:
            party_first_line = (
                f"{ordinal}: تقع مسؤولية الحادث على {party_info} بنسبة ({pct}%)؛ "
                f"وذلك للمخالفات النظامية الآتية:"
            )
        else:
            party_first_line = (
                f"{ordinal}: لا تقع مسؤولية في الحادث على {party_info} (بنسبة 0%)، "
                f"وتُخلى مسؤوليته من الحادث لعدم ثبوت خطأ أو إهمال من جانبه."
            )
        return (
            "<div class='liability-block'>"
            f"<div class='liability-heading'>{html.escape(party_first_line)}</div>"
            f"{ul}{deceased_note}{solidarity}</div>"
        )

    def _inn(ord_label, ts, unlic, reasons_text: str = "", party_idx: int = 1):
        """طرف بريء 0%: إعفاء (60)/(60/2) دون بنود تحديد المسؤولية قديمة + مخالفات إدارية مستقلة / سقوط (79/2)."""
        adm_bits = []
        try:
            admin_lines = _admin_violation_lines_for_zero_ratio(
                html.unescape(str(ts)),
                reasons_text or "",
                selected_ids=st.session_state.get("selected_articles") or [],
                party_index=party_idx,
            )
        except Exception:
            admin_lines = []
        if not admin_lines and _party_is_deceased(ts, party_idx):
            admin_lines = [
                f"• بالنسبة لـ({ts}): تسقط المخالفات المرورية الإدارية بوفاة المخالف بموجب المادة (79/2) من نظام المرور، "
                "مع بقاء المسؤولية في الحقوق الخاصة وفق الوجه الشرعي والنظامي."
            ]
        elif not admin_lines and unlic and not _party_is_deceased(ts, party_idx):
            admin_lines = [
                f"• ثبتت مخالفة إدارية مستقلة على ({ts}) بقيادة المركبة قبل الحصول على رخصة القيادة اللازمة "
                f"وفق المادة (32) من نظام المرور والفقرة (11) من جدول المخالفات رقم (5) الملحق به، "
                "وهي مخالفة إدارية مستقلة لا علاقة سببية لها بوقوع الحادث وفق الفقرة (60/1) من اللائحة التنفيذية، "
                "ولا تؤثر على إعفائه من مسؤولية الحادث (0%)."
            ]
        for line in admin_lines:
            clean = re.sub(r"^[-•*]+\s*", "", str(line or "").strip())
            if not clean:
                continue
            adm_bits.append(
                f"<div class='liability-innocent liability-admin-note'>{html.escape(clean)}</div>"
            )
        adm = "".join(adm_bits)
        solidarity = _owner_solidarity_html(party_idx, unlic)
        ordinal = ord_label
        pct = 0
        party_info = html.unescape(str(ts or ""))
        if int(pct) > 0:
            party_first_line = (
                f"{ordinal}: تقع مسؤولية الحادث على {party_info} بنسبة ({pct}%)؛ "
                f"وذلك للمخالفات النظامية الآتية:"
            )
        else:
            if _session_liability_case_kind() == "single":
                party_first_line = (
                    f"{ordinal}: عدم تحميل {party_info} أي نسبة من مسؤولية وقوع الحادث (0%)؛ "
                    "لثبوت أن سبب الحادث عارض مفاجئ أو سبب خارجي لا يد لقائد المركبة فيه."
                )
            else:
                party_first_line = (
                    f"{ordinal}: لا تقع مسؤولية في الحادث على {party_info} (بنسبة 0%)، "
                    f"وتُخلى مسؤوليته من الحادث لعدم ثبوت خطأ أو إهمال من جانبه."
                )
        return (
            "<div class='liability-block liability-innocent-wrap'>"
            f"<div class='liability-heading liability-innocent'>{html.escape(party_first_line)}</div>"
            f"{adm}{solidarity}</div>"
        )

    u1, u2 = _unlic(1, p1_title), _unlic(2, p2_title)
    _actual_party_rows = []
    _p_src = st.session_state.get("parties")
    if isinstance(_p_src, list):
        _actual_party_rows = [r for r in _p_src if isinstance(r, dict)]
    elif hasattr(_p_src, "to_dict"):
        try:
            _actual_party_rows = [r for r in _p_src.to_dict("records") if isinstance(r, dict)]
        except Exception:
            _actual_party_rows = []
    _actual_party_count = 0
    for _pr in _actual_party_rows:
        _nm = str(_pr.get("الاسم") or "").strip()
        _idv = str(_pr.get("الهوية") or "").strip()
        if _nm or _idv:
            _actual_party_count += 1
    _case_kind = _session_liability_case_kind()
    _solo_single_party = _case_kind == "single" or ((_actual_party_count <= 1) and (p2_ratio == 0))
    intro_text = (
        "بعد المعاينة واستكمال إجراءات الاستدلال، واستناداً إلى المادة (60) من نظام المرور "
        "والفقرة (60/2) من لائحته التنفيذية، تتحدد مسؤولية الحادث على النحو الآتي:"
    )
    preamble = (
        "<div class='liability-heading liability-preamble'>"
        f"{html.escape(intro_text)}"
        "</div>"
    )
    party_blocks = []
    if p1_ratio > 0:
        party_blocks.append(_conv(party_ords[0], safe_p1_title, p1_ratio, u1, reasons_text=p1_reasons, party_idx=1))
    else:
        party_blocks.append(_inn(party_ords[0], safe_p1_title, u1, reasons_text=p1_reasons, party_idx=1))
    if p2_ratio > 0:
        party_blocks.append(_conv(party_ords[1], safe_p2_title, p2_ratio, u2, reasons_text=p2_reasons, party_idx=2))
    elif not _solo_single_party:
        party_blocks.append(_inn(party_ords[1], safe_p2_title, u2, reasons_text=p2_reasons, party_idx=2))

    joined_parties = party_blocks[0] if party_blocks else ""
    if len(party_blocks) > 1:
        joined_parties = (
            party_blocks[0]
            + "<hr class='liability-divider' />"
            + "".join(party_blocks[1:])
        )
    companion_html = ""
    try:
        companion_lines = companion_opinion_paragraphs(
            st.session_state.get("parties") or [],
            st.session_state.get("vehicles") or [],
            st.session_state.get("est_declarations") if isinstance(st.session_state.get("est_declarations"), dict) else {},
        )
    except Exception:
        companion_lines = []
    if companion_lines:
        companion_html = "".join(
            "<div class='liability-block liability-companion'>"
            f"<div class='liability-heading'>{html.escape(line)}</div>"
            "</div>"
            for line in companion_lines
        )
    inner_content = preamble + joined_parties + companion_html + _taaddi_closing_html()
    return (
        '<div class="a4-keep-together liability-section">'
        f'<div class="section-badge">الرأي والمسؤولية</div>'
        f'<div class="box-content liability-box autofit-box section-box content-box report-box" data-autofit="liability">{inner_content}</div>'
        '</div>'
    )




_LIABILITY_RATIO_LOOKUP = {
    "100% الطرف الأول | 0% الطرف الثاني": (100, 0),
    "75% الطرف الأول | 25% الطرف الثاني": (75, 25),
    "50% الطرف الأول | 50% الطرف الثاني": (50, 50),
    "25% الطرف الأول | 75% الطرف الثاني": (25, 75),
    "0% الطرف الأول | 100% الطرف الثاني": (0, 100),
    SINGLE_RATIO_FULL: (100, 0),
    SINGLE_RATIO_NONE: (0, 0),
}
_TWO_PARTY_RATIO_OPTIONS = (
    "100% الطرف الأول | 0% الطرف الثاني",
    "75% الطرف الأول | 25% الطرف الثاني",
    "50% الطرف الأول | 50% الطرف الثاني",
    "25% الطرف الأول | 75% الطرف الثاني",
    "0% الطرف الأول | 100% الطرف الثاني",
)
_SINGLE_RATIO_OPTIONS = (SINGLE_RATIO_FULL, SINGLE_RATIO_NONE)


def _active_liability_ratio_options() -> list[str]:
    if _session_liability_case_kind() == "single":
        return list(_SINGLE_RATIO_OPTIONS)
    return list(_TWO_PARTY_RATIO_OPTIONS)


def _coerce_liability_ratio_choice(selected: str) -> str:
    opts = _active_liability_ratio_options()
    value = str(selected or "").strip()
    if value in opts:
        return value
    p1, _p2 = _LIABILITY_RATIO_LOOKUP.get(value, (100, 0))
    if _session_liability_case_kind() == "single":
        return SINGLE_RATIO_NONE if int(p1 or 0) <= 0 else SINGLE_RATIO_FULL
    if value == SINGLE_RATIO_NONE:
        return "0% الطرف الأول | 100% الطرف الثاني"
    if value == SINGLE_RATIO_FULL:
        return "100% الطرف الأول | 0% الطرف الثاني"
    return opts[0]


def _persist_liability_ratio_selection(selected: str, *, mark_manual: bool | None = True) -> None:
    """احفظ نسبة المسؤولية في متغير دائم محمي لا يُفقد عند التنقل بين التبويبات."""
    opts = _active_liability_ratio_options()
    value = _coerce_liability_ratio_choice(selected)
    if value not in opts:
        value = opts[0]
    st.session_state[SAVED_LIABILITY_RATIO_SELECT] = value
    # لا تكتب مفتاح الودجت إن كان موجوداً بنفس القيمة — تجنّب تعارض Streamlit
    if st.session_state.get("liability_ratio_select") != value:
        try:
            st.session_state["liability_ratio_select"] = value
        except Exception:
            pass
    p1, p2 = _LIABILITY_RATIO_LOOKUP.get(value, (100, 0))
    st.session_state["p1_ratio"] = int(p1)
    st.session_state["p2_ratio"] = int(p2)
    if mark_manual is True:
        st.session_state[LIABILITY_RATIO_IS_MANUAL] = True
    elif mark_manual is False:
        st.session_state[LIABILITY_RATIO_IS_MANUAL] = False
    st.session_state["_persisted_liability_ratio"] = value
    try:
        sync_permanent_form_data(reason="liability_ratio")
    except Exception:
        pass


def _on_liability_ratio_select_change() -> None:
    """أي اختيار يدوي من القائمة يثبّت النسبة ويمنع المحركات التلقائية من تغييرها."""
    selected = str(st.session_state.get("liability_ratio_select") or "")
    _persist_liability_ratio_selection(selected, mark_manual=True)


def _ensure_liability_ratio_defaults() -> None:
    opts = _active_liability_ratio_options()
    saved = _coerce_liability_ratio_choice(st.session_state.get(SAVED_LIABILITY_RATIO_SELECT) or "")
    current = _coerce_liability_ratio_choice(st.session_state.get("liability_ratio_select") or "")
    if saved in opts:
        st.session_state["liability_ratio_select"] = saved
        st.session_state[SAVED_LIABILITY_RATIO_SELECT] = saved
    elif current in opts:
        st.session_state["liability_ratio_select"] = current
        st.session_state[SAVED_LIABILITY_RATIO_SELECT] = current
    else:
        default = opts[0]
        st.session_state["liability_ratio_select"] = default
        st.session_state[SAVED_LIABILITY_RATIO_SELECT] = default
    if LIABILITY_RATIO_IS_MANUAL not in st.session_state:
        st.session_state[LIABILITY_RATIO_IS_MANUAL] = False
    value = str(st.session_state.get("liability_ratio_select") or opts[0])
    p1, p2 = _LIABILITY_RATIO_LOOKUP.get(value, (100, 0))
    if _session_liability_case_kind() == "single":
        p2 = 0
    st.session_state["p1_ratio"] = int(p1)
    st.session_state["p2_ratio"] = int(p2)


def restore_liability_ratio_automatic() -> None:
    """استعادة تلقائية صريحة لنسبة المسؤولية (زر استعادة / حادث جديد)."""
    st.session_state[LIABILITY_RATIO_IS_MANUAL] = False
    st.session_state[LIABILITY_RATIO_RESTORE_FLAG] = True
    default = _active_liability_ratio_options()[0]
    _persist_liability_ratio_selection(default, mark_manual=False)


def resolve_liability_ratios_from_session(*, update_widget_state: bool = True):
    """قراءة نسب المسؤولية وصفات الأطراف من session مع fallback للظل.

    عند update_widget_state=False لا تُكتب مفاتيح ودجات (مثل liability_ratio_select)
    لأن الاستدعاء قد يأتي من بناء A4 بعد رسم الحقول.
    """
    selected = str(
        st.session_state.get(SAVED_LIABILITY_RATIO_SELECT)
        or get_form_value("liability_ratio_select")
        or "100% الطرف الأول | 0% الطرف الثاني"
    )
    selected = _coerce_liability_ratio_choice(selected)
    # نسب الفقرة (60/2) فقط: 100 و75 و50 و25 و0 دون قيم وسيطة، أو خيارا الطرف الواحد
    if selected not in _LIABILITY_RATIO_LOOKUP:
        selected = _active_liability_ratio_options()[0]
        if update_widget_state and not st.session_state.get(LIABILITY_RATIO_IS_MANUAL):
            st.session_state.liability_ratio_select = selected
            st.session_state[SAVED_LIABILITY_RATIO_SELECT] = selected
    elif update_widget_state:
        # لا تُعدّل اختيار المستخدم اليدوي؛ فقط زامن المحفوظ
        st.session_state[SAVED_LIABILITY_RATIO_SELECT] = selected
        if st.session_state.get("liability_ratio_select") != selected:
            st.session_state["liability_ratio_select"] = selected
    p1_ratio, p2_ratio = _LIABILITY_RATIO_LOOKUP.get(selected, (100, 0))
    if _session_liability_case_kind() == "single":
        p2_ratio = 0
    p1_title = str(
        get_form_value("p1_title_input")
        or st.session_state.get("party_role_title_1")
        or "قائد المركبة الأولى"
    )
    p2_role = str(get_form_value("p2_role_select") or "قائد المركبة الثانية")
    if p2_role == "تحديد صفة مخصصة":
        p2_title = str(get_form_value("p2_custom_title") or p2_role)
    else:
        p2_title = p2_role or str(st.session_state.get("party_role_title_2") or "قائد المركبة الثانية")
    p1_reasons = str(get_form_value("p1_reasons") or "")
    p2_reasons = str(get_form_value("p2_reasons") or "")
    # نسب/عنوان مشتقّة — ليست مفاتيح ودجات Streamlit
    st.session_state["p1_ratio"] = int(p1_ratio)
    st.session_state["p2_ratio"] = int(p2_ratio)
    st.session_state["p2_title"] = p2_title
    return p1_title, int(p1_ratio), p1_reasons, p2_title, int(p2_ratio), p2_reasons












SKETCH_SCENARIOS = (
    "تجاوز واصطدام أمامي بزاوية",
    "استدارة يوتيرن واصطدام جانبي",
    "تصادم خلفي",
    "تصادم تقاطع",
    "انحراف واصطدام بجسم ثابت",
    "انقلاب",
    "دهس",
)
_COLOR_NAMES = {
    "أبيض": "#ffffff", "white": "#ffffff",
    "زيتوني": "#556b2f", "olive": "#556b2f",
    "أسود": "#222222", "اسود": "#222222", "black": "#222222",
    "أحمر": "#c1121f", "احمر": "#c1121f", "red": "#c1121f",
    "أزرق": "#1d4e89", "ازرق": "#1d4e89", "blue": "#1d4e89",
    "فضي": "#adb5bd", "رمادي": "#6c757d", "silver": "#adb5bd", "gray": "#6c757d",
    "أخضر": "#2d6a4f", "اخضر": "#2d6a4f", "green": "#2d6a4f",
    "بيج": "#d4a373", "بني": "#6f4e37", "برتقالي": "#e76f51", "أصفر": "#ffd60a", "اصفر": "#ffd60a",
}

def _match_scenario(value):
    text = str(value or "").strip()
    for name in SKETCH_SCENARIOS:
        if text == name or name in text or text in name:
            return name
    hints = (
        ("يوتيرن", SKETCH_SCENARIOS[1]),
        ("جانبي", SKETCH_SCENARIOS[1]),
        ("خلفي", SKETCH_SCENARIOS[2]),
        ("تقاطع", SKETCH_SCENARIOS[3]),
        ("جسم", SKETCH_SCENARIOS[4]),
        ("انحراف", SKETCH_SCENARIOS[4]),
        ("انقلاب", SKETCH_SCENARIOS[5]),
        ("دهس", SKETCH_SCENARIOS[6]),
        ("أمامي", SKETCH_SCENARIOS[0]),
        ("تجاوز", SKETCH_SCENARIOS[0]),
    )
    for hint, name in hints:
        if hint in text:
            return name
    return None





















_absorb_groq_env()
try:
    SAVED_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
except OSError:
    pass
_ESTIDLAL_APP_URL = "https://estidlal.streamlit.app/"

# === MULTI_DEPT_AUTH_START ===
def _auth_secret_bytes() -> bytes:
    return str(_BAYYINAH_AUTH_SECRET).encode("utf-8")




def _b64url_decode(token: str) -> str:
    pad = "=" * (-len(token) % 4)
    return base64.urlsafe_b64decode((token + pad).encode("ascii")).decode("utf-8")




def verify_auth_token(token: str, cid: str) -> str | None:
    """يعيد dept_id عند صحة التوقيع وتطابق cid وعدم انتهاء الصلاحية."""
    if not token or not cid:
        return None
    try:
        raw = _b64url_decode(str(token).strip())
        parts = raw.split("|")
        if len(parts) != 4:
            return None
        dept_id, token_cid, exp_s, sig = parts
        if token_cid != cid:
            return None
        if dept_id not in DEPARTMENTS_CONFIG:
            return None
        if int(exp_s) < int(time.time()):
            return None
        payload = f"{dept_id}|{token_cid}|{exp_s}"
        expect = hmac.new(_auth_secret_bytes(), payload.encode("utf-8"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expect, sig):
            return None
        return dept_id
    except Exception:
        return None


def _query_param(name: str) -> str:
    try:
        return str(st.query_params.get(name) or "").strip()
    except Exception:
        return ""


def _load_query_session() -> dict | None:
    sid = _query_param("s")
    if not sid:
        return None
    try:
        from database import get_active_session
        return get_active_session(sid)
    except Exception:
        return None


def _set_short_session_query(sid: str) -> None:
    token = str(sid or "").strip()
    if not token:
        return
    try:
        current = {str(key): str(value) for key, value in dict(st.query_params).items()}
    except Exception:
        current = {}
    case_id = str(current.get("case_id") or st.session_state.get("active_record_id") or st.session_state.get("est_case_id") or "").strip()
    wanted = {"s": token}
    if case_id:
        wanted["case_id"] = case_id
    if current == wanted:
        return
    try:
        st.query_params.clear()
        st.query_params["s"] = token
        if case_id:
            st.query_params["case_id"] = case_id
    except Exception:
        pass


def ensure_browser_cid() -> str:
    session_row = _load_query_session()
    qp_cid = str((session_row or {}).get("cid") or "").strip()
    if not qp_cid:
        qp_cid = _query_param("cid")
    # فضّل cid الجلسة القصيرة لدعم F5 وعزل المسودات بين المتصفحات
    cid = str(qp_cid or st.session_state.get("browser_cid") or "").strip()
    if not cid or len(cid) < 8:
        cid = secrets.token_urlsafe(16)
    st.session_state["browser_cid"] = cid
    return cid


def configure_department_workspace(dept_id: str, cid: str) -> None:
    """يربط مسارات الحفظ/المسودات/الصور بالقسم النشط ومعرف المتصفح."""
    global SAVED_IMAGES_DIR, DRAFT_FILE_PATH, P1_AUTOSAVE_PATH, DEPT_STAFF_PATH
    global DEPT_STAFF_STORAGE_KEY, _PERMANENT_FORM_DISK, DEFAULT_DEPT_STAFF
    dept = str(dept_id or "ardah").strip() or "ardah"
    st.session_state["active_dept_id"] = dept
    st.session_state["browser_cid"] = cid
    st.session_state["_auth_verified_ok"] = True
    SAVED_IMAGES_DIR = _select_images_dir(dept)
    try:
        SAVED_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    DRAFT_FILE_PATH = get_draft_file_path(dept, cid, for_write=True)
    P1_AUTOSAVE_PATH = get_p1_autosave_path(dept, cid, for_write=True)
    DEPT_STAFF_PATH = get_dept_staff_path(dept)
    DEPT_STAFF_STORAGE_KEY = get_dept_staff_storage_key(dept)
    _PERMANENT_FORM_DISK = get_permanent_form_disk(dept)
    DEFAULT_DEPT_STAFF = default_dept_staff_for(dept)
    try:
        import estidlal_persistence as _bp_cfg
        _bp_cfg.set_active_dept(dept)
    except Exception:
        pass


def _resolve_logged_in_dept() -> str | None:
    session_row = _load_query_session()
    if session_row and str(session_row.get("dept") or "") in DEPARTMENTS_CONFIG:
        cid = str(session_row.get("cid") or "").strip() or ensure_browser_cid()
        dept = str(session_row.get("dept") or "").strip()
        st.session_state["browser_cid"] = cid
        st.session_state["active_dept_id"] = dept
        st.session_state["_auth_verified_ok"] = True
        st.session_state["_session_sid"] = str(session_row.get("sid") or "")
        return dept
    cid = ensure_browser_cid()
    session_dept = str(st.session_state.get("active_dept_id") or "").strip()
    if session_dept in DEPARTMENTS_CONFIG and st.session_state.get("_auth_verified_ok"):
        return session_dept
    token = _query_param("auth")
    dept = verify_auth_token(token, cid)
    if dept:
        st.session_state["active_dept_id"] = dept
        st.session_state["_auth_verified_ok"] = True
        return dept
    return None


def notify_estidlal_ready() -> None:
    """إشارة جاهزية خفيفة إلى النافذة العليا بعد اكتمال واجهة التطبيق الفعلية."""
    components.html(
        """
<script>
(function () {
  function sendReady() {
    var payload = { type: "ESTIDLAL_READY", source: "estidlal" };
    try { window.top.postMessage("ESTIDLAL_READY", "*"); } catch (e1) {}
    try { window.top.postMessage(payload, "*"); } catch (e2) {}
    try { window.parent.postMessage("ESTIDLAL_READY", "*"); } catch (e3) {}
    try { window.parent.postMessage(payload, "*"); } catch (e4) {}
    try { window.top.postMessage("BAYYINAH_READY", "*"); } catch (e5) {}
    try { window.parent.postMessage("BAYYINAH_READY", "*"); } catch (e6) {}
  }
  function uiReady() {
    try {
      var doc = window.parent && window.parent.document ? window.parent.document : document;
      return !!doc.querySelector('[data-testid="stAppViewContainer"]');
    } catch (err) {
      return true;
    }
  }
  var tries = 0;
  var timer = setInterval(function () {
    tries += 1;
    if (uiReady() || tries > 40) {
      clearInterval(timer);
      sendReady();
    }
  }, 120);
  sendReady();
})();
</script>
        """,
        height=0,
        width=0,
    )


def _render_department_login_gate() -> None:
    traffic_logo = _APP_DIR / "traffic_logo.png"
    st.markdown(
        """
        <style id="estidlal-login-gate">
        @import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;700;800;900&display=swap');
        /* بوابة الدخول فقط: إخفاء القائمة أثناء شاشة PIN */
        [data-testid="stSidebar"] { display: none !important; }
        html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"],
        [data-testid="stMain"] .block-container {
            direction: rtl !important;
            text-align: right !important;
            font-family: 'Tajawal', 'Segoe UI', sans-serif !important;
        }
        [data-testid="stMain"] .block-container {
            max-width: 520px !important;
            width: 100% !important;
            margin-left: auto !important;
            margin-right: auto !important;
            padding-top: 1.15rem !important;
            padding-left: 0.9rem !important;
            padding-right: 0.9rem !important;
            padding-bottom: 2rem !important;
        }
        .estidlal-login-lead {
            color: #000000 !important;
            -webkit-text-fill-color: #000000 !important;
            margin: 12px 0 10px !important;
            font-size: 0.98rem !important;
            font-weight: 700 !important;
            line-height: 1.55 !important;
            text-align: right !important;
        }
        [data-testid="stForm"] {
            background: #FFFFFF !important;
            border: 1px solid #64748B !important;
            border-radius: 16px !important;
            padding: 14px 14px 16px !important;
        }
        [data-testid="stTextInput"] input {
            direction: rtl !important;
            text-align: right !important;
        }
        [data-testid="stWidgetLabel"],
        [data-testid="stWidgetLabel"] p,
        [data-testid="stAlert"],
        [data-testid="stAlert"] *,
        [data-testid="stNotification"],
        [data-testid="stNotification"] * {
            direction: rtl !important;
            text-align: right !important;
        }
        [data-testid="stHeaderActionElements"],
        h1 a, h2 a, [data-testid="stHeading"] a {
            display: none !important;
        }
        @media screen and (max-width: 768px) {
            [data-testid="stMain"] .block-container {
                padding-top: 0.7rem !important;
                padding-left: 0.7rem !important;
                padding-right: 0.7rem !important;
            }
            .estidlal-login-lead { font-size: 0.92rem !important; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(BRAND_CSS, unsafe_allow_html=True)
    if _ESTIDLAL_BRAND.get("data_uri"):
        st.markdown(hero_html(str(_ESTIDLAL_BRAND.get("data_uri") or "")), unsafe_allow_html=True)
    elif traffic_logo.is_file():
        try:
            st.image(str(traffic_logo), width=120)
        except OSError:
            pass
    st.markdown(
        '<p class="estidlal-login-lead">بوابة الدخول الرسمية — أدخل رمز القسم المعتمد</p>',
        unsafe_allow_html=True,
    )
    with st.form("dept_pin_login_form", clear_on_submit=False):
        pin_value = st.text_input(
            "رمز الدخول الخاص بالقسم (PIN)",
            type="password",
        )
        submitted = st.form_submit_button("دخول", use_container_width=True)
    if submitted:
        _pin_digits_map = str.maketrans(
            "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
            "01234567890123456789",
        )
        entered = str(pin_value or "").strip().translate(_pin_digits_map)
        entered = entered.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
        matched = None
        for dept_id, cfg in DEPARTMENTS_CONFIG.items():
            expected_pin = str(cfg.get("pin") or "")
            if len(entered) == len(expected_pin) and hmac.compare_digest(expected_pin, entered):
                matched = dept_id
                break
        if matched:
            cid = ensure_browser_cid()
            from database import create_active_session
            sid = create_active_session(matched, cid)
            st.session_state["active_dept_id"] = matched
            st.session_state["browser_cid"] = cid
            st.session_state["_auth_verified_ok"] = True
            st.session_state["_session_sid"] = sid
            _set_short_session_query(sid)
            configure_department_workspace(matched, cid)
            st.rerun()
        else:
            st.error("رمز الدخول غير صحيح. تحقق من PIN الخاص بقسمك.")


def logout_department_session() -> None:
    """تسجيل خروج آمن: حذف الجلسة القصيرة ومسح الرابط وتفريغ الحالة."""
    sid = str(st.session_state.get("_session_sid") or _query_param("s") or "").strip()
    if sid:
        try:
            from database import delete_active_session
            delete_active_session(sid)
        except Exception:
            pass
    try:
        st.query_params.clear()
    except Exception:
        pass
    for key in list(st.session_state.keys()):
        try:
            del st.session_state[key]
        except Exception:
            st.session_state.pop(key, None)


def render_copy_app_link_button() -> None:
    if st.button("🔗 نسخ رابط التطبيق للمشاركة", key="_copy_app_link_btn", width="stretch"):
        st.session_state["_copy_app_link_pending"] = True
    if not st.session_state.pop("_copy_app_link_pending", False):
        return
    st.html(
        """
        <div id="estidlal-copy-link-msg" dir="rtl"
             style="margin:6px 0 10px;padding:8px 10px;border-radius:10px;
                    background:#1B3B5A;border:1px solid #64748B;color:#F8FAFC;
                    font-size:0.82rem;line-height:1.5;">
          جارٍ تجهيز الرابط النظيف...
        </div>
        <script>
        (function () {
          var url = window.parent.location.origin + window.parent.location.pathname;
          var box = document.getElementById("estidlal-copy-link-msg");
          function show(ok) {
            if (!box) return;
            box.textContent = ok
              ? ("تم النسخ. الرابط الجاهز للإرسال: " + url)
              : ("انسخ الرابط يدوياً: " + url);
          }
          function fallback() {
            try {
              var area = document.createElement("textarea");
              area.value = url;
              document.body.appendChild(area);
              area.select();
              var ok = document.execCommand("copy");
              document.body.removeChild(area);
              show(!!ok);
            } catch (err) {
              show(false);
            }
          }
          if (navigator.clipboard && navigator.clipboard.writeText) {
            navigator.clipboard.writeText(url).then(function () { show(true); }).catch(fallback);
          } else {
            fallback();
          }
        })();
        </script>
        """,
        unsafe_allow_javascript=True,
    )


def render_department_sidebar_badge() -> None:
    dept_id = str(st.session_state.get("active_dept_id") or "").strip()
    cfg = DEPARTMENTS_CONFIG.get(dept_id) or {}
    name = cfg.get("name") or dept_id or "—"
    st.markdown(
        f"""
        <div style="margin:4px 0 12px;padding:10px 12px;border-radius:12px;
        background:linear-gradient(135deg,rgba(14,116,144,0.35),rgba(8,47,73,0.55));
        border:1px solid rgba(56,189,248,0.4);color:#e0f2fe;font-weight:700;text-align:center;">
        🏛️ {html.escape(str(name))}
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("🚪 تسجيل الخروج / تبديل الجهة", key="_dept_logout_btn", use_container_width=True):
        logout_department_session()
        st.rerun()


sync_department_databases()
_active_login_dept = _resolve_logged_in_dept()
if not _active_login_dept:
    _render_department_login_gate()
    from estidlal_sections import inject_estidlal_theme
    inject_estidlal_theme()
    st.markdown(
        """
<style id="estidlal-login-fields-final">
[data-testid="stTextInput"] input,
[data-testid="stTextInput"] [data-baseweb="input"] {
    background: #FFFFFF !important;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    border: 1.5px solid #94A3B8 !important;
}
.stButton > button, .stButton > button * {
    background: #0F2537 !important;
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}
</style>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(_ESTIDLAL_BLACK_TEXT_CSS, unsafe_allow_html=True)
    st.markdown(
        """
<style id="estidlal-login-contrast-final">
html body [data-testid="stMarkdownContainer"] .estidlal-hero-title,
html body [data-testid="stMarkdownContainer"] .estidlal-hero-sub,
html body .estidlal-hero-title,
html body .estidlal-hero-sub {
    color: #F8FAFC !important;
    -webkit-text-fill-color: #F8FAFC !important;
}
html body [data-testid="stMarkdownContainer"] .estidlal-hero-sub,
html body .estidlal-hero-sub {
    color: #CBD5E1 !important;
    -webkit-text-fill-color: #CBD5E1 !important;
}
html body [data-testid="stMarkdownContainer"] .estidlal-hero,
html body [data-testid="stMarkdownContainer"] .estidlal-hero-text,
html body [data-testid="stMarkdownContainer"] .estidlal-hero-title,
html body [data-testid="stMarkdownContainer"] .estidlal-hero-sub {
    direction: rtl !important;
    text-align: right !important;
}
html body [data-testid="stMarkdownContainer"] .estidlal-login-lead,
html body .estidlal-login-lead {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
}
</style>
        """,
        unsafe_allow_html=True,
    )
    notify_estidlal_ready()
    st.stop()
configure_department_workspace(_active_login_dept, ensure_browser_cid())
# ثبّت معرّف الجلسة القصير في الرابط لدعم F5، وامسح auth/cid الطويلين
try:
    from database import create_active_session, get_active_session
    _cid_now = ensure_browser_cid()
    _sid_now = str(st.session_state.get("_session_sid") or _query_param("s") or "").strip()
    _sid_row = get_active_session(_sid_now) if _sid_now else None
    if (
        not _sid_row
        or str(_sid_row.get("dept") or "") != _active_login_dept
        or str(_sid_row.get("cid") or "") != _cid_now
    ):
        _sid_now = create_active_session(_active_login_dept, _cid_now)
    st.session_state["_session_sid"] = _sid_now
    _set_short_session_query(_sid_now)
except Exception:
    pass
# === MULTI_DEPT_AUTH_END ===

# === BAYYINAH_PERSIST_HOOK_START ===
import estidlal_persistence as _bayyinah_persist
_bayyinah_persist.set_active_dept(_active_login_dept)
_bayyinah_persist.activate(__file__)
try:
    hydrate_active_kroky()
except Exception:
    pass
# === BAYYINAH_PERSIST_HOOK_END ===

# === PERSISTENT_AUTOSAVE_START ===
# نسخة احتياطية خفيفة بجانب المسودة اليدوية — مسار معزول لكل قسم.
def _persist_file_path() -> str:
    dept = str(st.session_state.get("active_dept_id") or "ardah").strip() or "ardah"
    if dept == "ardah":
        return str(_APP_DIR / ".bayyinah_saved_state.json")
    return str(_tenant_root(dept) / ".bayyinah_saved_state.json")


_PERSIST_FILE = _persist_file_path()
_PERSIST_SKIP_KEYS = frozenset({
    "state_initialized",
    "_persist_restored_ok",
    "_last_persisted_stamp",
    "_save_success_banner",
    "_sidebar_save_ok",
    "confirm_clear",
    "mobile_gallery_uploader",
    "video_bulk_files",
})
_PERSIST_SKIP_PREFIXES = (
    "FormSubmitter:",
    "button",
    "_persist",
    "_top_cmd_",
    "_sidebar_save",
    "mobile_gallery_uploader_",
    "clip_file_",
    "camera_input_",
)

def _is_persist_file_camera_key(key: str) -> bool:
    ks = str(key or "")
    if ks in ("mobile_gallery_uploader", "video_bulk_files"):
        return True
    if ks.startswith("mobile_gallery_uploader_") or ks.startswith("clip_file_") or ks.startswith("camera_input_"):
        return True
    if ks.endswith("_uploader") or ks.endswith("_camera") or "camera_input" in ks:
        return True
    return False

_BAYYINAH_JSON_DATA_WHITELIST = frozenset({
    SAVED_ACC_NUMBER, SAVED_ACC_LOCATION, SAVED_ACC_CAUSE,
    "p1_acc_number", "p1_acc_location", "p1_acc_cause",
    "hijri_date", "p1_acc_date", "p1_acc_time", "hijri_manual_date",
    "p1_report_date", "p1_report_time", "p1_dispatch_time", "p1_file_open_date",
    "p1_response_minutes", "p1_vehicles_arrival", "p1_casualty_arrival",
    "p1_acc_type", "p1_acc_weather", "p1_acc_injuries", "p1_acc_deaths",
    "p1_inspection_notes", "p1_saher_status", "p1_saher_notes",
    "p1_scene_geometry", "p1_road_surface", "p1_vehicles_position",
    "p1_scene_clues", "p1_inspection_style",
    "p1_parties_records", "p1_vehicles_records", "parties", "vehicles",
    DELETED_VEHICLE_LABELS_KEY,
    "selected_articles", "accident_results", "technical_description",
    "legal_opinion", "p1_reasons", "p2_reasons", "liability_html",
    SAVED_OPINION_TEXT,
    "accident_nature", "rights_status", "gallery_photos", "accident_photos_data",
    "active_tab", "last_saved_time", "acc_loc_value",
    *TAB3_LOCKED_SAVED_KEYS,
    *TAB3_LOCKED_MANUAL_KEYS,
    *TAB3_LOCKED_REV_KEYS,
    *RESULTS_EXTRA_SAVED_KEYS,
    *PROCEDURES_PERSIST_KEYS,
})
EXPLICIT_DATA_KEYS = EXPLICIT_DATA_KEYS | frozenset(
    key for key in _BAYYINAH_JSON_DATA_WHITELIST
    if key and not _is_widget_control_key(key)
)

def _is_persist_ui_widget_key(key: str) -> bool:
    ks = str(key or "")
    if _is_widget_control_key(ks) or _is_picker_subkey(ks) or _is_persist_file_camera_key(ks):
        return True
    if ks in WIDGET_TO_SAVED_ACC or ks in ("p1_acc_type_choice", "p1_acc_weather_choice"):
        return True
    if ks in RESULTS_EXTRA_WIDGET_KEYS:
        return True
    # ودجات text_area المقفلة + أزرار الحفظ/الاستعادة — ليست بيانات
    if "_ta_" in ks or ks.startswith("restore_auto_"):
        return True
    if ks.startswith("procedures_save_") or ks.startswith("procedures_restore_"):
        return True
    kl = ks.lower()
    if ks.startswith("FormSubmitter:") or "download" in kl or "form_submit" in kl:
        return True
    if "_btn_" in kl or "button" in kl or ks.endswith("_editor") or "data_editor" in kl:
        return True
    if ks.endswith("_manual_in") or ks.endswith("_sel_month_ui") or ks.endswith("_sel_year_ui"):
        return True
    if "_lux_" in ks:
        return True
    return False

def _save_estidlal_state():
    """نسخة احتياطية JSON — whitelist بيانات فقط بلا مفاتيح ودجات."""
    data = {}
    # ادفع الودجات → saved_acc_* قبل الحفظ
    for widget_key, saved_key in WIDGET_TO_SAVED_ACC.items():
        if widget_key in st.session_state and not _is_blank_p1_value(st.session_state.get(widget_key)):
            st.session_state[saved_key] = st.session_state.get(widget_key)
    for ks in _BAYYINAH_JSON_DATA_WHITELIST:
        if ks not in st.session_state:
            continue
        if _is_persist_ui_widget_key(ks):
            continue
        v = st.session_state.get(ks)
        if hasattr(v, "to_dict"):
            try:
                data[ks] = {"__df_records__": v.to_dict("records")}
                continue
            except Exception:
                pass
        try:
            json.dumps(v, ensure_ascii=False, default=str)
            data[ks] = v
        except Exception:
            continue
    try:
        persist_path = _persist_file_path()
        Path(persist_path).parent.mkdir(parents=True, exist_ok=True)
        with open(persist_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=str)
        return True
    except Exception:
        return False

def _load_estidlal_state_once():
    """استعادة whitelist فقط — بلا حلقة تعيين على كل مفاتيح الجلسة."""
    if st.session_state.get("_persist_restored_ok"):
        return
    st.session_state["_persist_restored_ok"] = True
    persist_path = _persist_file_path()
    if not os.path.exists(persist_path):
        return
    # إن وُجدت مسودة يدوية فهي المصدر المعتمد عند init_and_load_state
    if os.path.exists(get_draft_file_path()):
        return
    try:
        with open(persist_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return
        data = _filter_loaded_mapping(data)
        for k, v in data.items():
            ks = str(k)
            if ks not in _BAYYINAH_JSON_DATA_WHITELIST:
                continue
            if _is_persist_ui_widget_key(ks) or ks in _PERSIST_SKIP_KEYS:
                # رحّل p1_acc_* → saved_acc_*
                if ks in WIDGET_TO_SAVED_ACC and not _is_blank_p1_value(v):
                    saved_key = WIDGET_TO_SAVED_ACC[ks]
                    if saved_key not in st.session_state or _is_blank_p1_value(st.session_state.get(saved_key)):
                        st.session_state[saved_key] = v
                continue
            if ks in st.session_state and not _is_blank_p1_value(st.session_state.get(ks)):
                continue
            if isinstance(v, dict) and "__df_records__" in v:
                try:
                    _assign_session_if_allowed(ks, pd.DataFrame(v["__df_records__"]))
                except Exception:
                    _assign_session_if_allowed(ks, v["__df_records__"])
            else:
                _assign_session_if_allowed(ks, v)
    except Exception:
        pass

def _clear_estidlal_saved_state():
    try:
        persist_path = _persist_file_path()
        if os.path.exists(persist_path):
            os.remove(persist_path)
    except Exception:
        pass
    dept = str(st.session_state.get("active_dept_id") or "ardah").strip() or "ardah"
    if dept == "ardah":
        for stale in ("bayyinah_saved_state.json",):
            try:
                p = os.path.join(os.path.dirname(os.path.abspath(__file__)), stale)
                if os.path.exists(p):
                    os.remove(p)
            except Exception:
                pass

_load_estidlal_state_once()
# === PERSISTENT_AUTOSAVE_END ===

st.markdown("""<style id="tags-contrast-only">
@media screen {
  /* شرائح MultiSelect: كحلي مطفي مريح للعين */
  html body div#root [data-testid="stAppViewContainer"] [data-testid="stMultiSelect"] span[data-baseweb="tag"],
  html body div#root [data-testid="stAppViewContainer"] span[data-baseweb="tag"],
  html body div#root [data-testid="stAppViewContainer"] [data-baseweb="tag"] {
    background: #ffffff !important;
    background-color: #ffffff !important;
    background-image: none !important;
    color: #000000 !important;
    border: 1px solid #94A3B8 !important;
    box-shadow: none !important;
    text-shadow: none !important;
    font-weight: 700 !important;
    height: auto !important;
    min-height: 28px !important;
    white-space: normal !important;
    line-height: 1.6 !important;
    max-width: 100% !important;
    border-radius: 8px !important;
    padding: 6px 12px !important;
    margin: 4px 0 !important;
  }
  html body div#root [data-testid="stAppViewContainer"] span[data-baseweb="tag"] *,
  html body div#root [data-testid="stAppViewContainer"] [data-baseweb="tag"] * {
    background: transparent !important;
    background-color: transparent !important;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    border: none !important;
    box-shadow: none !important;
    text-shadow: none !important;
    font-weight: 700 !important;
  }
  html body div#root [data-testid="stAppViewContainer"] span[data-baseweb="tag"] svg,
  html body div#root [data-testid="stAppViewContainer"] [data-baseweb="tag"] svg,
  html body div#root [data-testid="stAppViewContainer"] [data-baseweb="tag"] [role="presentation"] {
    color: #93c5fd !important;
    fill: #93c5fd !important;
  }
}
</style>""", unsafe_allow_html=True)

def render_device_bootstrap():
    """تهيئة مخفية (height=0): PWA + إخفاء شارات Streamlit Cloud الحمراء/حساب GitHub دون مساس بـ #root أو iframe التطبيق."""
    components.html(
        """
<script>
(function () {
  try {
    if (window.frameElement) {
      var wrap = window.frameElement.closest('[data-testid="stElementContainer"], .element-container');
      if (wrap) {
        wrap.style.cssText = "height:0!important;min-height:0!important;margin:0!important;padding:0!important;overflow:hidden!important;border:0!important;";
      }
      try {
        window.frameElement.style.cssText = "height:0!important;min-height:0!important;border:0!important;position:absolute!important;opacity:0!important;pointer-events:none!important;";
      } catch (eFrame) {}
    }
  } catch (eCollapse) {}

  function hideStreamlitCloudBadges(doc) {
    try {
      if (!doc || !doc.head) return;
      var STYLE_ID = "hide-st-cloud-badges";
      var cssText = [
        '[class*="viewerBadge"],',
        '[class*="_viewerBadge"],',
        '[class*="_link_gzau3"],',
        '[class*="profileContainer"],',
        '[class*="_profileContainer"],',
        '[class*="profilePreview"],',
        '[class*="_profilePreview"],',
        'a[href*="streamlit.io"],',
        'a[href*="share.streamlit.io/user"],',
        'img[src*="avatars.githubusercontent.com"],',
        '[data-testid="manage-app-button"],',
        '[data-testid="stToolbar"],',
        'footer',
        '{',
        '  display: none !important;',
        '  visibility: hidden !important;',
        '  opacity: 0 !important;',
        '  pointer-events: none !important;',
        '  width: 0 !important;',
        '  height: 0 !important;',
        '}'
      ].join("\\n");
      var styleEl = doc.getElementById(STYLE_ID);
      if (!styleEl) {
        styleEl = doc.createElement("style");
        styleEl.id = STYLE_ID;
        doc.head.appendChild(styleEl);
      }
      if (styleEl.textContent !== cssText) styleEl.textContent = cssText;
    } catch (errStyle) {}
  }

  try {
    var parentWin = null;
    var topWin = null;
    try { parentWin = window.parent; } catch (eP) { parentWin = null; }
    try { topWin = window.top; } catch (eT) { topWin = null; }
    if (parentWin && parentWin.document) hideStreamlitCloudBadges(parentWin.document);
    if (topWin && topWin.document && (!parentWin || topWin.document !== parentWin.document)) {
      hideStreamlitCloudBadges(topWin.document);
    }
  } catch (errDocs) {}

  // PWA manifest / service worker (آمن على localhost)
  try {
    var parentWin2 = window.parent;
    if (parentWin2 && parentWin2.document && parentWin2.document.head) {
      if (!parentWin2.document.querySelector('link[rel="manifest"][data-estidlal-manifest]')) {
        var link = parentWin2.document.createElement("link");
        link.rel = "manifest";
        link.href = new parentWin2.URL("app/static/manifest.json", parentWin2.location.href).href;
        link.setAttribute("data-estidlal-manifest", "1");
        parentWin2.document.head.appendChild(link);
      }
      if (!parentWin2.document.querySelector('link[rel="apple-touch-icon"][data-estidlal-apple]')) {
        var apple = parentWin2.document.createElement("link");
        apple.rel = "apple-touch-icon";
        apple.href = new parentWin2.URL("app/static/app_icon.png", parentWin2.location.href).href;
        apple.setAttribute("data-estidlal-apple", "1");
        parentWin2.document.head.appendChild(apple);
      }
      if ("serviceWorker" in parentWin2.navigator && !parentWin2.__estidlalSwRegistered) {
        parentWin2.__estidlalSwRegistered = true;
        parentWin2.navigator.serviceWorker
          .register(new parentWin2.URL("app/static/sw.js", parentWin2.location.href).href)
          .catch(function () {});
      }
      if (!parentWin2.__estidlalInstallBound) {
        parentWin2.__estidlalInstallBound = true;
        parentWin2.addEventListener("beforeinstallprompt", function (event) {
          event.preventDefault();
          parentWin2.deferredPrompt = event;
        });
      }
    }
  } catch (errPwa) {}
})();
</script>
        """,
        height=0,
        width=0,
    )


render_device_bootstrap()




def _estidlal_apk_download_url() -> str:
    return "https://github.com/fhadvpn-byte/estidlal-traffic/releases/latest/download/estidlal-release.apk"


def _windows_desktop_icon_b64() -> str:
    """أيقونة 64x64 خفيفة مضمّنة داخل مشغّل ويندوز دون تنزيل من Streamlit Cloud."""
    source = _APP_DIR / "static" / "icon.ico"
    if not source.is_file():
        source = _APP_DIR / "static" / "icon-192.png"
    with Image.open(source) as image:
        frame = image.convert("RGBA").resize((64, 64), Image.Resampling.LANCZOS)
        buffer = io.BytesIO()
        frame.save(buffer, format="ICO", sizes=[(64, 64)])
    return base64.b64encode(buffer.getvalue()).decode("ascii")


def _windows_desktop_bat_bytes() -> bytes:
    """ملف Windows ASCII ينشئ اختصار منظومة استدلال ويفتح الرابط الرئيسي كنافذة مستقلة."""
    icon_b64 = _windows_desktop_icon_b64()
    chunks = [icon_b64[index:index + 900] for index in range(0, len(icon_b64), 900)]
    write_lines = []
    for index, chunk in enumerate(chunks):
        redirect = ">" if index == 0 else ">>"
        write_lines.append(f'{redirect}"%INSTALL_DIR%\\estidlal.b64" echo {chunk}')
    writes = "\r\n".join(write_lines)
    bat = (
        "@echo off\r\n"
        "setlocal EnableExtensions\r\n"
        f'set "APP_URL={_ESTIDLAL_APP_URL}"\r\n'
        'set "INSTALL_DIR=%LOCALAPPDATA%\\Estidlal"\r\n'
        'if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"\r\n'
        f"{writes}\r\n"
        "powershell -NoProfile -ExecutionPolicy Bypass -Command "
        "\"$dir=Join-Path $env:LOCALAPPDATA 'Estidlal'; "
        "$icon=Join-Path $dir 'estidlal.ico'; "
        "$b64File=Join-Path $dir 'estidlal.b64'; "
        "$b64=((Get-Content $b64File) -join '').Trim(); "
        "[IO.File]::WriteAllBytes($icon,[Convert]::FromBase64String($b64)); "
        "Remove-Item -Force $b64File -ErrorAction SilentlyContinue; "
        "$name=-join ([char[]](0x0627,0x0633,0x062A,0x062F,0x0644,0x0627,0x0644)); "
        "$browser=$null; "
        "$candidates=@("
        "(Join-Path $env:ProgramFiles 'Microsoft\\Edge\\Application\\msedge.exe'), "
        "(Join-Path ${env:ProgramFiles(x86)} 'Microsoft\\Edge\\Application\\msedge.exe'), "
        "(Join-Path $env:ProgramFiles 'Google\\Chrome\\Application\\chrome.exe'), "
        "(Join-Path ${env:ProgramFiles(x86)} 'Google\\Chrome\\Application\\chrome.exe'), "
        "(Join-Path $env:LOCALAPPDATA 'Google\\Chrome\\Application\\chrome.exe')"
        "); "
        "foreach($c in $candidates){ if($c -and (Test-Path $c)){ $browser=$c; break } }; "
        "if(-not $browser){ exit 1 }; "
        "$desktop=[Environment]::GetFolderPath('Desktop'); "
        "$start=Join-Path $env:APPDATA 'Microsoft\\Windows\\Start Menu\\Programs'; "
        "$shell=New-Object -ComObject WScript.Shell; "
        "foreach($folder in @($desktop,$start)){ "
        "$lnk=Join-Path $folder ($name + '.lnk'); "
        "$s=$shell.CreateShortcut($lnk); "
        "$s.TargetPath=$browser; "
        "$s.Arguments='--app=' + $env:APP_URL; "
        "$s.WorkingDirectory=$dir; "
        "$s.WindowStyle=1; "
        "$s.Description=$name; "
        "if(Test-Path $icon){ $s.IconLocation=$icon + ',0' }; "
        "$s.Save() "
        "}; "
        "Start-Process -FilePath $browser -ArgumentList @('--app=' + $env:APP_URL)\"\r\n"
        "echo Estidlal shortcut created.\r\n"
        "endlocal\r\n"
    )
    data = bat.encode("ascii")
    if data.startswith(b"\xef\xbb\xbf"):
        raise RuntimeError("desktop launcher must not include a UTF-8 BOM")
    return data


def render_estidlal_install_sidebar() -> None:
    apk_url = _estidlal_apk_download_url()
    with st.container(key="glow-install-bayyinah"):
        st.subheader("تثبيت تطبيق استدلال (أندرويد + كمبيوتر)")
        st.link_button(
            "حزمة أندرويد (Android APK)",
            apk_url,
            width="stretch",
        )
        st.download_button(
            "تثبيت نسخة الكمبيوتر (Windows)",
            data=_windows_desktop_bat_bytes(),
            file_name="Estidlal-Desktop.bat",
            mime="application/x-bat",
            use_container_width=True,
            key="_download_bayyinah_desktop_bat",
        )


# قائمة جانبية يمنى ثابتة (مفتوحة دائماً في DOM) + زر طي مخصص عبر body.bayanah-sb-closed
st.markdown("""
<style id="estidlal-rtl-sidebar-unified">
/* إخفاء شريط أدوات ستريملت العلوي ومقبض التحجيم المسبب للخط العمودي */
[data-testid="stToolbar"],
[data-testid="stDecoration"],
#MainMenu,
[data-testid="stSidebarResizeHandle"],
section[data-testid="stSidebar"] div[style*="col-resize"],
[data-testid="stSidebarCollapseButton"] {
  display: none !important;
}
/* إبقاء زر التوسيع الداخلي لستريملت موجوداً في الـ DOM للنقر البرمجي التلقائي دون تشويه الشاشة */
header[data-testid="stHeader"] {
  background: transparent !important;
  height: 0 !important;
  min-height: 0 !important;
  overflow: visible !important;
}
[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"] {
  opacity: 0 !important;
  pointer-events: none !important;
  position: fixed !important;
  top: -200px !important;
}
/* تثبيت القائمة الجانبية دائماً في أقصى اليمين كدرج سلس لا يختفي محتواه أبداً */
section[data-testid="stSidebar"] {
  display: block !important;
  visibility: visible !important;
  opacity: 1 !important;
  position: fixed !important;
  top: 0 !important;
  right: 0 !important;
  left: auto !important;
  width: 310px !important;
  min-width: 310px !important;
  max-width: 85vw !important;
  height: 100vh !important;
  height: 100dvh !important;
  margin: 0 !important;
  padding-top: 48px !important;
  transform: translateX(0%) !important;
  transition: transform 0.25s ease-in-out !important;
  z-index: 999990 !important;
  overflow-y: auto !important;
  overflow-x: hidden !important;
  border-left: 1px solid rgba(56, 189, 248, 0.4) !important;
  box-shadow: -6px 0 24px rgba(0, 0, 0, 0.45) !important;
  background: #0a192f !important;
}
/* عند إخفاء القائمة بزرنا المخصص تنزلق لخارج يمين الشاشة 100% بدون أي خط أو شريط تمرير */
body.bayanah-sb-closed section[data-testid="stSidebar"] {
  transform: translateX(105%) !important;
  box-shadow: none !important;
  pointer-events: none !important;
}
/* موازنة عرض الصفحة الرئيسية على الكمبيوتر بحيث تظهر القائمة اليمنى بجانبها دون قص أو تغطية */
[data-testid="stAppViewContainer"],
[data-testid="stMain"] {
  margin: 0 !important;
  width: 100% !important;
  max-width: 100% !important;
}
@media (min-width: 992px) {
  body:not(.bayanah-sb-closed) [data-testid="stMain"] .block-container {
    padding-right: 330px !important;
    transition: padding-right 0.25s ease-in-out !important;
  }
}
</style>
""", unsafe_allow_html=True)

# زر قائمة خفيف لمرة واحدة — بدون MutationObserver / setInterval
st.components.v1.html("""
<script>
(function() {
  try {
    var doc = window.parent.document;
    setTimeout(function() {
      try {
        var sb = doc.querySelector('section[data-testid="stSidebar"]');
        if (sb && sb.getAttribute('aria-expanded') === 'false') {
          var expBtn = doc.querySelector('[data-testid="stExpandSidebarButton"], [data-testid="stSidebarCollapsedControl"] button, [data-testid="collapsedControl"] button');
          if (expBtn) expBtn.click();
        }
      } catch(e) {}
    }, 400);
    if (!doc.getElementById('bayanah-right-menu-toggle')) {
      if (window.parent.innerWidth < 992) {
        doc.body.classList.add('bayanah-sb-closed');
      }
      var btn = doc.createElement('button');
      btn.id = 'bayanah-right-menu-toggle';
      btn.type = 'button';
      function updateLabel() {
        var closed = doc.body.classList.contains('bayanah-sb-closed');
        btn.innerHTML = closed ? '☰ بيانات القسم' : '✕ إخفاء القائمة';
      }
      function placeMenuButton() {
        var mobile = window.parent.innerWidth <= 768;
        if (mobile) {
          btn.style.cssText = 'position:relative;top:auto;right:auto;z-index:20;display:flex;align-items:center;justify-content:center;margin:8px 10px 10px auto;padding:7px 14px;border-radius:10px;font-family:Tajawal,Arial,sans-serif;font-weight:700;font-size:13px;cursor:pointer;background:#1E3A5F;color:#FFFFFF;border:1px solid rgba(255,255,255,0.35);box-shadow:0 4px 12px rgba(0,0,0,0.35);max-width:calc(100vw - 20px);width:max-content;';
          var host = doc.querySelector('[data-testid="stMain"] .block-container') || doc.querySelector('[data-testid="stMain"]') || doc.body;
          if (btn.parentElement !== host) host.insertBefore(btn, host.firstChild);
        } else {
          btn.style.cssText = 'position:fixed;top:8px;right:10px;z-index:9999999;padding:7px 14px;border-radius:10px;font-family:Tajawal,Arial,sans-serif;font-weight:700;font-size:13px;cursor:pointer;background:#1E3A5F;color:#FFFFFF;border:1px solid rgba(255,255,255,0.35);box-shadow:0 4px 12px rgba(0,0,0,0.35);max-width:calc(100vw - 20px);';
          if (btn.parentElement !== doc.body) doc.body.appendChild(btn);
        }
      }
      placeMenuButton();
      window.parent.addEventListener('resize', placeMenuButton);
      updateLabel();
      btn.onclick = function() {
        doc.body.classList.toggle('bayanah-sb-closed');
        updateLabel();
        var sb = doc.querySelector('section[data-testid="stSidebar"]');
        if (!doc.body.classList.contains('bayanah-sb-closed') && sb && sb.getAttribute('aria-expanded') === 'false') {
          var expBtn = doc.querySelector('[data-testid="stExpandSidebarButton"], [data-testid="stSidebarCollapsedControl"] button, [data-testid="collapsedControl"] button');
          if (expBtn) expBtn.click();
        }
      };
      if (!btn.parentElement) doc.body.appendChild(btn);
    }
    function collapseHiddenFrames() {
      doc.querySelectorAll('iframe[title="st.iframe"]').forEach(function(frame) {
        var rect = frame.getBoundingClientRect();
        if (rect.height > 4 && frame.offsetHeight > 4) return;
        frame.style.setProperty('display', 'none', 'important');
        frame.style.setProperty('border', '0', 'important');
        frame.style.setProperty('height', '0', 'important');
        var box = frame.closest('[data-testid="stElementContainer"]') || frame.parentElement;
        if (box) {
          box.style.setProperty('display', 'none', 'important');
          box.style.setProperty('height', '0', 'important');
          box.style.setProperty('margin', '0', 'important');
          box.style.setProperty('padding', '0', 'important');
          box.style.setProperty('min-height', '0', 'important');
        }
      });
      doc.querySelectorAll('[data-testid="stMain"] [data-testid="stElementContainer"]').forEach(function(box) {
        if ((box.innerText || '').trim()) return;
        if (box.querySelector('input, textarea, button, img, canvas, iframe')) return;
        var rect = box.getBoundingClientRect();
        if (rect.height > 2) return;
        box.style.setProperty('display', 'none', 'important');
        box.style.setProperty('height', '0', 'important');
        box.style.setProperty('margin', '0', 'important');
        box.style.setProperty('padding', '0', 'important');
        box.style.setProperty('min-height', '0', 'important');
      });
    }
    collapseHiddenFrames();
    setTimeout(collapseHiddenFrames, 400);
    setTimeout(collapseHiddenFrames, 1200);
    var host = window.parent || window;
    if (!host.__estidlalFrameObserver) {
      host.__estidlalFrameObserver = new MutationObserver(function() { collapseHiddenFrames(); });
      host.__estidlalFrameObserver.observe(doc.body, {childList: true, subtree: true});
    }
  } catch (err) {}
})();
</script>
""", height=0)


# تنسيق واجهة استدلال: كحلي ملكي ونص أسود وحقول بيضاء
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;700;800;900&display=swap');
    html, body, [class*="css"] {
        font-family: 'Tajawal', 'Segoe UI Emoji', 'Segoe UI Symbol', sans-serif;
        direction: rtl;
        text-align: right;
    }
    .stApp,
    [data-testid="stAppViewContainer"] {
        background: #0a192f !important;
        color: #e2eafc;
    }
    [data-testid="stLogo"],
    [data-testid="stLogoSpacer"] {
        display: none !important;
        height: 0 !important;
        min-height: 0 !important;
        margin: 0 !important;
        padding: 0 !important;
    }
    .main .block-container {
        max-width: 100% !important;
        width: 100% !important;
    }
    h1, h2, h3,
    [data-testid="stHeading"],
    [data-testid="stHeading"] h1,
    [data-testid="stHeading"] h2,
    [data-testid="stHeading"] h3,
    [data-testid="stHeading"] span,
    [data-testid="stWidgetLabel"] p,
    [data-testid="stCaptionContainer"] p {
        color: #e2eafc !important;
        font-family: 'Tajawal', sans-serif;
    }
    .glow-container,
    [class*="st-key-glow"] {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(0, 242, 254, 0.45);
        border-radius: 16px;
        padding: 16px 18px;
        margin-bottom: 14px;
        box-shadow: 0 0 18px rgba(0, 242, 254, 0.28), inset 0 0 12px rgba(79, 172, 254, 0.08);
    }
    [data-testid="stVerticalBlockBorderWrapper"],
    [data-testid="stExpander"],
    [data-testid="stDataFrame"],
    [data-testid="stDataEditor"],
    [data-testid="stFileUploader"] section,
    [data-testid="stAlert"],
    iframe[title="st.iframe"] {
        border-radius: 14px !important;
        box-shadow: 0 0 16px rgba(0, 242, 254, 0.22) !important;
    }
    [data-testid="stTextInput"] [data-baseweb="input"],
    [data-testid="stNumberInput"] [data-baseweb="input"],
    [data-testid="stDateInput"] [data-baseweb="input"],
    [data-testid="stTimeInput"] [data-baseweb="input"],
    [data-testid="stTextArea"] [data-baseweb="textarea"],
    [data-testid="stTextArea"] [data-baseweb="base-input"],
    [data-testid="stSelectbox"] [data-baseweb="select"] > div,
    [data-testid="stDateInput"] [data-baseweb="select"] > div,
    [data-testid="stTimeInput"] [data-baseweb="select"] > div,
    [data-testid="stTextInputRootElement"],
    [data-testid="stTextAreaRootElement"],
    [data-testid="stNumberInputContainer"],
    [data-testid="stSelectbox"] .react-aria-ComboBox > div,
    [data-testid="stSelectboxVirtualDropdown"] {
        background: #ffffff !important;
        color: #000000 !important;
        border: 1px solid #94A3B8 !important;
        border-radius: 10px !important;
        box-shadow: none !important;
    }
    [data-testid="stMultiSelect"] [data-baseweb="select"] > div,
    [data-testid="stMultiSelect"] .react-aria-ComboBox > div,
    [data-testid="stMultiSelectVirtualDropdown"] {
        background: #ffffff !important;
        background-color: #ffffff !important;
        background-image: none !important;
        color: #000000 !important;
        border: 1px solid #94A3B8 !important;
        border-radius: 10px !important;
        box-shadow: none !important;
    }
    [data-testid="stRadioOption"] {
        background: #ffffff !important;
        border: 1px solid #94A3B8 !important;
        border-radius: 10px !important;
        padding: 6px 12px !important;
        color: #000000 !important;
    }
    [data-testid="stTextInput"] input,
    [data-testid="stTextArea"] textarea,
    [data-testid="stNumberInput"] input,
    [data-testid="stDateInput"] input,
    [data-testid="stTimeInput"] input,
    [data-testid="stSelectbox"] input,
    [data-testid="stMultiSelect"] input {
        background: transparent !important;
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        caret-color: #000000 !important;
        border: 0 !important;
        box-shadow: none !important;
    }
    [data-testid="stTextInput"] input::placeholder,
    [data-testid="stTextArea"] textarea::placeholder,
    [data-testid="stNumberInput"] input::placeholder,
    [data-testid="stSelectbox"] input::placeholder,
    [data-testid="stMultiSelect"] input::placeholder {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        opacity: 1 !important;
    }
    [data-testid="stTextInput"] input:-webkit-autofill,
    [data-testid="stTextArea"] textarea:-webkit-autofill,
    [data-testid="stNumberInput"] input:-webkit-autofill {
        -webkit-box-shadow: 0 0 0 1000px #ffffff inset !important;
        -webkit-text-fill-color: #000000 !important;
    }
    [data-testid="stTextInput"] [data-baseweb="input"]:focus-within,
    [data-testid="stNumberInput"] [data-baseweb="input"]:focus-within,
    [data-testid="stDateInput"] [data-baseweb="input"]:focus-within,
    [data-testid="stTextArea"] [data-baseweb="textarea"]:focus-within,
    [data-testid="stSelectbox"] [data-baseweb="select"] > div:focus-within {
        border-color: #00f2fe !important;
        box-shadow: 0 0 18px rgba(0, 242, 254, 0.62) !important;
    }
    [data-testid="stMultiSelect"] [data-baseweb="select"] > div:focus-within {
        border-color: #3b82f6 !important;
        box-shadow: none !important;
    }
    [data-testid="stSelectbox"] [data-baseweb="select"] span,
    [data-testid="stSelectbox"] [data-baseweb="select"] div {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
    }
    [data-testid="stMultiSelect"] [data-baseweb="select"] span,
    [data-testid="stMultiSelect"] [data-baseweb="select"] div {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
    }
    [data-testid="stMultiSelect"] [data-baseweb="tag"],
    [data-testid="stMultiSelect"] span[data-baseweb="tag"],
    span[data-baseweb="tag"],
    [data-baseweb="tag"] {
        background: #ffffff !important;
        background-color: #ffffff !important;
        background-image: none !important;
        color: #000000 !important;
        border: 1px solid #94A3B8 !important;
        box-shadow: none !important;
        text-shadow: none !important;
        font-weight: 700 !important;
        height: auto !important;
        min-height: 28px !important;
        white-space: normal !important;
        line-height: 1.6 !important;
        max-width: 100% !important;
        border-radius: 8px !important;
        padding: 6px 12px !important;
        margin: 4px 0 !important;
    }
    [data-testid="stMultiSelect"] [data-baseweb="tag"] span,
    [data-testid="stMultiSelect"] span[data-baseweb="tag"] span,
    span[data-baseweb="tag"] span,
    [data-baseweb="tag"] span {
        background: transparent !important;
        background-color: transparent !important;
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        border: none !important;
        box-shadow: none !important;
        text-shadow: none !important;
        font-weight: 700 !important;
        font-size: 14.5px !important;
        white-space: normal !important;
        line-height: 1.6 !important;
    }
    [data-testid="stMultiSelect"] [data-baseweb="tag"] svg,
    [data-testid="stMultiSelect"] span[data-baseweb="tag"] svg,
    span[data-baseweb="tag"] svg,
    [data-baseweb="tag"] svg,
    [data-baseweb="tag"] [role="presentation"] {
        background: transparent !important;
        background-color: transparent !important;
        color: #93c5fd !important;
        fill: #93c5fd !important;
        border: none !important;
        box-shadow: none !important;
    }
    [data-testid="stMultiSelect"] [data-baseweb="tag"]:hover svg,
    [data-baseweb="tag"]:hover svg,
    [data-baseweb="tag"] svg:hover,
    [data-baseweb="tag"] [role="presentation"]:hover {
        color: #f87171 !important;
        fill: #f87171 !important;
    }
    [data-testid="stSelectbox"] svg,
    [data-testid="stDateInput"] svg {
        fill: #0F2537 !important;
    }
    [data-testid="stNumberInput"] svg,
    [data-testid="stNumberInput"] button svg {
        fill: #FFFFFF !important;
        color: #FFFFFF !important;
    }
    [data-testid="stMultiSelect"] svg {
        fill: #0F2537 !important;
    }
    [data-testid="stNumberInput"] button {
        background: #0F2537 !important;
        color: #FFFFFF !important;
        border: 1px solid #64748B !important;
    }
    [data-baseweb="popover"],
    [data-baseweb="menu"],
    [data-baseweb="calendar"],
    [data-baseweb="datepicker"],
    ul[role="listbox"],
    [data-baseweb="popover"] ul {
        background: #ffffff !important;
        color: #000000 !important;
        border: 1px solid #94A3B8 !important;
        border-radius: 10px !important;
        box-shadow: none !important;
    }
    [data-baseweb="popover"] li,
    [role="option"],
    li[role="option"] {
        background: #ffffff !important;
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
    }
    [data-baseweb="popover"] li *,
    [role="option"] *,
    li[role="option"] * {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
    }
    [data-baseweb="popover"] li:hover,
    [role="option"]:hover,
    [role="option"][aria-selected="true"],
    li[role="option"]:hover,
    li[role="option"][aria-selected="true"] {
        background: #E2E8F0 !important;
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
    }
    [data-baseweb="popover"] li:hover *,
    [role="option"]:hover *,
    [role="option"][aria-selected="true"] *,
    li[role="option"]:hover *,
    li[role="option"][aria-selected="true"] * {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
    }
    [data-testid="stRadioOption"],
    [data-testid="stRadio"] [role="radiogroup"] label,
    [data-testid="stCheckbox"] label {
        background: #ffffff !important;
        border: 1px solid #94A3B8 !important;
        border-radius: 10px !important;
        padding: 6px 12px !important;
        color: #000000 !important;
    }
    [data-testid="stRadio"] [role="radiogroup"] label *,
    [data-testid="stCheckbox"] label * {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
    }
    /* الخيار النشط في الراديو/الاختيار */
    [data-testid="stRadioOption"]:has(input:checked),
    [data-testid="stRadio"] label:has(input:checked),
    [data-testid="stCheckbox"] label:has(input:checked),
    [data-testid="stRadio"] [aria-checked="true"],
    [data-testid="stCheckbox"] [aria-checked="true"] {
        background: #0F2537 !important;
        border: 2px solid #64748B !important;
        color: #ffffff !important;
        font-weight: 800 !important;
    }
    [data-testid="stRadio"] label:has(input:checked) *,
    [data-testid="stCheckbox"] label:has(input:checked) *,
    [data-testid="stRadioOption"]:has(input:checked) * {
        color: #ffffff !important;
        -webkit-text-fill-color: #ffffff !important;
        font-weight: 800 !important;
    }
    .st-key-est_show_investigator [data-testid="stCheckbox"] label,
    .st-key-est_show_unit_head [data-testid="stCheckbox"] label,
    .st-key-est_show_director [data-testid="stCheckbox"] label,
    .st-key-est_show_investigator [data-testid="stCheckbox"] label:has(input:checked),
    .st-key-est_show_unit_head [data-testid="stCheckbox"] label:has(input:checked),
    .st-key-est_show_director [data-testid="stCheckbox"] label:has(input:checked) {
        background: #FFFFFF !important;
        background-color: #FFFFFF !important;
        border: 1.5px solid #0F2537 !important;
        color: #000000 !important;
    }
    .st-key-est_show_investigator [data-testid="stCheckbox"] label *,
    .st-key-est_show_unit_head [data-testid="stCheckbox"] label *,
    .st-key-est_show_director [data-testid="stCheckbox"] label *,
    .st-key-est_show_investigator [data-testid="stCheckbox"] label:has(input:checked) *,
    .st-key-est_show_unit_head [data-testid="stCheckbox"] label:has(input:checked) *,
    .st-key-est_show_director [data-testid="stCheckbox"] label:has(input:checked) *,
    .st-key-est_show_investigator [data-testid="stCheckbox"] [aria-checked="true"],
    .st-key-est_show_unit_head [data-testid="stCheckbox"] [aria-checked="true"],
    .st-key-est_show_director [data-testid="stCheckbox"] [aria-checked="true"],
    .st-key-est_show_investigator [data-testid="stCheckbox"] [aria-checked="true"] *,
    .st-key-est_show_unit_head [data-testid="stCheckbox"] [aria-checked="true"] *,
    .st-key-est_show_director [data-testid="stCheckbox"] [aria-checked="true"] * {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        font-weight: 700 !important;
    }
    .st-key-est_show_investigator [data-testid="stCheckbox"] [aria-checked="true"],
    .st-key-est_show_unit_head [data-testid="stCheckbox"] [aria-checked="true"],
    .st-key-est_show_director [data-testid="stCheckbox"] [aria-checked="true"] {
        background: #FFFFFF !important;
        background-color: #FFFFFF !important;
        border: 1.5px solid #0F2537 !important;
    }
    [data-testid="stFileUploaderDropzone"] {
        background: #ffffff !important;
        border: 1.5px dashed #94A3B8 !important;
        border-radius: 12px !important;
        padding: 14px 18px !important;
    }
    [data-testid="stFileUploaderDropzone"] span,
    [data-testid="stFileUploaderDropzone"] small,
    [data-testid="stFileUploaderDropzone"] div {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
    }
    [data-testid="stFileUploaderDropzone"] button {
        background: #0F2537 !important;
        color: #ffffff !important;
        -webkit-text-fill-color: #ffffff !important;
        font-weight: 800 !important;
        border: 1.5px solid #64748B !important;
        text-shadow: 0 1px 2px rgba(0,0,0,0.45) !important;
    }
    [data-testid="stSlider"] [role="slider"] {
        background: #0F2537 !important;
        box-shadow: 0 0 10px rgba(0, 242, 254, 0.8) !important;
    }
    .stTabs [data-baseweb="tab-list"],
    .stTabs [role="tablist"] {
        gap: 8px;
        background: transparent;
        flex-wrap: wrap !important;
        overflow: visible !important;
    }
    .stTabs [data-baseweb="tab"],
    .stTabs [data-testid="stTab"] {
        background: #ffffff !important;
        color: #000000 !important;
        border-radius: 10px !important;
        padding: 10px 16px;
        font-weight: 500 !important;
        border: 1px solid #94A3B8 !important;
        box-shadow: none;
    }
    .stTabs [data-testid="stTab"]:hover {
        background: #E2E8F0 !important;
        color: #000000 !important;
        box-shadow: none;
    }
    .stTabs [data-testid="stTab"]:hover {
        
    }
    .stTabs [aria-selected="true"],
    .stTabs [data-testid="stTab"][aria-selected="true"] {
        background: #0F2537 !important;
        color: #ffffff !important;
        font-weight: 800 !important;
        border: 2px solid #64748B !important;
        box-shadow: none;
    }
    .stTabs [aria-selected="true"] p,
    .stTabs [aria-selected="true"] span,
    .stTabs [aria-selected="true"] div {
        color: #ffffff !important;
        -webkit-text-fill-color: #ffffff !important;
        font-weight: 800 !important;
    }
    .stTabs [data-testid="stTab"]:not([aria-selected="true"]):hover p,
    .stTabs [data-testid="stTab"]:not([aria-selected="true"]):hover span {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        font-weight: 700 !important;
    }
    .stTabs [data-testid="stTab"]:not([aria-selected="true"]) p,
    .stTabs [data-testid="stTab"]:not([aria-selected="true"]) span,
    .stTabs [data-testid="stTab"]:not([aria-selected="true"]) div {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        font-weight: 500 !important;
    }
    .stTabs [data-baseweb="tab-highlight"] { background-color: #0F2537 !important; }
    .stTabs [data-baseweb="tab-border"] { background-color: #94A3B8 !important; }
    /* أزرار رئيسية: كحلي ملكي ونص أبيض */
    div.stButton > button[kind="primary"],
    div.stDownloadButton > button[kind="primary"],
    [data-testid="stBaseButton-primary"],
    [data-testid="stBaseButton-primaryFormSubmit"],
    button[kind="primary"],
    button[data-testid="stBaseButton-primary"] {
        background: #0F2537 !important;
        color: #ffffff !important;
        -webkit-text-fill-color: #ffffff !important;
        border: 1.5px solid #64748B !important;
        border-radius: 10px !important;
        font-weight: 800 !important;
        font-size: 15px !important;
        font-family: 'Tajawal', 'Segoe UI Emoji', 'Segoe UI Symbol', sans-serif !important;
        text-shadow: 0 1px 2px rgba(0,0,0,0.45) !important;
        box-shadow: 0 4px 14px rgba(15, 118, 110, 0.35);
        transition: transform 0.2s ease, box-shadow 0.2s ease, filter 0.2s ease;
    }
    /* أزرار ثانوية: كحلي داكن */
    div.stButton > button:not([kind="primary"]),
    div.stDownloadButton > button:not([kind="primary"]),
    [data-testid="stBaseButton-secondary"],
    [data-testid="stBaseButton-secondaryFormSubmit"],
    button[kind="secondary"],
    button[data-testid="stBaseButton-secondary"] {
        background: #0f293a !important;
        color: #ffffff !important;
        -webkit-text-fill-color: #ffffff !important;
        border: 1px solid #64748B !important;
        border-radius: 10px !important;
        font-weight: 800 !important;
        font-size: 15px !important;
        font-family: 'Tajawal', 'Segoe UI Emoji', 'Segoe UI Symbol', sans-serif !important;
        text-shadow: 0 1px 2px rgba(0,0,0,0.45) !important;
        box-shadow: 0 2px 10px rgba(15, 41, 58, 0.45);
        transition: transform 0.2s ease, box-shadow 0.2s ease, filter 0.2s ease;
    }
    div.stButton > button:hover,
    div.stDownloadButton > button:hover,
    [data-testid="stBaseButton-secondary"]:hover,
    [data-testid="stBaseButton-primary"]:hover,
    [data-testid="stBaseButton-primaryFormSubmit"]:hover,
    [data-testid="stBaseButton-secondaryFormSubmit"]:hover {
        filter: brightness(1.08);
        color: #ffffff !important;
        -webkit-text-fill-color: #ffffff !important;
        box-shadow: 0 0 18px rgba(45, 212, 191, 0.45);
    }
    div.stButton > button p,
    div.stDownloadButton > button p,
    div.stButton > button span,
    div.stDownloadButton > button span,
    div.stButton > button div,
    div.stDownloadButton > button div,
    [data-testid="stBaseButton-secondary"] p,
    [data-testid="stBaseButton-primary"] p,
    [data-testid="stBaseButton-secondary"] span,
    [data-testid="stBaseButton-primary"] span,
    [data-testid="stBaseButton-secondary"] div,
    [data-testid="stBaseButton-primary"] div,
    [data-testid="stBaseButton-primaryFormSubmit"] p,
    [data-testid="stBaseButton-primaryFormSubmit"] span,
    [data-testid="stBaseButton-secondaryFormSubmit"] p,
    [data-testid="stBaseButton-secondaryFormSubmit"] span {
        color: #ffffff !important;
        -webkit-text-fill-color: #ffffff !important;
        font-weight: 800 !important;
        font-size: 15px !important;
        text-shadow: 0 1px 2px rgba(0,0,0,0.45) !important;
    }
    /* أزرار معطّلة */
    div.stButton > button:disabled,
    div.stDownloadButton > button:disabled,
    button:disabled,
    [data-testid="stBaseButton-primary"]:disabled,
    [data-testid="stBaseButton-secondary"]:disabled {
        background: #1e293b !important;
        color: #cbd5e1 !important;
        -webkit-text-fill-color: #cbd5e1 !important;
        border: 1px solid #475569 !important;
        box-shadow: none !important;
        opacity: 1 !important;
    }
    div.stButton > button:disabled p,
    div.stButton > button:disabled span,
    div.stButton > button:disabled div,
    button:disabled p,
    button:disabled span,
    button:disabled div {
        color: #cbd5e1 !important;
        -webkit-text-fill-color: #cbd5e1 !important;
        text-shadow: none !important;
    }
    iframe[title="st.iframe"] {
        background: #0d2137 !important;
        border-radius: 14px;
        border: 1px solid rgba(0, 242, 254, 0.35) !important;
    }
    @media screen and (max-width: 768px) {
        html, body,
        [data-testid="stAppViewContainer"],
        [data-testid="stMain"],
        .main,
        .block-container,
        .main .block-container {
            margin-left: 0 !important;
            margin-right: 0 !important;
            left: 0 !important;
            right: 0 !important;
            width: 100% !important;
            max-width: 100% !important;
            transform: none !important;
            overflow-x: hidden !important;
            box-sizing: border-box !important;
        }
        .main .block-container {
            padding-left: 0.5rem !important;
            padding-right: 0.5rem !important;
            padding-top: 2rem !important;
        }
        iframe {
            width: 100% !important;
            max-width: 100% !important;
            box-sizing: border-box !important;
        }
        .stTabs [data-baseweb="tab-list"],
        .stTabs [role="tablist"] {
            flex-wrap: wrap !important;
        }
        h1 { font-size: 1.3rem !important; }
        h2 { font-size: 1.1rem !important; }
        h3 { font-size: 1rem !important; }
    }
    /* طباعة A4 محصورة داخل HTML التقرير المستقل — ليست في واجهة Streamlit */
    .officer-role-card { background: #FFFFFF; border: 1px solid #94A3B8; border-right: 3.5px solid #0F2537; border-radius: 10px; padding: 8px 10px 4px 10px; margin: 10px 0 6px 0; }
    .officer-role-title { font-size: 13px; font-weight: 800; color: #000000; margin-bottom: 4px; }
    div[data-testid="stPopover"] > button p { font-size: 13px !important; white-space: nowrap !important; overflow: visible !important; }
    .st-key-officer_role_mubasher,
    .st-key-officer_role_supervisor,
    .st-key-officer_role_manager {
        background: #FFFFFF;
        border: 1px solid #94A3B8;
        border-right: 3.5px solid #0F2537;
        border-radius: 10px;
        padding: 8px 10px 4px 10px;
        margin: 10px 0 6px 0;
    }
    .st-key-officer_role_mubasher .officer-role-card,
    .st-key-officer_role_supervisor .officer-role-card,
    .st-key-officer_role_manager .officer-role-card {
        background: transparent;
        border: none;
        padding: 0;
        margin: 0;
    }

</style>
""", unsafe_allow_html=True)
init_and_load_state()
init_and_restore_page1_state()
try:
    hydrate_active_kroky()
except Exception:
    pass
_maybe_seed_araq_accident_once()
_maybe_apply_araq_speed_rule()
_hold_tab_fields_across_pages()
inject_estidlal_field_styles()
if 'parties' not in st.session_state:
    st.session_state.parties = _clone_page1_value(st.session_state.get("p1_parties_records") or _blank_parties())
if 'vehicles' not in st.session_state:
    st.session_state.vehicles = _clone_page1_value(st.session_state.get("p1_vehicles_records") or _blank_vehicles())
if st.session_state.pop("_open_estidlal_print_tab", False):
    st.session_state.active_tab = MAIN_TAB_OPTIONS[5]
_pending_case = st.session_state.pop("_est_pending_open_case", None)
if _pending_case:
    from database import get_case
    from estidlal_sections import apply_saved_case
    _pending_payload = get_case(int(_pending_case))
    if _pending_payload:
        load_dossier_into_session(_pending_payload)
        apply_saved_case(_pending_payload)
    _pending_tab = str(st.session_state.pop("_est_pending_tab", "") or "").strip()
    if _pending_tab:
        st.session_state.active_tab = _pending_tab
if "active_tab" not in st.session_state:
    st.session_state.active_tab = MAIN_TAB_OPTIONS[0]
_normalize_active_tab()
normalize_road_terms_in_mapping(st.session_state)
with st.sidebar:
    st.markdown(BRAND_CSS, unsafe_allow_html=True)
    st.markdown(
        sidebar_brand_html(str(_ESTIDLAL_BRAND.get("data_uri") or "")),
        unsafe_allow_html=True,
    )
    render_copy_app_link_button()
    render_department_sidebar_badge()
    (
        dept_region,
        dept_branch,
        officer_1_name,
        officer_1_rank,
        officer_2_name,
        officer_2_rank,
        manager_name,
        manager_rank,
    ) = render_persistent_sidebar_settings()
    from estidlal_sections import render_public_security_sidebar_settings
    render_public_security_sidebar_settings()
    render_estidlal_install_sidebar()
header_slot = st.container()
# قيم افتراضية آمنة لحقول A4 قبل أي تبويب (لا تعتمد على متغيرات محلية)
for _a4_key, _a4_default in (
    ("accident_nature", DEFAULT_REPORT_STATE.get("accident_nature", "")),
    ("rights_status", DEFAULT_REPORT_STATE.get("rights_status", "")),
    ("accident_results", ""),
    ("technical_description", ""),
    ("p1_reasons", DEFAULT_REPORT_STATE.get("p1_reasons", "")),
    ("p2_reasons", DEFAULT_REPORT_STATE.get("p2_reasons", "")),
    ("p1_title_input", DEFAULT_REPORT_STATE.get("p1_title_input", "قائد المركبة الأولى")),
    ("p2_role_select", DEFAULT_REPORT_STATE.get("p2_role_select", "قائد المركبة الثانية")),
    ("p2_custom_title", DEFAULT_REPORT_STATE.get("p2_custom_title", "")),
    ("p2_title", DEFAULT_REPORT_STATE.get("p2_role_select", "قائد المركبة الثانية")),
    ("actions_taken_editor", ""),
    ("liability_html", ""),
    ("p1_ratio", 100),
    ("p2_ratio", 0),
    ("criminal_participating_agency", ""),
    ("criminal_escaped_vehicles", ""),
    ("criminal_shots_fired", "لا"),
    ("criminal_contraband_found", "لم يتم العثور على ممنوعات"),
):
    if _a4_key not in st.session_state:
        st.session_state[_a4_key] = _a4_default
# حقن ظل التبويب3 فوق الافتراضات الفارغة في كل دورة
try:
    reinject_permanent_form_data()
except Exception:
    pass
if "parties" not in st.session_state:
    st.session_state.parties = _blank_parties()
if "vehicles" not in st.session_state:
    st.session_state.vehicles = _blank_vehicles()
st.markdown(
    """
    <style>
    div[data-testid="stRadio"][aria-label="active_tab"] > div,
    div[data-testid="stRadio"]:has(> label) {
        gap: 0.35rem !important;
    }
    div[role="radiogroup"] label[data-baseweb="radio"] {
        background: #ffffff !important;
        border: 1px solid #94A3B8 !important;
        border-radius: 10px !important;
        padding: 8px 12px !important;
        box-shadow: none !important;
        color: #000000 !important;
        font-weight: 800 !important;
    }
    div[role="radiogroup"] label[data-baseweb="radio"] *,
    div[role="radiogroup"] label[data-baseweb="radio"] p,
    div[role="radiogroup"] label[data-baseweb="radio"] span {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        font-weight: 800 !important;
    }
    div[role="radiogroup"] label[data-baseweb="radio"]:has(input:checked) {
        border: 2px solid #0F2537 !important;
        box-shadow: none !important;
        background: #0F2537 !important;
        color: #ffffff !important;
        font-weight: 800 !important;
    }
    div[role="radiogroup"] label[data-baseweb="radio"]:has(input:checked) *,
    div[role="radiogroup"] label[data-baseweb="radio"]:has(input:checked) p,
    div[role="radiogroup"] label[data-baseweb="radio"]:has(input:checked) span {
        color: #ffffff !important;
        -webkit-text-fill-color: #ffffff !important;
        font-weight: 800 !important;
    }
    
</style>
    """,
    unsafe_allow_html=True,
)
def _on_active_tab_change():
    # تفريغ في الذاكرة فقط — بلا كتابة قرص/شبكة حتى يفتح التبويب من أول ضغطة
    try:
        if str(st.session_state.get("p1_party_view_mode") or "📱 البطاقات") != "📱 البطاقات":
            _flush_page1_editors_to_session()
    except Exception:
        pass
    try:
        ensure_core_accident_fields_from_vault()
        sync_page1_to_vault(
            write_disk=False,
            allow_blank_overwrite=False,
        )
    except Exception:
        pass
    try:
        _sync_actions_widget_into_final(lock_if_changed=True)
    except Exception:
        pass
    # ظل التبويب3 في الجلسة فقط (بدون JSON على القرص)
    try:
        shadow = dict(st.session_state.get("_PERMANENT_FORM_DATA_") or {})
        for key in TAB3_PERMANENT_KEYS:
            if key in st.session_state:
                shadow[key] = _clone_form_value(st.session_state.get(key))
        shadow["_synced_reason"] = "tab_change_memory"
        st.session_state["_PERMANENT_FORM_DATA_"] = shadow
    except Exception:
        pass

st.radio(
    "أقسام التقرير",
    options=MAIN_TAB_OPTIONS,
    horizontal=True,
    key="active_tab",
    label_visibility="collapsed",
    on_change=_on_active_tab_change,
)
if st.session_state.active_tab == MAIN_TAB_OPTIONS[0]:
    from estidlal_sections import render_estidlal_cover_section
    render_estidlal_cover_section()
    st.subheader("معلومات الحادث الأساسية")
    _acc_type_options = ["تصادم مركبتين", "دهس مشاة", "انقلاب", "تصادم متعدد", "اصطدام بجسم ثابت"]
    _loaded_page1_keys = set(st.session_state.get("_p1_loaded_keys") or [])
    if "hijri_date" not in st.session_state:
        st.session_state.hijri_date = str(st.session_state.get("p1_acc_date") or "")
    if st.session_state.get("acc_date_override"):
        st.session_state.hijri_date = st.session_state.pop("acc_date_override")
        st.session_state.pop("hijri_date_manual_in", None)
        st.session_state.p1_acc_date = st.session_state.hijri_date
    if st.session_state.get("acc_loc_override"):
        _loc_ov = st.session_state.pop("acc_loc_override")
        st.session_state[SAVED_ACC_LOCATION] = _loc_ov
        if "p1_acc_location" not in st.session_state:
            st.session_state.p1_acc_location = _loc_ov
    elif st.session_state.get("acc_loc_value") and _is_blank_p1_value(st.session_state.get(SAVED_ACC_LOCATION)):
        st.session_state[SAVED_ACC_LOCATION] = st.session_state.get("acc_loc_value")
        if "p1_acc_location" not in st.session_state:
            st.session_state.p1_acc_location = st.session_state.get("acc_loc_value")
    # أعد حقن رقم/موقع/سبب إلى saved_acc_* وازرع الودجت بـ setdefault فقط
    ensure_core_accident_fields_from_vault()
    for _wk, _sk in WIDGET_TO_SAVED_ACC.items():
        if _wk not in st.session_state and not _is_blank_p1_value(st.session_state.get(_sk)):
            st.session_state[_wk] = st.session_state.get(_sk)
    if st.session_state.get("p1_acc_type_choice") not in _acc_type_options:
        saved_type = st.session_state.get("p1_acc_type")
        if "p1_acc_type" in _loaded_page1_keys and saved_type in _acc_type_options:
            st.session_state.p1_acc_type_choice = saved_type
        else:
            st.session_state.pop("p1_acc_type_choice", None)
    # منتقيات الوقت والتاريخ + رقم الحادث خارج النموذج حتى تُحفظ فوراً ولا تُفقد بالتنقل
    picker_c1, picker_c2 = st.columns(2, gap="medium")
    with picker_c1:
        accident_time = render_time_input("وقت الحادث", "p1_acc_time")
        acc_time = accident_time
    with picker_c2:
        accident_date = render_hijri_date_input("تاريخ الحادث", "hijri_date")
        acc_date = accident_date
        if accident_date:
            st.session_state.p1_acc_date = accident_date
            st.session_state.hijri_manual_date = accident_date
    render_hijri_date_input("تاريخ فتح الملف", "p1_file_open_date", default_report_date_text())

    r1_c1, r1_c2, r1_c3 = st.columns(3, gap="medium")
    with r1_c1:
        acc_num = st.text_input(
            "رقم الحادث",
            key="p1_acc_number",
            on_change=_on_core_accident_field_change,
        )
    with r1_c2:
        acc_type = st.selectbox(
            "نوع الحادث",
            _acc_type_options,
            index=None,
            placeholder="اختر نوع الحادث",
            key="p1_acc_type_choice",
        ) or ""
    if str(st.session_state.get("p1_party_view_mode") or "📱 البطاقات") != "📱 البطاقات":
        try:
            _flush_page1_editors_to_session()
        except Exception:
            pass
    try:
        sync_casualty_counts_if_health_changed()
    except Exception:
        pass
    with r1_c3:
        acc_injuries = st.number_input(
            "عدد الإصابات",
            min_value=0,
            key="p1_acc_injuries",
            on_change=_mark_casualty_counts_manual,
        )
    acc_deaths = st.number_input(
        "عدد الوفيات",
        min_value=0,
        key="p1_acc_deaths",
        on_change=_mark_casualty_counts_manual,
    )
    _casualty_note = ""
    try:
        _casualty_note = casualty_count_mismatch_note()
    except Exception:
        _casualty_note = ""
    if _casualty_note:
        st.caption(_casualty_note)
    acc_loc = st.session_state.get("p1_acc_location", "")
    acc_weather = st.session_state.get("p1_acc_weather_choice") or st.session_state.get("p1_acc_weather") or ""
    acc_cause = st.session_state.get("p1_acc_cause", "")
    # مزامنة فورية للخزنة دون طمس القيم بنص فارغ
    sync_page1_to_vault(
        extra_keys=list(PAGE1_EXTRA_SYNC_KEYS),
        write_disk=True,
        allow_blank_overwrite=False,
    )

    _party_columns = list(_PARTY_TABLE_COLUMNS)
    _vehicle_columns = list(_VEHICLE_TABLE_COLUMNS)
    _normalized_parties, _qual_changed = _normalize_party_qualification_rows(st.session_state.get("parties"))
    st.session_state.parties = _normalized_parties
    _saved_party_records, _saved_qual_changed = _normalize_party_qualification_rows(st.session_state.get("p1_parties_records"))
    if _saved_qual_changed:
        st.session_state.p1_parties_records = _saved_party_records
    parties_df_seed = fill_smart_table_defaults(pd.DataFrame(st.session_state.parties), PARTY_SMART_DEFAULTS)
    parties_df_seed = _coerce_text_columns(parties_df_seed, PARTY_TEXT_FIELDS)
    if not parties_df_seed.empty:
        _seed_rows, _ = _normalize_party_qualification_rows(_frame_records(parties_df_seed))
        parties_df_seed = _coerce_text_columns(pd.DataFrame(_seed_rows), PARTY_TEXT_FIELDS)
    # صفوف المركبات للسائقين فقط (استبعاد مشاة/راكب/مرافق + احترام الحذف اليدوي)
    _party_rows_for_veh = _normalize_party_labels_list(st.session_state.get("parties") or [])
    st.session_state.parties = _party_rows_for_veh
    _prune_deleted_vehicle_labels(_party_rows_for_veh)
    _aligned_vehicles = _align_vehicles_to_non_pedestrian_parties(
        _party_rows_for_veh,
        st.session_state.get("vehicles") or [],
        respect_deletions=True,
    )
    st.session_state.vehicles = _aligned_vehicles
    st.session_state["_rendered_vehicle_labels"] = [
        _canonical_party_label(v.get("الطرف"))
        for v in _aligned_vehicles
        if isinstance(v, dict) and _clean_party_text(v.get("الطرف"))
    ]
    for _veh_fix in _aligned_vehicles:
        if isinstance(_veh_fix, dict):
            _veh_fix["ملكية المركبة"] = _normalize_vehicle_ownership(_veh_fix.get("ملكية المركبة"))
    vehicles_source = fill_smart_table_defaults(pd.DataFrame(_aligned_vehicles), VEHICLE_SMART_DEFAULTS)
    vehicles_source = _coerce_text_columns(vehicles_source, VEHICLE_TEXT_FIELDS)
    if isinstance(vehicles_source, pd.DataFrame) and "ملكية المركبة" not in vehicles_source.columns and not vehicles_source.empty:
        vehicles_source["ملكية المركبة"] = OWNERSHIP_DRIVER_IS_OWNER
    _veh_eligible_sig = tuple(
        sorted(
            _canonical_party_label(p.get("الطرف"))
            for p in _party_rows_for_veh
            if isinstance(p, dict)
            and _clean_party_text(p.get("الطرف"))
            and not _is_non_driver_role(p.get("المشاركة"))
            and _canonical_party_label(p.get("الطرف")) not in _get_deleted_vehicle_labels()
        )
    )
    _raw_veh_ed = st.session_state.get("p1_vehicles_editor")
    _incoming_veh_edits = isinstance(_raw_veh_ed, dict) and any(
        _raw_veh_ed.get(k) for k in ("edited_rows", "added_rows", "deleted_rows")
    )
    if st.session_state.get("_vehicles_eligible_sig") != _veh_eligible_sig:
        st.session_state["_vehicles_eligible_sig"] = _veh_eligible_sig
        if not _incoming_veh_edits:
            st.session_state.pop("p1_vehicles_editor", None)

    if st.session_state.pop("_p1_submit_saved_ok", False):
        st.toast("تم اعتماد وحفظ بيانات الحادث والأطراف والمركبات بنجاح", icon="✅")
    _queued_unqual_warn = st.session_state.pop("_p1_submit_unqual_warn", "")
    if _queued_unqual_warn:
        st.warning(_queued_unqual_warn)
    # زر سريع: طرف أول هارب / مركبة مجهولة (خارج النموذج لإعادة الرسم فوراً)
    if st.button(
        "🚨 تسجيل طرف أول هارب (مركبة مجهولة البيانات)",
        key="flee_unknown_party1_btn",
        use_container_width=True,
        help="تعبئة الطرف الأول ومركبته كسائق/مركبة مجهولة هاربة من موقع الحادث ثم إعادة الرسم.",
    ):
        _apply_fleeing_unknown_fill(1)
        st.rerun()

    st.subheader("جدول معلومات أطراف الحادث")
    _render_party_management_bar()
    if _party_view_is_cards():
        _render_touch_party_cards()
        edited_parties_df = pd.DataFrame(st.session_state.get("parties") or [])
    else:
        edited_parties_df = st.data_editor(
            parties_df_seed,
            key="p1_parties_editor",
            num_rows="dynamic",
            width="stretch",
            column_order=[key for key, _label in reversed(_party_columns)],
            column_config={
                "الطرف": st.column_config.TextColumn("الأطراف", default=""),
                "الاسم": st.column_config.TextColumn("الاسم", default=""),
                "الهوية": st.column_config.TextColumn("الهوية / الإقامة", default=""),
                "الجنسية": st.column_config.TextColumn("الجنسية", default=""),
                "الجوال": st.column_config.TextColumn("الجوال", default=""),
                "العمر": st.column_config.TextColumn("العمر", default=""),
                "المشاركة": st.column_config.SelectboxColumn(
                    "نوع المشاركة",
                    options=["", "سائق", "راكب", "مرافق", "مشاة"],
                ),
                "الحالة": st.column_config.SelectboxColumn("الحالة الصحية", options=HEALTH_OPTIONS),
                "التأهيل": st.column_config.SelectboxColumn(
                    "تأهيل للقيادة",
                    options=QUALIFICATION_OPTIONS,
                    default="مؤهل للقيادة",
                    required=False,
                ),
            },
        )
        _store_live_party_editor(edited_parties_df)
    parties_df = edited_parties_df
    try:
        _live_party_rows = _frame_records(edited_parties_df) if isinstance(edited_parties_df, pd.DataFrame) else []
        _live_party_rows, _ = _normalize_party_qualification_rows(_live_party_rows)
        _render_party_role_cards(_live_party_rows)
    except Exception:
        pass
    st.divider()
    st.subheader("جدول معلومات المركبات")
    st.caption("أطراف المشاة والركاب لا يظهرون في جدول المركبات ولا في تلفيات المركبات بالتقرير.")
    if _party_view_is_cards():
        _render_touch_vehicle_cards()
        edited_vehicles_df = pd.DataFrame(st.session_state.get("vehicles") or [])
        vehicles_df = edited_vehicles_df
    else:
        edited_vehicles_df = st.data_editor(
            vehicles_source,
            key="p1_vehicles_editor",
            num_rows="dynamic",
            width="stretch",
            column_order=[key for key, _label in reversed(_vehicle_columns)],
            column_config={
                "الطرف": st.column_config.TextColumn("الأطراف", default=""),
                "نوع المركبة": st.column_config.TextColumn("نوع المركبة", default=""),
                "الموديل": st.column_config.TextColumn("الموديل", default=""),
                "رقم اللوحة": st.column_config.TextColumn("رقم اللوحة", default=""),
                "الرقم التسلسلي": st.column_config.TextColumn("الرقم التسلسلي", default=""),
                "نوع الترخيص": st.column_config.SelectboxColumn("نوع الترخيص", options=VEHICLE_REG_OPTIONS),
                "التأمين": st.column_config.SelectboxColumn("التأمين", options=VEHICLE_INS_OPTIONS),
                "وثيقة التأمين": st.column_config.TextColumn("وثيقة التأمين", default=""),
                "ملكية المركبة": st.column_config.SelectboxColumn(
                    "ملكية المركبة",
                    options=OWNERSHIP_OPTIONS,
                    default=OWNERSHIP_DRIVER_IS_OWNER,
                    required=False,
                ),
            },
        )
        vehicles_df = edited_vehicles_df
        _store_live_vehicle_editor(edited_vehicles_df)
    _picker_rows = _frame_records(edited_parties_df) if isinstance(edited_parties_df, pd.DataFrame) else list(st.session_state.get("parties") or [])
    _render_companion_vehicle_pickers(_picker_rows)
    _owner_vehicle_rows = _frame_records(edited_vehicles_df) if isinstance(edited_vehicles_df, pd.DataFrame) else list(st.session_state.get("vehicles") or [])
    _render_vehicle_owner_fields(_owner_vehicle_rows)
    page1_submitted = st.button("💾 اعتماد وحفظ بيانات الحادث والأطراف والمركبات", key="p1_commit_parties_vehicles", width="stretch")

    inject_rtl_tab_for_data_editors()
    _do_p1_submit_rerun = False
    if page1_submitted:
        raw_parties = _normalize_party_labels_list(_frame_records(parties_df))
        cleaned_parties, _ = _normalize_party_qualification_rows(raw_parties)
        cleaned_parties = _normalize_party_labels_list(cleaned_parties)
        _submitted_vehicles = _frame_records(vehicles_df)
        _delta_vehs = _extract_rows_from_editor_state(
            st.session_state.get("p1_vehicles_editor"),
            st.session_state.get("vehicles") or [],
        )
        if _delta_vehs is not None:
            _sub_cnt = sum(1 for r in _submitted_vehicles if isinstance(r, dict) and not _is_blank_vehicle_row(r))
            _del_cnt = sum(1 for r in _delta_vehs if isinstance(r, dict) and not _is_blank_vehicle_row(r))
            if _del_cnt > _sub_cnt:
                _submitted_vehicles = _delta_vehs
        _mark_missing_driver_vehicles_as_deleted(
            cleaned_parties,
            _submitted_vehicles,
            rendered_labels=list(st.session_state.get("_rendered_vehicle_labels") or []),
        )
        aligned_vehicles = _align_vehicles_to_non_pedestrian_parties(
            cleaned_parties,
            _submitted_vehicles,
            respect_deletions=True,
        )
        _ex_lbls = {_canonical_party_label(p.get("الطرف")) for p in cleaned_parties if isinstance(p, dict)}
        for _v in aligned_vehicles:
            if isinstance(_v, dict) and not _is_blank_vehicle_row(_v):
                _vl = _canonical_party_label(_v.get("الطرف"))
                if _vl and _vl not in _ex_lbls:
                    cleaned_parties.append(_sanitize_party_row({
                        "الطرف": _vl, "الاسم": "", "الهوية": "",
                        "المشاركة": "سائق", "الحالة": "سليم", "التأهيل": "مؤهل للقيادة",
                    }))
                    _ex_lbls.add(_vl)
        st.session_state.parties = cleaned_parties
        for _veh in aligned_vehicles:
            if isinstance(_veh, dict):
                _veh["ملكية المركبة"] = _normalize_vehicle_ownership(_veh.get("ملكية المركبة"))
        st.session_state.vehicles = aligned_vehicles
        try:
            _remember_vehicle_ownership_rows(aligned_vehicles)
        except Exception:
            pass
        try:
            _sync_expired_license_reasons()
        except Exception:
            pass
        try:
            _sync_insurance_8c_reasons()
        except Exception:
            pass
        st.session_state.p1_parties_records = _clone_page1_value(cleaned_parties)
        try:
            from estidlal_sections import _purge_deceased_statement_state
            _purge_deceased_statement_state()
        except Exception:
            pass
        st.session_state.p1_vehicles_records = _clone_page1_value(aligned_vehicles)
        st.session_state["_vehicles_eligible_sig"] = tuple(
            sorted(
                _canonical_party_label(p.get("الطرف"))
                for p in cleaned_parties
                if isinstance(p, dict)
                and _clean_party_text(p.get("الطرف"))
                and not _is_non_driver_role(p.get("المشاركة"))
                and _canonical_party_label(p.get("الطرف")) not in _get_deleted_vehicle_labels()
            )
        )
        st.session_state.pop("p1_parties_editor", None)
        st.session_state.pop("p1_vehicles_editor", None)
        _unqual_drivers = _unqualified_driver_parties(cleaned_parties)
        if _unqual_drivers:
            _names = "، ".join((_p.get("الطرف") or _p.get("الاسم") or "سائق") for _p in _unqual_drivers)
            st.session_state["_p1_submit_unqual_warn"] = f"تنبيه رخصة قيادة: {_names} غير مؤهل للقيادة (السائقون فقط)."
        refresh_party_role_titles(parties=cleaned_parties, vehicles=st.session_state.vehicles, force=True)
        _mirror_page1_fields()
        parties_df = pd.DataFrame(cleaned_parties)
        vehicles_df = pd.DataFrame(aligned_vehicles)
        _do_p1_submit_rerun = True
    else:
        # الإبقاء على آخر اعتماد في الجلسة دون إعادة كتابة مع كل حرف
        parties_df = pd.DataFrame(st.session_state.get("parties") or [])
        vehicles_df = pd.DataFrame(st.session_state.get("vehicles") or [])
        acc_num = st.session_state.get("p1_acc_number", "")
        acc_type = st.session_state.get("p1_acc_type_choice") or st.session_state.get("p1_acc_type") or ""
        acc_injuries = st.session_state.get("p1_acc_injuries", 0)
        acc_loc = st.session_state.get("p1_acc_location", "")
        acc_weather = st.session_state.get("p1_acc_weather_choice") or st.session_state.get("p1_acc_weather") or ""
        acc_deaths = st.session_state.get("p1_acc_deaths", 0)
        acc_cause = st.session_state.get("p1_acc_cause", "")

    if st.session_state.pop("_p1_save_requested", False):
        commit_and_save_dossier("tab1_requested", persist_db=True)
        perform_manual_save(show_toast=True)
        rerun_app()
    _vehicle_rows = list(st.session_state.get("vehicles") or [])

    def _vehicle_type_at(index):
        if index < len(_vehicle_rows) and isinstance(_vehicle_rows[index], dict):
            return str(_vehicle_rows[index].get("نوع المركبة") or "")
        return ""

    refresh_party_role_titles(force=False)
    sync_cross_page_smart_links(
        injuries_count=int(st.session_state.get("p1_acc_injuries") or 0),
        deaths_count=int(st.session_state.get("p1_acc_deaths") or 0),
        veh1_type=_vehicle_type_at(0),
        veh2_type=_vehicle_type_at(1),
        p1_title_key="p1_title_input",
        sketch_leg1_key="legend_key_1",
        sketch_leg2_key="legend_key_2",
    )
    if _do_p1_submit_rerun:
        # _v3_auto_refresh_tab3_texts_ok
        try:
            if not _tab3_text_is_manual("accident_results"):
                _set_tab3_generated_text("accident_results", build_accident_results_text())
        except Exception:
            pass
        try:
            if not _tab3_text_is_manual("technical_description"):
                apply_full_accident_narrative(force=False)
        except Exception:
            pass
        commit_and_save_dossier("tab1_parties_vehicles", persist_db=True)
        if perform_manual_save(show_toast=False):
            st.session_state["_p1_submit_saved_ok"] = True
        else:
            sync_page1_to_vault(extra_keys=list(PAGE1_EXTRA_SYNC_KEYS), write_disk=True)
        rerun_app()
from traffic_law_db import (
    TRAFFIC_LAW_ARTICLES,
    TRAFFIC_LAW_BY_ID,
    LAW_UI_SECTIONS,
    articles_for_ui_section,
    format_official_conviction_line,
    expand_article_ids,
    split_pipe_conviction_text,
    LEGACY_COMBINED_ARTICLE_EXPAND,
    _TRAFFIC_ARTICLE_ID_ALIASES,
)








def _scrub_regulation_phrasing(text: str) -> str:
    """أزل التكرار الخاطئ: من اللائحة التنفيذية من نظام المرور ولائحته التنفيذية."""
    body = str(text or "")
    replacements = (
        ("من اللائحة التنفيذية من نظام المرور ولائحته التنفيذية", "من اللائحة التنفيذية لنظام المرور"),
        ("من اللائحة التنفيذية من نظام المرور", "من اللائحة التنفيذية لنظام المرور"),
        ("من نظام المرور ولائحته التنفيذية من اللائحة التنفيذية", "من اللائحة التنفيذية لنظام المرور"),
    )
    for a, b in replacements:
        body = body.replace(a, b)
    return body






# عبارات فعلية جازمة لبنود المحرك (بلا تخيير بـ«أو»)
_ARTICLE_NARRATIVE_ACTIONS = {
    "art_8_c": "عدم وجود تأمين سارٍ يغطي المسؤولية المدنية للمركبة وقت الحادث",
    "art_50_sub_to_main": "عدم إعطاء أفضلية المرور للمركبات القادمة من طريق رئيسي عند تقاطعها مع طريق فرعي",
    "art_28": "نقله أحمالاً مخالفة للأوزان والأبعاد مع عدم تغطية الحمولة المنقولة وتثبيتها وفق قواعد السلامة",
    "art_32": "قيادته المركبة قبل الحصول على رخصة القيادة اللازمة نظاماً",
    "art_77": "سماح مالك المركبة والمسؤول عنها لشخص غير حاصل على رخصة القيادة بقيادتها",
    "art_32_3": "قيادته المركبة برخصة لا تتناسب مع حجمها ونوع استخدامها",
    "art_33_expired": "قيادته برخصة قيادة منتهية الصلاحية",
    "art_33_carry": "عدم حمله رخصة القيادة ورخصة السير أثناء القيادة",
    "art_14_reg_expired": "قيادته المركبة برخصة سير منتهية الصلاحية",
    "art_50_control_speed": "عدم سيطرته على مركبته وعدم مواءمة سرعته مع ظروف ومنعطفات الطريق بما يحقق السلامة العامة لمستخدمي الطريق",
    "art_50_2_4_vehicle_control": "عدم سيطرته على مركبته وفق السرعة النظامية وظروف الطريق بما يحقق السلامة العامة لمستخدمي الطريق",
    "art_50_9_3_adapt_speed": "عدم تخفيفه السرعة في المنعطفات والمنحدرات والازدحام وعند ضعف الرؤية",
    "art_50_sudden_brake": "استعماله المكابح فجأة دون ضرورة سلامة",
    "art_50_lanes": "عدم التزامه بحدود المسارات المحددة على الطريق وتخطيه الخطوط الطولية المتصلة",
    "art_50_right_side": "عدم التزامه الجانب الأيمن من الطريق وعدم ترك مسافة جانبية كافية عند التلاقي",
    "art_53_right_side_rule": "عدم التزامه جهة السير اليمنى المقررة نظاماً",
    "art_50_2_12_multi_lane": "عدم التزامه بمسارات نهر الطريق وفق الفقرة (50/2/12)",
    "art_50_2_20_meeting_clearance": "عند التلاقي لم يقترب من حافة المسار ولم يترك مسافة جانبية كافية",
    "art_50_2_23_keep_right_cases": "عدم التزامه أقصى الجانب الأيمن في الحالات التي توجب ذلك نظاماً",
    "art_50_lane_change": "انحرافه عن مساره وتغيير اتجاهه دون التأكد من خلو الاتجاه ودون إعطاء الإشارة ومنح الأفضلية",
    "art_50_u_turn": "دورانه للخلف دون مراعاة أفضلية المركبات القادمة",
    "art_50_following": "سيره خلف المركبة الأمامية دون ترك مسافة كافية تتناسب مع السرعة",
    "art_50_overtake": "تجاوزه في موضع يُمنع فيه التجاوز",
    "art_50_priority": "دخوله التقاطع والطريق الرئيسي دون منح أولوية المرور لمن له الأفضلية نظاماً",
    "art_50_2_14_intersection_caution": "اقترابه من التقاطع دون تهدئة كافية ودون تمكين نفسه من إيقاف المركبة لمن لهم الأولوية",
    "art_50_6_1_1_priority_rules": "عدم مراعاته قواعد الأفضلية في التقاطع أو الدوار أو التقاء الطريق الرئيسي بالفرعي",
    "art_50_left_turn_oncoming": "التفافه إلى اليسار دون الالتزام بالمسار النظامي ودون إعطاء الإشارة والتأكد من خلو الاتجاه",
    "art_50_2_24_deviation_signal": "شروعه في الانحراف أو الالتفاف دون التأكد من إمكان إجرائه بأمان ودون إعطاء الإشارة الكافية",
    "art_50_7_6_left_turn_lane": "التفافه إلى اليسار من غير الالتزام بالمسار النظامي للالتفاف يساراً",
    "art_50_right_turn_wide_swing": "التفافه إلى اليمين دون التزام الطرف الأيمن أو الأسهم المحددة",
    "art_50_7_3_right_turn_edge": "التفافه إلى اليمين دون التزام الطرف الأيمن للطريق",
    "art_50_uphill": "عدم منحه الأفضلية للمركبة الصاعدة عند التلاقي في طريق يتعذر فيه السير المتزامن",
    "art_50_red_light": "تجاوزه الإشارة الحمراء وخط الوقوف أثناء النور الملزم بالتوقف",
    "art_53_wrong_way": "قيادته المركبة باتجاه معاكس لحركة السير المقررة",
    "art_62_distraction": "انشغاله عن مراقبة الطريق أثناء القيادة",
    "art_50_reverse": "رجوعه إلى الخلف في الطريق العام دون التأكد من خلو المسار",
    "art_50_parking": "إيقافه المركبة بصورة خاطئة بما عرّض مستخدمي الطريق للخطر",
    "art_55_driver": "تعريضه المشاة للخطر وعدم منحهم أفضلية المرور",
    "art_55_pedestrian": "عبور عابر الطريق من غير الأماكن المخصصة دون التأكد من خلو الطريق",
    "art_60_animals": "ترك حيوان سائب في حرم الطريق",
    "art_60_5_animal_liability": "ثبوت مسؤولية مالك الحيوان أو المسؤول عنه في الحادث",
    "art_50_1_9_animals_away": "ترك الحيوانات قرب حرم الطريق بدون حراسة أو تقييد محكم",
    "art_62_2_3_animals_road": "تفريطه بعدم إبعاد الحيوانات عن حرم الطريق أو السماح بعبورها من غير الأماكن المخصصة",
    "art_63_flee": "مغادرته موقع الحادث دون إبلاغ الإدارة المختصة ودون تقديم المساعدة الممكنة",
    "art_63_hit_and_run": "عدم توقفه في مكان الحادث وعدم إبلاغ الإدارة المختصة",
    "art_63_1_stop_and_report": "عدم إيقافه المركبة في مكان الحادث أو عدم إبلاغ الإدارة المختصة أو عدم تقديم المساعدة للمصابين",
    "art_63_2_leave_or_swap": "مغادرته موقع الحادث أو استبدال السائق أو طمس المعالم أو الفرار دون إبلاغ الإدارة المختصة",
    "art_62_serious": "تسببه في حادث مروري مقترن بالتعدي والتفريط نتج عنه وفاة وإصابة جسيمة",
    "art_62_1_death_or_loss": "ارتكابه حادثاً مرورياً متعدياً أو مفرطاً نتج عنه وفاة أو زوال عضو أو تعطيل منفعته",
    "art_62_2_injury_over_15": "ارتكابه حادثاً مرورياً متعدياً أو مفرطاً نتج عنه إصابة تزيد مدة شفائها على خمسة عشر يوماً",
    "art_62_2_grave": "ارتكابه حادثاً مرورياً متعدياً ومفرطاً نتج عنه وفاة وإصابة جسيمة",
    "art_50_60_1_pedestrian_caution": "عدم أخذه الحيطة والحذر اللازمين أثناء السير",
    "art_50_54_pedestrian_priority": "عدم إعطائه أفضلية المرور للمشاة أثناء عبورهم في المسارات المخصصة لهم",
    "art_56_1_2_pedestrian_crossing": "عبور المشاة للطريق من غير الأماكن المخصصة لهم دون التأكد من خلو الطريق",
    "art_56_table1_5_pedestrian_signals": "عدم تقيد المشاة بالإشارات الخاصة بهم وسيرهم داخل نهر الطريق",
}

def _strip_doubt_or(text: str) -> str:
    """أزل صيغ التخيير المبهمة بـ«أو» من السرد المروري."""
    body = str(text or "")
    body = re.sub(r"\s+أو\s+لم\s+", " و", body)
    body = re.sub(r"\s+أو\s+لا\s+", " و", body)
    body = body.replace(" فقد قائد المركبة السيطرة أو لم يكيف سرعته", " فقد قائد المركبة السيطرة ولم يواءم سرعته")
    body = body.replace("السيطرة أو لم يكيف", "السيطرة ولم يواءم")
    return body

def _narrative_ordinal_ar(idx: int) -> str:
    return {1: "الأولى", 2: "الثانية", 3: "الثالثة", 4: "الرابعة"}.get(int(idx) or 1, str(idx))

def _driver_party_for_slot(slot_index: int, parties=None) -> dict:
    parties = list(parties if parties is not None else (st.session_state.get("parties") or []))
    drivers = [p for p in parties if isinstance(p, dict) and not _is_non_driver_role(p.get("المشاركة"))]
    if 0 <= int(slot_index) - 1 < len(drivers):
        return drivers[int(slot_index) - 1]
    if 0 <= int(slot_index) - 1 < len(parties) and isinstance(parties[int(slot_index) - 1], dict):
        return parties[int(slot_index) - 1]
    return {}

def _vehicle_for_party_index(party_index: int, parties=None, vehicles=None) -> dict:
    # _v3_narrative_driver_slot_ok
    parties = list(parties if parties is not None else (st.session_state.get("parties") or []))
    vehicles = list(vehicles if vehicles is not None else (st.session_state.get("vehicles") or []))
    party = _driver_party_for_slot(party_index, parties)
    plabel = _canonical_party_label(party.get("الطرف")) or str(party.get("الطرف") or f"الطرف {party_index}").strip()
    for veh in vehicles:
        if not isinstance(veh, dict):
            continue
        if (_canonical_party_label(veh.get("الطرف")) or str(veh.get("الطرف") or "").strip()) == plabel:
            return veh
    if 0 <= party_index - 1 < len(vehicles) and isinstance(vehicles[party_index - 1], dict):
        return vehicles[party_index - 1]
    return {}


def _describe_party_vehicle_intro(party_index: int, *, counterpart: bool = False) -> str:
    """وصف ميداني للمركبة/السائق دون لوحات أو سنوات صنع — الترقيم حسب ترتيب السائقين."""
    parties = list(st.session_state.get("parties") or [])
    drivers = [p for p in parties if isinstance(p, dict) and not _is_non_driver_role(p.get("المشاركة"))]
    # party_index هنا = رقم المركبة/السائق (1،2،…) وليس فهرس صف في parties
    party = _driver_party_for_slot(party_index, parties)
    if not party and 0 <= party_index - 1 < len(parties) and isinstance(parties[party_index - 1], dict):
        party = parties[party_index - 1]
    role = str((party or {}).get("المشاركة") or "")
    name = str((party or {}).get("الاسم") or "").strip()
    if _is_pedestrian_party(party) or "مشاة" in role or "عابر" in role:
        who = f"عابر الطريق (المشاة) / {name}" if name else "عابر الطريق (المشاة)"
        return (("وفي المقابل يتواجد " if counterpart else "يتواجد ") + who)
    veh = _vehicle_for_party_index(party_index, parties)
    vtype = re.sub(r"[()]", " ", str(veh.get("نوع المركبة") or "")).strip()
    vtype = re.sub(r"\s+", " ", vtype) or "مركبة"
    ord_ar = _narrative_ordinal_ar(party_index)
    lead = "بينما تسير" if counterpart else "أثناء سير"
    driver = f"بقيادة / {name}" if name else "بقيادة قائدها"
    clause = f"{lead} المركبة {ord_ar} {vtype} {driver}"
    comps = []
    for companion in parties:
        if not isinstance(companion, dict) or companion is party:
            continue
        if not _is_companion_role(companion.get("المشاركة")):
            continue
        if _lookup_companion_vehicle_ordinal(companion, parties) != int(party_index):
            continue
        companion_name = str(companion.get("الاسم") or "").strip()
        comps.append(f"المرافق / {companion_name}" if companion_name else "المرافق")
    if comps:
        clause += "، وبرفقته " + "، و".join(comps)
    return clause

def _article_action_phrase(article: dict) -> str:
    aid = str((article or {}).get("id") or "")
    if aid == "art_50_60_1_pedestrian_caution" and not _accident_involves_pedestrians():
        return "عدم أخذه الحيطة والحذر اللازمين أثناء السير"
    if aid in {"art_55_driver", "art_50_54_pedestrian_priority", "art_55_pedestrian",
               "art_56_1_2_pedestrian_crossing", "art_56_table1_5_pedestrian_signals"} and not _accident_involves_pedestrians():
        return ""
    if aid in _ARTICLE_NARRATIVE_ACTIONS:
        phrase = _ARTICLE_NARRATIVE_ACTIONS[aid]
        if not _accident_involves_pedestrians():
            phrase = phrase.replace("لتفادي تعريض المشاة للخطر", "").replace("تعريض المشاة للخطر", "تعريض مستخدمي الطريق للخطر")
            phrase = re.sub(r"\s{2,}", " ", phrase).strip(" ،")
        return phrase
    # من resultPoint: حوّل إلى مصدر مضاف بعد تنظيف «أو»
    rp = str((article or {}).get("resultPoint") or (article or {}).get("label") or "").strip()
    if " - " in rp:
        rp = rp.split(" - ", 1)[-1].strip()
    rp = rp.rstrip(".")
    rp = rp.replace(" أو ", " و")
    if not rp:
        return ""
    # إن بدأت بفعل ماضٍ أبقها، وإلا صُغها كمصدر
    if rp.startswith(("عدم ", "قياد", "استعمال", "تجاوز", "دخول", "انحراف", "سير", "مغادر", "ترك", "عبور", "سماح", "نقل", "انشغال")):
        return rp
    return f"مخالفته المتمثلة في {rp}"

def _collision_phrase() -> str:
    acc_type = str(
        st.session_state.get("p1_acc_type_choice")
        or st.session_state.get("p1_acc_type")
        or ""
    ).strip()
    scenario = str(st.session_state.get("sketch_scenario") or "").strip()
    matched = _match_scenario(scenario) if scenario else ""
    if matched:
        return matched
    mapping = {
        "تصادم مركبتين": "تصادم بين المركبتين",
        "دهس مشاة": "دهس لعابر الطريق (المشاة)",
        "انقلاب": "انقلاب المركبة",
        "تصادم متعدد": "تصادم متعدد بين المركبات",
        "اصطدام بجسم ثابت": "اصطدام بجسم ثابت",
    }
    return mapping.get(acc_type, acc_type or "التصادم")



_MANEUVER_ALIASES = {
    "تصادم أمامي / وجهاً لوجه": "تصادم أمامي وجهاً لوجه",
    "دوران للخلف (يوتيرن)": "دوران للخلف",
}


def _narrative_quick_options_from_session() -> dict:
    """خيارات سريعة فوق كيفية الوقوع، مع تجاهل قيم البوصلة والسبب الخام."""
    direction = str(st.session_state.get("narrative_travel_direction") or "").strip()
    if direction not in TRAVEL_DIRECTION_OPTIONS:
        direction = ""
    maneuver = str(
        st.session_state.get("narrative_maneuver_type")
        or st.session_state.get("sketch_maneuver_type")
        or ""
    ).strip()
    maneuver = _MANEUVER_ALIASES.get(maneuver, maneuver)
    if maneuver not in MANEUVER_OPTIONS:
        maneuver = ""
    impact = str(
        st.session_state.get("narrative_impact_point")
        or st.session_state.get("sketch_impact_point")
        or ""
    ).strip()
    lane1 = str(st.session_state.get("narrative_lane_p1") or st.session_state.get("sketch_lane_p1") or "").strip()
    lane2 = str(st.session_state.get("narrative_lane_p2") or st.session_state.get("sketch_lane_p2") or "").strip()
    return {
        "direction": direction,
        "maneuver": maneuver,
        "impact": impact,
        "lane1": lane1,
        "lane2": lane2,
    }


TRAVEL_DIRECTION_OPTIONS = (
    "تقاطع طريق فرعي مع طريق رئيسي",
    "تقاطع رباعي متكافئ",
    "اتجاه واحد — نفس المسار (أمام وخلف)",
    "اتجاه واحد — مساران متجاوران",
    "اتجاهان متقابلان على طريق مفرد",
    "دخول ومنطقة دوران (دوار مروري)",
    "مسار منفرد (حادث مركبة واحدة)",
)
MANEUVER_OPTIONS = (
    "تصادم خلفي",
    "تصادم جانبي",
    "تصادم أمامي وجهاً لوجه",
    "انحراف وتغيير مسار",
    "دوران للخلف",
    "تجاوز غير نظامي",
    "عدم إعطاء أفضلية",
    "دهس مشاة",
    "اصطدام بجسم ثابت",
    "انقلاب",
)
_ADMIN_ARTICLE_IDS = frozenset({
    "art_8_c",
    "art_32",
    "art_77",
    "art_32_3",
    "art_33_expired",
    "art_33_carry",
    "art_14_reg_expired",
})
_ADMIN_MARKERS = (
    "تأمين",
    "رخصة قيادة",
    "رخصة القيادة",
    "رخصة سير",
    "رخصة السير",
    "بدون رخصة",
    "طمس",
    "عدم وضوح اللوحات",
)
_NARRATIVE_PARTY_ORDINAL = {1: "الأول", 2: "الثاني", 3: "الثالث", 4: "الرابع"}


def _narrative_key(text: str) -> str:
    body = str(text or "")
    body = body.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ة", "ه").replace("ى", "ي")
    return re.sub(r"[^\u0600-\u06FFa-z0-9]", "", body)


def _narrative_same_meaning(left: str, right: str) -> bool:
    a = _narrative_key(left)
    b = _narrative_key(right)
    if not a or not b:
        return False
    if a in b or b in a:
        return True
    tokens_a = set(re.findall(r"[\u0600-\u06FF]{3,}", str(left or "")))
    tokens_b = set(re.findall(r"[\u0600-\u06FF]{3,}", str(right or "")))
    if not tokens_a or not tokens_b:
        return False
    return len(tokens_a & tokens_b) / min(len(tokens_a), len(tokens_b)) >= 0.62


def _narrative_unique(items: list[str], *, semantic: bool = True) -> list[str]:
    kept: list[str] = []
    for item in items:
        text = re.sub(r"\s+", " ", str(item or "")).strip(" ،.")
        if not text:
            continue
        if semantic:
            if any(_narrative_same_meaning(text, old) for old in kept):
                continue
        elif any(_narrative_key(text) == _narrative_key(old) for old in kept):
            continue
        kept.append(text)
    return kept


def _narrative_is_admin(text: str, article_id: str = "") -> bool:
    if article_id in _ADMIN_ARTICLE_IDS:
        return True
    return any(marker in str(text or "") for marker in _ADMIN_MARKERS)


def _narrative_road_phrase(location: str) -> str:
    place = re.sub(r"\s+", " ", str(location or "")).strip()
    if not place:
        return "في موقع الحادث"
    if place.startswith("طريق "):
        return f"على ({place})"
    return f"على (طريق {place})"


def _narrative_vehicle_label(vehicle: dict) -> str:
    raw = str((vehicle or {}).get("نوع المركبة") or "مركبة")
    flat = re.sub(r"[()]", " ", raw)
    flat = re.sub(r"\s+", " ", flat).strip() or "مركبة"
    model = str((vehicle or {}).get("الموديل") or (vehicle or {}).get("موديل") or "").strip()
    if model and "موديل" not in flat and model not in flat:
        flat = f"{flat} موديل {model}"
    plate = str((vehicle or {}).get("رقم اللوحة") or "").strip()
    if plate:
        return f"{flat} لوحة رقم ({plate})"
    return flat


def _narrative_party_clause(slot: int, parties: list[dict]) -> str:
    party = _driver_party_for_slot(slot, parties)
    name = str((party or {}).get("الاسم") or "").strip()
    vehicle = _vehicle_for_party_index(slot, parties)
    label = _narrative_vehicle_label(vehicle)
    ordinal = _narrative_ordinal_ar(slot)
    party_ord = _NARRATIVE_PARTY_ORDINAL.get(slot, str(slot))
    driver = f"بقيادة الطرف {party_ord} السائق / {name}" if name else "بقيادة قائدها"
    companions = []
    for companion in parties:
        if not isinstance(companion, dict) or companion is party:
            continue
        if not _is_companion_role(companion.get("المشاركة")):
            continue
        if _lookup_companion_vehicle_ordinal(companion, parties) != int(slot):
            continue
        companion_name = str(companion.get("الاسم") or "").strip()
        companions.append(f"المرافق / {companion_name}" if companion_name else "المرافق")
    companion_bit = (" وبرفقته " + "، و".join(companions)) if companions else ""
    driver_count = len([
        row for row in parties
        if isinstance(row, dict) and not _is_non_driver_role(row.get("المشاركة"))
        and (str(row.get("الاسم") or "").strip() or str(row.get("المشاركة") or "").strip())
    ])
    vehicle_word = "المركبة" if driver_count <= 1 else f"المركبة {ordinal}"
    if driver_count <= 1 and name:
        driver = f"بقيادة السائق / {name}"
    return f"{vehicle_word} {label} {driver}{companion_bit}"


def _narrative_outcome(parties: list[dict]) -> str:
    bits = []
    for party in parties:
        if not isinstance(party, dict):
            continue
        name = str(party.get("الاسم") or "").strip()
        role = str(party.get("المشاركة") or "").strip()
        health = str(party.get("الحالة") or "").strip()
        if not name and not health:
            continue
        who = name or role or "أحد الأطراف"
        if any(token in health for token in ("متوف", "وفاة")):
            bits.append(f"وفاة {who}")
        elif "مصاب" in health:
            bits.append(f"إصابة {who}")
    if not bits:
        return ""
    if len(bits) == 1:
        return f"وأسفر الحادث عن {bits[0]}"
    return "وأسفر الحادث عن " + "، و".join(bits[:-1]) + f"، و{bits[-1]}"


def _narrative_ratios() -> tuple[int, int]:
    try:
        resolved = resolve_liability_ratios_from_session(update_widget_state=False)
        return int(resolved[1] or 0), int(resolved[4] or 0)
    except Exception:
        pass
    try:
        first = int(st.session_state.get("p1_ratio") or 0)
    except (TypeError, ValueError):
        first = 0
    try:
        second = int(st.session_state.get("p2_ratio") or 0)
    except (TypeError, ValueError):
        second = 0
    return first, second


def generate_full_accident_narrative(selected_article_ids=None, **_kwargs) -> str:
    """فقرة مرورية جنائية واحدة: مسار، خطر، سبب حركي، استقرار كروكي، ثم المخالفات الإدارية."""
    selected_ids = list(selected_article_ids if selected_article_ids is not None else (st.session_state.get("selected_articles") or []))
    aliases = globals().get("_TRAFFIC_ARTICLE_ID_ALIASES") or {}
    norm_ids = []
    for aid in selected_ids:
        aid = aliases.get(aid, aid)
        if aid in TRAFFIC_LAW_BY_ID and aid not in norm_ids:
            norm_ids.append(aid)
    try:
        norm_ids = list(expand_article_ids(norm_ids))
    except Exception:
        pass
    selected_articles = [TRAFFIC_LAW_BY_ID[aid] for aid in norm_ids if aid in TRAFFIC_LAW_BY_ID]
    parties = [p for p in (st.session_state.get("parties") or []) if isinstance(p, dict)]
    vehicles = [v for v in (st.session_state.get("vehicles") or []) if isinstance(v, dict)]
    quick = _narrative_quick_options_from_session()
    location = str(
        st.session_state.get("sketch_road_name")
        or _read_core_accident_value("p1_acc_location")
        or st.session_state.get("p1_acc_location")
        or ""
    ).strip()
    acc_type = str(st.session_state.get("p1_acc_type_choice") or st.session_state.get("p1_acc_type") or "").strip()
    direction = str(quick.get("direction") or "").strip()
    maneuver = str(quick.get("maneuver") or "").strip()
    impact = str(quick.get("impact") or "").strip()
    cause = str(st.session_state.get("p1_acc_cause") or "").strip()
    road = _narrative_road_phrase(location)
    first_vehicle = _narrative_party_clause(1, parties)
    _driver_n = len([
        p for p in parties
        if isinstance(p, dict) and not _is_non_driver_role(p.get("المشاركة"))
        and (str(p.get("الاسم") or "").strip() or str(p.get("المشاركة") or "").strip())
    ])
    second_vehicle = _narrative_party_clause(2, parties) if _driver_n >= 2 else ""
    pedestrian = next((p for p in parties if _is_pedestrian_party(p)), None)
    pedestrian_name = str((pedestrian or {}).get("الاسم") or "").strip()
    pedestrian_who = f"عابر الطريق المشاة / {pedestrian_name}" if pedestrian_name else "عابر الطريق المشاة"
    if not direction and any(token in f"{cause} {maneuver}" for token in ("تقاطع", "أفضل", "فرعي", "رئيسي")):
        direction = TRAVEL_DIRECTION_OPTIONS[0]
    causal: list[str] = []
    administrative: list[str] = []
    if cause and not _narrative_is_admin(cause):
        causal.append(cause)
    elif cause:
        administrative.append(cause)
    if maneuver and maneuver not in {"دهس مشاة", "اصطدام بجسم ثابت", "انقلاب"} and not _narrative_is_admin(maneuver):
        causal.append(maneuver)
    for article in selected_articles:
        phrase = _article_action_phrase(article)
        aid = str(article.get("id") or "")
        if not phrase:
            continue
        if _narrative_is_admin(phrase, aid):
            administrative.append(phrase)
        else:
            causal.append(phrase)
    for vehicle in vehicles:
        insurance = str(vehicle.get("التأمين") or "")
        if "غير مؤمن" in insurance or "بدون تأمين" in insurance:
            plate = str(vehicle.get("رقم اللوحة") or "").strip()
            plate_bit = f" لوحة رقم ({plate})" if plate else ""
            administrative.append(
                f"عدم وجود تأمين سارٍ على المركبة {_narrative_vehicle_label(vehicle)}"
                if plate
                else "عدم وجود تأمين سارٍ على المركبة"
            )
    causal = _narrative_unique(causal)
    administrative = _narrative_unique(administrative, semantic=False)
    if any("تأمين" in item and "لوحة" in item for item in administrative):
        administrative = [item for item in administrative if not ("تأمين" in item and "لوحة" not in item)]
    causal = [item for item in causal if not any(_narrative_same_meaning(item, admin) for admin in administrative)]
    primary = causal[0] if causal else ""
    secondary = next((item for item in causal[1:] if not _narrative_same_meaning(item, primary)), "")
    ratio_1, ratio_2 = _narrative_ratios()
    higher = 1 if ratio_1 >= ratio_2 else 2
    lower = 2 if higher == 1 else 1
    if "عدم سيطر" in secondary and ((lower == 2 and ratio_2 <= 0) or (lower == 1 and ratio_1 <= 0)):
        secondary = ""
    if "عدم سيطر" in primary and ratio_1 <= 0 and ratio_2 > 0:
        primary, secondary = secondary or primary, ""
    impact_bit = f" في {impact}" if impact else ""
    if acc_type == "دهس مشاة" or pedestrian:
        motion = (
            f"{road}، كانت {first_vehicle} سائرة في مسارها، "
            f"ودخل {pedestrian_who} نهر الطريق حتى التقى بالمركبة{impact_bit}"
        )
        result = f"فوقع الالتقاء بين المركبة و{pedestrian_who} في نهر الطريق"
    elif acc_type == "انقلاب" or "منفرد" in direction or (not second_vehicle and "حيوان" not in acc_type and "جسم" not in acc_type):
        motion = f"{road}، كانت {first_vehicle} سائرة في مسارها المنفرد"
        result = "فاختلت سيطرتها وانقلبت حتى استقرت في موضعها النهائي"
        if "جسم" in acc_type or maneuver == "اصطدام بجسم ثابت":
            result = "فاعترضها جسم ثابت في حرم الطريق وارتطمت به حتى استقرت في موضعها النهائي"
        elif _session_accident_is_stray_animal() or "حيوان" in acc_type:
            result = "فاعترضها حيوان سائب في حرم الطريق وارتطمت به حتى استقرت في موضعها النهائي"
    elif "فرعي" in direction:
        motion = (
            f"{road}، كانت {first_vehicle} قادمة من الطريق الفرعي نحو الطريق الرئيسي، "
            f"بينما كانت {second_vehicle} سائرة على الطريق الرئيسي في مسارها النظامي"
        )
        result = f"فوقع الالتقاء بين المركبتين{impact_bit}"
    elif "رباعي" in direction:
        motion = (
            f"{road}، اقتربت {first_vehicle} و{second_vehicle} من تقاطع رباعي متكافئ من اتجاهين متقاطعين"
        )
        result = f"فنشأ الالتقاء داخل التقاطع{impact_bit}"
    elif "أمام وخلف" in direction or "خلفي" in maneuver:
        motion = f"{road}، كانت {first_vehicle} تسير خلف {second_vehicle} في المسار نفسه"
        result = f"فوقع الاصطدام من الخلف{impact_bit}"
    elif "متجاور" in direction or "جانبي" in maneuver:
        motion = f"{road}، كانت {first_vehicle} و{second_vehicle} تسيران في اتجاه واحد على مسارين متجاورين"
        result = f"فوقع الاصطدام الجانبي بينهما{impact_bit}"
    elif "دوار" in direction:
        motion = f"{road}، دخلت {first_vehicle} منطقة دوران الدوار بينما كانت {second_vehicle} داخل منطقة الدوران"
        result = f"فوقع الالتقاء داخل الدوار{impact_bit}"
    elif "متقابل" in direction or "وجهاً" in maneuver:
        motion = f"{road}، كانت {first_vehicle} و{second_vehicle} تسيران باتجاهين متقابلين على طريق مفرد"
        result = f"فوقع التصادم الأمامي بينهما{impact_bit}"
    elif second_vehicle:
        motion = f"{road}، كانت {first_vehicle}، بينما كانت {second_vehicle}"
        result = f"فوقع الالتقاء بين المركبتين{impact_bit}"
    else:
        motion = f"{road}، كانت {first_vehicle} سائرة في مسارها"
        result = f"فوقع الحادث{impact_bit}"
    if not second_vehicle and ratio_1 > 0:
        fault = (
            f"ونشأ الخطر في المسافة الحرجة بسبب {primary or 'انحراف المركبة أو فقد السيطرة عليها'} من قائد المركبة"
        )
    elif not second_vehicle and ratio_1 <= 0:
        fault = "ونشأ الحادث عن عارض مفاجئ أو سبب خارجي لا يد لقائد المركبة فيه"
    elif ratio_1 > 0 and ratio_2 <= 0:
        fault = (
            f"ونشأ الخطر في المسافة الحرجة بسبب {primary or 'اعتراض المركبة الأولى للمسار'} من قائد المركبة الأولى، "
            "ففوجئ قائد المركبة الثانية وهو سالك مساره النظامي باعتراض المركبة الأولى دون تمكنه من تلافي الاصطدام"
        )
    elif ratio_2 > 0 and ratio_1 <= 0:
        fault = (
            f"ونشأ الخطر في المسافة الحرجة بسبب {primary or 'اعتراض المركبة الثانية للمسار'} من قائد المركبة الثانية، "
            "ففوجئ قائد المركبة الأولى وهو سالك مساره النظامي بذلك الاعتراض دون تمكنه من تلافي الاصطدام"
        )
    elif ratio_1 > 0 and ratio_2 > 0 and secondary:
        fault = (
            f"ونشأ الخطر في المسافة الحرجة بسبب {primary} من قائد المركبة {_narrative_ordinal_ar(higher)}، "
            f"واقترن ذلك بالتقصير التفاعلي لقائد المركبة {_narrative_ordinal_ar(lower)} المتمثل في {secondary}"
        )
    elif primary:
        fault = f"ونشأ الخطر في المسافة الحرجة بسبب {primary}"
    else:
        fault = "ونشأ الخطر في المسافة الحرجة قبيل نقطة الالتقاء"
    if second_vehicle:
        settle = (
            "وبعد الارتطام استمرت حركة المركبات وفق محصلة الدفع الحركي وزاوية الاصطدام حتى استقرارها "
            "في موضعها النهائي الموقّع بالأبعاد والاتجاهات في الرسم الكروكي المعتمد بالصفحة رقم (٢)"
        )
    else:
        settle = (
            "وبعد وقوع الحادث استقرت المركبة في موضعها النهائي الموقّع بالأبعاد والاتجاهات "
            "في الرسم الكروكي المعتمد بالصفحة رقم (٢)"
        )
    outcome = _narrative_outcome(parties)
    admin_tail = ""
    if administrative:
        joined_admin = "، و".join(administrative)
        admin_tail = f"، كما تبيّن من التدقيق النظامي {joined_admin} وقت وقوع الحادث"
    narrative = "، ".join(
        part.strip(" ،")
        for part in (motion, fault, result, settle, outcome)
        if str(part or "").strip()
    ).rstrip(" ،.")
    narrative = f"{narrative}{admin_tail}."
    narrative = _scrub_regulation_phrasing(_strip_doubt_or(narrative))
    narrative = narrative.replace("على طريق / موقع", "على").replace("وفي المقابل / المسار الآخر", "بينما")
    narrative = re.sub(r"وبصحبته\s*\(\d+\)\s*من المرافقين[^،.]*", "", narrative)
    narrative = re.sub(r"\(?\s*\d{1,3}\s*%\s*\)?", "", narrative)
    narrative = re.sub(r"\s{2,}", " ", narrative)
    narrative = re.sub(r"\s+([،.])", r"\1", narrative)
    narrative = re.sub(r"،\s*،", "،", narrative)
    if not _accident_involves_pedestrians():
        narrative = re.sub(r"و?تعريض\s+المشاة\s+للخطر", "", narrative)
    return narrative.replace("\n", " ").strip()


def _unified_inspection_paragraph() -> str:
    from inspection_studio import compose_unified_inspection

    return compose_unified_inspection()


def apply_full_accident_narrative(*, force: bool = False, selected_article_ids=None) -> str:
    """اكتب الصياغة المدمجة للمعيانة وكيفية الوقوع في الحقل الموحد."""
    text = _unified_inspection_paragraph() or generate_full_accident_narrative(selected_article_ids)
    if not text:
        return ""
    text = re.sub(r"\s+", " ", text).strip()
    if force:
        try:
            st.session_state["technical_description_is_manual"] = False
            st.session_state["p1_inspection_notes_is_manual"] = False
        except Exception:
            pass
        _write_tab3_saved_text("technical_description", text, mark_manual=False)
        _bump_tab3_text_rev("technical_description")
        st.session_state["p1_inspection_notes"] = text
    else:
        _set_tab3_generated_text("technical_description", text)
        if not st.session_state.get("p1_inspection_notes_is_manual"):
            st.session_state["p1_inspection_notes"] = text
    return text

def generate_accident_report_fields(selected_article_ids):
    """توليد كيفية الوقوع الكاملة والنصوص الحرفية لتحديد المسؤولية — نتائج الحادث من الأطراف/المركبات."""
    selected_ids = list(selected_article_ids or [])
    selected_articles = [article for article in TRAFFIC_LAW_ARTICLES if article["id"] in set(selected_ids)]
    if not selected_articles:
        full = generate_full_accident_narrative([])
        return {
            "resultsText": "",
            "technicalDraftText": full,
            "legalOpinionText": "",
            "hasCriminalSuspicion": False,
        }
    has_criminal_suspicion = any(article["isQuasiCriminal"] for article in selected_articles)
    technical_draft_text = generate_full_accident_narrative(list(selected_ids))
    # نص حرفي للمواد المختارة فقط — بلا عبارات إنشائية عامة أو مواد افتراضية
    legal_opinion_text = "\n".join(_literal_conviction_texts(selected_ids))
    return {
        "resultsText": "",
        "technicalDraftText": technical_draft_text,
        "legalOpinionText": legal_opinion_text,
        "hasCriminalSuspicion": has_criminal_suspicion,
    }

ACTIONS_SCENARIOS = {
    "1. صلح وتنازل ميداني نهائي": (
        "تم إفهام الأطراف بحقوقهم النظامية، وانتهى الحادث بالصلح والتنازل الخطي التام بين الطرفين في الموقع دون أي مطالبات مالية أو حقوقية، وأُخلي سبيل الأطراف والمركبات."
    ),
    "2. إحالة للتقدير وشركة التأمين (تأمين ساري)": (
        "تم استكمال إجراءات المعاينة والرسم الكروكي، وإشعار الأطراف بمراجعة مركز تقدير أضرار المركبات (تقدير) ومطالبة شركة التأمين إلكترونياً بالحق الخاص."
    ),
    "3. عدم وجود تأمين / تعذر الصلح (إحالة للمحكمة المرورية)": (
        "لعدم وجود تأمين ساري وتعذر الصلح، تم توجيه المتضرر لمركز التقدير لتثبيت قيمة التلفيات، واستكمال أوراق المعاملة لإحالتها إلى المحكمة المختصة (الدائرة المرورية) للفصل في الحق الخاص."
    ),
    "4. حادث إصابات (إسعاف وطلب تقارير طبية)": (
        "تم إسعاف المصابين عبر الهلال الأحمر إلى المستشفى، ومخاطبة المستشفى لتزويدنا بالتقرير الطبي الأولي والنهائي موضحاً به مدة الشفاء، واتخاذ الإجراء النظامي بحق المتسبب (توقيف / كفالة نظامية)."
    ),
    "5. حادث وفاة (إيداع الجثمان وتوقيف وإحالة للنيابة العامة)": (
        "تمت معاينة الموقع ونقل الجثمان إلى ثلاجة الموتى بالمستشفى، وتوقيف السائق المتسبب وحجز المركبات، والرفع بملف القضية كاملاً إلى النيابة العامة بحكم الاختصاص للنظر في الحقين العام والخاص."
    ),
    "6. حادث دهس مشاة": (
        "تم نقل المصاب للمستشفى وطلب التقرير الطبي، ومعاينة نقطة الاصطدام ومسار العبور، وضبط أقوال السائق والشهود ومراجعة الكاميرات المحيطة بالموقع."
    ),
    "7. مخالفة جسيمة موجبة للتوقيف والحق العام (عكس سير / قطع إشارة / تجاوز خاطئ / تفحيط)": (
        "نظراً لارتكاب مخالفة مرورية جسيمة عرضت السلامة العامة للخطر، تم إيقاف السائق المتسبب وحجز المركبة وتطبيق المخالفة النظامية، وإحالة الأوراق لجهة الاختصاص للنظر في الحق العام."
    ),
    "8. اشتباه حالة غير طبيعية أو شبهة جنائية / مضبوطات": (
        "للاشتباه بوضع غير طبيعي أو شبهة جنائية، تم التحفظ الفوري على الأطراف والمركبة وتحرير محضر ضبط بالموجودات، وإحالة السائق للفحص الطبي المخبري وتسليم القضية لجهة الاختصاص (الشرطة / مكافحة المخدرات) مع حفظ الشق المروري."
    ),
    "9. هروب طرف من موقع الحادث (تعميم وبحث وتحري)": (
        "نظراً لهروب أحد أطراف الحادث من الموقع، تم تدوين الأوصاف والمعلومات المتوفرة ومراجعة كاميرات المراقبة، ومخاطبة العمليات للتعميم عن المركبة والبحث والتحري لضبط السائق الهارب."
    ),
    "10. عهدة رسمية أو عسكرية بحوزة أحد الأطراف (سلاح / أجهزة / مناظير)": (
        "تبين أن أحد الأطراف بالزي الرسمي وبحوزته عهدة رسمية (سلاح شخصي / ذخيرة / جهاز اتصال)، وتم جردها والتحفظ عليها بموجب محضر رسمي وتسليمها لمندوب مرجعه الرسمي."
    ),
    "11. طرف مركبة حكومية / رسمية": (
        "نظراً لكون إحدى المركبات حكومية، تم إشعار الجهة الرسمية التابع لها السائق لحضور مندوبها وحصر التلفيات واستكمال الإجراءات المتبعة لمركبات الدولة."
    ),
    "12. تلفيات ممتلكات عامة أو خاصة (عمود إنارة / كهرباء / سياج / لوحة إرشادية)": (
        "تم حصر التلفيات الواقعة على الممتلكات العامة/الخاصة بالمحضر، ومخاطبة الجهة المتضررة (البلدية / شركة الكهرباء / وزارة النقل / المالك) لتقدير قيمة التلفيات ومطالبة المتسبب أو التأمين بها."
    ),
    "13. حادث مفرد لطرف واحد (انقلاب / انحراف / ارتطام بجبل أو عائق ثابت)": (
        "تمت معاينة الموقع وتبين أنه حادث مفرد دون اشتراك طرف آخر أو وجود شبهة جنائية، وتم حصر التلفيات ورفع المركبة لتأمين سلامة الطريق."
    ),
    "14. ارتطام بحيوان سائب (إبل / ماشية)": (
        "تمت معاينة الموقع وتحديد زمن وقوع الحادث وحرم الطريق، والتحري عن مالك الحيوان السائب (عبر الوسم أو الشريحة) لاستدعائه وتطبيق التعليمات واللوائح المنظمة لذلك."
    ),
    "15. قيادة حدث (صغير سن) أو غير مؤهل للقيادة": (
        "تم رصد مخالفة عدم وجود رخصة قيادة، واستدعاء ولي أمر الحدث / مالك المركبة وأخذ الإقرارات والكفالة النظامية (أو الإحالة لدار الملاحظة الاجتماعية في الحوادث الجسيمة)."
    ),
    "16. حجز المركبات بالسطحة وإخلاء الطريق": (
        "تم رفع المركبات المتضررة بواسطة السطحة وإيداعها حجز المرور لعدم صلاحيتها للسير أو لوجود مطالبة قائمة، وإزالة مخلفات الحادث وإعادة فتح الحركة المرورية."
    ),
    "17. تضرر بضائع أو حمولات منقولة (شاحنات)": (
        "تم إثبات حالة الحمولة المتضررة في المحضر وإشعار مالك البضاعة / الناقل لاستكمال إجراءات التقدير والتأمين، وتأمين نقل الحمولة من نهر الطريق."
    ),
    "18. تعذر سحب المركبة أو انتشالها لقاء سقوطها من مرتفع": (
        "تعذر سحب المركبة أو انتشالها من موقع استقرارها وقت المعاينة لقاء سقوطها من مرتفع شديد الوعورة وصعوبة وصول آليات السحب والرفع إليها، وجرى إثبات الحالة في الموقع واتخاذ الإجراءات النظامية اللازمة."
    ),
    "19. عمل محضر مشترك مع الدفاع المدني": (
        "جرى الشخوص لموقع الحادث ومباشرته بالاشتراك مع فرقة الدفاع المدني المختصة، وتم عمل محضر مشترك مع الدفاع المدني يتضمن وقائع الحالة والإجراءات المتخذة في الموقع وإرفاقه بأوراق المعاملة."
    ),
    "20. إيداع جثمان المتوفى بثلاجة الموتى بالمستشفى": (
        "تم إيداع جثمان المتوفى بثلاجة الموتى بالمستشفى وإثبات ذلك في أوراق المعاملة."
    ),
    "21. عمل خطاب كشف طبي على الجثمان للمتوفين": (
        "تم عمل خطاب كشف طبي على الجثمان للمتوفى وإرفاقه بأوراق المعاملة."
    ),
    "22. حصر وتحريز المتعلقات الشخصية للمتوفى بمحضر رسمي": (
        "تم حصر وتحريز المتعلقات الشخصية للمتوفى بمحضر رسمي وإرفاقه بأوراق المعاملة."
    ),
    "23. إشعار ذوي المتوفى وطلب صك حصر الورثة والوكالة الشرعية": (
        "تم إشعار ذوي المتوفى وطلب صك حصر الورثة والوكالة الشرعية لاستكمال الإجراءات النظامية."
    ),
    "24. إشعار النيابة العامة والجهات المختصة بوقوع حادث وفاة": (
        "تم إشعار النيابة العامة والجهات المختصة بوقوع حادث وفاة واستكمال اللازم نظاماً."
    ),
    "25. إصدار خطاب تسليم الجثمان وتصريح الدفن بعد الكشف الطبي": (
        "تم إصدار خطاب تسليم الجثمان وتصريح الدفن بعد الكشف الطبي."
    ),
    "26. انقضاء الدعوى الجزائية العامة لوفاة المتسبب في الحادث": (
        "تقرر انقضاء الدعوى الجزائية العامة لوفاة المتسبب في الحادث وفق الموجب النظامي."
    ),
    "27. تسليم المركبة لمالكها أو من ينوب عنه نظاماً": (
        "تم تسليم المركبة لمالكها أو من ينوب عنه نظاماً بموجب محضر تسليم رسمي بعد انتهاء المعاينة واستكمال الإجراءات النظامية."
    ),
    "28. تسليم مركبة المتوفى لذويه / الوكيل الشرعي": (
        "تم تسليم مركبة المتوفى لذويه (أو الوكيل الشرعي) بموجب محضر تسليم رسمي بعد انتهاء المعاينة واستكمال الإجراءات النظامية."
    ),
    FLEEING_DEATH_ACTION_KEY: FLEEING_DEATH_ACTION_TEXT,
    "30. تسليم جثمان المتوفى (مقيم/أجنبي) وترحيله إلى بلاده لدفنه": (
        "إيداع جثمان المتوفى ثلاجة الموتى بالمستشفى واستكمال الكشف الطبي الشرعي، "
        "والتنسيق مع سفارة بلاده ووكيله الشرعي لتسليم الجثمان وإصدار خطاب عدم الممانعة "
        "لإنهاء إجراءات شحنه وترحيله إلى بلاده لدفنه هناك بناءً على رغبة ذويه وفق الأنظمة والتعليمات، "
        "مع استيفاء صك حصر الورثة والوكالة الشرعية المصدقة لحفظ الحق الخاص."
    ),
}

FATALITY_ACTION_NUMBERS = set(range(20, 27)) | {30}

def _accident_deaths_count() -> int:
    try:
        return int(st.session_state.get("p1_acc_deaths") or 0)
    except (TypeError, ValueError):
        return 0

def _action_key_number(key) -> int:
    try:
        head = str(key or "").strip().split(".", 1)[0].strip()
        return int(head)
    except (TypeError, ValueError):
        return -1

def pluralize_fatality_action_text(text: str, deaths_count: int = None) -> str:
    """ذكاء لغوي لجمع صياغات بنود الوفيات 20–26 عند عدد الوفيات ≥ 2."""
    if deaths_count is None:
        deaths_count = _accident_deaths_count()
    out = str(text or "")
    if int(deaths_count or 0) < 2:
        return out
    # الأطول أولاً حتى لا يُكسر «جثمان المتوفى» إلى «جثمان المتوفين»
    out = out.replace("جثمان المتوفى", "جثامين المتوفين")
    out = out.replace("للمتوفى", "للمتوفين")
    out = out.replace("المتوفى", "المتوفين")
    return out

def action_scenario_text(key: str, deaths_count: int = None) -> str:
    raw = ACTIONS_SCENARIOS.get(key, "")
    if _action_key_number(key) in FATALITY_ACTION_NUMBERS:
        return pluralize_fatality_action_text(raw, deaths_count)
    return raw


def _normalize_procedure_body(line: str) -> str:
    s = str(line or "").strip()
    s = re.sub(r"^\d+\s*[-–—.)]\s*", "", s).strip()
    return s


def _parse_procedure_bodies(text: str) -> list[str]:
    return [
        body
        for body in (_normalize_procedure_body(raw) for raw in str(text or "").splitlines())
        if body
    ]


def _format_procedure_bodies(bodies: list[str]) -> str:
    lines = []
    seen = set()
    for body in bodies or []:
        clean = _normalize_procedure_body(body)
        if not clean:
            continue
        sig = re.sub(r"\s+", " ", clean)
        if sig in seen:
            continue
        seen.add(sig)
        lines.append(f"{len(lines) + 1}- {clean}")
    return "\n".join(lines)



def _procedures_text_maps() -> tuple[dict, dict, dict]:
    """خرائط كاملة: مفتاح→نص رسمي، نص→مفتاح، رقم→مفتاح."""
    by_key: dict[str, str] = {}
    by_body: dict[str, str] = {}
    by_num: dict[int, str] = {}
    if "ACTIONS_SCENARIOS" not in globals():
        return by_key, by_body, by_num
    deaths_count = _accident_deaths_count()
    for key in ACTIONS_SCENARIOS.keys():
        body = _normalize_procedure_body(action_scenario_text(key, deaths_count))
        if not body:
            continue
        by_key[key] = body
        by_body[body] = key
        num = _action_key_number(key)
        if num >= 0:
            by_num[num] = key
    return by_key, by_body, by_num


def _smart_merge_procedures_text(prev_keys, new_keys, current_text: str) -> str:
    """دمج ذكي مع القفل اليدوي: إضافة/حذف وفق prev_selected_procs مع إعادة ترقيم."""
    by_key, _by_body, _by_num = _procedures_text_maps()
    prev_list = [k for k in (prev_keys or []) if k in by_key]
    new_list = [k for k in (new_keys or []) if k in by_key]
    prev_set = set(prev_list)
    new_set = set(new_list)
    removed = prev_set - new_set
    added = [k for k in new_list if k not in prev_set]
    remove_bodies = {by_key[k] for k in removed if k in by_key}
    kept = [
        body
        for body in _parse_procedure_bodies(current_text)
        if body not in remove_bodies
    ]
    existing = set(kept)
    for key in added:
        body = by_key.get(key) or ""
        if body and body not in existing:
            kept.append(body)
            existing.add(body)
    return _format_procedure_bodies(kept)


def _append_missing_selected_procedures_once() -> bool:
    """إلحاق مرة عند التحميل إن كان الإجراء محدداً ونصّه غير موجود (حتى مع is_manual)."""
    if st.session_state.get("_persisted_actions_locked") or _procedures_is_manual():
        st.session_state["_procedures_once_append_done"] = True
        return False
    if st.session_state.get("_procedures_once_append_done"):
        return False
    st.session_state["_procedures_once_append_done"] = True
    _ensure_procedures_defaults()
    by_key, _by_body, _by_num = _procedures_text_maps()
    selected = [
        key
        for key in (st.session_state.get("selected_actions_multi") or [])
        if key in by_key
    ]
    if not selected:
        st.session_state[PREV_SELECTED_PROCS] = list(selected)
        return False
    current = str(st.session_state.get(SAVED_PROCEDURES_TEXT) or "")
    bodies = _parse_procedure_bodies(current)
    existing = set(bodies)
    changed = False
    for key in selected:
        body = by_key.get(key) or ""
        if body and body not in existing:
            bodies.append(body)
            existing.add(body)
            changed = True
    if changed:
        merged = _format_procedure_bodies(bodies)
        _write_saved_procedures(
            merged,
            mark_manual=True if _procedures_is_manual() else None,
            bump_rev=False,
            sync_widget=True,
        )
    if not st.session_state.get(PREV_SELECTED_PROCS):
        st.session_state[PREV_SELECTED_PROCS] = list(selected)
    if not st.session_state.get(PREV_ACTIONS_SELECTION):
        st.session_state[PREV_ACTIONS_SELECTION] = list(selected)
    return changed


def sync_selected_actions():
    """on_change للقائمة: أعد التوليد فقط عند تغيّر الاختيار الفعلي؛ مع القفل ادمج البنود الجديدة فقط."""
    _ensure_procedures_defaults()
    if isinstance(st.session_state.get("selected_actions_multi"), list):
        st.session_state["_persisted_selected_actions"] = list(st.session_state.get("selected_actions_multi") or [])
    allowed = set(_filter_actions_options_for_case(list(ACTIONS_SCENARIOS.keys()))) if "ACTIONS_SCENARIOS" in globals() else set()
    new_keys = [
        key
        for key in (st.session_state.get("selected_actions_multi") or [])
        if "ACTIONS_SCENARIOS" in globals() and key in ACTIONS_SCENARIOS and key in allowed
    ]
    prev_keys = list(
        st.session_state.get(PREV_ACTIONS_SELECTION)
        or st.session_state.get(PREV_SELECTED_PROCS)
        or []
    )
    if tuple(prev_keys) == tuple(new_keys):
        return
    if _procedures_is_manual():
        current = str(
            st.session_state.get(ACTIONS_FINAL_TEXT)
            or st.session_state.get(SAVED_PROCEDURES_TEXT)
            or ""
        )
        merged = _smart_merge_procedures_text(prev_keys, new_keys, current)
        if merged != current:
            _write_saved_procedures(merged, mark_manual=True, bump_rev=False, sync_widget=True)
    else:
        text = _build_procedures_text_from_selection(new_keys)
        _write_saved_procedures(text, mark_manual=False, bump_rev=False, sync_widget=True)
    st.session_state[PREV_SELECTED_PROCS] = list(new_keys)
    st.session_state[PREV_ACTIONS_SELECTION] = list(new_keys)
    try:
        sync_permanent_form_data(reason="procedures_multiselect")
    except Exception:
        pass

flush_pending_casualty_actions()

VEHICLE_ARRIVAL_OPTIONS = (
    "مستقرة في موضعها النهائي داخل نهر الطريق",
    "مستقرة خارج نهر الطريق على الكتف الترابي",
    "إحدى المركبات مستقرة بالطريق والأخرى خارج المسار",
    "منقلبة ومستقرة في موضعها النهائي بالموقع",
    "تم تحريكها لكتف الطريق لتأمين الحركة المرورية",
)
CASUALTY_ARRIVAL_OPTIONS = (
    "لا توجد إصابات بشرية والأطراف متواجدون بالموقع بحالة سليمة",
    "المصابون في الموقع وجرى إسعافهم عبر الهلال الأحمر للمستشفى",
    "تم إسعاف المصابين ونقلهم للمستشفى قبل وصول الدورية",
    "وجود حالة وفاة في الموقع ومصابين جرى إسعافهم ونقلهم للمستشفى",
    "وجود حالة وفاة في الموقع جرى التحفظ عليها واستكمال إجراءات النقل الرسمي",
    "تم نقل المتوفى والمصابين من الموقع عبر الفرق الإسعافية للمستشفى",
)
ANIMAL_ARTICLE_IDS = frozenset({
    "art_50_1_9_animals_away",
    "art_60_animals",
    "art_60_5_animal_liability",
    "art_62_2_3_animals_road",
})


def _clock_minutes(raw) -> int | None:
    parsed = parse_time_string(str(raw or ""))
    if not parsed:
        return None
    hour, minute, period = parsed
    try:
        hour_i = int(hour)
        minute_i = int(minute)
    except (TypeError, ValueError):
        return None
    hour_i = hour_i % 12
    if str(period) == "م":
        hour_i += 12
    return hour_i * 60 + minute_i


def _suggested_response_minutes() -> int:
    report_m = _clock_minutes(st.session_state.get("p1_report_time"))
    dispatch_m = _clock_minutes(st.session_state.get("p1_dispatch_time"))
    if report_m is None or dispatch_m is None:
        return 10
    diff = dispatch_m - report_m
    if diff < 0:
        diff += 24 * 60
    if diff <= 0:
        return 10
    return int(diff)


def _party_health_counts() -> tuple[int, int]:
    injuries = 0
    deaths = 0
    rows = st.session_state.get("p1_parties_records") or st.session_state.get("parties") or []
    for row in rows:
        if not isinstance(row, dict):
            continue
        health = str(row.get("الحالة") or row.get("الحالة الصحية") or "").strip()
        if any(token in health for token in ("متوف", "وفاة", "متوفى")):
            deaths += 1
        elif "مصاب" in health:
            injuries += 1
    return injuries, deaths


def _suggested_casualty_arrival() -> str:
    injuries, deaths = _party_health_counts()
    if deaths and injuries:
        return CASUALTY_ARRIVAL_OPTIONS[3]
    if deaths:
        return CASUALTY_ARRIVAL_OPTIONS[4]
    if injuries:
        return CASUALTY_ARRIVAL_OPTIONS[1]
    return CASUALTY_ARRIVAL_OPTIONS[0]


def _session_accident_is_stray_animal() -> bool:
    blob = " ".join(
        str(st.session_state.get(key) or "")
        for key in (
            "p1_acc_type_choice",
            "p1_acc_type",
            "p1_acc_cause",
            "saved_acc_cause",
        )
    )
    return ("حيوان" in blob) or ("مواشي" in blob)


def _line_is_stray_animal_statute(text: str) -> bool:
    raw = str(text or "")
    markers = (
        "يحظر ترك هذه الحيوانات قرب الطريق",
        "50/1/9",
        "ترك الحيوانات قرب",
        "art_50_1_9_animals_away",
    )
    if any(marker in raw for marker in markers):
        return True
    return "حيوان" in raw and ("حرم الطريق" in raw or "سائب" in raw or "بدون حراسة" in raw)


def _strip_stray_animal_statute_text(text: str) -> str:
    if _session_accident_is_stray_animal():
        return str(text or "")
    kept = []
    for line in str(text or "").splitlines():
        if _line_is_stray_animal_statute(line):
            continue
        kept.append(line)
    cleaned = "\n".join(kept).strip()
    cleaned = cleaned.replace(
        "يحظر ترك هذه الحيوانات قرب الطريق بدون حراسة إلا إذا كانت مقيدة بإحكام وبعيدة عن حرم الطريق.",
        "",
    )
    return cleaned.strip()


def _sync_dispatch_quick_fields() -> None:
    time_sig = (
        str(st.session_state.get("p1_report_time") or ""),
        str(st.session_state.get("p1_dispatch_time") or ""),
    )
    if st.session_state.get("_p1_response_minutes_sig") != time_sig:
        st.session_state["p1_response_minutes"] = _suggested_response_minutes()
        st.session_state["_p1_response_minutes_sig"] = time_sig
    elif "p1_response_minutes" not in st.session_state:
        st.session_state["p1_response_minutes"] = 10
    try:
        current_minutes = int(st.session_state.get("p1_response_minutes"))
    except (TypeError, ValueError):
        current_minutes = 10
    if current_minutes < 0:
        st.session_state["p1_response_minutes"] = 10
    if st.session_state.get("p1_vehicles_arrival") not in VEHICLE_ARRIVAL_OPTIONS:
        st.session_state["p1_vehicles_arrival"] = VEHICLE_ARRIVAL_OPTIONS[0]
    casualty_sig = _party_health_counts()
    suggested = _suggested_casualty_arrival()
    if st.session_state.get("_p1_casualty_arrival_sig") != casualty_sig:
        if st.session_state.get("p1_casualty_arrival") not in CASUALTY_ARRIVAL_OPTIONS or not st.session_state.get("_p1_casualty_arrival_manual"):
            st.session_state["p1_casualty_arrival"] = suggested
        st.session_state["_p1_casualty_arrival_sig"] = casualty_sig
        st.session_state["_p1_casualty_arrival_manual"] = False
    elif st.session_state.get("p1_casualty_arrival") not in CASUALTY_ARRIVAL_OPTIONS:
        st.session_state["p1_casualty_arrival"] = suggested


def _mark_casualty_arrival_manual() -> None:
    st.session_state["_p1_casualty_arrival_manual"] = True


def _sync_unified_inspection_from_widget() -> None:
    text = re.sub(r"\s+", " ", str(st.session_state.get("p1_inspection_notes") or "")).strip()
    st.session_state["p1_inspection_notes"] = text
    st.session_state["p1_inspection_notes_is_manual"] = True
    if text:
        _write_tab3_saved_text("technical_description", text, mark_manual=True)
        st.session_state["_persisted_technical_description"] = text


def _render_inspection_dispatch_fields() -> None:
    """حقول البلاغ والانتقال والطقس والإضاءة والمعاينة مع الإبقاء على مفاتيح الحفظ."""
    ensure_core_accident_fields_from_vault()
    _sync_dispatch_quick_fields()
    st.subheader("البلاغ والانتقال والمعاينة الميدانية")
    _acc_weather_options = ["صحو", "غائم", "ممطر", "غبار / عوالق ترابية", "ضباب"]
    _lighting_options = ["نهار", "ليل مع إنارة", "ليل بدون إنارة", "غسق / فجر"]
    _report_source_options = ["بلاغ هاتفي", "مباشرة ميدانية", "غرفة العمليات", "دورية مرورية"]
    if st.session_state.get("p1_acc_weather_choice") not in _acc_weather_options:
        saved_weather = st.session_state.get("p1_acc_weather")
        if saved_weather in _acc_weather_options:
            st.session_state.p1_acc_weather_choice = saved_weather
        else:
            st.session_state.p1_acc_weather_choice = "صحو"
    if "p1_acc_cause" not in st.session_state:
        st.session_state.p1_acc_cause = str(_read_core_accident_value("p1_acc_cause") or "")
    r1, r2, r3 = st.columns(3, gap="medium")
    with r1:
        render_hijri_date_input("تاريخ ورود البلاغ", "p1_report_date", default_report_date_text())
    with r2:
        render_time_input("وقت ورود البلاغ", "p1_report_time", default_report_time_text())
    with r3:
        if st.session_state.get("p1_report_source") not in _report_source_options:
            st.session_state.p1_report_source = "مباشرة ميدانية"
        st.selectbox("مصدر البلاغ", _report_source_options, key="p1_report_source")
    render_time_input("وقت الانتقال للموقع", "p1_dispatch_time", default_report_time_text())
    d1, d2, d3 = st.columns(3, gap="medium")
    with d1:
        st.number_input(
            "الوقت المستغرق للوصول للموقع (بالدقائق)",
            min_value=0,
            max_value=24 * 60,
            step=1,
            key="p1_response_minutes",
            persist_state="session",
        )
    with d2:
        st.selectbox(
            "وضع المركبات عند الوصول للموقع",
            VEHICLE_ARRIVAL_OPTIONS,
            key="p1_vehicles_arrival",
            persist_state="session",
        )
    with d3:
        st.selectbox(
            "وضع المصابين والمتوفين عند الوصول",
            CASUALTY_ARRIVAL_OPTIONS,
            key="p1_casualty_arrival",
            persist_state="session",
            on_change=_mark_casualty_arrival_manual,
        )
    w1, w2, w3 = st.columns(3, gap="medium")
    with w1:
        st.selectbox("الطقس", _acc_weather_options, key="p1_acc_weather_choice")
        weather_choice = st.session_state.get("p1_acc_weather_choice")
        if weather_choice:
            st.session_state["p1_acc_weather"] = weather_choice
    with w2:
        if st.session_state.get("p1_acc_lighting") not in _lighting_options:
            st.session_state.p1_acc_lighting = "نهار"
        st.selectbox("الإضاءة", _lighting_options, key="p1_acc_lighting")
    with w3:
        st.text_input(
            "سبب الحادث الرئيسي (المختصر)",
            key="p1_acc_cause",
            on_change=_on_core_accident_field_change,
        )
    from inspection_studio import ensure_initial_inspection_draft, render_inspection_studio
    analysis_key = ""
    analysis_base = "https://api.groq.com/openai/v1"
    try:
        analysis_key = str(get_active_analysis_key() or "").strip()
        if analysis_key:
            analysis_base = _analysis_base_url(analysis_key)
    except Exception:
        analysis_key = ""
    ensure_initial_inspection_draft()
    render_inspection_studio(api_key=analysis_key, base_url=analysis_base)
    st.text_area(
        "المعاينة الميدانية وكيفية وقوع الحادث (الصياغة الفنية المدمجة)",
        key="p1_inspection_notes",
        height=220,
        persist_state="session",
        on_change=_sync_unified_inspection_from_widget,
    )


if st.session_state.active_tab in (MAIN_TAB_OPTIONS[2], MAIN_TAB_OPTIONS[4]):
    # قبل رسم أدوات المعاينة أو الرأي: أعد حقن المفاتيح الغائبة من الظل
    try:
        reinject_permanent_form_data()
    except Exception:
        pass
    _ensure_tab3_locked_text_defaults()
    try:
        _ensure_liability_ratio_defaults()
    except Exception:
        pass
    if st.session_state.get("acc_how_override"):
        override_text = st.session_state.pop("acc_how_override")
        if not _tab3_text_is_manual("technical_description"):
            kept_override = _extract_marked_block(_read_tab3_saved_text("technical_description"))
            _write_tab3_saved_text(
                "technical_description",
                _upsert_marked_block(override_text, kept_override),
                mark_manual=False,
            )
            _bump_tab3_text_rev("technical_description")
    if st.session_state.active_tab == MAIN_TAB_OPTIONS[4]:
        selected_law_ids = render_traffic_law_engine_ui()
    else:
        selected_law_ids = list(st.session_state.get("selected_articles") or [])
    # نفّذ توليداً معلّقاً من أزرار الإدراج إن تعذّر الاستدعاء المباشر
    if st.session_state.pop("_pending_full_narrative_force", None):
        apply_full_accident_narrative(force=True, selected_article_ids=selected_law_ids)
    generated_fields = generate_accident_report_fields(selected_law_ids)
    # لا تعِد توليد كيفية الوقوع/الرأي إلا عند تغير بصمة المواد/القرائن/النسب
    st.session_state.law_selection_sig = tuple(selected_law_ids)
    content_fp = compute_tab3_content_fingerprint()
    previous_fp = st.session_state.get("tab3_content_fingerprint")
    texts_already = (
        not _is_blank_form_value(_read_tab3_saved_text("technical_description"))
        or not _is_blank_form_value(_read_tab3_saved_text("p1_reasons"))
    )
    blank_unlocked = (
        (
            _is_blank_form_value(_read_tab3_saved_text("technical_description"))
            and not _tab3_text_is_manual("technical_description")
        )
        or (
            _is_blank_form_value(_read_tab3_saved_text("p1_reasons"))
            and not _tab3_text_is_manual("p1_reasons")
            and int(st.session_state.get("p1_ratio") or 0) > 0
        )
        or (
            _is_blank_form_value(_read_tab3_saved_text("p2_reasons"))
            and not _tab3_text_is_manual("p2_reasons")
            and int(st.session_state.get("p2_ratio") or 0) > 0
        )
    )
    should_regen = False
    force_how = False
    if previous_fp is None:
        # أول مرة: لا تستبدل نصوصاً موجودة؛ ولّد فقط إن كانت فارغة ومواد مختارة
        should_regen = (bool(selected_law_ids) and not texts_already) or blank_unlocked
    elif previous_fp != content_fp or blank_unlocked:
        should_regen = True
        # تغيير المواد أو نسب المسؤولية → تحديث فوري يزيل الجملة القديمة العالقة
        try:
            prev_articles, _prev_ev, prev_ratios = previous_fp
            cur_articles, _cur_ev, cur_ratios = content_fp
            force_how = (prev_articles != cur_articles) or (prev_ratios != cur_ratios)
        except Exception:
            force_how = True
    if should_regen:
        if force_how:
            apply_full_accident_narrative(force=True, selected_article_ids=selected_law_ids)
        else:
            apply_full_accident_narrative(force=False, selected_article_ids=selected_law_ids)
        opinion_text = generated_fields.get("legalOpinionText") or ""
        # وزّع النصوص الحرفية على الأطراف المسؤولين فقط (وليس p1 دائماً)
        try:
            _lr = resolve_liability_ratios_from_session(update_widget_state=False)
            _p1r, _p2r = int(_lr[1] or 0), int(_lr[4] or 0)
        except Exception:
            _p1r = int(st.session_state.get("p1_ratio") or 100)
            _p2r = int(st.session_state.get("p2_ratio") or 0)
        if opinion_text:
            if _p1r > 0:
                _set_tab3_generated_text("p1_reasons", opinion_text)
            if _p2r > 0:
                _set_tab3_generated_text("p2_reasons", opinion_text)
        # نسبة 0% → مسح أسباب ذلك الطرف دائماً (مستقل عن الطرف الآخر)
        _clear_zero_ratio_liability_reasons(_p1r, _p2r)
    # بصمة واحدة فقط — لا تُحدَّث مجدداً بعد محرك القرائن حتى لا تُخفى تغيّراته
    st.session_state.tab3_content_fingerprint = content_fp
    if st.session_state.active_tab == MAIN_TAB_OPTIONS[2]:
        _render_inspection_dispatch_fields()
    if st.session_state.active_tab == MAIN_TAB_OPTIONS[4] and generated_fields["hasCriminalSuspicion"]:
        st.warning("تشمل المواد المختارة شقاً جنائياً أو شبه جنائي، وتُحال إلى الشرطة أو النيابة.")
    if st.session_state.active_tab == MAIN_TAB_OPTIONS[2]:
        render_video_evidence_engine()

    # بنود إضافية في نتائج الحادث — saved_* مصدر الحقيقة؛ on_change يرقّع النص حتى مع is_manual
    _ensure_results_extras_defaults()
    if st.session_state.active_tab == MAIN_TAB_OPTIONS[2]:
        st.markdown("#### بنود إضافية في نتائج الحادث")
        _ex1, _ex2 = st.columns(2)
        with _ex1:
            st.checkbox(
                "نفوق حيوانات/مواشي أو حيوان أليف",
                key="results_animal_loss_enabled",
                on_change=_on_results_extras_change,
            )
            if st.session_state.get("results_animal_loss_enabled") or st.session_state.get(SAVED_HAS_ANIMALS):
                st.text_input(
                    "وصف النفوق (يُدرج بنداً في النتائج):",
                    key="results_animal_loss_text",
                    placeholder="مثلاً: نفوق رأسي أغنام في موقع الحادث",
                    on_change=_on_results_extras_change,
                )
        with _ex2:
            st.checkbox(
                "تلفيات ممتلكات عامة أو خاصة",
                key="results_property_damage_enabled",
                on_change=_on_results_extras_change,
            )
            if st.session_state.get("results_property_damage_enabled") or st.session_state.get(SAVED_HAS_PROP):
                st.text_input(
                    "وصف التلفيات (يُدرج بنداً في النتائج):",
                    key="results_property_damage_text",
                    placeholder="مثلاً: تلفيات عمود إنارة / سياج",
                    on_change=_on_results_extras_change,
                )
    # مزامنة الودجات → saved_* ثم ترقيع النص (إن لم يُستدعَ on_change بعد)
    _sync_results_extras_widgets_to_saved()
    patch_saved_results_extras(bump_rev=True)

    # نتائج الحادث من الأطراف/المركبات — لا تُكتب فوق النص إن is_manual
    # (بنود النفوق/التلفيات تُرقَّع أعلاه حتى مع is_manual)
    results_fp = compute_results_data_fingerprint()
    previous_results_fp = st.session_state.get("results_data_fingerprint")
    should_regen_results = (
        previous_results_fp is None
        or previous_results_fp != results_fp
        or _is_blank_form_value(_read_tab3_saved_text("accident_results"))
    )
    if should_regen_results and not _tab3_text_is_manual("accident_results"):
        generated_results = _strip_results_lead_in(build_accident_results_text())
        _set_tab3_generated_text("accident_results", generated_results)
        # ثبّت أجسام البنود الإضافية بعد التوليد الكامل
        if st.session_state.get(SAVED_HAS_ANIMALS):
            st.session_state[_LAST_ANIMAL_RESULT_BODY] = (
                _normalize_result_item_body(st.session_state.get(SAVED_ANIMALS_DESC) or "")
                or RESULTS_ANIMAL_DEFAULT
            )
        if st.session_state.get(SAVED_HAS_PROP):
            st.session_state[_LAST_PROP_RESULT_BODY] = (
                _normalize_result_item_body(st.session_state.get(SAVED_PROP_DESC) or "")
                or RESULTS_PROP_DEFAULT
            )
    elif not _tab3_text_is_manual("accident_results"):
        _cleaned_results = _strip_results_lead_in(_read_tab3_saved_text("accident_results"))
        if _cleaned_results != _read_tab3_saved_text("accident_results"):
            _write_tab3_saved_text("accident_results", _cleaned_results, mark_manual=False)
    st.session_state.results_data_fingerprint = results_fp

    if st.session_state.active_tab == MAIN_TAB_OPTIONS[2]:
        acc_results = render_tab3_locked_text_area(
            "accident_results",
            "نتائج الحادث (معاينة/تعديل يدوي قبل الطباعة)",
            height=110,
        )
    if "p1_title_input" not in st.session_state:
        st.session_state.p1_title_input = DEFAULT_REPORT_STATE["p1_title_input"]
    if "p2_custom_title" not in st.session_state:
        st.session_state.p2_custom_title = DEFAULT_REPORT_STATE["p2_custom_title"]
    # لا تزرع نصوصاً افتراضية فوق تفريغ يدوي أو saved_* موجود (حتى لو فارغ)
    if (
        "saved_p1_reasons_text" not in st.session_state
        and "p1_reasons" not in st.session_state
        and not _tab3_text_is_manual("p1_reasons")
        and _is_blank_form_value(_read_tab3_saved_text("p1_reasons"))
    ):
        _write_tab3_saved_text("p1_reasons", "", mark_manual=False)
    if (
        "saved_p2_reasons_text" not in st.session_state
        and "p2_reasons" not in st.session_state
        and not _tab3_text_is_manual("p2_reasons")
        and _is_blank_form_value(_read_tab3_saved_text("p2_reasons"))
    ):
        _write_tab3_saved_text("p2_reasons", "", mark_manual=False)
    # تنظيف مسودات قديمة مرة واحدة لكل جلسة عند الدخول للتبويب
    if not st.session_state.get("_liability_reasons_sanitized_once"):
        try:
            sanitize_and_store_liability_reasons("p1_reasons")
            sanitize_and_store_liability_reasons("p2_reasons")
            st.session_state["_liability_reasons_sanitized_once"] = True
        except Exception:
            pass
    if not isinstance(st.session_state.get("custom_p1_ratio"), int):
        try:
            st.session_state.custom_p1_ratio = int(st.session_state.get("custom_p1_ratio") or 75)
        except (TypeError, ValueError):
            st.session_state.custom_p1_ratio = 75
    _role_titles = refresh_party_role_titles(force=False)
    if st.session_state.active_tab == MAIN_TAB_OPTIONS[4]:
        st.markdown("### ⚖️ الرأي وتوزيع نسب المسؤولية")
        _liability_case_kind = _session_liability_case_kind()
        _liability_party_rows = _party_rows_for_liability(st.session_state.get("parties") or [])
        _license_violation_parties = _unqualified_driver_parties(st.session_state.get("parties") or [])
        # استبعاد المرافق والراكب والشاهد وصاحب الممتلكات من أطراف توزيع نسب الخطأ
        if _liability_party_rows:
            _liab_labels = []
            for _idx, p in enumerate(_liability_party_rows, start=1):
                _role_title = (
                    st.session_state.get(f"party_role_title_{_idx}")
                    or build_driver_party_title(_idx)
                    or (p.get("الطرف") or "طرف")
                )
                if _is_pedestrian_party(p):
                    _ped_name = p.get("الاسم") or "بدون اسم"
                    _role_title = f"الطرف الثاني — المشاة / {_ped_name}"
                _party_name = str(p.get("الاسم") or "").strip()
                _qual = str(p.get("التأهيل") or "").strip()
                if _party_name and _party_name in str(_role_title):
                    _label = str(_role_title)
                else:
                    _label = f"{_role_title} / {_party_name or 'بدون اسم'}"
                if _qual and _qual not in _label:
                    _label = f"{_label} | {_qual}"
                _liab_labels.append(_label)
            if _liability_case_kind == "single":
                _caption_head = "أطراف توزيع المسؤولية (قائد المركبة فقط — المرافق مستبعد): "
            elif _liability_case_kind == "pedestrian":
                _caption_head = "أطراف توزيع المسؤولية (قائد المركبة والمشاة): "
            else:
                _caption_head = "أطراف توزيع المسؤولية (قادة المركبات المسجلون): "
            st.caption(_caption_head + " · ".join(_liab_labels))
        _expired_license_parties = [p for p in _liability_party_rows if _is_expired_license_driver(p)]
        if _expired_license_parties:
            _exp_labels = [
                f"{(p.get('الطرف') or 'طرف')} — {(p.get('الاسم') or 'سائق')} | رخصة منتهية"
                for p in _expired_license_parties
            ]
            st.info("ملخص السائقين — رخصة منتهية: " + " · ".join(_exp_labels))
        if _license_violation_parties:
            _lic_labels = [
                f"{(p.get('الطرف') or 'طرف')} — {(p.get('الاسم') or 'سائق')}"
                for p in _license_violation_parties
            ]
            st.info("مخالفات رخصة القيادة المحتملة (سائق غير مؤهل فقط): " + " · ".join(_lic_labels))
            # لا تُقترح مادة الرخصة على راكب/مشاة
            _sel = st.session_state.get("selected_articles") or []
            if "art_32" not in _sel:
                st.caption("يمكن إدراج المادة (32) يدوياً للسائق غير المؤهل عند الحاجة.")
            if "art_32" in _sel and "art_77" not in _sel:
                st.caption("إن سمح المالك لغير المرخص بالقيادة، أدرج المادة (77) لتضامن المالك في المسؤولية المادية.")
        _ensure_liability_ratio_defaults()
        ratio_options = _active_liability_ratio_options()
        if str(st.session_state.get("liability_ratio_select") or "") not in ratio_options:
            st.session_state["liability_ratio_select"] = ratio_options[0]
        _ratio_head_l, _ratio_head_r = st.columns([4, 1.2])
        with _ratio_head_r:
            if st.session_state.get(LIABILITY_RATIO_IS_MANUAL):
                st.caption("🔒 نسبة مثبتة")
            if st.button("استعادة تلقائية", key="restore_auto_liability_ratio", use_container_width=True):
                restore_liability_ratio_automatic()
                st.rerun()
        with _ratio_head_l:
            selected_ratio = st.selectbox(
                "توزيع نسبة الخطأ والمسؤولية (وفق الفقرة 60/2):",
                options=ratio_options,
                key="liability_ratio_select",
                format_func=_fmt_ratio_rtl,
                on_change=_on_liability_ratio_select_change,
            )
        # زامن المحفوظ الدائم دون فرض قفل يدوي إلا إذا كان مثبتاً مسبقاً أو تغيّر الاختيار
        st.session_state[SAVED_LIABILITY_RATIO_SELECT] = selected_ratio
        st.session_state["p1_ratio"], st.session_state["p2_ratio"] = _LIABILITY_RATIO_LOOKUP[selected_ratio]
        p1_ratio, p2_ratio = _LIABILITY_RATIO_LOOKUP[selected_ratio]
        p1_ratio = int(p1_ratio)
        p2_ratio = int(p2_ratio)
        if _liability_case_kind == "single":
            p2_ratio = 0
        st.session_state["p1_ratio"] = p1_ratio
        st.session_state["p2_ratio"] = p2_ratio
        _p2_driver_title = (
            (_role_titles or {}).get(2)
            or st.session_state.get("party_role_title_2")
            or build_driver_party_title(2)
        )
        if _liability_case_kind == "pedestrian":
            _ped_row = next((row for row in _liability_party_rows if _is_pedestrian_party(row)), {})
            _ped_name = str((_ped_row or {}).get("الاسم") or "").strip()
            _p2_driver_title = f"الطرف الثاني — المشاة / {_ped_name}" if _ped_name else "الطرف الثاني — المشاة"
        if _liability_case_kind == "single":
            p1_title = st.text_input(
                "صفة قائد المركبة في التقرير:",
                key="p1_title_input"
            )
            p2_title = ""
            st.session_state["p2_title"] = ""
        else:
            c_t1, c_t2 = st.columns(2)
            with c_t1:
                p1_title = st.text_input(
                    "صفة الطرف الأول في التقرير:",
                    key="p1_title_input"
                )
            with c_t2:
                if _liability_case_kind == "pedestrian":
                    p2_role_options = [_p2_driver_title, "تحديد صفة مخصصة"]
                else:
                    p2_role_options = [
                        _p2_driver_title,
                        "عابر الطريق (المشاة)",
                        "قائد الدراجة النارية / الهوائية",
                        "تحديد صفة مخصصة",
                    ]
                # ترحيل القيمة القديمة لصفة الطرف الثاني إلى الصيغة الجديدة باسم السائق
                _cur_p2 = str(st.session_state.get("p2_role_select") or "")
                if _cur_p2 not in p2_role_options:
                    if _liability_case_kind == "pedestrian" or _is_auto_managed_party_title(_cur_p2, 2) or _cur_p2.startswith("قائد المركبة الثانية"):
                        st.session_state.p2_role_select = _p2_driver_title
                    else:
                        st.session_state.p2_role_select = p2_role_options[0]
                p2_role_type = st.selectbox(
                    "نوع وصفة الطرف الثاني:",
                    options=p2_role_options,
                    key="p2_role_select"
                )
                if p2_role_type == "تحديد صفة مخصصة":
                    p2_title = st.text_input(
                        "اكتب صفة الطرف الثاني:",
                        key="p2_custom_title"
                    )
                else:
                    p2_title = p2_role_type
                st.session_state["p2_title"] = p2_title
        # عند 0% امسح أسباب ذلك الطرف فوراً من الحقل ومن A4
        _clear_zero_ratio_liability_reasons(p1_ratio, p2_ratio)
        try:
            _sync_expired_license_reasons(p1_ratio, p2_ratio)
        except Exception:
            pass
        try:
            _sync_speed_violation_reasons(p1_ratio, p2_ratio)
        except Exception:
            pass
        try:
            _sync_insurance_8c_reasons(p1_ratio, p2_ratio)
        except Exception:
            pass
        if p1_ratio > 0:
            p1_reasons = render_tab3_locked_text_area(
                "p1_reasons",
                f"المواد النظامية وأسباب تحديد المسؤولية ونسبتها على {p1_title} ({p1_ratio}%) — (كل سبب في سطر جديد):",
                height=110,
            )
        else:
            p1_reasons = ""
        if _liability_case_kind != "single" and p2_ratio > 0:
            p2_reasons = render_tab3_locked_text_area(
                "p2_reasons",
                f"المواد النظامية وأسباب تحديد المسؤولية ونسبتها على {p2_title} ({p2_ratio}%) — (كل سبب في سطر جديد):",
                height=110,
            )
        else:
            p2_reasons = ""
        _render_speed_taaddi_card()
        liability_html = _refresh_saved_opinion_text(
            build_liability_section_html(
                p1_title=p1_title,
                p1_ratio=p1_ratio,
                p1_reasons=p1_reasons,
                p2_title=p2_title,
                p2_ratio=p2_ratio,
                p2_reasons=p2_reasons,
            )
        )
        st.session_state.tab3_content_fingerprint = compute_tab3_content_fingerprint()
        try:
            sync_permanent_form_data(reason="tab3_liability")
        except Exception:
            pass
if st.session_state.active_tab == MAIN_TAB_OPTIONS[2]:
    from estidlal_sections import render_estidlal_inspection_closing
    render_estidlal_inspection_closing()
if st.session_state.active_tab == MAIN_TAB_OPTIONS[4]:
    st.markdown(
        "<hr style='border:0;height:1px;background:#94A3B8;margin:22px 0 14px 0;'>",
        unsafe_allow_html=True,
    )
    st.markdown("### 📋 التصنيف والحقوق والإجراءات المتخذة")
    accident_nature_options = [
        "حادث مروري اعتيادي (تلفيات مادية)",
        "حادث مروري جسيم (إصابات)",
        "حادث مروري جسيم (وفاة)",
        "حادث دهس (مشاة)",
        "حادث مفرد لطرف واحد (انقلاب / ارتطام بثابت)",
        "حادث ارتطام بحيوان سائب",
        "حادث مصحوب بهروب من الموقع",
        "حادث مصحوب بشبهة جنائية / حالة غير طبيعية",
        "تحديد تصنيف مخصص",
    ]
    rights_options = list(RIGHTS_STATUS_OPTIONS)
    _restore_persisted_tab_fields()
    _held_nature = str(st.session_state.get(PERSISTED_ACCIDENT_CLASSIFICATION) or "")
    if st.session_state.get("acc_nature_sel") not in accident_nature_options:
        st.session_state.acc_nature_sel = _held_nature if _held_nature in accident_nature_options else accident_nature_options[0]
    if "acc_nature_custom" not in st.session_state:
        st.session_state.acc_nature_custom = "حادث مروري اعتيادي"
    _held_rights = str(st.session_state.get(PERSISTED_RIGHTS_STATUS) or "")
    if st.session_state.get("rights_sel") not in rights_options:
        st.session_state.rights_sel = _held_rights if _held_rights in rights_options else rights_options[0]
    if "rights_custom" not in st.session_state:
        st.session_state.rights_custom = ""
    _actions_locked = _actions_text_is_locked()
    if not isinstance(st.session_state.get("selected_actions_multi"), list):
        _held_actions = st.session_state.get(PERSISTED_SELECTED_ACTIONS)
        if isinstance(_held_actions, list):
            st.session_state.selected_actions_multi = list(_held_actions)
        elif _actions_locked:
            st.session_state.selected_actions_multi = []
        else:
            st.session_state.selected_actions_multi = ["1. صلح وتنازل ميداني نهائي"]
    _actions_options_for_case = _filter_actions_options_for_case(list(ACTIONS_SCENARIOS.keys()))
    _actions_options_set = set(_actions_options_for_case)
    _prev_selected_actions = list(st.session_state.selected_actions_multi)
    st.session_state.selected_actions_multi = [
        key
        for key in st.session_state.selected_actions_multi
        if key in ACTIONS_SCENARIOS and key in _actions_options_set
    ]
    # إن حُذفت 27/28 لعدم وجود مركبة قابلة للتسليم — أعد توليد النص غير اليدوي فقط عند تغيّر الاختيار
    if (
        _prev_selected_actions != st.session_state.selected_actions_multi
        and not _actions_locked
    ):
        _write_saved_procedures(
            _build_procedures_text_from_selection(st.session_state.selected_actions_multi),
            mark_manual=False,
            bump_rev=False,
            sync_widget=True,
        )
        st.session_state[PREV_SELECTED_PROCS] = list(st.session_state.selected_actions_multi)
        st.session_state[PREV_ACTIONS_SELECTION] = list(st.session_state.selected_actions_multi)
    _ensure_procedures_defaults()
    if _actions_locked:
        _held_actions_text = st.session_state.get(PERSISTED_ACTIONS_FINAL_TEXT)
        if _held_actions_text is not None and ACTIONS_TEXTAREA_WIDGET not in st.session_state:
            st.session_state[ACTIONS_FINAL_TEXT] = str(_held_actions_text)
            st.session_state[SAVED_PROCEDURES_TEXT] = str(_held_actions_text)
            st.session_state[ACTIONS_TEXTAREA_WIDGET] = str(_held_actions_text)
    elif _is_blank_form_value(st.session_state.get(ACTIONS_FINAL_TEXT)) and _is_blank_form_value(
        st.session_state.get(SAVED_PROCEDURES_TEXT)
    ):
        seed = _build_procedures_text_from_selection()
        if not seed:
            seed = f"1- {ACTIONS_SCENARIOS['1. صلح وتنازل ميداني نهائي']}"
        _write_saved_procedures(seed, mark_manual=False, bump_rev=False, sync_widget=True)
        _sel = [
            key
            for key in (st.session_state.get("selected_actions_multi") or [])
            if key in ACTIONS_SCENARIOS
        ]
        st.session_state[PREV_SELECTED_PROCS] = list(_sel)
        st.session_state[PREV_ACTIONS_SELECTION] = list(_sel)
    # إن كان 27/28 (أو غيرهما) محدداً ونصّه غائب — ألحق مرة حتى مع القفل اليدوي
    _append_missing_selected_procedures_once()
    if not st.session_state.get(PREV_ACTIONS_SELECTION):
        _sel = [
            key
            for key in (st.session_state.get("selected_actions_multi") or [])
            if key in ACTIONS_SCENARIOS
        ]
        st.session_state[PREV_SELECTED_PROCS] = list(_sel)
        st.session_state[PREV_ACTIONS_SELECTION] = list(_sel)

    def _on_acc_nature_sel_change() -> None:
        selected = str(st.session_state.get("acc_nature_sel") or "")
        if selected == "تحديد تصنيف مخصص":
            custom = str(st.session_state.get("acc_nature_custom") or "").strip()
            st.session_state["accident_nature"] = custom or selected
        else:
            st.session_state["accident_nature"] = selected
        st.session_state[PERSISTED_ACCIDENT_CLASSIFICATION] = str(st.session_state.get("accident_nature") or selected)
        try:
            sync_permanent_form_data(reason="acc_nature_sel")
        except Exception:
            pass

    def _on_rights_sel_change() -> None:
        selected = str(st.session_state.get("rights_sel") or "")
        if selected == RIGHTS_CUSTOM_OPTION:
            custom = str(st.session_state.get("rights_custom") or "").strip()
            st.session_state["rights_status"] = custom
        else:
            st.session_state["rights_status"] = selected
        st.session_state[PERSISTED_RIGHTS_STATUS] = str(st.session_state.get("rights_status") or selected)
        try:
            sync_permanent_form_data(reason="rights_sel")
        except Exception:
            pass

    def _on_rights_custom_change() -> None:
        if str(st.session_state.get("rights_sel") or "") == RIGHTS_CUSTOM_OPTION:
            st.session_state["rights_status"] = str(
                st.session_state.get("rights_custom") or ""
            ).strip()
            st.session_state[PERSISTED_RIGHTS_STATUS] = st.session_state["rights_status"]
            try:
                sync_permanent_form_data(reason="rights_custom")
            except Exception:
                pass

    col_p3_1, col_p3_2 = st.columns(2)
    with col_p3_1:
        selected_nature = st.selectbox(
            "طبيعة وتصنيف الحادث:",
            options=accident_nature_options,
            key="acc_nature_sel",
            on_change=_on_acc_nature_sel_change,
        )
        if selected_nature == "تحديد تصنيف مخصص":
            accident_nature_val = st.text_input(
                "اكتب طبيعة وتصنيف الحادث:",
                key="acc_nature_custom"
            )
        else:
            accident_nature_val = selected_nature
    with col_p3_2:
        selected_rights = st.selectbox(
            "الحقوق الخاصة والعامة:",
            options=rights_options,
            key="rights_sel",
            on_change=_on_rights_sel_change,
        )
        if selected_rights == RIGHTS_CUSTOM_OPTION:
            rights_status_val = st.text_input(
                "اكتب حالة الحقوق الخاصة والعامة:",
                key="rights_custom",
                on_change=_on_rights_custom_change,
            )
        else:
            rights_status_val = selected_rights
    st.session_state["accident_nature"] = str(accident_nature_val or "")
    # اطبع حرفياً الخيار المختار (بما فيه انقضاء الحق العام لوفاة المتسبب)
    st.session_state["rights_status"] = str(rights_status_val or "")
    st.session_state[PERSISTED_ACCIDENT_CLASSIFICATION] = st.session_state["accident_nature"]
    st.session_state[PERSISTED_RIGHTS_STATUS] = st.session_state["rights_status"]
    if isinstance(st.session_state.get("selected_actions_multi"), list):
        st.session_state[PERSISTED_SELECTED_ACTIONS] = list(st.session_state.get("selected_actions_multi") or [])
    try:
        sync_permanent_form_data(reason="tab3_rights")
    except Exception:
        pass
    # إعادة التوليد من القائمة فقط عبر on_change — لا تُفرض عند تغيّر عدد الوفيات هنا
    # أخفِ 27/28 عند غياب أطراف قابلة لتسليم مركبة (مشاة/هارب مجهول فقط)
    st.multiselect(
        "اختر إجراءً واحداً وادمج عدة إجراءات معاً (تُرقّم تلقائياً بالأسفل):",
        options=_actions_options_for_case,
        format_func=lambda key: str(key).replace(" أو ", " و "),
        key="selected_actions_multi",
        on_change=sync_selected_actions,
        placeholder="اختر إجراءً أو أكثر",
        wrap=True,
    )
    # تهيئة الودجت الثابت من النص المعتمد قبل الرسم (بدون value=)
    _canonical_actions = str(
        st.session_state.get(ACTIONS_FINAL_TEXT)
        or st.session_state.get(SAVED_PROCEDURES_TEXT)
        or ""
    )
    if ACTIONS_TEXTAREA_WIDGET not in st.session_state:
        st.session_state[ACTIONS_TEXTAREA_WIDGET] = _canonical_actions
    _proc_head_l, _proc_head_r = st.columns([3.2, 2.2])
    with _proc_head_r:
        if _procedures_is_manual():
            st.caption("🔒 تعديل يدوي محفوظ")
        _btn_save, _btn_restore = st.columns(2)
        with _btn_save:
            st.button(
                "حفظ النص",
                key="procedures_save_btn",
                use_container_width=True,
                on_click=_on_actions_save_click,
            )
        with _btn_restore:
            st.button(
                "استعادة القالب التلقائي",
                key="procedures_restore_btn",
                use_container_width=True,
                on_click=_on_actions_restore_click,
            )
        if st.session_state.pop("_actions_save_toast", None):
            try:
                st.toast("✅ تم حفظ نص الإجراءات المتخذة واعتماده في التقرير المطبوع")
            except Exception:
                st.success("✅ تم حفظ نص الإجراءات المتخذة واعتماده في التقرير المطبوع")
    with _proc_head_l:
        st.caption("النص النهائي لـ (الإجراءات المتخذة) — احفظ بعد التعديل اليدوي")

    actions_taken_raw = st.text_area(
        "النص النهائي لـ (الإجراءات المتخذة) في التقرير — يمكنك التعديل أو إضافة تفاصيل (مثل نوع العهدة أو اسم المستشفى):",
        height=120,
        key=ACTIONS_TEXTAREA_WIDGET,
        on_change=_on_actions_textarea_change,
    )
    # ثبّت النص المعتمد من الودجت قبل بناء HTML الطباعة
    _sync_actions_widget_into_final(lock_if_changed=_procedures_is_manual())
    final_actions_html = build_final_actions_html(
        st.session_state.get(ACTIONS_FINAL_TEXT)
        or st.session_state.get(SAVED_PROCEDURES_TEXT)
        or ""
    )
    st.session_state["final_actions_html"] = final_actions_html
    accident_nature = str(st.session_state.get("accident_nature") or accident_nature_val or "")
    rights_status = str(st.session_state.get("rights_status") or rights_status_val or "")
    if "جنائي" in accident_nature:
        st.markdown("#### 🚨 تفاصيل الشق الجنائي والأمني")
        col1, col2 = st.columns(2)
        with col1:
            participating_agency = st.text_input(
                "الجهة الأمنية المباشرة (مثل: الأفواج الأمنية / الدوريات):",
                placeholder="مثال: سرية المهام - الفوج الأول",
                key="criminal_participating_agency",
            )
            escaped_vehicles = st.text_input(
                "بيانات المركبات الهاربة أو المعترضة (إن وجدت):",
                key="criminal_escaped_vehicles",
            )
        with col2:
            shots_fired = st.selectbox(
                "هل تم إطلاق نار أثناء المطاردة؟",
                ["لا", "نعم - طلقات تحذيرية فقط", "نعم - طلقات تحذيرية ومباشرة لإعطاب المركبة"],
                key="criminal_shots_fired",
            )
            contraband_found = st.selectbox(
                "نتيجة تفتيش المركبة:",
                ["لم يتم العثور على ممنوعات", "تم العثور على ممنوعات (يرفق بمحضر الضبط)"],
                key="criminal_contraband_found",
            )
    else:
        participating_agency = str(st.session_state.get("criminal_participating_agency") or "")
        escaped_vehicles = str(st.session_state.get("criminal_escaped_vehicles") or "")
        shots_fired = str(st.session_state.get("criminal_shots_fired") or "")
        contraband_found = str(st.session_state.get("criminal_contraband_found") or "")
    try:
        sync_permanent_form_data(reason="tab3_actions")
    except Exception:
        pass
_SKETCH_ATTACH_LABEL = "✅ إرفاق صفحة الكروكي"
_SKETCH_OMIT_LABEL = "❌ حذف صفحة الكروكي - حادث قديم"

def _on_sketch_choice_tab4():
    # عند اختيار حذف صفحة الكروكي لحادث قديم: تخطّي بناء sketch_page_html نهائياً
    st.session_state.include_sketch = st.session_state.get("include_sketch_choice_tab4") == _SKETCH_ATTACH_LABEL
    if not st.session_state.include_sketch:
        st.session_state["_omit_sketch_page"] = True
    else:
        st.session_state.pop("_omit_sketch_page", None)


def _sketch_availability_control(widget_key, on_change):
    """مفتاح الواجهة مستقل عن include_sketch؛ تُحدَّث القيمة الدائمة عبر on_change فقط."""
    if not isinstance(st.session_state.get("include_sketch"), bool):
        st.session_state.include_sketch = True
    selected = _SKETCH_ATTACH_LABEL if st.session_state.include_sketch else _SKETCH_OMIT_LABEL
    # مزامنة مفتاح الواجهة قبل الرسم فقط (لا بعده)
    if st.session_state.get(widget_key) not in (_SKETCH_ATTACH_LABEL, _SKETCH_OMIT_LABEL):
        st.session_state[widget_key] = selected
    elif st.session_state.get(widget_key) != selected and st.session_state.get("_force_sketch_choice_sync"):
        st.session_state[widget_key] = selected
        st.session_state.pop("_force_sketch_choice_sync", None)
    st.radio(
        "حالة الرسم الكروكي في التقرير",
        (_SKETCH_ATTACH_LABEL, _SKETCH_OMIT_LABEL),
        key=widget_key,
        on_change=on_change,
        horizontal=True,
    )
    # لا تسند إلى session_state[widget_key] بعد الرسم — حدّث البيانات فقط
    st.session_state.include_sketch = st.session_state.get(widget_key) == _SKETCH_ATTACH_LABEL

# استرجاع الكروكي/الجوي عند كل تشغيل بعد تعريف الدوال — لا تُمسَح عند مغادرة التبويب
try:
    _load_remembered_sketch()
except Exception:
    pass
try:
    _load_remembered_aerial()
except Exception:
    pass
# لا ensure_media_every_cycle هنا — يمنع قراءة pickle الثقيلة وإعادة صور محذوفة من القرص
# تصفير ذاكرة المتصفح للكروكي فقط عند «حادث جديد»
if st.session_state.pop("_BAYYINAH_CLEAR_BROWSER_SKETCH_", None):
    st.components.v1.html(
        """
<script>
(function(){
  try {
    var p = window.parent;
    if (p) {
      p.__BAYYINAH_SKETCH_STATE__ = { asphalt: null, aerial: null, clearedAt: Date.now() };
      try { p.localStorage.removeItem("bayyinah_asphalt_editor"); } catch (e1) {}
      try { p.localStorage.removeItem("bayyinah_aerial_editor"); } catch (e2) {}
    }
    try {
      indexedDB.deleteDatabase("BayyinahPersistDB");
    } catch (e3) {}
  } catch (err) {}
})();
</script>
        """,
        height=0,
    )

_ASPHALT_COMP_DIR = Path(__file__).resolve().parent / "asphalt_studio_component"
_asphalt_studio_component = components.declare_component(
    "asphalt_sketch_studio",
    path=str(_ASPHALT_COMP_DIR),
)
_SATELLITE_COMP_DIR = Path(__file__).resolve().parent / "satellite_studio_component"
_satellite_studio_component = components.declare_component(
    "satellite_tactical_studio",
    path=str(_SATELLITE_COMP_DIR),
)

def _store_committed_sketch(data_uri: str, sketch_image_state_key: str):
    image = str(data_uri or "").strip()
    if not image.startswith("data:image/"):
        return
    st.session_state[sketch_image_state_key] = image
    st.session_state[SKETCH_DATA_URL_KEY] = image
    _remember_sketch_data_url(image, SKETCH_DATA_URL_KEY)

_LAYOUT_DUAL = "🖥️ عرض مزدوج: الكروكي التفاعلي وبجانبه خريطة التصوير الجوي"
_LAYOUT_SKETCH = "🛣️ الكروكي التفاعلي بعرض كامل"
_LAYOUT_SAT = "🛰️ خريطة التصوير الجوي بعرض كامل"

def _accept_asphalt_commit(sketch_image_state_key: str, default_loc: str):
    saved_state = st.session_state.get("_saved_asphalt_state")
    result = _asphalt_studio_component(
        default_loc=default_loc,
        saved_state=saved_state,
        has_committed_image=str(st.session_state.get(SKETCH_DATA_URL_KEY) or st.session_state.get(sketch_image_state_key) or "").startswith("data:image/"),
        key="bayyinah_asphalt_studio_v2",
        default=None,
    )
    if isinstance(result, dict) and (result.get("image") or result.get("state")):
        last_ts = st.session_state.get("_last_sketch_commit_ts")
        if result.get("ts") != last_ts:
            st.session_state["_last_sketch_commit_ts"] = result.get("ts")
            if result.get("image"):
                _store_committed_sketch(result["image"], sketch_image_state_key)
            committed_state = result.get("state") if isinstance(result.get("state"), dict) else {}
            if committed_state.get("fallMeters") is None and isinstance(saved_state, dict) and saved_state.get("fallMeters") is not None:
                committed_state["fallMeters"] = saved_state.get("fallMeters")
            st.session_state["_saved_asphalt_state"] = committed_state
            st.session_state["saved_asphalt_state"] = committed_state
            st.session_state["kroky_scene_json"] = committed_state
            persist_kroky_media(
                image=str(result.get("image") or st.session_state.get("sketch_data_url") or ""),
                svg=str(st.session_state.get("sketch_svg") or ""),
                scene=committed_state,
            )
            try:
                _sync_sketch_legend_from_asphalt_items(committed_state, key_prefix="legend_key_")
            except Exception:
                pass
            if not result.get("auto"):
                try:
                    import estidlal_persistence as _bp
                    _bp.save_full_workspace(reason="sketch_commit")
                except Exception:
                    pass
                try:
                    commit_and_save_dossier("tab2_sketch", persist_db=True)
                except Exception:
                    pass
                st.toast("✅ تم اعتماد الكروكي في تقرير A4 بنجاح!")

def _coord_digits(value) -> str:
    try:
        return f"{float(value):.5f}"
    except (TypeError, ValueError):
        text = str(value or "").strip()
        return text


def _on_coord_fields_edited() -> None:
    st.session_state["_coord_fields_manual"] = True


def _sync_form_coordinates_from_map(lat, lng) -> bool:
    """انقل إحداثيات الخريطة إلى النموذج ما لم يعدّلها المستخدم يدوياً."""
    lat_s = _coord_digits(lat)
    lng_s = _coord_digits(lng)
    if not lat_s or not lng_s:
        return False
    if st.session_state.get("_coord_fields_manual"):
        st.session_state["_coords_from_map"] = [lat_s, lng_s]
        return False
    changed = (
        str(st.session_state.get("est_latitude") or "").strip() != lat_s
        or str(st.session_state.get("est_longitude") or "").strip() != lng_s
    )
    st.session_state["est_latitude"] = lat_s
    st.session_state["est_longitude"] = lng_s
    st.session_state["_coords_from_map"] = [lat_s, lng_s]
    return changed


def _prefill_coordinate_fields() -> None:
    state = st.session_state.get("_saved_satellite_state") or st.session_state.get("saved_satellite_state") or {}
    if isinstance(state, dict):
        lat = state.get("lat")
        lng = state.get("lng")
        center = state.get("center")
        if (lat is None or lng is None) and isinstance(center, (list, tuple)) and len(center) >= 2:
            lat, lng = center[0], center[1]
        _sync_form_coordinates_from_map(lat, lng)
    lat_s = str(st.session_state.get("est_latitude") or "").strip()
    lng_s = str(st.session_state.get("est_longitude") or "").strip()
    if st.session_state.get("_coord_fields_manual"):
        return
    if lat_s:
        st.session_state.est_lat_input = lat_s
    if lng_s:
        st.session_state.est_lng_input = lng_s


def _normalize_satellite_state(raw_state):
    state = dict(raw_state) if isinstance(raw_state, dict) else {}
    center = state.get("center")
    lat = state.get("lat")
    lng = state.get("lng")
    if isinstance(center, (list, tuple)) and len(center) >= 2:
        try:
            lat = float(center[0]) if lat is None else float(lat)
            lng = float(center[1]) if lng is None else float(lng)
        except (TypeError, ValueError):
            pass
    elif lat is not None and lng is not None:
        try:
            state["center"] = [float(lat), float(lng)]
            lat, lng = float(lat), float(lng)
        except (TypeError, ValueError):
            pass
    if lat is not None and lng is not None:
        state["lat"] = lat
        state["lng"] = lng
        state["center"] = [lat, lng]
    try:
        state["zoom"] = int(state.get("zoom") or 18)
    except (TypeError, ValueError):
        state["zoom"] = 18
    if not isinstance(state.get("shapes"), list):
        state["shapes"] = []
    provider = str(state.get("provider") or state.get("tileProvider") or "google").strip().lower()
    state["provider"] = "esri" if provider == "esri" else "google"
    state["labelsVisible"] = bool(state.get("labelsVisible", True))
    return state

def _normalize_report_media_mode(mode) -> str:
    text = str(mode or "").strip()
    return text if text in REPORT_MEDIA_OPTIONS else "كلاهما"

def _persist_report_media_mode_disk(mode: str):
    mode = _normalize_report_media_mode(mode)
    try:
        SAVED_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
        REPORT_MEDIA_MODE_PATH.write_text(mode, encoding="utf-8")
        if AERIAL_STATE_PATH.is_file():
            try:
                meta = json.loads(AERIAL_STATE_PATH.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError, TypeError):
                meta = {}
            if isinstance(meta, dict):
                meta["report_media_mode"] = mode
                AERIAL_STATE_PATH.write_text(
                    json.dumps(meta, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
    except OSError:
        pass

def _sync_include_flags_from_media_mode(mode: str):
    mode = _normalize_report_media_mode(mode)
    if mode == "كروكي فقط":
        st.session_state["include_sketch"] = True
        st.session_state["include_aerial"] = False
    elif mode == "جوي فقط":
        st.session_state["include_sketch"] = False
        st.session_state["include_aerial"] = True
    else:
        st.session_state["include_sketch"] = True
        st.session_state["include_aerial"] = True
    return mode

def _sync_report_media_mode_from_flags():
    include_sketch = bool(st.session_state.get("include_sketch", True))
    include_aerial = bool(st.session_state.get("include_aerial", True))
    mode = st.session_state.get(REPORT_MEDIA_MODE_KEY)
    if mode not in REPORT_MEDIA_OPTIONS:
        if include_sketch and include_aerial:
            mode = "كلاهما"
        elif include_aerial and not include_sketch:
            mode = "جوي فقط"
        else:
            mode = "كروكي فقط"
        st.session_state[REPORT_MEDIA_MODE_KEY] = mode
        _persist_report_media_mode_disk(mode)
    return mode

def _apply_report_media_mode(mode: str, *, refresh_ui: bool = False):
    """تحديث قيمة البيانات فقط (ليس مفتاح الواجهة). عند التغيير البرمجي: pop للـ UI ثم rerun."""
    mode = _sync_include_flags_from_media_mode(mode)
    st.session_state[REPORT_MEDIA_MODE_KEY] = mode
    _persist_report_media_mode_disk(mode)
    if refresh_ui:
        st.session_state.pop(REPORT_MEDIA_MODE_UI_KEY, None)

def _on_report_media_mode_ui_change():
    choice = st.session_state.get(REPORT_MEDIA_MODE_UI_KEY)
    _apply_report_media_mode(choice, refresh_ui=False)

def _render_report_media_mode_control():
    """راديو بواجهة مستقلة عن مفتاح الحفظ الدائم لتفادي StreamlitWidgetAlreadyInstantiatedError."""
    _sync_report_media_mode_from_flags()
    current = _normalize_report_media_mode(st.session_state.get(REPORT_MEDIA_MODE_KEY))
    st.session_state[REPORT_MEDIA_MODE_KEY] = current
    # تهيئة مفتاح الواجهة قبل الرسم فقط إن كان غائباً/غير صالح (لا تعدّله بعد الرسم)
    if st.session_state.get(REPORT_MEDIA_MODE_UI_KEY) not in REPORT_MEDIA_OPTIONS:
        st.session_state[REPORT_MEDIA_MODE_UI_KEY] = current
    st.radio(
        "محتوى التقرير المعتمد",
        options=list(REPORT_MEDIA_OPTIONS),
        horizontal=True,
        key=REPORT_MEDIA_MODE_UI_KEY,
        on_change=_on_report_media_mode_ui_change,
    )
    # مزامنة الأعلام من القيمة المحفوظة دون الكتابة على مفتاح الواجهة
    _sync_include_flags_from_media_mode(st.session_state.get(REPORT_MEDIA_MODE_KEY))

def _render_aerial_reference():
    saved_state = _normalize_satellite_state(
        st.session_state.get("_saved_satellite_state") or st.session_state.get("saved_satellite_state")
    )
    sat_result = _satellite_studio_component(
        saved_sat_state=saved_state or None,
        has_aerial_image=str(st.session_state.get(AERIAL_DATA_URL_KEY) or "").startswith("data:image/"),
        key="bayyinah_satellite_studio_v1",
        default=None,
    )
    if isinstance(sat_result, dict) and (sat_result.get("state") or sat_result.get("lat") is not None):
        map_state = _normalize_satellite_state(sat_result.get("state") or sat_result)
        if map_state.get("lat") is not None and map_state.get("lng") is not None:
            st.session_state["_saved_satellite_state"] = dict(map_state)
            st.session_state["saved_satellite_state"] = dict(map_state)
            if _sync_form_coordinates_from_map(map_state.get("lat"), map_state.get("lng")):
                st.rerun()
    if isinstance(sat_result, dict) and str(sat_result.get("image") or "").startswith("data:image/"):
        last_ts = st.session_state.get("_last_aerial_commit_ts")
        if sat_result.get("ts") != last_ts:
            st.session_state["_last_aerial_commit_ts"] = sat_result.get("ts")
            map_state = _normalize_satellite_state(sat_result.get("state"))
            # حفظ فوري دائم عند الاعتماد (نفس أسلوب الكروكي)
            _remember_aerial_data_url(sat_result["image"], map_state)
            _sync_form_coordinates_from_map(map_state.get("lat"), map_state.get("lng"))
            try:
                import estidlal_persistence as _bp
                _bp.save_full_workspace(reason="aerial_commit")
            except Exception:
                pass
            if st.session_state.get(REPORT_MEDIA_MODE_KEY) == "كروكي فقط":
                _apply_report_media_mode("كلاهما", refresh_ui=True)
                st.toast("✅ تم اعتماد التصوير الجوي في تقرير A4 بنجاح!")
                st.rerun()
            st.session_state["include_aerial"] = True
            if not sat_result.get("auto"):
                st.toast("✅ تم اعتماد التصوير الجوي في تقرير A4 بنجاح!")
    aerial_preview = str(st.session_state.get("aerial_sketch_data_url") or "").strip()
    if aerial_preview.startswith("data:image/"):
        st.success("✅ التصوير الجوي محفوظ ومعتمد في التقرير")
        try:
            st.image(base64.b64decode(aerial_preview.split(",", 1)[-1]), width=280)
        except Exception:
            pass
        if st.button("🗑️ حذف التصوير الجوي المعتمد", key="_remove_aerial_sketch"):
            _clear_remembered_aerial()
            # بعد حذف الجوي: إن كان الوضع «جوي فقط» ارجع لـ «كروكي فقط»
            if st.session_state.get(REPORT_MEDIA_MODE_KEY) == "جوي فقط":
                _apply_report_media_mode("كروكي فقط", refresh_ui=True)
            st.rerun()

def render_interactive_asphalt_studio(
    sketch_image_state_key: str = "sketch_data_url",
    location_state_key: str = "p1_acc_location",
):
    """استوديو كروكي أسفلتي مع خريطة التصوير الجوي بجانبه عند الحاجة."""
    default_loc = str(st.session_state.get(location_state_key, "") or "").strip()
    mode_sel = st.session_state.get("_studio_layout_mode") or _LAYOUT_DUAL
    show_sketch = mode_sel != _LAYOUT_SAT
    show_sat = mode_sel != _LAYOUT_SKETCH
    if show_sketch and show_sat:
        col_sketch, col_sat = st.columns([1.35, 1], gap="medium")
        with col_sketch:
            _accept_asphalt_commit(sketch_image_state_key, default_loc)
        with col_sat:
            _render_aerial_reference()
    elif show_sketch:
        _accept_asphalt_commit(sketch_image_state_key, default_loc)
    else:
        _render_aerial_reference()
    preview = str(st.session_state.get(sketch_image_state_key) or st.session_state.get(SKETCH_DATA_URL_KEY) or "")
    if preview.startswith("data:image/"):
        with st.expander("👁️ معاينة الكروكي المعتمد حالياً في ورقة الطباعة A4", expanded=False):
            encoded = preview.split(",", 1)[-1]
            st.image(base64.b64decode(encoded), use_container_width=True)

if st.session_state.active_tab == MAIN_TAB_OPTIONS[1]:
    ensure_core_accident_fields_from_vault()
    st.subheader("الموقع وسرعة الطريق")
    if "p1_acc_location" not in st.session_state or not str(st.session_state.get("p1_acc_location") or "").strip():
        _restored_loc = str(_read_core_accident_value("p1_acc_location") or "").strip()
        if _restored_loc:
            st.session_state.p1_acc_location = _restored_loc
    loc_c1, loc_c2, loc_c3 = st.columns(3, gap="medium")
    with loc_c1:
        st.text_input(
            "موقع الحادث",
            key="p1_acc_location",
            on_change=_on_core_accident_field_change,
        )
    _prefill_coordinate_fields()
    with loc_c2:
        st.session_state.est_latitude = st.text_input(
            "خط العرض",
            value=st.session_state.get("est_latitude", ""),
            key="est_lat_input",
            on_change=_on_coord_fields_edited,
        )
    with loc_c3:
        st.session_state.est_longitude = st.text_input(
            "خط الطول",
            value=st.session_state.get("est_longitude", ""),
            key="est_lng_input",
            on_change=_on_coord_fields_edited,
        )
    _load_remembered_sketch()
    _load_remembered_aerial()
    col_sketch_state, col_media, col_layout, col_place = st.columns([1.0, 1.1, 1.5, 1.0])
    with col_sketch_state:
        _sketch_availability_control("include_sketch_choice_tab4", _on_sketch_choice_tab4)
    with col_media:
        _render_report_media_mode_control()
    with col_layout:
        st.radio(
            "نمط عرض التخطيط",
            options=[_LAYOUT_DUAL, _LAYOUT_SKETCH, _LAYOUT_SAT],
            horizontal=True,
            key="_studio_layout_mode",
        )
        # مفتاح مختلف عن مفتاح الواجهة — آمن بعد الرسم
        st.session_state["studio_layout_mode"] = st.session_state.get("_studio_layout_mode")
    with col_place:
        aerial_place_choice = st.radio(
            "موضع لقطة التصوير الجوي",
            ["أسفل الكروكي", "بجانب الكروكي"],
            horizontal=True,
            key="aerial_place_choice",
        )
        # مفتاح مختلف عن مفتاح الواجهة — آمن بعد الرسم
        st.session_state["aerial_place"] = "beside" if str(aerial_place_choice).startswith("بجانب") else "below"
    render_interactive_asphalt_studio(
        sketch_image_state_key="sketch_data_url",
        location_state_key="p1_acc_location",
    )
    if "sketch_road_name" not in st.session_state:
        st.session_state["sketch_road_name"] = str(_read_core_accident_value("p1_acc_location") or "")
    road_name_sign = st.text_input("اسم الطريق الرئيسي", key="sketch_road_name")
    if "p1_road_speed" not in st.session_state:
        st.session_state.p1_road_speed = int(st.session_state.get("speed_p1_limit") or 0)
    st.number_input(
        "سرعة الطريق (كم/س)",
        min_value=0,
        max_value=400,
        step=1,
        key="p1_road_speed",
    )
    _saher_status_options = [
        "لا يوجد رصد آلي في موقع الحادث",
        "يوجد رصد آلي ثابت في موقع الحادث",
        "يوجد رصد آلي متحرك في موقع الحادث",
        "موقع الحادث مغطى بكاميرات الرصد والمراقبة المرورية",
    ]
    _saher_legacy = {
        "لا يوجد رصد آلي (ساهر) في موقع الحادث": _saher_status_options[0],
        "يوجد رصد آلي (ساهر) ثابت في موقع الحادث": _saher_status_options[1],
        "يوجد رصد آلي (ساهر) متحرك في موقع الحادث": _saher_status_options[2],
        "موقع الحادث مغطى بكاميرات مراقبة مرورية": _saher_status_options[3],
    }
    current_saher = str(st.session_state.get("p1_saher_status") or "")
    if current_saher in _saher_legacy:
        st.session_state.p1_saher_status = _saher_legacy[current_saher]
    elif current_saher not in _saher_status_options:
        cleaned_saher = current_saher.replace("(ساهر)", "").replace("ساهر", "").replace("  ", " ").strip()
        st.session_state.p1_saher_status = cleaned_saher if cleaned_saher in _saher_status_options else _saher_status_options[0]
    if "p1_saher_notes" not in st.session_state:
        st.session_state.p1_saher_notes = ""
    saher_c1, saher_c2 = st.columns(2, gap="medium")
    with saher_c1:
        st.selectbox(
            "الرصد الآلي",
            _saher_status_options,
            key="p1_saher_status",
            persist_state="session",
        )
    with saher_c2:
        st.text_input(
            "تفاصيل وملاحظات الرصد الآلي",
            key="p1_saher_notes",
            placeholder="رقم الكاميرا أو السرعة المرصودة أو ملاحظة المعاينة حول الرصد",
            persist_state="session",
        )
    render_compact_sketch_legends(key_prefix="legend_key_")
    legend_keys = [str(st.session_state.get(f"legend_key_{index}") or "") for index in range(1, 11)]
    if st.button("حفظ/اعتماد الكروكي", key="est_save_sketch", width="stretch"):
        commit_and_save_dossier("tab2_sketch", persist_db=True)
        st.success("تم حفظ واعتماد الكروكي.")
        rerun_app()







with header_slot:
    st.markdown(BRAND_CSS, unsafe_allow_html=True)
    render_compact_command_header(
        on_save_callback=_quick_save_from_header,
        on_reset_callback=_reset_new_accident,
    )
    _save_banner = st.session_state.pop("_save_success_banner", None)
    if _save_banner:
        st.success(f"تم الحفظ بنجاح — آخر حفظ: {_save_banner}")
    from estidlal_sections import render_referred_cases_filter
    render_referred_cases_filter("header")

# --- MultiSelect كحلي مطفي بأعلى أولوية (واجهة فقط — لا يمس A4) ---
st.markdown("""<style id="final-matte-multiselect-navy">
@media screen {
  /* إخفاء خيار Select all في قائمة MultiSelect */
  [data-baseweb="popover"] li[role="option"][aria-label*="Select all" i],
  [data-baseweb="popover"] li[role="option"][aria-label*="select all" i],
  [data-baseweb="popover"] li[role="option"][aria-label*="اختيار الكل"],
  [data-baseweb="popover"] li[role="option"][aria-label*="تحديد الكل"],
  [data-baseweb="menu"] li[role="option"][aria-label*="Select all" i],
  [data-baseweb="menu"] li[role="option"][aria-label*="اختيار الكل"] {
    display: none !important;
    height: 0 !important;
    max-height: 0 !important;
    overflow: hidden !important;
    padding: 0 !important;
    margin: 0 !important;
    border: none !important;
    visibility: hidden !important;
  }

  div[data-testid="stMultiSelect"] div[data-baseweb="select"] > div,
  [data-testid="stMultiSelect"] [data-baseweb="select"] > div {
    background: #ffffff !important;
    background-color: #ffffff !important;
    background-image: none !important;
    border: 1px solid #94A3B8 !important;
    box-shadow: none !important;
    border-radius: 10px !important;
  }
  div[data-testid="stMultiSelect"] span[data-baseweb="tag"],
  div[data-testid="stMultiSelect"] [data-baseweb="tag"],
  [data-testid="stMultiSelect"] span[data-baseweb="tag"],
  [data-baseweb="tag"] {
    background: #ffffff !important;
    background-color: #ffffff !important;
    background-image: none !important;
    border: 1px solid #94A3B8 !important;
    box-shadow: none !important;
    border-radius: 8px !important;
    padding: 6px 12px !important;
    margin: 4px 0 !important;
    height: auto !important;
    max-width: 100% !important;
    white-space: normal !important;
  }
  [data-baseweb="tag"] span,
  div[data-testid="stMultiSelect"] [data-baseweb="tag"] span {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    font-weight: 700 !important;
    font-size: 14.5px !important;
    line-height: 1.6 !important;
    white-space: normal !important;
    text-shadow: none !important;
  }
  [data-baseweb="tag"] svg,
  [data-baseweb="tag"] [role="presentation"],
  div[data-testid="stMultiSelect"] [data-baseweb="tag"] svg,
  div[data-testid="stMultiSelect"] [data-baseweb="tag"] [role="presentation"] {
    color: #93c5fd !important;
    fill: #93c5fd !important;
  }
  [data-baseweb="tag"]:hover svg,
  [data-baseweb="tag"] svg:hover,
  [data-baseweb="tag"] [role="presentation"]:hover,
  div[data-testid="stMultiSelect"] [data-baseweb="tag"]:hover svg {
    color: #f87171 !important;
    fill: #f87171 !important;
  }
  [data-baseweb="popover"] ul,
  [data-baseweb="popover"] li,
  [role="option"],
  li[role="option"] {
    background: #ffffff !important;
    background-color: #ffffff !important;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    box-shadow: none !important;
  }
  [data-baseweb="popover"] li:hover,
  [role="option"]:hover,
  [role="option"][aria-selected="true"],
  li[role="option"]:hover,
  li[role="option"][aria-selected="true"] {
    background: #E2E8F0 !important;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
  }
}
</style>""", unsafe_allow_html=True)

try:
    ensure_core_accident_fields_from_vault()
    sync_page1_to_vault(
        extra_keys=list(PAGE1_EXTRA_SYNC_KEYS),
        write_disk=False,
        allow_blank_overwrite=False,
    )
except Exception:
    pass
try:
    _capture_persisted_tab_fields()
except Exception:
    pass
# لا finalize_run / autosave — الحفظ فقط بزر 💾
notify_estidlal_ready()

if st.session_state.get("active_tab") == MAIN_TAB_OPTIONS[3]:
    from estidlal_sections import render_estidlal_investigation_section
    render_estidlal_investigation_section()
if st.session_state.get("active_tab") == MAIN_TAB_OPTIONS[4]:
    from estidlal_sections import render_estidlal_chief_section
    render_estidlal_chief_section()
if st.session_state.get("active_tab") == MAIN_TAB_OPTIONS[5]:
    from estidlal_sections import render_estidlal_print_tab
    render_estidlal_print_tab()
from estidlal_sections import inject_estidlal_theme
inject_estidlal_theme()  # هوية استدلال وتباين الحقول يُحقنان آخر شيء
st.markdown(
    """
<style id="estidlal-fields-final">
input, textarea, select,
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stDateInput"] input,
[data-testid="stTimeInput"] input,
[data-testid="stSelectbox"] input,
[data-testid="stMultiSelect"] input,
[data-testid="stTextInput"] [data-baseweb="input"],
[data-testid="stNumberInput"] [data-baseweb="input"],
[data-testid="stDateInput"] [data-baseweb="input"],
[data-testid="stTimeInput"] [data-baseweb="input"],
[data-testid="stTextArea"] [data-baseweb="textarea"],
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div,
[data-testid="stDataFrame"],
[data-testid="stDataEditor"],
[data-testid="stTable"] {
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    background-image: none !important;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    caret-color: #000000 !important;
    border: 1.5px solid #94A3B8 !important;
    border-width: 1.5px !important;
    box-shadow: none !important;
}
[data-testid="stSidebar"] input,
[data-testid="stSidebar"] textarea,
[data-testid="stSidebar"] [data-baseweb="input"],
[data-testid="stSidebar"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] [data-testid="stDataEditor"] {
    background: #FFFFFF !important;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    border: 1.5px solid #94A3B8 !important;
}
.stButton > button, .stDownloadButton > button, button[kind="primary"],
.stButton > button *, .stDownloadButton > button *,
.estidlal-unified-header, .estidlal-unified-header *,
.estidlal-status-pill {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}
.stButton > button, .stDownloadButton > button, button[kind="primary"] {
    background: #0F2537 !important;
    border: 1px solid #64748B !important;
}
[data-testid="stPopover"] > div > button,
[data-testid="stPopover"] > button,
[data-testid="stPopoverButton"],
[data-testid="stPopover"] > div > button *,
[data-testid="stPopover"] > button *,
[data-testid="stPopoverButton"] * {
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    background-image: none !important;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    border: 1.5px solid #94A3B8 !important;
    border-width: 1.5px !important;
    text-shadow: none !important;
}
.estidlal-unified-header {
    display: flex;
    flex-direction: row;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    background: #0F2537 !important;
    border: 1px solid #64748B;
    border-radius: 16px;
    padding: 12px 16px;
    margin: 0 0 10px 0;
}
.estidlal-unified-brand {
    display: flex;
    flex-direction: row;
    align-items: center;
    gap: 12px;
}
.estidlal-unified-header .estidlal-hero-logo {
    width: 56px;
    height: 56px;
    object-fit: cover;
    border-radius: 12px;
    border: 1px solid #64748B;
}
[data-testid="stMain"] .estidlal-unified-header,
[data-testid="stMain"] .estidlal-unified-header *,
[data-testid="stMain"] .estidlal-unified-header span,
[data-testid="stMain"] .estidlal-unified-header .estidlal-hero-title,
[data-testid="stMain"] .estidlal-unified-header .estidlal-hero-sub,
[data-testid="stMain"] .estidlal-status-pill,
[data-testid="stMain"] .estidlal-status-pill * {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}
.estidlal-status-pill {
    background: rgba(255,255,255,0.16) !important;
    border: 1px solid #94A3B8 !important;
    padding: 4px 10px;
    border-radius: 999px;
    font-weight: 700;
}
</style>
    """,
    unsafe_allow_html=True,
)
st.markdown(_ESTIDLAL_BLACK_TEXT_CSS, unsafe_allow_html=True)
st.markdown(
    """
<style id="estidlal-owner-companion-contrast">
html body .st-key-companion_vehicle_card,
html body .st-key-vehicle_owner_card {
    background: #F8FAFC !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 12px !important;
    padding: 12px 14px 10px 14px !important;
    margin: 8px 0 12px 0 !important;
}
html body .st-key-companion_vehicle_card h1,
html body .st-key-companion_vehicle_card h2,
html body .st-key-companion_vehicle_card h3,
html body .st-key-companion_vehicle_card h4,
html body .st-key-companion_vehicle_card h5,
html body .st-key-companion_vehicle_card h6,
html body .st-key-companion_vehicle_card p,
html body .st-key-companion_vehicle_card span,
html body .st-key-companion_vehicle_card label,
html body .st-key-companion_vehicle_card [data-testid="stMarkdownContainer"],
html body .st-key-companion_vehicle_card [data-testid="stMarkdownContainer"] *,
html body .st-key-companion_vehicle_card [data-testid="stWidgetLabel"],
html body .st-key-companion_vehicle_card [data-testid="stWidgetLabel"] *,
html body .st-key-companion_vehicle_card [data-testid="stCaptionContainer"],
html body .st-key-companion_vehicle_card [data-testid="stCaptionContainer"] *,
html body .st-key-vehicle_owner_card h1,
html body .st-key-vehicle_owner_card h2,
html body .st-key-vehicle_owner_card h3,
html body .st-key-vehicle_owner_card h4,
html body .st-key-vehicle_owner_card h5,
html body .st-key-vehicle_owner_card h6,
html body .st-key-vehicle_owner_card p,
html body .st-key-vehicle_owner_card span,
html body .st-key-vehicle_owner_card label,
html body .st-key-vehicle_owner_card [data-testid="stMarkdownContainer"],
html body .st-key-vehicle_owner_card [data-testid="stMarkdownContainer"] *,
html body .st-key-vehicle_owner_card [data-testid="stWidgetLabel"],
html body .st-key-vehicle_owner_card [data-testid="stWidgetLabel"] *,
html body .st-key-vehicle_owner_card [data-testid="stCaptionContainer"],
html body .st-key-vehicle_owner_card [data-testid="stCaptionContainer"] * {
    color: #0F172A !important;
    -webkit-text-fill-color: #0F172A !important;
    font-weight: 700 !important;
}
html body .st-key-companion_vehicle_card input,
html body .st-key-companion_vehicle_card textarea,
html body .st-key-companion_vehicle_card [data-baseweb="select"],
html body .st-key-companion_vehicle_card [data-baseweb="select"] *,
html body .st-key-vehicle_owner_card input,
html body .st-key-vehicle_owner_card textarea,
html body .st-key-vehicle_owner_card [data-baseweb="select"],
html body .st-key-vehicle_owner_card [data-baseweb="select"] * {
    color: #0F172A !important;
    -webkit-text-fill-color: #0F172A !important;
    font-weight: 600 !important;
}
</style>
    """,
    unsafe_allow_html=True,
)
st.markdown(
    """
<style id="estidlal-icon-font">
[data-testid="stIconMaterial"],
.material-symbols-rounded,
[class*="material-icons"],
span[translate="no"] {
    font-family: "Material Symbols Rounded" !important;
    font-weight: 400 !important;
    font-style: normal !important;
    letter-spacing: normal !important;
    text-transform: none !important;
    line-height: 1 !important;
    font-feature-settings: "liga" 1 !important;
    -webkit-font-feature-settings: "liga" 1 !important;
}
[class*="st-key-dt_box_"] [data-testid="stPopover"] button div[aria-hidden="true"] {
    display: none !important;
}
[data-testid="stSelectbox"] [data-testid="stIconMaterial"],
[data-testid="stMultiSelect"] [data-testid="stIconMaterial"],
[data-testid="stDateInput"] [data-testid="stIconMaterial"] {
    color: #0F2537 !important;
    -webkit-text-fill-color: #0F2537 !important;
}
[data-testid="stNumberInput"] button [data-testid="stIconMaterial"],
[data-testid="stNumberInput"] button span[translate="no"] {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}
</style>
    """,
    unsafe_allow_html=True,
)
st.markdown(
    """
<style id="estidlal-video-fixes">
html body .estidlal-death-alert,
html body .estidlal-death-alert *,
html body [data-testid="stHtml"] .estidlal-death-alert,
html body [data-testid="stHtml"] .estidlal-death-alert * {
  color: #F8FAFC !important;
  -webkit-text-fill-color: #F8FAFC !important;
}
iframe[title="st.iframe"] {
  border-color: transparent !important;
  box-shadow: none !important;
}
iframe[height="0"],
iframe[height="0px"] {
  height: 0 !important;
  min-height: 0 !important;
  border: 0 !important;
  box-shadow: none !important;
  background: transparent !important;
}
div[data-testid="stElementContainer"]:has(iframe[height="0"]),
div[data-testid="stElementContainer"]:has(iframe[height="0px"]) {
  height: 0 !important;
  min-height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  overflow: hidden !important;
}
[data-testid="stMain"] .block-container,
[data-testid="stMainBlockContainer"] {
  padding-top: 3.4rem !important;
}
@media screen and (max-width: 768px) {
  [data-testid="stMain"] .block-container,
  [data-testid="stMainBlockContainer"] {
    padding-top: 3.7rem !important;
    padding-left: 0.65rem !important;
    padding-right: 0.65rem !important;
  }
  .estidlal-unified-header {
    flex-direction: column !important;
    align-items: stretch !important;
    gap: 8px !important;
    padding: 10px 12px !important;
  }
  .estidlal-unified-brand { align-items: flex-start !important; }
  .estidlal-hero-title { font-size: 1.02rem !important; line-height: 1.35 !important; }
  .estidlal-status-pill {
    display: block !important;
    white-space: normal !important;
    border-radius: 12px !important;
    line-height: 1.45 !important;
    padding: 6px 10px !important;
  }
  [data-testid="stHorizontalBlock"] {
    flex-wrap: wrap !important;
    flex-direction: column !important;
    gap: 0.45rem !important;
  }
  [data-testid="stHorizontalBlock"] > div,
  [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
  [data-testid="column"] {
    width: 100% !important;
    flex: 1 1 100% !important;
    min-width: 100% !important;
  }
  [data-testid="stSelectbox"] [data-baseweb="select"] > div,
  [data-testid="stSelectbox"] [data-baseweb="select"] span {
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: unset !important;
    height: auto !important;
  }
  [data-testid="stRadio"] [role="radiogroup"] {
    flex-wrap: wrap !important;
    gap: 0.4rem !important;
  }
  [data-testid="stRadioOption"],
  div[data-testid="stRadio"] label[data-baseweb="radio"] {
    white-space: normal !important;
    max-width: 100% !important;
    height: auto !important;
    line-height: 1.35 !important;
  }
  [data-testid="stRadioOption"] p,
  div[data-testid="stRadio"] label[data-baseweb="radio"] p {
    white-space: normal !important;
    overflow-wrap: anywhere;
  }
  iframe[title="st.iframe"] {
    max-width: 100% !important;
  }
  html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"],
  [data-testid="stMainBlockContainer"] {
    overflow-x: hidden !important;
    max-width: 100vw !important;
  }
  [class*="st-key-dt_box_"] [data-testid="stHorizontalBlock"] {
    flex-direction: row !important;
    flex-wrap: nowrap !important;
    align-items: center !important;
  }
  [class*="st-key-dt_box_"] [data-testid="stHorizontalBlock"] > div,
  [class*="st-key-dt_box_"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"],
  [class*="st-key-dt_box_"] [data-testid="column"] {
    width: auto !important;
    min-width: 0 !important;
    flex: 1 1 auto !important;
  }
  [class*="st-key-dt_box_"] [data-testid="stHorizontalBlock"] > div:last-child,
  [class*="st-key-dt_box_"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:last-child {
    flex: 0 0 46px !important;
    width: 46px !important;
    min-width: 46px !important;
    max-width: 46px !important;
  }
  [data-testid="stMultiSelect"],
  [data-testid="stMultiSelect"] > div,
  [data-testid="stMultiSelect"] [data-baseweb="select"],
  [data-testid="stMultiSelect"] [data-baseweb="select"] > div,
  [data-testid="stMultiSelect"] [data-baseweb="select"] span {
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: unset !important;
    height: auto !important;
    min-height: 44px !important;
    max-width: 100% !important;
  }
  [data-testid="stMultiSelect"] [data-baseweb="tag"],
  [data-testid="stMultiSelect"] span[data-baseweb="tag"] {
    max-width: 100% !important;
    white-space: normal !important;
    height: auto !important;
    overflow: visible !important;
  }
  [data-testid="stMultiSelect"] .react-aria-ComboBox,
  [data-testid="stMultiSelect"] .react-aria-ComboBox > [role="group"],
  [data-testid="stMultiSelect"] [role="group"] {
    height: auto !important;
    max-height: none !important;
    overflow: visible !important;
  }
  [data-testid="stMultiSelectTagsContainer"] {
    display: flex !important;
    flex-wrap: wrap !important;
    align-items: stretch !important;
    gap: 6px !important;
    overflow: visible !important;
    height: auto !important;
    max-height: none !important;
    width: 100% !important;
  }
  [data-testid="stMultiSelectTagsContainer"] span {
    height: auto !important;
    max-height: none !important;
    overflow: visible !important;
    white-space: normal !important;
  }
  [data-testid="stMultiSelectTagsContainer"] > span,
  [data-testid="stMultiSelectTagsContainer"] span {
    white-space: normal !important;
    overflow: visible !important;
    text-overflow: unset !important;
    height: auto !important;
    max-width: 100% !important;
    line-height: 1.45 !important;
  }
  [data-testid="stMultiSelect"] [role="group"] {
    height: auto !important;
    min-height: 44px !important;
    align-items: flex-start !important;
    overflow: visible !important;
  }
  [class*="st-key-law_remove_"] button {
    width: 44px !important;
    min-width: 44px !important;
    max-width: 48px !important;
    padding-left: 0 !important;
    padding-right: 0 !important;
  }
  [data-testid="stDataFrame"],
  [data-testid="stDataEditor"],
  [data-testid="stTable"] {
    max-width: 100% !important;
    overflow-x: auto !important;
  }
}
</style>
    """,
    unsafe_allow_html=True,
)
st.markdown(
    """
<style id="estidlal-mobile-layout">
#bayanah-right-menu-toggle,
#bayanah-right-menu-toggle:hover,
#bayanah-right-menu-toggle:active,
#bayanah-right-menu-toggle:focus {
  color: #FFFFFF !important;
  -webkit-text-fill-color: #FFFFFF !important;
  font-weight: 700 !important;
  background: #1E3A5F !important;
  background-color: #1E3A5F !important;
  border: 1px solid rgba(255, 255, 255, 0.35) !important;
}
.st-key-party_manage_bar [data-testid="stHorizontalBlock"] {
  flex-direction: row !important;
  flex-wrap: wrap !important;
}
.st-key-touch_party_cards,
.st-key-touch_vehicle_cards {
  display: block !important;
}
@media screen and (max-width: 768px) {
  header[data-testid="stHeader"] {
    height: 0 !important;
    min-height: 0 !important;
  }
  [data-testid="stSidebarCollapseButton"],
  [data-testid="stSidebarCollapsedControl"],
  [data-testid="collapsedControl"],
  [data-testid="stExpandSidebarButton"],
  [data-testid="stBaseButton-headerNoPadding"],
  header[data-testid="stHeader"] button {
    display: none !important;
    visibility: hidden !important;
    width: 0 !important;
    height: 0 !important;
    overflow: hidden !important;
  }
  #bayanah-right-menu-toggle {
    position: relative !important;
    top: auto !important;
    right: auto !important;
  }
  [data-testid="stMain"] .block-container,
  [data-testid="stMainBlockContainer"] {
    padding-top: 0.4rem !important;
  }
  .estidlal-unified-header {
    flex-direction: row !important;
    align-items: center !important;
    gap: 8px !important;
    padding: 8px 10px !important;
  }
  .estidlal-unified-header .estidlal-hero-logo {
    width: 36px !important;
    height: 36px !important;
  }
  .estidlal-hero-title { font-size: 0.92rem !important; }
  .estidlal-hero-sub { display: none !important; }
  .estidlal-status-pill {
    font-size: 0.75rem !important;
    padding: 3px 8px !important;
  }
  .st-key-top_cmd_row [data-testid="stHorizontalBlock"] {
    flex-direction: row !important;
    flex-wrap: nowrap !important;
    gap: 0.35rem !important;
  }
  .st-key-top_cmd_row [data-testid="stHorizontalBlock"] > div,
  .st-key-top_cmd_row [data-testid="column"] {
    width: auto !important;
    min-width: 0 !important;
    flex: 1 1 0 !important;
  }
  .st-key-top_cmd_row button {
    min-height: 42px !important;
    padding-left: 4px !important;
    padding-right: 4px !important;
    font-size: 12px !important;
  }
  .st-key-active_tab [role="radiogroup"] {
    display: grid !important;
    grid-template-columns: 1fr 1fr !important;
    gap: 6px !important;
  }
  .st-key-active_tab [role="radiogroup"] label {
    width: 100% !important;
    margin: 0 !important;
  }
  .st-key-party_manage_bar [data-testid="stHorizontalBlock"] {
    flex-direction: column !important;
  }
  [class*="st-key-dt_box_"] [data-testid="stPopover"] button {
    width: 42px !important;
    min-width: 42px !important;
    height: 42px !important;
    min-height: 42px !important;
  }
}
</style>
    """,
    unsafe_allow_html=True,
)

