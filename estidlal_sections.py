# -*- coding: utf-8 -*-
"""أقسام ملف الاستدلال."""

from __future__ import annotations

import base64
import html
from datetime import datetime

import pandas as pd
import streamlit as st

from database import (
    FILE_STATUS_APPROVED,
    FILE_STATUS_DRAFT,
    FILE_STATUS_REFERRED,
    count_cases_by_status,
    empty_assignment_row,
    get_settings,
    list_cases_by_status,
    save_case,
    save_settings,
    search_cases,
)
from estidlal_bridge import build_case_from_session, generate_interrogations_from_session, settings_for_print
from datetime_inputs import render_hijri_date_input, render_time_input
from fingerprint_image import process_fingerprint_bytes
from opinion_engine import (
    OWNERSHIP_NOT_OWNER,
    OWNERSHIP_OWNER,
    TAADDI_NONE,
    TAADDI_OPTIONS,
    build_structured_opinion,
    driver_is_owner,
    is_driver_party,
)
from traffic_law_db import TRAFFIC_LAW_ARTICLES
from investigation_engine import (
    AUTH_MODES,
    BODY_HOLD_WARNING,
    BODY_PLACE_OPTIONS,
    BODY_RECEIPT_TITLE,
    BODY_RELATION_AGENT,
    BODY_RELATION_DELEGATE,
    BODY_RELATION_FATHER,
    BODY_RELATION_OPTIONS,
    CONVICTION_OPTIONS,
    DEATH_CONVICTION_NO,
    DEATH_CONVICTION_OPTIONS,
    HOSPITAL_WARDS,
    INJURED_CONSCIOUS,
    INJURED_CONSCIOUSNESS_OPTIONS,
    INJURED_UNABLE,
    INVESTIGATION_SCENARIOS,
    MODE_PAPER,
    MODE_TOUCH_CAMERA,
    MODE_TOUCH_OTG,
    PLACE_HOSPITAL,
    PRIVATE_RIGHT_OPTIONS,
    PROCEDURE_RECEIPT_ITEMS,
    PROCEDURE_RECEIPT_TITLE,
    REFERRAL_DESTINATIONS,
    STATEMENT_PLACES,
    UNABLE_REASONS,
    WITNESS_ROLES,
    build_body_receipt_text,
    build_procedure_receipt_text,
    empty_body_receipt,
    empty_chief_review,
    empty_declarations,
    empty_heirs_waiver,
    empty_injured_waiver,
    identity_length_warning,
    infer_father_name,
    infer_scenario,
    is_deceased_party,
    is_fleeing_party,
    is_injured_party,
    is_party_eligible_for_interrogation,
    match_party_for_statement,
    normalize_capture,
    phone_length_warning,
    normalize_death_records,
    normalize_declarations,
    normalize_interrogation_blocks,
    purge_ineligible_statements,
    sync_death_count,
    sync_smart_declarations,
)
from print_engine import build_preview_html, to_arabic_digits
from signature_component import signature_pad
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
    st.session_state.setdefault("est_death_records", [])
    st.session_state.setdefault("est_party_consciousness", {})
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
    st.session_state.setdefault("est_workflow", {"status": FILE_STATUS_DRAFT})
    st.session_state.setdefault("est_investigation_scenario", "")
    st.session_state.setdefault("est_declarations", empty_declarations())
    st.session_state.setdefault("est_chief_review", empty_chief_review())
    st.session_state.setdefault("est_latitude", "")
    st.session_state.setdefault("est_longitude", "")
    st.session_state.setdefault("est_qa_rev", 0)


def render_public_security_sidebar_settings() -> None:
    _ensure_est_state()
    cover = dict(st.session_state.est_cover)
    pin_settings = get_settings()
    pin_value = st.text_input(
        "رمز اعتماد رئيس الحوادث (اختياري)",
        value=str(pin_settings.get("chief_approval_pin") or ""),
        type="password",
        key="est_settings_chief_pin",
        help="اتركه فارغاً لفتح الاعتماد. المثال المرجعي 1122.",
    )
    if pin_value != str(pin_settings.get("chief_approval_pin") or ""):
        pin_settings["chief_approval_pin"] = pin_value
        save_settings(pin_settings)
    render_referred_cases_filter("sidebar")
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


def _today_label() -> str:
    dated = str(st.session_state.get("p1_acc_date") or st.session_state.get("hijri_date") or "").strip()
    return dated or datetime.now().strftime("%Y-%m-%d")


def _party_seed_rows() -> list[dict]:
    rows = st.session_state.get("p1_parties_records") or st.session_state.get("parties") or []
    seeded = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        seeded.append(
            {
                "name": str(row.get("الاسم") or ""),
                "id_number": str(row.get("الهوية") or ""),
                "role": str(row.get("المشاركة") or ""),
            }
        )
    return seeded


def _clear_statement_widgets() -> None:
    for key in list(st.session_state.keys()):
        text = str(key)
        if text == "est_chief_review":
            continue
        if text.startswith(("est_q_", "est_a_", "est_decl_", "est_chief_", "est_cap_")):
            st.session_state.pop(key, None)


def _seed_assignment_date_widgets(assignments: list) -> None:
    for index, row in enumerate(list(assignments or [])[:5]):
        st.session_state[f"est_assign_date_{index}"] = str((row or {}).get("assign_date") or "")
        st.session_state[f"est_complete_date_{index}"] = str((row or {}).get("complete_date") or "")


def apply_saved_case(payload: dict) -> None:
    if not payload:
        return
    from road_terms import normalize_road_terms
    payload = normalize_road_terms(payload)
    st.session_state.est_case_id = payload.get("id")
    cover = dict(payload.get("cover") or {})
    while len(cover.get("assignments") or []) < 5:
        cover.setdefault("assignments", [])
        cover["assignments"].append(empty_assignment_row())
    st.session_state.est_cover = cover
    _seed_assignment_date_widgets(cover.get("assignments") or [])
    loaded_interrogations, _changed = normalize_interrogation_blocks(payload.get("interrogations") or [])
    st.session_state.est_interrogations = loaded_interrogations
    st.session_state.est_declarations = normalize_declarations(payload.get("declarations"))
    st.session_state.est_chief_review = dict(payload.get("chief_review") or empty_chief_review())
    workflow = dict(payload.get("workflow") or {})
    workflow.setdefault("status", FILE_STATUS_DRAFT)
    st.session_state.est_workflow = workflow
    st.session_state.est_actions = dict(payload.get("actions") or {})
    st.session_state.est_closing = dict(payload.get("closing") or {})
    scenario = ""
    blocks = st.session_state.est_interrogations
    if blocks:
        scenario = str(blocks[0].get("scenario") or "")
    st.session_state.est_investigation_scenario = scenario
    report = payload.get("report") or {}
    if report.get("accident_number") or (payload.get("cover") or {}).get("accident_number"):
        st.session_state.p1_acc_number = (payload.get("cover") or {}).get("accident_number") or report.get("accident_number")
    if report.get("location"):
        st.session_state.p1_acc_location = report.get("location")
    if report.get("inspection_notes"):
        st.session_state.p1_inspection_notes = report.get("inspection_notes")
    sketch = dict(payload.get("sketch") or {})
    sketch_uri = str(sketch.get("image_data_uri") or "").strip()
    if sketch_uri.startswith("data:image"):
        st.session_state.sketch_data_url = sketch_uri
    sketch_svg = str(sketch.get("svg_markup") or "").strip()
    if "<svg" in sketch_svg.lower():
        st.session_state.sketch_svg = sketch_svg
    if "include_sketch" in payload:
        st.session_state.include_sketch = bool(payload.get("include_sketch"))
        if payload.get("include_sketch"):
            st.session_state.pop("_omit_sketch_page", None)
        else:
            st.session_state["_omit_sketch_page"] = True
    if report.get("saher_status"):
        st.session_state.p1_saher_status = report.get("saher_status")
    if "saher_notes" in report:
        st.session_state.p1_saher_notes = report.get("saher_notes") or ""
    from dossier_sync import load_dossier_into_session

    load_dossier_into_session(payload)
    st.session_state.est_qa_rev = int(st.session_state.get("est_qa_rev") or 0) + 1
    _clear_statement_widgets()
    _purge_deceased_statement_state()


def _investigation_party_rows() -> list[dict]:
    rows = st.session_state.get("p1_parties_records") or st.session_state.get("parties") or []
    consciousness = dict(st.session_state.get("est_party_consciousness") or {})
    prepared = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            continue
        item = dict(row)
        item["consciousness"] = str(
            consciousness.get(str(index))
            or consciousness.get(index)
            or row.get("حالة الوعي")
            or INJURED_CONSCIOUS
        )
        prepared.append(item)
    return prepared


