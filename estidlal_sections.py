# -*- coding: utf-8 -*-
"""أقسام ملف الاستدلال المضافة فوق منظومة بينة."""

from __future__ import annotations

import base64

import pandas as pd
import streamlit as st

from database import empty_assignment_row, get_settings, save_case, save_settings, search_cases
from estidlal_bridge import build_case_from_session, generate_interrogations_from_session, settings_for_print
from print_engine import build_a3_html, build_a4_html
from public_security_logo import custom_emblem_data_uri, save_uploaded_emblem

ACTION_OPTIONS = [
    "إحالة لتقدير الخسائر",
    "طلب تقرير طبي",
    "فحص فني",
    "كفالة حضورية",
    "قرار توقيف مؤقت",
    "إقرار تنازل",
]
ACTION_KEYS = {
    "إحالة لتقدير الخسائر": "damage_estimate",
    "طلب تقرير طبي": "medical_reports",
    "فحص فني": "technical_inspection",
    "كفالة حضورية": "bail",
    "قرار توقيف مؤقت": "temporary_detention",
    "إقرار تنازل": "waiver",
}


def _file_to_data_uri(uploaded) -> str:
    if uploaded is None:
        return ""
    raw = uploaded.getvalue()
    mime = uploaded.type or "image/png"
    return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"


def _persist_uploaded_public_security_logo(uploaded) -> str:
    if uploaded is None:
        return ""
    raw = uploaded.getvalue()
    data_uri = save_uploaded_emblem(raw, uploaded.name or "public_security_custom.png", uploaded.type or "")
    settings = get_settings()
    settings["logo_data_uri"] = data_uri
    save_settings(settings)
    return data_uri


def _current_custom_logo_uri(settings: dict | None = None) -> str:
    settings = settings or get_settings()
    stored = str(settings.get("logo_data_uri") or "").strip()
    if stored.startswith("data:image"):
        return stored
    return custom_emblem_data_uri()


def _ensure_est_state() -> None:
    settings = get_settings()
    st.session_state.setdefault(
        "est_cover",
        {
            "region_police_1": settings.get("region_police_1") or "",
            "region_police_2": settings.get("region_police_2") or "",
            "region_police_3": settings.get("region_police_3") or "",
            "admin_line": settings.get("admin_line")
            or "للمرور / مرور منطقة جازان / قسم مرور العارضة",
            "security_registry": "",
            "agency_code": settings.get("agency_code") or "",
            "security_day": "",
            "security_month": "",
            "security_year": "",
            "accident_number": "",
            "criminal_case_number": "",
            "assignments": [empty_assignment_row() for _ in range(5)],
            "logo_data_uri": _current_custom_logo_uri(settings),
            "logo_grayscale": bool(settings.get("logo_grayscale", True)),
        },
    )
    st.session_state.setdefault("est_interrogations", [])
    st.session_state.setdefault(
        "est_actions",
        {
            "damage_estimate": False,
            "medical_reports": False,
            "technical_inspection": False,
            "bail": False,
            "temporary_detention": False,
            "waiver": False,
            "selected_labels": [],
            "notes": "",
            "letters": [],
        },
    )
    st.session_state.setdefault(
        "est_closing",
        {
            "show_investigator": bool(settings.get("default_show_investigator", True)),
            "show_unit_head": bool(settings.get("default_show_unit_head", True)),
            "show_director": bool(settings.get("default_show_director", True)),
            "close_date": "",
            "close_time": "",
            "notes": "",
        },
    )
    if not st.session_state.get("_est_signers_migrated"):
        closing_now = dict(st.session_state.get("est_closing") or {})
        closing_now["show_investigator"] = True
        closing_now["show_unit_head"] = True
        closing_now["show_director"] = True
        st.session_state.est_closing = closing_now
        st.session_state["_est_signers_migrated"] = True
    st.session_state.setdefault("est_print_mode", "a4")
    st.session_state.setdefault("est_latitude", "")
    st.session_state.setdefault("est_longitude", "")
    st.session_state.setdefault("est_qa_rev", 0)