def _purge_deceased_statement_state() -> None:
    parties = _investigation_party_rows()
    interrogations, declarations, changed = purge_ineligible_statements(
        parties,
        st.session_state.get("est_interrogations") or [],
        st.session_state.get("est_declarations") or {},
    )
    death_records = normalize_death_records(st.session_state.get("est_death_records") or [], parties)
    st.session_state.est_interrogations = interrogations
    declarations["death_records"] = death_records
    declarations["party_consciousness"] = dict(st.session_state.get("est_party_consciousness") or {})
    st.session_state.est_declarations = declarations
    st.session_state.est_death_records = death_records
    if changed:
        st.session_state.est_qa_rev = int(st.session_state.get("est_qa_rev") or 0) + 1
        _clear_statement_widgets()


def request_open_case(case_id: int, tab: str = "") -> None:
    st.session_state["_est_pending_open_case"] = int(case_id)
    if tab:
        st.session_state["_est_pending_tab"] = tab


def render_referred_cases_filter(location: str = "main") -> None:
    count = count_cases_by_status(FILE_STATUS_REFERRED)
    title = f"📥 الملفات المحالة لرئيس الحوادث ({count})"
    rows = list_cases_by_status(FILE_STATUS_REFERRED)
    if location != "sidebar" and not rows:
        with st.expander("فلتر الملفات المحالة لرئيس الحوادث (0)", expanded=False):
            st.caption("لا توجد ملفات بانتظار رأي رئيس الحوادث.")
        return
    if location == "sidebar":
        st.subheader(title)
    else:
        st.info(title, title="فلتر العرض السريع")
    if not rows:
        st.caption("لا توجد ملفات بانتظار رأي رئيس الحوادث.")
        return
    labels = []
    mapping = {}
    for row in rows:
        label = f"{row.get('accident_number') or row.get('id')} — {row.get('title') or 'ملف استدلال'}"
        labels.append(label)
        mapping[label] = int(row["id"])
    choice = st.selectbox(
        "اختر ملفاً محالاً",
        labels,
        key=f"est_referred_choice_{location}",
    )
    if st.button("فتح الملف المحال", key=f"est_open_referred_{location}", width="stretch"):
        request_open_case(mapping[choice], "1 — الغلاف وفتح الملف")
        st.rerun()


def _save_current_case() -> int:
    case = build_case_from_session()
    case_id = save_case(case, st.session_state.get("est_case_id"))
    st.session_state.est_case_id = case_id
    return case_id


def _refer_case_to_chief() -> None:
    today = _today_label()
    cover = dict(st.session_state.get("est_cover") or {})
    assignments = list(cover.get("assignments") or [])
    while len(assignments) < 5:
        assignments.append(empty_assignment_row())
    officer = " ".join(
        part
        for part in (
            str(st.session_state.get("officer_1_rank") or ""),
            str(st.session_state.get("officer_1_name") or ""),
        )
        if part.strip()
    ).strip()
    chief = " ".join(
        part
        for part in (
            str(st.session_state.get("officer_2_rank") or ""),
            str(st.session_state.get("officer_2_name") or ""),
        )
        if part.strip()
    ).strip()
    first = dict(assignments[0])
    first.update(
        {
            "rank_name": officer or first.get("rank_name") or "ضابط الخفر",
            "assign_date": today,
            "complete_date": today,
        }
    )
    second = dict(assignments[1])
    second.update(
        {
            "rank_name": chief or second.get("rank_name") or "رئيس الحوادث",
            "assign_date": today,
            "complete_date": "",
        }
    )
    assignments[0] = first
    assignments[1] = second
    cover["assignments"] = assignments
    st.session_state.est_cover = cover
    _seed_assignment_date_widgets(assignments)
    workflow = dict(st.session_state.get("est_workflow") or {})
    workflow["status"] = FILE_STATUS_REFERRED
    workflow["referred_at"] = today
    st.session_state.est_workflow = workflow
    _save_current_case()


def _approve_chief_review() -> None:
    today = _today_label()
    cover = dict(st.session_state.get("est_cover") or {})
    assignments = list(cover.get("assignments") or [])
    while len(assignments) < 5:
        assignments.append(empty_assignment_row())
    second = dict(assignments[1])
    chief = " ".join(
        part
        for part in (
            str(st.session_state.get("officer_2_rank") or ""),
            str(st.session_state.get("officer_2_name") or ""),
        )
        if part.strip()
    ).strip()
    second["rank_name"] = second.get("rank_name") or chief or "رئيس الحوادث"
    second["complete_date"] = today
    assignments[1] = second
    cover["assignments"] = assignments
    st.session_state.est_cover = cover
    _seed_assignment_date_widgets(assignments)
    review = dict(st.session_state.get("est_chief_review") or empty_chief_review())
    review["approved"] = True
    review["approved_date"] = today
    st.session_state.est_chief_review = review
    workflow = dict(st.session_state.get("est_workflow") or {})
    workflow["status"] = FILE_STATUS_APPROVED
    workflow["approved_at"] = today
    st.session_state.est_workflow = workflow
    closing = dict(st.session_state.get("est_closing") or {})
    closing["close_date"] = closing.get("close_date") or today
    st.session_state.est_closing = closing
    _save_current_case()


def _guard_conviction_word(text: str) -> str:
    cleaned = str(text or "")
    if "إدانة" in cleaned or "إدانه" in cleaned:
        cleaned = cleaned.replace("إدانة", "تحديد المسؤولية").replace("إدانه", "تحديد المسؤولية")
        st.warning("يُثبت الملف تحديد المسؤولية ونسبتها، ولا يُستخدم لفظ الإدانة.")
    return cleaned


def _remember_image(record: dict, field: str, value: str | None) -> None:
    image = str(value or "").strip()
    if image.startswith("data:image") and image != str(record.get(field) or ""):
        record[field] = image
        st.session_state.est_capture_needs_save = True


def _remember_fingerprint(record: dict, uploaded) -> None:
    if uploaded is None:
        return
    raw = uploaded.getvalue()
    digest = str(len(raw)) + ":" + raw[:24].hex()
    if digest == record.get("_fingerprint_digest"):
        return
    record["fingerprint_png"] = process_fingerprint_bytes(raw)
    record["_fingerprint_digest"] = digest
    st.session_state.est_capture_needs_save = True


def render_capture_panel(record: dict, key_prefix: str) -> dict:
    data = normalize_capture(record)
    place = st.segmented_control(
        "مكان سماع الأقوال",
        STATEMENT_PLACES,
        default=data["place"] if data["place"] in STATEMENT_PLACES else STATEMENT_PLACES[0],
        key=f"{key_prefix}_place",
        width="stretch",
        wrap=True,
        required=True,
    )
    if place:
        data["place"] = place
    if data["place"] == PLACE_HOSPITAL:
        data["hospital_name"] = st.text_input(
            "اسم المستشفى",
            value=data.get("hospital_name") or "مستشفى العارضة العام",
            key=f"{key_prefix}_hospital",
        )
        ward = st.segmented_control(
            "القسم",
            HOSPITAL_WARDS,
            default=data["hospital_ward"] if data["hospital_ward"] in HOSPITAL_WARDS else HOSPITAL_WARDS[0],
            key=f"{key_prefix}_ward",
            width="stretch",
        )
        if ward:
            data["hospital_ward"] = ward
        data["bed_or_file"] = st.text_input(
            "رقم السرير أو الملف الطبي (اختياري)",
            value=data.get("bed_or_file") or "",
            key=f"{key_prefix}_bed",
        )
    data["health_note"] = st.text_input(
        "الحالة الصحية عند سماع الأقوال",
        value=data.get("health_note") or "",
        key=f"{key_prefix}_health",
    )
    data["auth_mode"] = st.radio(
        "طريقة توثيق التوقيع والبصمة",
        AUTH_MODES,
        index=AUTH_MODES.index(data["auth_mode"]) if data["auth_mode"] in AUTH_MODES else 0,
        key=f"{key_prefix}_mode",
    )
    if data["auth_mode"] == MODE_PAPER:
        st.caption("تُترك خانة التوقيع ومربع بصمة الإبهام فارغين للتوقيع والبصمة الحية بعد الطباعة في المكتب.")
    elif data["auth_mode"] in {MODE_TOUCH_OTG, MODE_TOUCH_CAMERA}:
        st.markdown("**توقيع لمسي**")
        approved = signature_pad(
            key=f"{key_prefix}_pad",
            existing=data.get("signature_png") or "",
        )
        _remember_image(data, "signature_png", approved)
        if data.get("signature_png"):
            st.image(data["signature_png"], alt="التوقيع المعتمد لهذا الطرف", width=280)
        if data["auth_mode"] == MODE_TOUCH_OTG:
            uploaded = st.file_uploader(
                "رفع صورة البصمة من قارئ OTG",
                type=["png", "jpg", "jpeg", "webp"],
                key=f"{key_prefix}_otg",
            )
        else:
            uploaded = st.camera_input(
                "تصوير البصمة بكاميرا الجوال",
                key=f"{key_prefix}_camera",
                width="stretch",
            )
            studio = st.file_uploader(
                "أو رفع صورة البصمة من الاستوديو",
                type=["png", "jpg", "jpeg", "webp"],
                key=f"{key_prefix}_studio",
            )
            uploaded = uploaded or studio
        _remember_fingerprint(data, uploaded)
        if data.get("fingerprint_png"):
            st.image(data["fingerprint_png"], alt="البصمة بعد إزالة الخلفية", width=180)
    else:
        data["unable_reason"] = st.segmented_control(
            "سبب التعذر الصحي",
            UNABLE_REASONS,
            default=data["unable_reason"] if data["unable_reason"] in UNABLE_REASONS else UNABLE_REASONS[0],
            key=f"{key_prefix}_unable",
            width="stretch",
        ) or data["unable_reason"]
        data["unable_detail"] = st.text_input(
            "تفصيل التعذر إن لزم",
            value=data.get("unable_detail") or "",
            key=f"{key_prefix}_unable_detail",
        )
        data["witness_name"] = st.text_input(
            "اسم الشاهد",
            value=data.get("witness_name") or "",
            key=f"{key_prefix}_witness_name",
        )
        data["witness_role"] = st.segmented_control(
            "صفة الشاهد",
            WITNESS_ROLES,
            default=data["witness_role"] if data["witness_role"] in WITNESS_ROLES else WITNESS_ROLES[0],
            key=f"{key_prefix}_witness_role",
            width="stretch",
        ) or data["witness_role"]
        data["witness_id"] = st.text_input(
            "رقم الهوية أو الرقم الوظيفي",
            value=data.get("witness_id") or "",
            key=f"{key_prefix}_witness_id",
        )
        st.markdown("**توقيع شاهد الحضور**")
        witness_sign = signature_pad(
            key=f"{key_prefix}_witness_pad",
            existing=data.get("witness_signature_png") or "",
        )
        _remember_image(data, "witness_signature_png", witness_sign)
        if data.get("witness_signature_png"):
            st.image(data["witness_signature_png"], alt="توقيع شاهد الحضور", width=280)
    return data


def render_estidlal_cover_section() -> None:
    _ensure_est_state()
    cover = dict(st.session_state.est_cover)
    with st.expander("إعدادات الغلاف وجدول التكليف (الصفوف 1–5)", expanded=False):
        _render_estidlal_cover_fields(cover)


def _render_estidlal_cover_fields(cover: dict) -> None:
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
    editor_rows = []
    for row in assignments[:5]:
        editor_rows.append(
            {
                "rank_name": row.get("rank_name") or "",
                "assign_sign": row.get("assign_sign") or "",
                "complete_sign": row.get("complete_sign") or "",
            }
        )
    edited = st.data_editor(
        pd.DataFrame(editor_rows),
        hide_index=True,
        num_rows="fixed",
        key="est_assignments_editor",
        alt="جدول التكليف في غلاف ملف الاستدلال",
        column_config={
            "rank_name": "رتبة واسم المكلف بالإجراء",
            "assign_sign": "التوقيع",
            "complete_sign": "التوقيع",
        },
    )
    merged_rows = []
    edited_rows = edited.fillna("").to_dict(orient="records")
    for index, edited_row in enumerate(edited_rows):
        source = dict(assignments[index]) if index < len(assignments) else empty_assignment_row()
        assign_key = f"est_assign_date_{index}"
        complete_key = f"est_complete_date_{index}"
        if assign_key not in st.session_state:
            st.session_state[assign_key] = str(source.get("assign_date") or "")
        if complete_key not in st.session_state:
            st.session_state[complete_key] = str(source.get("complete_date") or "")
        date_c1, date_c2 = st.columns(2, gap="medium")
        with date_c1:
            assign_date = render_hijri_date_input(
                f"تاريخ التكليف — الصف {index + 1}",
                assign_key,
                str(source.get("assign_date") or ""),
            )
        with date_c2:
            complete_date = render_hijri_date_input(
                f"تاريخ الإنجاز — الصف {index + 1}",
                complete_key,
                str(source.get("complete_date") or ""),
            )
        source["rank_name"] = edited_row.get("rank_name") or ""
        source["assign_sign"] = edited_row.get("assign_sign") or ""
        source["complete_sign"] = edited_row.get("complete_sign") or ""
        source["assign_date"] = assign_date
        source["complete_date"] = complete_date
        merged_rows.append(source)
    cover["assignments"] = merged_rows
    st.session_state.est_cover = cover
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


def _smart_context() -> dict:
    settings = get_settings()
    parties = _investigation_party_rows()
    chief = dict(st.session_state.get("est_chief_review") or {})
    return {
        "accident_number": str(st.session_state.get("p1_acc_number") or ""),
        "accident_date": str(st.session_state.get("p1_acc_date") or st.session_state.get("hijri_date") or ""),
        "road_name": str(st.session_state.get("sketch_road_name") or st.session_state.get("p1_acc_location") or ""),
        "officer_rank": str(st.session_state.get("officer_1_rank") or settings.get("investigator_rank") or ""),
        "officer_name": str(st.session_state.get("officer_1_name") or settings.get("investigator_name") or ""),
        "liability_approved": bool(chief.get("approved")),
        "liability": [
            {
                "party_name": str((parties[0] or {}).get("الاسم") or "") if parties else "",
                "percent": int(st.session_state.get("p1_ratio") or 0),
            },
            {
                "party_name": str((parties[1] or {}).get("الاسم") or "") if len(parties) > 1 else "",
                "percent": int(st.session_state.get("p2_ratio") or 0),
            },
        ],
    }


def _vehicle_rows_for_sync() -> list[dict]:
    rows = st.session_state.get("p1_vehicles_records") or st.session_state.get("vehicles") or []
    return [dict(row) for row in rows if isinstance(row, dict)]


def _render_receipt_auth(record: dict, key_prefix: str) -> dict:
    data = normalize_capture(record)
    modes = [MODE_PAPER, MODE_TOUCH_CAMERA]
    current = data["auth_mode"] if data["auth_mode"] in modes else MODE_PAPER
    data["auth_mode"] = st.radio(
        "طريقة توثيق التوقيع",
        modes,
        index=modes.index(current),
        key=f"{key_prefix}_mode",
    )
    if data["auth_mode"] == MODE_TOUCH_CAMERA:
        approved = signature_pad(key=f"{key_prefix}_pad", existing=data.get("signature_png") or "")
        _remember_image(data, "signature_png", approved)
        if data.get("signature_png"):
            st.image(data["signature_png"], alt="التوقيع اللمسي المعتمد", width=280)
    else:
        st.caption("يُترك سطر التوقيع فارغاً للتوقيع الحي بعد الطباعة.")
    return data


def _render_live_text(record: dict, text_key: str, manual_key: str, builder) -> None:
    regen_flag = f"{manual_key}_regen_pending"
    if st.session_state.pop(regen_flag, False):
        st.session_state[manual_key] = False
    manual = st.toggle(
        "✏️ تفعيل التعديل اليدوي الحر للنص",
        value=bool(record.get("text_manual")),
        key=manual_key,
    )
    record["text_manual"] = bool(manual)
    generated = builder(record)
    if not record["text_manual"]:
        record["receipt_text"] = generated
        st.session_state[text_key] = generated
        st.markdown("**النص الرسمي المتولد لحظياً**")
        st.write(generated)
        return
    if text_key not in st.session_state:
        st.session_state[text_key] = str(record.get("receipt_text") or generated)
    if st.button("🔄 إعادة التوليد الذكي من الحقول", key=f"{text_key}_regen", width="stretch"):
        st.session_state[text_key] = generated
        record["receipt_text"] = generated
        record["text_manual"] = False
        st.session_state[regen_flag] = True
        st.rerun()
    record["receipt_text"] = st.text_area("النص الرسمي القابل للتعديل", key=text_key, height=220)