def render_public_security_sidebar_settings() -> None:
    _ensure_est_state()
    cover = dict(st.session_state.est_cover)
    st.markdown("**شعار الأمن العام للغلاف المطبوع**")
    logo = st.file_uploader(
        "رفع شعار الأمن العام",
        type=["png", "jpg", "jpeg", "webp", "svg"],
        key="est_sidebar_logo_uploader",
    )
    if logo is not None:
        cover["logo_data_uri"] = _persist_uploaded_public_security_logo(logo)
        st.session_state.est_cover = cover
        st.caption("حُفظ الشعار في مجلد assets ويظهر مباشرة على الغلاف.")


def render_estidlal_file_tab() -> None:
    _ensure_est_state()
    cover = dict(st.session_state.est_cover)
    st.subheader("بيانات الغلاف الرسمي")
    st.caption("خانات شرطة المنطقة فارغة افتراضياً وقابلة للتعبئة. سطر الإدارة العامة قابل للتعديل.")
    c1, c2, c3 = st.columns(3)
    with c1:
        cover["region_police_1"] = st.text_input(
            "شرطة منطقة — الخانة الأولى",
            value=cover.get("region_police_1", ""),
            key="est_region_1",
        )
    with c2:
        cover["region_police_2"] = st.text_input(
            "شرطة منطقة — الخانة الثانية",
            value=cover.get("region_police_2", ""),
            key="est_region_2",
        )
    with c3:
        cover["region_police_3"] = st.text_input(
            "شرطة منطقة — الخانة الثالثة",
            value=cover.get("region_police_3", ""),
            key="est_region_3",
        )
    cover["admin_line"] = st.text_input(
        "الإدارة العامة",
        value=cover.get("admin_line") or "للمرور / مرور منطقة جازان / قسم مرور العارضة",
        key="est_admin_line",
    )
    logo = st.file_uploader(
        "رفع شعار الأمن العام",
        type=["png", "jpg", "jpeg", "webp", "svg"],
        key="est_logo_uploader",
    )
    if logo is not None:
        cover["logo_data_uri"] = _persist_uploaded_public_security_logo(logo)
    cover["logo_grayscale"] = st.checkbox(
        "طباعة شعار الأمن العام بالتدرج الرمادي الرسمي (مطابق للمطابع)",
        value=bool(cover.get("logo_grayscale", True)),
        key="est_logo_grayscale",
    )
    stored_gray = bool(get_settings().get("logo_grayscale", True))
    if bool(cover["logo_grayscale"]) != stored_gray:
        settings = get_settings()
        settings["logo_grayscale"] = bool(cover["logo_grayscale"])
        save_settings(settings)

    st.markdown("**رقم الحالة الأمنية**")
    s1, s2, s3, s4, s5 = st.columns(5)
    with s1:
        cover["security_registry"] = st.text_input(
            "رقم القيد في سجل البلاغات",
            value=cover.get("security_registry", ""),
            max_chars=6,
            key="est_security_registry",
        )
    with s2:
        cover["agency_code"] = st.text_input(
            "رمز الجهة",
            value=cover.get("agency_code", ""),
            max_chars=4,
            key="est_agency_code",
        )
    with s3:
        cover["security_day"] = st.text_input(
            "اليوم",
            value=cover.get("security_day", ""),
            max_chars=2,
            key="est_security_day",
        )
    with s4:
        cover["security_month"] = st.text_input(
            "الشهر",
            value=cover.get("security_month", ""),
            max_chars=2,
            key="est_security_month",
        )
    with s5:
        cover["security_year"] = st.text_input(
            "السنة",
            value=cover.get("security_year", ""),
            max_chars=2,
            key="est_security_year",
        )
    n1, n2 = st.columns(2)
    with n1:
        cover["accident_number"] = st.text_input(
            "رقم الحادث المروري للغلاف",
            value=cover.get("accident_number") or str(st.session_state.get("p1_acc_number") or ""),
            max_chars=18,
            key="est_accident_number",
        )
    with n2:
        cover["criminal_case_number"] = st.text_input(
            "رقم القضية الجنائية",
            value=cover.get("criminal_case_number", ""),
            max_chars=18,
            key="est_criminal_case_number",
        )
    assignments = cover.get("assignments") or [empty_assignment_row() for _ in range(5)]
    while len(assignments) < 5:
        assignments.append(empty_assignment_row())
    edited = st.data_editor(
        pd.DataFrame(assignments[:5]),
        hide_index=True,
        num_rows="fixed",
        key="est_assignments_editor",
        alt="جدول التكليف في غلاف ملف الاستدلال",
        column_config={
            "rank_name": "رتبة واسم المكلف بالإجراء",
            "assign_date": "تاريخ التكليف",
            "assign_sign": "التوقيع",
            "complete_date": "تاريخ الإنجاز",
            "complete_sign": "التوقيع",
        },
    )
    cover["assignments"] = edited.fillna("").to_dict(orient="records")
    st.session_state.est_cover = cover

    k1, k2 = st.columns(2)
    with k1:
        st.session_state.est_latitude = st.text_input(
            "خط العرض للكروكي",
            value=st.session_state.get("est_latitude", ""),
            key="est_lat_input",
        )
    with k2:
        st.session_state.est_longitude = st.text_input(
            "خط الطول للكروكي",
            value=st.session_state.get("est_longitude", ""),
            key="est_lng_input",
        )

    st.subheader("محاضر الاستجواب وسماع الأقوال")
    if st.button("توليد أسئلة وأجوبة الاستجواب من بيانات الأطراف", icon=":material/quiz:", key="est_generate_qa"):
        st.session_state.est_interrogations = generate_interrogations_from_session()
        st.session_state.est_qa_rev = int(st.session_state.get("est_qa_rev") or 0) + 1
        for key in list(st.session_state.keys()):
            if str(key).startswith("est_q_") or str(key).startswith("est_a_"):
                st.session_state.pop(key, None)
        st.rerun()
    blocks = list(st.session_state.get("est_interrogations") or [])
    qa_rev = int(st.session_state.get("est_qa_rev") or 0)
    if not blocks:
        st.info(
            "ولّد الأسئلة من بيانات الأطراف ونوع الحادث المدخل، ثم عدّل الأقوال عند الحاجة.",
            title="لا توجد محاضر أقوال بعد",
        )
    for b_index, block in enumerate(blocks):
        title = f"{block.get('role') or 'طرف'} — {block.get('party_name') or ''}"
        with st.expander(title, expanded=b_index == 0):
            qa_list = block.get("qa") or []
            for q_index, item in enumerate(qa_list):
                item["q"] = st.text_input(
                    f"س {q_index + 1}",
                    value=item.get("q", ""),
                    key=f"est_q_{qa_rev}_{b_index}_{q_index}",
                )
                item["a"] = st.text_area(
                    f"ج {q_index + 1}",
                    value=item.get("a", ""),
                    key=f"est_a_{qa_rev}_{b_index}_{q_index}",
                )
            st.caption("التوقيع / البصمة قرين أقوال هذا الطرف تُطبع في محضر سماع الأقوال.")
    st.session_state.est_interrogations = blocks

    st.subheader("الإجراءات الملحقة والاعتماد")
    actions = dict(st.session_state.est_actions)
    selected = st.multiselect(
        "الإجراءات الملحقة المطلوبة في الملف",
        ACTION_OPTIONS,
        default=[label for label in (actions.get("selected_labels") or []) if label in ACTION_OPTIONS],
        key="est_actions_multiselect",
    )
    actions["selected_labels"] = selected
    for label, key in ACTION_KEYS.items():
        actions[key] = label in selected
    actions["notes"] = st.text_area(
        "ملاحظات الإجراءات الملحقة",
        value=actions.get("notes", ""),
        key="est_actions_notes",
    )
    st.session_state.est_actions = actions

    closing = dict(st.session_state.est_closing)
    closing["show_investigator"] = st.checkbox(
        "إظهار ضابط الخفر في الاعتماد",
        value=bool(closing.get("show_investigator", True)),
        key="est_show_investigator",
    )
    closing["show_unit_head"] = st.checkbox(
        "إظهار رئيس الحوادث في الاعتماد",
        value=bool(closing.get("show_unit_head", True)),
        key="est_show_unit_head",
    )
    closing["show_director"] = st.checkbox(
        "إظهار مدير القسم في الاعتماد",
        value=bool(closing.get("show_director", True)),
        key="est_show_director",
    )
    d1, d2 = st.columns(2)
    with d1:
        closing["close_date"] = st.text_input(
            "تاريخ إقفال الملف",
            value=closing.get("close_date", ""),
            key="est_close_date",
        )
    with d2:
        closing["close_time"] = st.text_input(
            "وقت إقفال الملف",
            value=closing.get("close_time", ""),
            key="est_close_time",
        )
    closing["notes"] = st.text_area(
        "ملاحظات الإقفال",
        value=closing.get("notes", ""),
        key="est_close_notes",
    )
    st.session_state.est_closing = closing

    if st.button("حفظ إعدادات الغلاف", icon=":material/save:", key="est_save_cover_settings"):
        settings = get_settings()
        settings["region_police_1"] = cover.get("region_police_1", "")
        settings["region_police_2"] = cover.get("region_police_2", "")
        settings["region_police_3"] = cover.get("region_police_3", "")
        settings["admin_line"] = cover.get("admin_line", "")
        settings["agency_code"] = cover.get("agency_code", "")
        if cover.get("logo_data_uri"):
            settings["logo_data_uri"] = cover.get("logo_data_uri")
        settings["logo_grayscale"] = bool(cover.get("logo_grayscale", True))
        save_settings(settings)
        st.success("تم حفظ إعدادات الغلاف.")