def render_estidlal_investigation_section() -> None:
    _ensure_est_state()
    _purge_deceased_statement_state()
    synced_deaths = sync_death_count(
        _investigation_party_rows(),
        st.session_state.get("p1_acc_deaths") or 0,
    )
    if int(st.session_state.get("p1_acc_deaths") or 0) != synced_deaths:
        st.session_state.p1_acc_deaths = synced_deaths
    workflow = dict(st.session_state.get("est_workflow") or {})
    st.subheader("حالة الملف")
    st.caption(str(workflow.get("status") or FILE_STATUS_DRAFT))

    st.subheader("محاضر التحقيق وسماع الأقوال")
    current_scenario = str(st.session_state.get("est_investigation_scenario") or "")
    if current_scenario not in INVESTIGATION_SCENARIOS:
        current_scenario = infer_scenario(
            str(st.session_state.get("p1_acc_type_choice") or st.session_state.get("p1_acc_type") or ""),
            int(st.session_state.get("p1_acc_injuries") or 0),
            int(st.session_state.get("p1_acc_deaths") or 0),
            str(st.session_state.get("p1_acc_cause") or ""),
        )
    scenario = st.selectbox(
        "سيناريو التحقيق",
        INVESTIGATION_SCENARIOS,
        index=INVESTIGATION_SCENARIOS.index(current_scenario),
        key="est_investigation_scenario_choice",
    )
    st.session_state.est_investigation_scenario = scenario
    if st.button("توليد أسئلة التحقيق العميقة حسب السيناريو", icon=":material/quiz:", key="est_generate_qa"):
        _purge_deceased_statement_state()
        previous = {
            (str(item.get("party_name") or ""), str(item.get("role") or "")): item.get("capture")
            for item in (st.session_state.get("est_interrogations") or [])
            if isinstance(item, dict)
        }
        generated = generate_interrogations_from_session()
        for item in generated:
            kept = previous.get((str(item.get("party_name") or ""), str(item.get("role") or "")))
            if kept:
                item["capture"] = kept
        parties_now = _investigation_party_rows()
        generated, declarations, _changed = purge_ineligible_statements(
            parties_now,
            generated,
            st.session_state.get("est_declarations") or {},
        )
        declarations["convictions"] = []
        declarations["conviction_enabled"] = False
        st.session_state.est_interrogations = generated
        st.session_state.est_declarations = declarations
        st.session_state.est_qa_rev = int(st.session_state.get("est_qa_rev") or 0) + 1
        _clear_statement_widgets()
        st.rerun()
    blocks, qa_changed = normalize_interrogation_blocks(st.session_state.get("est_interrogations") or [])
    parties_now = _investigation_party_rows()
    blocks, declarations_now, purged = purge_ineligible_statements(
        parties_now,
        blocks,
        st.session_state.get("est_declarations") or {},
    )
    if qa_changed or purged:
        st.session_state.est_interrogations = blocks
        st.session_state.est_declarations = declarations_now
        st.session_state.est_qa_rev = int(st.session_state.get("est_qa_rev") or 0) + 1
        _clear_statement_widgets()
        st.rerun()
    qa_rev = int(st.session_state.get("est_qa_rev") or 0)
    death_records = normalize_death_records(st.session_state.get("est_death_records") or [], parties_now)
    consciousness = dict(st.session_state.get("est_party_consciousness") or {})
    if not parties_now:
        st.info(
            "اختر سيناريو التحقيق ثم ولّد الأسئلة من بيانات الأطراف.",
            title="لا توجد أطراف بعد",
        )
    for p_index, party in enumerate(parties_now):
        label = str(party.get("الطرف") or f"الطرف {p_index + 1}")
        name = str(party.get("الاسم") or label)
        if is_deceased_party(party):
            record = next((item for item in death_records if item.get("party_index") == p_index), None)
            if record is None:
                record = normalize_death_records([], [party])[0]
                record["party_index"] = p_index
                death_records.append(record)
            st.markdown(
                "<div class='estidlal-death-alert' style='background:#4A1C24;color:#F8FAFC;"
                "border:1px solid #6B7280;border-radius:10px;padding:12px 14px;"
                "font-weight:700;margin:8px 0;'>"
                f"⛔ الطرف ({html.escape(label)}) : {html.escape(name)} — الحالة: متوفى "
                "(محظور نظامياً استجوابه — تم تفعيل إجراءات الوفاة وولي الدم تلقائياً)"
                "</div>",
                unsafe_allow_html=True,
            )
            with st.container(border=True):
                d1, d2 = st.columns(2)
                with d1:
                    record["hospital_morgue"] = st.text_input(
                        "المستشفى / ثلاجة الموتى المودع بها الجثمان",
                        value=record.get("hospital_morgue") or "",
                        key=f"est_death_hosp_{p_index}",
                    )
                with d2:
                    record["death_report_no"] = st.text_input(
                        "رقم وتاريخ التقرير الطبي للوفاة (إن وجد)",
                        value=record.get("death_report_no") or "",
                        key=f"est_death_report_{p_index}",
                    )
                    record["death_report_date"] = render_hijri_date_input(
                        "تاريخ التقرير الطبي للوفاة",
                        f"est_death_report_date_{p_index}",
                        record.get("death_report_date") or "",
                    )
                record["heir_enabled"] = st.checkbox(
                    "📝 تدوين إفادة ولي الدم / الوكيل الشرعي لورثة المتوفى (الحق الخاص)",
                    value=bool(record.get("heir_enabled")),
                    key=f"est_heir_enabled_{p_index}",
                )
                if record["heir_enabled"]:
                    h1, h2 = st.columns(2)
                    with h1:
                        record["heir_name"] = st.text_input(
                            "اسم ولي الدم / الوكيل الشرعي",
                            value=record.get("heir_name") or "",
                            key=f"est_heir_name_{p_index}",
                        )
                        record["heir_relation"] = st.text_input(
                            "صلة القرابة بالمتوفى",
                            value=record.get("heir_relation") or "",
                            key=f"est_heir_rel_{p_index}",
                        )
                    with h2:
                        record["heir_id"] = st.text_input(
                            "هوية ولي الدم / الوكيل الشرعي",
                            value=record.get("heir_id") or "",
                            key=f"est_heir_id_{p_index}",
                        )
                        record["heir_deed_no"] = st.text_input(
                            "رقم صك حصر الورثة",
                            value=record.get("heir_deed_no") or "",
                            key=f"est_heir_deed_{p_index}",
                        )
                    record["heir_agency_no"] = st.text_input(
                        "رقم الوكالة الشرعية",
                        value=record.get("heir_agency_no") or "",
                        key=f"est_heir_agency_{p_index}",
                    )
                    heir_qa = list(record.get("heir_qa") or [])
                    for q_index, item in enumerate(heir_qa):
                        q_no = to_arabic_digits(q_index + 1)
                        item["q"] = st.text_input(
                            f"س{q_no}",
                            value=item.get("q") or "",
                            key=f"est_heir_q_{qa_rev}_{p_index}_{q_index}",
                        )
                        item["a"] = st.text_area(
                            f"ج{q_no}",
                            value=item.get("a") or "",
                            key=f"est_heir_a_{qa_rev}_{p_index}_{q_index}",
                            height=90,
                        )
                    record["heir_qa"] = heir_qa
                    st.markdown("**توقيع وبصمة ولي الدم / الوكيل الشرعي**")
                    record["heir_capture"] = render_capture_panel(
                        record.get("heir_capture") or {},
                        f"est_cap_heir_{qa_rev}_{p_index}",
                    )
            for rec_index, existing in enumerate(death_records):
                if existing.get("party_index") == p_index:
                    death_records[rec_index] = record
                    break
            continue
        if is_fleeing_party(party):
            st.info(
                f"ثبت غياب الطرف ({label}) / {name} لكونه هارباً مجهول البيانات، وجارٍ البحث والتحري عنه. لا يُفتح له محضر س/ج.",
                title="طرف هارب — إثبات إجرائي",
            )
            continue
        if is_injured_party(party):
            choice_key = f"est_consciousness_{p_index}"
            if choice_key not in st.session_state:
                st.session_state[choice_key] = consciousness.get(str(p_index)) or INJURED_CONSCIOUS
            chosen = st.radio(
                f"حالة الوعي وقت الانتقال — {label} / {name}",
                INJURED_CONSCIOUSNESS_OPTIONS,
                key=choice_key,
            )
            consciousness[str(p_index)] = chosen
            party["consciousness"] = chosen
            if chosen == INJURED_UNABLE:
                st.warning(
                    "يُخفى محضر س/ج لهذا المصاب، ويُطبع محضر انتقال للمستشفى وإثبات تعذر سماع أقواله لحالته الصحية.",
                    title="تعذر الاستجواب الطبي",
                )
                continue
        if not is_party_eligible_for_interrogation(party):
            continue
        block = next(
            (
                item
                for item in blocks
                if str(item.get("party_name") or "") == name
                or (
                    str(item.get("party_id") or "")
                    and str(item.get("party_id") or "") == str(party.get("الهوية") or "")
                )
            ),
            None,
        )
        if not block:
            st.caption(f"ولّد أسئلة التحقيق لفتح محضر {label} / {name}.")
            continue
        b_index = blocks.index(block)
        title = f"{block.get('role') or 'طرف'} — {block.get('party_name') or ''}"
        with st.expander(title, expanded=b_index == 0):
            qa_list = block.get("qa") or []
            for q_index, item in enumerate(qa_list):
                q_no = to_arabic_digits(q_index + 1)
                item["q"] = st.text_input(
                    f"س{q_no}",
                    value=item.get("q", ""),
                    key=f"est_q_{qa_rev}_{b_index}_{q_index}",
                )
                answer_height = 140 if q_index == 1 else 90
                answer_placeholder = (
                    "دوّن رواية الطرف التفصيلية لكيفية وقوع الحادث بحرية كاملة..."
                    if q_index == 1
                    else None
                )
                item["a"] = st.text_area(
                    f"ج{q_no}",
                    value=item.get("a", ""),
                    key=f"est_a_{qa_rev}_{b_index}_{q_index}",
                    height=answer_height,
                    placeholder=answer_placeholder,
                )
            st.markdown("**مكان الأقوال وتوثيق التوقيع والبصمة**")
            block["capture"] = render_capture_panel(block.get("capture") or {}, f"est_cap_q_{qa_rev}_{b_index}")
    st.session_state.est_interrogations = blocks
    st.session_state.est_death_records = death_records
    st.session_state.est_party_consciousness = consciousness

    st.subheader("الإقرارات الختامية")
    declarations = normalize_declarations(st.session_state.get("est_declarations"), parties_now)
    declarations = sync_smart_declarations(
        declarations,
        parties_now,
        _vehicle_rows_for_sync(),
        _smart_context(),
        death_records,
    )
    declarations["convictions"] = []
    declarations["conviction_enabled"] = False

    st.markdown("**إقرار تنازل مصاب**")
    waivers = list(declarations.get("injured_waivers") or [])
    add_col, _rest = st.columns([1, 2])
    with add_col:
        if st.button("إضافة بطاقة تنازل لمصاب", key="est_add_injured_waiver", width="stretch"):
            waivers.append(empty_injured_waiver())
            declarations["injured_waivers"] = waivers
            st.session_state.est_declarations = declarations
            st.rerun()
    kept_waivers = []
    for index, row in enumerate(waivers):
        matched_waiver = match_party_for_statement(
            parties_now,
            str(row.get("injured_name") or ""),
            str(row.get("injured_id") or ""),
        )
        if matched_waiver and is_deceased_party(matched_waiver):
            continue
        with st.container(border=True):
            st.markdown(f"**بطاقة تنازل المصاب {index + 1}**")
            c1, c2 = st.columns(2)
            with c1:
                row["injured_name"] = st.text_input("اسم المصاب", value=row.get("injured_name") or "", key=f"est_decl_inj_name_{qa_rev}_{index}")
                row["injury_type"] = st.text_input("نوع الإصابة", value=row.get("injury_type") or "", key=f"est_decl_inj_type_{qa_rev}_{index}")
                row["waived_to"] = st.text_input("اسم المتنازل له", value=row.get("waived_to") or "", key=f"est_decl_inj_to_{qa_rev}_{index}")
                row["witness_1_name"] = st.text_input("اسم الشاهد الأول", value=row.get("witness_1_name") or "", key=f"est_decl_w1_name_{qa_rev}_{index}")
            with c2:
                row["injured_id"] = st.text_input("هوية المصاب", value=row.get("injured_id") or "", key=f"est_decl_inj_id_{qa_rev}_{index}")
                row["hospital"] = st.text_input("المستشفى", value=row.get("hospital") or "", key=f"est_decl_inj_hosp_{qa_rev}_{index}")
                row["witness_1_id"] = st.text_input("هوية الشاهد الأول", value=row.get("witness_1_id") or "", key=f"est_decl_w1_id_{qa_rev}_{index}")
                row["witness_2_name"] = st.text_input("اسم الشاهد الثاني", value=row.get("witness_2_name") or "", key=f"est_decl_w2_name_{qa_rev}_{index}")
                row["witness_2_id"] = st.text_input("هوية الشاهد الثاني", value=row.get("witness_2_id") or "", key=f"est_decl_w2_id_{qa_rev}_{index}")
            row["waiver_text"] = st.text_area(
                "نص التنازل الشرعي عن الحق الخاص والأرش والتعويض",
                value=row.get("waiver_text") or "",
                key=f"est_decl_inj_text_{qa_rev}_{index}",
            )
            row["capture"] = render_capture_panel(row.get("capture") or {}, f"est_cap_inj_{qa_rev}_{index}")
            if st.button("حذف هذه البطاقة", key=f"est_decl_inj_del_{qa_rev}_{index}"):
                continue
            kept_waivers.append(row)
    declarations["injured_waivers"] = kept_waivers

    deceased_rows = [row for row in parties_now if is_deceased_party(row)]
    heirs = dict(declarations.get("heirs_waiver") or empty_heirs_waiver())
    if deceased_rows:
        first_dead = deceased_rows[0]
        dead_name = str(first_dead.get("الاسم") or "")
        if dead_name and not str(heirs.get("deceased_name") or "").strip():
            heirs["deceased_name"] = dead_name
        if not str(st.session_state.get("est_decl_heirs_name") or "").strip() and heirs.get("deceased_name"):
            st.session_state["est_decl_heirs_name"] = heirs["deceased_name"]
    heirs["enabled"] = st.checkbox(
        "تفعيل إقرار تنازل ذوي المتوفى عن الحق الخاص",
        value=bool(heirs.get("enabled")),
        key="est_decl_heirs_enabled",
    )
    if heirs["enabled"]:
        h1, h2 = st.columns(2)
        with h1:
            heirs["deceased_name"] = st.text_input("اسم المتوفى", value=heirs.get("deceased_name") or "", key="est_decl_heirs_name")
            heirs["id_number"] = st.text_input("رقم هوية الوكيل أو الورثة", value=heirs.get("id_number") or "", key="est_decl_heirs_id")
            heirs["heirs_deed_no"] = st.text_input("رقم صك حصر الورثة", value=heirs.get("heirs_deed_no") or "", key="est_decl_heirs_deed")
            heirs["agency_no"] = st.text_input("رقم الوكالة الشرعية", value=heirs.get("agency_no") or "", key="est_decl_heirs_agency")
        with h2:
            heirs["agent_or_heirs"] = st.text_input("اسم الوكيل الشرعي أو الورثة", value=heirs.get("agent_or_heirs") or "", key="est_decl_heirs_agent")
            heirs["heirs_deed_date"] = render_hijri_date_input(
                "تاريخ صك حصر الورثة",
                "est_decl_heirs_deed_date",
                heirs.get("heirs_deed_date") or "",
            )
            heirs["agency_date"] = render_hijri_date_input(
                "تاريخ الوكالة الشرعية",
                "est_decl_heirs_agency_date",
                heirs.get("agency_date") or "",
            )
        heirs["waiver_text"] = st.text_area(
            "نص التنازل مع بقاء الحق العام",
            value=heirs.get("waiver_text") or "",
            key="est_decl_heirs_text",
        )
        hw1, hw2 = st.columns(2)
        with hw1:
            heirs["witness_1_name"] = st.text_input("اسم الشاهد الأول", value=heirs.get("witness_1_name") or "", key="est_decl_heirs_w1_name")
            heirs["witness_1_id"] = st.text_input("هوية الشاهد الأول", value=heirs.get("witness_1_id") or "", key="est_decl_heirs_w1_id")
        with hw2:
            heirs["witness_2_name"] = st.text_input("اسم الشاهد الثاني", value=heirs.get("witness_2_name") or "", key="est_decl_heirs_w2_name")
            heirs["witness_2_id"] = st.text_input("هوية الشاهد الثاني", value=heirs.get("witness_2_id") or "", key="est_decl_heirs_w2_id")
        heirs["capture"] = render_capture_panel(heirs.get("capture") or {}, f"est_cap_heirs_{qa_rev}")
    declarations["heirs_waiver"] = heirs
    declarations["death_records"] = death_records
    declarations["party_consciousness"] = consciousness

    receipts = list(declarations.get("body_receipts") or [])
    for index, body in enumerate(receipts):
        party_index = int(body.get("party_index") or index)
        with st.container(border=True):
            st.markdown(f"**{BODY_RECEIPT_TITLE}**")
            st.caption(
                f"المتوفى: {body.get('deceased_name') or ''} — الهوية: {body.get('deceased_id') or ''} — "
                f"الجنسية: {body.get('nationality') or 'غير مدخلة'} — الحادث: {body.get('accident_number') or ''} — "
                f"التاريخ: {body.get('accident_date') or ''} — الطريق: {body.get('road_name') or ''}"
            )
            body["hospital_morgue"] = st.text_input(
                "ثلاجة الموتى بالمستشفى",
                value=body.get("hospital_morgue") or "مستشفى العارضة العام",
                key=f"est_smart_body_hosp_{party_index}",
            )
            rel_key = f"est_smart_body_rel_{party_index}"
            name_key = f"est_smart_body_recipient_{party_index}"
            infer_key = f"est_smart_body_infer_{party_index}"
            body["recipient_relation"] = st.selectbox(
                "صفة المُقر وصلة القرابة",
                BODY_RELATION_OPTIONS,
                index=BODY_RELATION_OPTIONS.index(body.get("recipient_relation"))
                if body.get("recipient_relation") in BODY_RELATION_OPTIONS
                else 0,
                key=rel_key,
            )
            inferred = infer_father_name(str(body.get("deceased_name") or ""))
            current_name = str(st.session_state.get(name_key) or body.get("recipient_name") or "")
            previous_inferred = str(st.session_state.get(infer_key) or body.get("inferred_recipient_name") or "")
            if body["recipient_relation"] == BODY_RELATION_FATHER and inferred:
                if not current_name or current_name == previous_inferred:
                    st.session_state[name_key] = inferred
                    current_name = inferred
            st.session_state[infer_key] = inferred
            body["inferred_recipient_name"] = inferred
            c1, c2 = st.columns(2)
            with c1:
                body["recipient_name"] = st.text_input(
                    "اسم المستلم",
                    value=current_name,
                    key=name_key,
                )
                body["recipient_id"] = st.text_input(
                    "هوية المستلم",
                    value=body.get("recipient_id") or "",
                    key=f"est_smart_body_id_{party_index}",
                )
                id_warning = identity_length_warning(body["recipient_id"])
                if id_warning:
                    st.caption(id_warning)
            with c2:
                body["recipient_phone"] = st.text_input(
                    "جوال المستلم",
                    value=body.get("recipient_phone") or "",
                    key=f"est_smart_body_phone_{party_index}",
                )
                phone_warning = phone_length_warning(body["recipient_phone"])
                if phone_warning:
                    st.caption(phone_warning)
                body["document_place"] = st.selectbox(
                    "مكان توثيق الإقرار والسند",
                    BODY_PLACE_OPTIONS,
                    index=BODY_PLACE_OPTIONS.index(body.get("document_place"))
                    if body.get("document_place") in BODY_PLACE_OPTIONS
                    else 0,
                    key=f"est_smart_body_place_{party_index}",
                )
            if body["recipient_relation"] == BODY_RELATION_AGENT:
                a1, a2, a3 = st.columns(3)
                with a1:
                    body["agency_no"] = st.text_input(
                        "رقم الوكالة الشرعية",
                        value=body.get("agency_no") or "",
                        key=f"est_smart_body_agency_{party_index}",
                    )
                with a2:
                    body["agency_date"] = render_hijri_date_input(
                        "تاريخ الوكالة",
                        f"est_smart_body_agency_date_{party_index}",
                        body.get("agency_date") or "",
                    )
                with a3:
                    body["heirs_deed_no"] = st.text_input(
                        "رقم صك حصر الورثة",
                        value=body.get("heirs_deed_no") or "",
                        key=f"est_smart_body_deed_{party_index}",
                    )
            if body["recipient_relation"] == BODY_RELATION_DELEGATE:
                d1, d2 = st.columns(2)
                with d1:
                    body["delegation_no"] = st.text_input(
                        "رقم خطاب التفويض الرسمي / السفارة",
                        value=body.get("delegation_no") or "",
                        key=f"est_smart_body_deleg_{party_index}",
                    )
                with d2:
                    body["burial_destination"] = st.text_input(
                        "جهة الدفن أو الترحيل",
                        value=body.get("burial_destination") or "",
                        key=f"est_smart_body_dest_{party_index}",
                    )
            body["death_conviction"] = st.selectbox(
                "الإقرار والقناعة بسبب الوفاة",
                DEATH_CONVICTION_OPTIONS,
                index=DEATH_CONVICTION_OPTIONS.index(body.get("death_conviction"))
                if body.get("death_conviction") in DEATH_CONVICTION_OPTIONS
                else 0,
                key=f"est_smart_body_conv_{party_index}",
            )
            body["private_right"] = st.selectbox(
                "الموقف من الحق الخاص",
                PRIVATE_RIGHT_OPTIONS,
                index=PRIVATE_RIGHT_OPTIONS.index(body.get("private_right"))
                if body.get("private_right") in PRIVATE_RIGHT_OPTIONS
                else 0,
                key=f"est_smart_body_right_{party_index}",
            )
            if body["death_conviction"] == DEATH_CONVICTION_NO:
                st.warning(BODY_HOLD_WARNING)
            else:
                p1, p2 = st.columns(2)
                with p1:
                    body["delivery_letter_no"] = st.text_input(
                        "رقم خطاب التسليم",
                        value=body.get("delivery_letter_no") or "",
                        key=f"est_smart_body_letter_{party_index}",
                    )
                    body["delivery_letter_date"] = render_hijri_date_input(
                        "تاريخ خطاب التسليم",
                        f"est_smart_body_letter_date_{party_index}",
                        body.get("delivery_letter_date") or "",
                    )
                with p2:
                    body["burial_permit_no"] = st.text_input(
                        "رقم تصريح الدفن",
                        value=body.get("burial_permit_no") or "",
                        key=f"est_smart_body_permit_{party_index}",
                    )
                    body["burial_permit_date"] = render_hijri_date_input(
                        "تاريخ تصريح الدفن",
                        f"est_smart_body_permit_date_{party_index}",
                        body.get("burial_permit_date") or "",
                    )
            st.markdown("**الشاهدان المواطنان**")
            w1, w2, w3 = st.columns(3)
            with w1:
                body["witness_1_name"] = st.text_input(
                    "اسم الشاهد الأول",
                    value=body.get("witness_1_name") or "",
                    key=f"est_smart_body_w1_name_{party_index}",
                )
            with w2:
                body["witness_1_id"] = st.text_input(
                    "رقم هوية الشاهد الأول",
                    value=body.get("witness_1_id") or "",
                    key=f"est_smart_body_w1_id_{party_index}",
                )
            with w3:
                body["witness_1_phone"] = st.text_input(
                    "جوال الشاهد الأول",
                    value=body.get("witness_1_phone") or "",
                    key=f"est_smart_body_w1_phone_{party_index}",
                )
            w4, w5, w6 = st.columns(3)
            with w4:
                body["witness_2_name"] = st.text_input(
                    "اسم الشاهد الثاني",
                    value=body.get("witness_2_name") or "",
                    key=f"est_smart_body_w2_name_{party_index}",
                )
            with w5:
                body["witness_2_id"] = st.text_input(
                    "رقم هوية الشاهد الثاني",
                    value=body.get("witness_2_id") or "",
                    key=f"est_smart_body_w2_id_{party_index}",
                )
            with w6:
                body["witness_2_phone"] = st.text_input(
                    "جوال الشاهد الثاني",
                    value=body.get("witness_2_phone") or "",
                    key=f"est_smart_body_w2_phone_{party_index}",
                )
            _render_live_text(
                body,
                f"est_smart_body_text_{party_index}",
                f"est_smart_body_manual_{party_index}",
                build_body_receipt_text,
            )
            body["capture"] = _render_receipt_auth(body.get("capture") or {}, f"est_smart_body_auth_{party_index}")
        receipts[index] = body
    declarations["body_receipts"] = receipts
    declarations["body_receipt"] = receipts[0] if receipts else empty_body_receipt()
    st.session_state.est_declarations = declarations
    if st.session_state.pop("est_capture_needs_save", False):
        _save_current_case()

    st.subheader("الإجراءات الملحقة والاعتماد")
    actions = dict(st.session_state.est_actions)
    selected = st.multiselect(
        "الإجراءات الملحقة المطلوبة في الملف",
        ACTION_OPTIONS,
        default=[label for label in (actions.get("selected_labels") or []) if label in ACTION_OPTIONS],
        key="est_actions_multiselect",
        placeholder="اختر الإجراءات المطلوبة",
        wrap=True,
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

    if st.button("حفظ التحقيق والإقرارات وسند الاستلام", key="est_save_investigation", width="stretch"):
        from dossier_sync import commit_and_save_dossier

        commit_and_save_dossier("tab4_investigation", persist_db=True)
        st.success("تم حفظ التحقيق والإقرارات وسند الاستلام.")
    if st.button(
        "📤 إنهاء التحقيق وإحالة الملف إلى رئيس الحوادث",
        key="est_refer_to_chief",
        width="stretch",
    ):
        from dossier_sync import commit_and_save_dossier

        commit_and_save_dossier("tab4_refer", persist_db=True)
        _refer_case_to_chief()
        st.success("أُحيل الملف إلى رئيس الحوادث، وسُجّل التكليف في جدول الغلاف.")
        st.rerun()


def render_estidlal_inspection_closing() -> None:
    _ensure_est_state()
    st.subheader("تواقيع إقفال محضر المعاينة")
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
        closing["close_date"] = render_hijri_date_input(
            "تاريخ إقفال الملف",
            "est_close_date",
            closing.get("close_date", ""),
        )
    with d2:
        closing["close_time"] = render_time_input(
            "وقت إقفال الملف",
            "est_close_time",
            closing.get("close_time", ""),
        )
    closing["notes"] = st.text_area(
        "ملاحظات الإقفال",
        value=closing.get("notes", ""),
        key="est_close_notes",
    )
    st.session_state.est_closing = closing
    if st.button("حفظ/اعتماد المعاينة والبلاغ", key="est_save_inspection", width="stretch"):
        from dossier_sync import commit_and_save_dossier

        commit_and_save_dossier("tab3_inspection", persist_db=True)
        st.success("تم حفظ واعتماد المعاينة والبلاغ.")


def _opinion_party_rows() -> list[dict]:
    rows = st.session_state.get("p1_parties_records") or st.session_state.get("parties") or []
    return [dict(row) for row in rows if isinstance(row, dict)]


def _opinion_vehicle_rows() -> list[dict]:
    rows = st.session_state.get("p1_vehicles_records") or st.session_state.get("vehicles") or []
    return [dict(row) for row in rows if isinstance(row, dict)]


def _opinion_driver_slots() -> list[tuple[dict, dict]]:
    vehicles = _opinion_vehicle_rows()
    slots = []
    vehicle_index = 0
    for party in _opinion_party_rows():
        if not (str(party.get("الاسم") or "").strip() or str(party.get("الهوية") or "").strip()):
            continue
        if not is_driver_party(party):
            continue
        vehicle = vehicles[vehicle_index] if vehicle_index < len(vehicles) else {}
        vehicle_index += 1
        slots.append((party, vehicle if isinstance(vehicle, dict) else {}))
    return slots


def _render_structured_opinion_controls(review: dict) -> dict:
    pending = st.session_state.pop("_pending_structured_opinion", None)
    if pending:
        st.session_state["est_structured_opinion_preview"] = pending
        st.session_state["structured_opinion_text"] = pending
        review["liability_text"] = pending
        review["opinion_text"] = pending
    st.markdown("### الرأي والمسؤولية والإحالة")
    slots = _opinion_driver_slots()
    road_default = 0
    try:
        road_default = int(st.session_state.get("opinion_road_speed") or st.session_state.get("p1_road_speed") or 0)
    except (TypeError, ValueError):
        road_default = 0
    road_speed = st.number_input(
        "السرعة النظامية للطريق (كلم/ساعة)",
        min_value=0,
        max_value=200,
        value=road_default,
        step=1,
        key="opinion_road_speed",
    )
    article_options = [
        str(article.get("id"))
        for article in TRAFFIC_LAW_ARTICLES
        if isinstance(article, dict) and article.get("id")
    ]
    article_labels = {
        str(article.get("id")): str(article.get("label") or article.get("id"))
        for article in TRAFFIC_LAW_ARTICLES
        if isinstance(article, dict) and article.get("id")
    }
    drivers_payload = {}
    for index, (party, vehicle) in enumerate(slots):
        name = str(party.get("الاسم") or f"السائق {index + 1}")
        st.markdown(f"**{name}**")
        default_ratio = 0
        if index == 0:
            default_ratio = int(st.session_state.get("p1_ratio") or 0)
        elif index == 1:
            default_ratio = int(st.session_state.get("p2_ratio") or 0)
        ratio = st.number_input(
            "نسبة المسؤولية (%)",
            min_value=0,
            max_value=100,
            value=int(st.session_state.get(f"opinion_ratio_{index}", default_ratio) or 0),
            step=1,
            key=f"opinion_ratio_{index}",
        )
        violations = st.multiselect(
            "المخالفات النظامية المنسوبة له",
            options=article_options,
            format_func=lambda item: article_labels.get(item, item),
            key=f"opinion_violations_{index}",
            placeholder="اختر المخالفات المنسوبة",
            wrap=True,
        )
        speed = st.number_input(
            "السرعة المقرّ بها / المرصودة للسائق (كلم/ساعة)",
            min_value=0,
            max_value=300,
            value=int(st.session_state.get(f"opinion_speed_{index}", 0) or 0),
            step=1,
            key=f"opinion_speed_{index}",
        )
        owner_default = OWNERSHIP_OWNER if driver_is_owner(vehicle.get("ملكية المركبة")) else OWNERSHIP_NOT_OWNER
        ownership = st.selectbox(
            "ملكية المركبة للسائق",
            [OWNERSHIP_OWNER, OWNERSHIP_NOT_OWNER],
            index=0 if owner_default == OWNERSHIP_OWNER else 1,
            key=f"opinion_ownership_{index}",
        )
        drivers_payload[str(index)] = {
            "ratio": int(ratio),
            "violations": list(violations or []),
            "speed": int(speed or 0),
            "ownership": ownership,
            "proof": "إفادته",
        }
    taaddi = st.multiselect(
        "صور التعدي والتفريط الإضافية (المادة 62)",
        options=list(TAADDI_OPTIONS),
        default=[TAADDI_NONE],
        key="opinion_taaddi_forms",
        placeholder="اختر صور التعدي والتفريط",
        wrap=True,
    )
    destination = review.get("destination") if review.get("destination") in REFERRAL_DESTINATIONS else REFERRAL_DESTINATIONS[0]
    if st.button("✨ توليد الرأي والمسؤولية بالترتيب النظامي المعتمد", key="opinion_generate_structured", width="stretch"):
        text = build_structured_opinion(
            {
                "parties": _opinion_party_rows(),
                "vehicles": _opinion_vehicle_rows(),
                "road_speed": int(road_speed or 0),
                "destination": destination,
                "destination_detail": review.get("destination_detail") or "",
                "controls": {"drivers": drivers_payload, "taaddi_forms": list(taaddi or []), "road_speed": int(road_speed or 0)},
            }
        )
        if slots:
            st.session_state["p1_ratio"] = int(drivers_payload.get("0", {}).get("ratio") or 0)
        if len(slots) > 1:
            st.session_state["p2_ratio"] = int(drivers_payload.get("1", {}).get("ratio") or 0)
        st.session_state["_pending_structured_opinion"] = text
        st.rerun()
    preview = st.text_area(
        "معاينة الرأي والمسؤولية وتعديلها",
        value=st.session_state.get("structured_opinion_text") or review.get("liability_text") or "",
        height=320,
        key="est_structured_opinion_preview",
    )
    preview = _guard_conviction_word(preview)
    st.session_state["structured_opinion_text"] = preview
    review["liability_text"] = preview
    if preview:
        review["opinion_text"] = preview
    return review


def render_estidlal_chief_section() -> None:
    _ensure_est_state()
    st.subheader("اعتماد رئيس الحوادث وجهة الرفع النهائية")
    review = dict(st.session_state.get("est_chief_review") or empty_chief_review())
    settings_now = get_settings()
    pin = str(settings_now.get("chief_approval_pin") or "").strip()
    locked = bool(review.get("approved")) and bool(pin) and not bool(st.session_state.get("est_chief_pin_ok"))
    if pin:
        entered = st.text_input(
            "رمز اعتماد رئيس الحوادث",
            value="",
            type="password",
            key="est_chief_pin_input",
            help="رمز اختياري من إعدادات القسم. المثال المرجعي 1122.",
        )
        if entered and entered == pin:
            st.session_state.est_chief_pin_ok = True
            locked = False
        elif entered:
            st.error("رمز الاعتماد غير مطابق.")
    if locked:
        st.warning("الملف معتمد ومقفل. أدخل رمز الاعتماد لتعديله.")
    else:
        review = _render_structured_opinion_controls(review)
        review["opinion_text"] = _guard_conviction_word(
            st.text_area(
                "الرأي الفني النهائي",
                value=review.get("opinion_text") or "",
                key="est_chief_opinion",
            )
        )
        review["causes"] = _guard_conviction_word(
            st.text_area(
                "أسباب الحادث",
                value=review.get("causes") or "",
                key="est_chief_causes",
            )
        )
        review["legal_texts"] = _guard_conviction_word(
            st.text_area(
                "المواد النظامية بنصها الحرفي",
                value=review.get("legal_texts") or "",
                key="est_chief_legal",
            )
        )
        review["liability_text"] = _guard_conviction_word(
            st.session_state.get("structured_opinion_text") or review.get("liability_text") or ""
        )
        destination = review.get("destination") if review.get("destination") in REFERRAL_DESTINATIONS else REFERRAL_DESTINATIONS[0]
        review["destination"] = st.selectbox(
            "جهة الرفع النهائية",
            REFERRAL_DESTINATIONS,
            index=REFERRAL_DESTINATIONS.index(destination),
            key="est_chief_destination",
        )
        detail_label = (
            "تسمية الدائرة أو المحافظة"
            if review["destination"] == REFERRAL_DESTINATIONS[0]
            else "الوحدة المختصة"
        )
        detail_placeholder = (
            "النيابة العامة بمحافظة العارضة"
            if review["destination"] == REFERRAL_DESTINATIONS[0]
            else "شعبة الحوادث / الهيئة المرورية"
        )
        review["destination_detail"] = st.text_input(
            detail_label,
            value=review.get("destination_detail") or "",
            placeholder=detail_placeholder,
            key="est_chief_destination_detail",
        )
        st.session_state.est_chief_review = review
        if st.button("اعتماد وحفظ الرأي والمسؤولية", key="est_save_opinion", width="stretch"):
            from dossier_sync import commit_and_save_dossier

            commit_and_save_dossier("tab5_opinion", persist_db=True)
            st.success("تم اعتماد وحفظ الرأي والمسؤولية.")
        if st.button("✅ اعتماد رئيس الحوادث وإقفال الملف للرفع", key="est_chief_approve", width="stretch"):
            from dossier_sync import commit_and_save_dossier

            commit_and_save_dossier("tab5_chief", persist_db=True)
            _approve_chief_review()
            st.success("اعتُمد الملف وأُقفل للرفع، وسُجّل تاريخ إنجاز رئيس الحوادث في الغلاف.")
            st.rerun()


def render_estidlal_file_tab() -> None:
    render_estidlal_cover_section()
    render_estidlal_investigation_section()
    render_estidlal_inspection_closing()
    render_estidlal_chief_section()


PRINT_MODE_LABELS = {
    "a4": "طباعة ملف الاستدلال المتسلسل (A4)",
    "a3_full": "طباعة الملزمة المطوية (A3)",
    "a3_investigation": "طباعة أوراق التحقيق والإقرارات فقط — للخفر",
    "a3_chief": "طباعة أوراق الغلاف والمعاينة والرأي والإحالة — لرئيس الحوادث",
}


def render_estidlal_print_tab() -> None:
    _ensure_est_state()
    st.subheader("طباعة ملف الاستدلال الرسمي")
    st.caption("صفحات ١-٤ للفتح والكروكي والمعاينة، تليها صفحات التحقيق والإقرارات ثم الرأي والمسؤولية والإحالة بتسلسل متصل.")
    current_mode = st.session_state.get("est_print_mode", "a4")
    if current_mode not in PRINT_MODE_LABELS:
        current_mode = "a4"
    mode = st.segmented_control(
        "خيارات الطباعة",
        options=list(PRINT_MODE_LABELS),
        format_func=lambda item: PRINT_MODE_LABELS[item],
        default=current_mode,
        key="est_print_mode_control_v2",
        width="stretch",
        wrap=True,
    )
    if mode:
        st.session_state.est_print_mode = mode
    else:
        mode = current_mode
    from dossier_sync import commit_and_save_dossier

    commit_and_save_dossier("print_preview", persist_db=False)
    case = build_case_from_session()
    settings = settings_for_print()
    html_doc = build_preview_html(case, settings, mode)
    c1, c2 = st.columns(2)
    with c1:
        if st.button("💾 حفظ ملف الاستدلال في الأرشيف", icon=":material/save:", key="est_save_archive", width="stretch"):
            commit_and_save_dossier("archive_save", persist_db=True)
            case_id = st.session_state.get("active_record_id") or st.session_state.get("est_case_id")
            st.success(f"تم حفظ الملف برقم الأرشيف {case_id}.")
    with c2:
        st.download_button(
            "تنزيل ملف الطباعة",
            data=html_doc.encode("utf-8"),
            file_name="estidlal_a4.html" if mode == "a4" else f"estidlal_{mode}.html",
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
        labels = []
        mapping = {}
        for row in rows:
            label = f"{row.get('id')} — {row.get('accident_number') or ''} — {row.get('title') or 'ملف استدلال'}"
            labels.append(label)
            mapping[label] = int(row["id"])
        choice = st.selectbox("فتح ملف محفوظ من الأرشيف", labels, key="est_archive_open_choice")
        if st.button("فتح الملف المحدد من الأرشيف", key="est_archive_open_btn", width="stretch"):
            request_open_case(mapping[choice])
            st.rerun()


ESTIDLAL_THEME_CSS = """
<style id="estidlal-theme-override">
/* هوية استدلال: كحلي ملكي ونص أسود وحقول بيضاء */

html, body, [data-testid="stAppViewContainer"], [data-testid="stHeader"],
[data-testid="stMain"], .stApp, .block-container {
    background: #F1F5F9 !important;
    color: #000000 !important;
}
h1, h2, h3, h4, h5, h6, label, p, span, li, .stMarkdown, [data-testid="stWidgetLabel"] p {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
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
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    background-color: #FFFFFF !important;
    caret-color: #000000 !important;
    font-weight: 600 !important;
}
[data-baseweb="popover"], [data-baseweb="menu"], ul[role="listbox"],
[data-baseweb="menu"] li, [role="option"] {
    background: #FFFFFF !important;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
}
div[data-testid="stRadio"] label[data-baseweb="radio"] {
    background: #FFFFFF !important;
    border: 1px solid #64748B !important;
    color: #000000 !important;
}
div[data-testid="stRadio"] label[data-baseweb="radio"] * {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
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
    color: #000000 !important;
}
.estidlal-login-wrap {
    background: #FFFFFF !important;
    border: 1px solid #64748B !important;
    color: #000000 !important;
}
.estidlal-login-wrap h1, .estidlal-login-wrap p {
    color: #000000 !important;
}
div[data-testid="stMultiSelect"] div[data-baseweb="select"] > div,
[data-testid="stMultiSelect"] [data-baseweb="select"] > div,
div[data-testid="stMultiSelect"] span[data-baseweb="tag"],
[data-baseweb="tag"] {
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    border: 1px solid #64748B !important;
    color: #000000 !important;
}
[data-baseweb="tag"] span,
div[data-testid="stMultiSelect"] [data-baseweb="tag"] span {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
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
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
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
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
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
    color: #000000 !important;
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
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    caret-color: #000000 !important;
    background-color: transparent !important;
}
[data-testid="stRadioOption"] {
    background: #FFFFFF !important;
    border: 1px solid #64748B !important;
    color: #000000 !important;
}
[data-testid="stRadioOption"] * {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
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
.estidlal-cmd-bar {
    background: #0F2537 !important;
    border: 1px solid #64748B !important;
}
.estidlal-cmd-bar span {
    color: #F8FAFC !important;
    -webkit-text-fill-color: #F8FAFC !important;
}
.estidlal-login-wrap,
.estidlal-login-wrap:empty {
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
.estidlal-cmd-bar,
.estidlal-cmd-bar span,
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
.stButton > button,
.stDownloadButton > button,
.stButton > button *,
.stDownloadButton > button * {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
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
input, textarea,
[data-testid="stTextInputField"],
[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input,
[data-testid="stSelectbox"] input,
[data-testid="stMultiSelect"] input {
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    background-image: none !important;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
    caret-color: #000000 !important;
}
[data-testid="stSidebar"] input,
[data-testid="stSidebar"] textarea,
[data-testid="stSidebar"] [data-testid="stTextInputField"] {
    background: #FFFFFF !important;
    background-color: #FFFFFF !important;
    background-image: none !important;
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
}
.qa-question,
.qa-answer,
.qa-question *,
.qa-answer * {
    color: #000000 !important;
    -webkit-text-fill-color: #000000 !important;
}
.qa-question {
    background: #F8FAFC !important;
    border: 1px solid #94A3B8 !important;
    border-right: 4px solid #0F2537 !important;
    border-radius: 10px !important;
    padding: 10px 12px !important;
    margin: 10px 0 6px 0 !important;
    font-weight: 600 !important;
    line-height: 1.7 !important;
}
.qa-answer {
    background: #FFFFFF !important;
    border: 1px solid #94A3B8 !important;
    border-right: 4px solid #1B3B5A !important;
    border-radius: 10px !important;
    padding: 10px 12px !important;
    margin: 0 0 8px 0 !important;
    font-weight: 600 !important;
    line-height: 1.7 !important;
}
.estidlal-cmd-bar {
    display: flex !important;
    flex-wrap: wrap !important;
    gap: 8px !important;
    align-items: center !important;
}
.estidlal-cmd-title {
    display: flex !important;
    flex-direction: column !important;
    min-width: 220px !important;
}
</style>
"""


def inject_estidlal_theme() -> None:
    st.markdown(ESTIDLAL_THEME_CSS, unsafe_allow_html=True)