def render_estidlal_print_tab() -> None:
    _ensure_est_state()
    st.subheader("طباعة ملف الاستدلال الرسمي")
    st.caption("المعاينة تشمل الغلاف وباقي أوجه ملف الاستدلال الرسمي قبل الطباعة.")
    mode = st.segmented_control(
        "وضع الطباعة",
        options=["a4", "a3"],
        format_func=lambda m: "طباعة A4 متسلسلة" if m == "a4" else "طباعة ملزمة A3 مطوية",
        default=st.session_state.get("est_print_mode", "a4"),
        key="est_print_mode_control",
    )
    if mode:
        st.session_state.est_print_mode = mode
    else:
        mode = st.session_state.est_print_mode
    case = build_case_from_session()
    settings = settings_for_print()
    html_doc = build_a3_html(case, settings) if mode == "a3" else build_a4_html(case, settings)
    c1, c2 = st.columns(2)
    with c1:
        if st.button("حفظ ملف الاستدلال في الأرشيف", icon=":material/save:", key="est_save_archive", width="stretch"):
            case_id = save_case(case, st.session_state.get("est_case_id"))
            st.session_state.est_case_id = case_id
            st.success(f"تم حفظ الملف برقم الأرشيف {case_id}.")
    with c2:
        st.download_button(
            "تنزيل ملف الطباعة",
            data=html_doc.encode("utf-8"),
            file_name="estidlal_booklet_a3.html" if mode == "a3" else "estidlal_a4.html",
            mime="text/html",
            icon=":material/download:",
            key="est_download_print",
            width="stretch",
        )
    st.iframe(html_doc, height=920, alt="معاينة ملف الاستدلال الرسمي قبل الطباعة")
    query = st.text_input("بحث في أرشيف ملفات الاستدلال", key="est_archive_query")
    rows = search_cases(query)
    if rows:
        st.dataframe(
            pd.DataFrame(rows)[["id", "title", "accident_number", "security_number", "party_names", "updated_at"]],
            hide_index=True,
            alt="أرشيف ملفات الاستدلال المحفوظة",
        )


ESTIDLAL_THEME_CSS = """
<style id="estidlal-theme-override">
/* هوية استدلال: تجاوز ثيم بينة الداكن بعد آخر حقن CSS */

html, body, [data-testid="stAppViewContainer"], [data-testid="stHeader"],
[data-testid="stMain"], .stApp, .block-container {
    background: #F1F5F9 !important;
    color: #0F172A !important;
}
h1, h2, h3, h4, h5, h6, label, p, span, li, .stMarkdown, [data-testid="stWidgetLabel"] p {
    color: #0F172A !important;
    -webkit-text-fill-color: #0F172A !important;
}
input, textarea, select,
[data-baseweb="input"] input,
[data-baseweb="textarea"] textarea,
[data-baseweb="select"] > div,
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input,
[data-testid="stSelectbox"] div,
[data-testid="stMultiSelect"] div,
[data-testid="stMultiSelect"] span {
    color: #0F172A !important;
    -webkit-text-fill-color: #0F172A !important;
    background-color: #FFFFFF !important;
    caret-color: #0F172A !important;
    font-weight: 600 !important;
}
[data-baseweb="popover"], [data-baseweb="menu"], ul[role="listbox"],
[data-baseweb="menu"] li, [role="option"] {
    background: #FFFFFF !important;
    color: #0F172A !important;
    -webkit-text-fill-color: #0F172A !important;
}
div[data-testid="stRadio"] label[data-baseweb="radio"] {
    background: #FFFFFF !important;
    border: 1px solid #64748B !important;
    color: #0F172A !important;
}
div[data-testid="stRadio"] label[data-baseweb="radio"] * {
    color: #0F172A !important;
    -webkit-text-fill-color: #0F172A !important;
}
div[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) {
    background: #1B3B5A !important;
    border: 2px solid #64748B !important;
}
div[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) * {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}
.stButton > button, .stDownloadButton > button, button[kind="primary"] {
    background: #0F2537 !important;
    color: #FFFFFF !important;
    border: 1px solid #64748B !important;
}
[data-testid="stDataFrame"], [data-testid="stDataEditor"], [data-testid="stTable"] {
    background: #FFFFFF !important;
    color: #0F172A !important;
}
.bayyinah-login-wrap {
    background: #FFFFFF !important;
    border: 1px solid #64748B !important;
    color: #0F172A !important;
}
.bayyinah-login-wrap h1, .bayyinah-login-wrap p {
    color: #0F172A !important;
}
div[data-testid="stMultiSelect"] div[data-baseweb="select"] > div,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div,
div[data-testid="stMultiSelect"] span[data-baseweb="tag"],
[data-baseweb="tag"] {
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    border: 1px solid #64748B !important;
    color: #0F172A !important;
}
[data-baseweb="tag"] span,
div[data-testid="stMultiSelect"] [data-baseweb="tag"] span {
    color: #0F172A !important;
    -webkit-text-fill-color: #0F172A !important;
}
[data-testid="stSidebar"] {
    background: #0F2537 !important;
    border-left: 1px solid #64748B !important;
}
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3,
[data-testid="stSidebar"] p, [data-testid="stSidebar"] span, [data-testid="stSidebar"] label,
[data-testid="stSidebar"] .stMarkdown, [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
    color: #F8FAFC !important;
    -webkit-text-fill-color: #F8FAFC !important;
}
[data-testid="stSidebar"] input, [data-testid="stSidebar"] textarea,
[data-testid="stSidebar"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] [data-baseweb="select"] span {
    background: #FFFFFF !important;
    color: #0F172A !important;
    -webkit-text-fill-color: #0F172A !important;
    border: 1px solid #64748B !important;
}
.stButton > button, .stDownloadButton > button, button[kind="primary"],
.stButton > button *, .stDownloadButton > button * {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}
[data-testid="stMain"] [data-testid="stWidgetLabel"] p,
[data-testid="stMain"] [data-testid="stWidgetLabel"] label,
[data-testid="stMain"] label,
[data-testid="stMain"] p,
[data-testid="stMain"] span,
[data-testid="stMain"] h1,
[data-testid="stMain"] h2,
[data-testid="stMain"] h3 {
    color: #0F172A !important;
    -webkit-text-fill-color: #0F172A !important;
}
[data-testid="stTextInput"] [data-baseweb="input"],
[data-testid="stNumberInput"] [data-baseweb="input"],
[data-testid="stDateInput"] [data-baseweb="input"],
[data-testid="stTimeInput"] [data-baseweb="input"],
[data-testid="stTextArea"] [data-baseweb="textarea"],
[data-testid="stTextArea"] [data-baseweb="base-input"],
[data-testid="stSelectbox"] [data-baseweb="select"] > div,
[data-testid="stSelectbox"] .react-aria-ComboBox > div,
[data-testid="stMultiSelect"] .react-aria-ComboBox > div,
[data-testid="stSelectboxVirtualDropdown"],
[data-testid="stMultiSelectVirtualDropdown"],
[data-testid="stTextInputRootElement"],
[data-testid="stTextAreaRootElement"],
[data-testid="stNumberInputContainer"] {
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    background-image: none !important;
    color: #0F172A !important;
    border: 1px solid #64748B !important;
    box-shadow: none !important;
}
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input,
[data-testid="stDateInput"] input,
[data-testid="stTimeInput"] input,
[data-testid="stSelectbox"] input,
[data-testid="stMultiSelect"] input,
[data-testid="stSelectbox"] .react-aria-ComboBox,
[data-testid="stSelectbox"] .react-aria-ComboBox *,
[data-testid="stMultiSelect"] .react-aria-ComboBox,
[data-testid="stMultiSelect"] .react-aria-ComboBox * {
    color: #0F172A !important;
    -webkit-text-fill-color: #0F172A !important;
    caret-color: #0F172A !important;
    background-color: transparent !important;
}
[data-testid="stRadioOption"] {
    background: #FFFFFF !important;
    border: 1px solid #64748B !important;
    color: #0F172A !important;
}
[data-testid="stRadioOption"] * {
    color: #0F172A !important;
    -webkit-text-fill-color: #0F172A !important;
}
[data-testid="stRadioOption"][data-selected="true"] {
    background: #1B3B5A !important;
    border: 2px solid #64748B !important;
    color: #FFFFFF !important;
}
[data-testid="stRadioOption"][data-selected="true"] * {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}
.bayyinah-cmd-bar {
    background: #0F2537 !important;
    border: 1px solid #64748B !important;
}
.bayyinah-cmd-bar span {
    color: #F8FAFC !important;
    -webkit-text-fill-color: #F8FAFC !important;
}
.bayyinah-login-wrap,
.bayyinah-login-wrap:empty {
    display: none !important;
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
    padding: 0 !important;
    height: 0 !important;
    margin: 0 !important;
}
[data-testid="stMain"] [data-testid="stRadioOption"] {
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    border: 1px solid #64748B !important;
}
[data-testid="stMain"] [data-testid="stRadioOption"][data-selected="true"] {
    background: #1B3B5A !important;
    background-color: #1B3B5A !important;
    border: 2px solid #64748B !important;
}
[data-testid="stMain"] [data-testid="stRadioOption"][data-selected="true"],
[data-testid="stMain"] [data-testid="stRadioOption"][data-selected="true"] * {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}
.bayyinah-cmd-bar,
.bayyinah-cmd-bar span,
.estidlal-hero-title,
.estidlal-hero-sub,
.estidlal-side-title,
.estidlal-side-sub,
.estidlal-side-ver {
    color: #F8FAFC !important;
    -webkit-text-fill-color: #F8FAFC !important;
}
.stButton > button,
.stDownloadButton > button,
.stButton > button *,
.stDownloadButton > button * {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}
input, textarea,
[data-testid="stTextInputField"],
[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input,
[data-testid="stSelectbox"] input,
[data-testid="stMultiSelect"] input {
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    background-image: none !important;
    color: #0F172A !important;
    -webkit-text-fill-color: #0F172A !important;
    caret-color: #0F172A !important;
}
[data-testid="stSidebar"] input,
[data-testid="stSidebar"] textarea,
[data-testid="stSidebar"] [data-testid="stTextInputField"] {
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    background-image: none !important;
    color: #0F172A !important;
    -webkit-text-fill-color: #0F172A !important;
}
.bayyinah-cmd-bar {
    display: flex !important;
    flex-wrap: wrap !important;
    gap: 8px !important;
    align-items: center !important;
}
.bayyinah-cmd-title {
    display: flex !important;
    flex-direction: column !important;
    min-width: 220px !important;
}
</style>
"""


def inject_estidlal_theme() -> None:
    st.markdown(ESTIDLAL_THEME_CSS, unsafe_allow_html=True)
