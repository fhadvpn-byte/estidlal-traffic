# -*- coding: utf-8 -*-
"""ربط حالة جلسة استدلال بقالب ملف الاستدلال."""

from __future__ import annotations

from typing import Any

import streamlit as st

from database import FILE_STATUS_DRAFT, get_settings
from road_terms import normalize_road_terms
from investigation_engine import (
    empty_chief_review,
    generate_interrogations,
    infer_scenario,
    normalize_death_records,
    normalize_declarations,
    normalize_interrogation_blocks,
    purge_ineligible_statements,
    resolve_vehicle_index,
    sync_death_count,
    sync_injury_count,
    sync_smart_declarations,
)


def _ss(key: str, default: Any = "") -> Any:
    value = st.session_state.get(key, default)
    return default if value is None else value


def _party_rows() -> list[dict[str, Any]]:
    rows = st.session_state.get("p1_parties_records") or st.session_state.get("parties") or []
    return [dict(row) for row in rows if isinstance(row, dict)]


def _vehicle_rows() -> list[dict[str, Any]]:
    rows = st.session_state.get("p1_vehicles_records") or st.session_state.get("vehicles") or []
    return [dict(row) for row in rows if isinstance(row, dict)]


def _saved_case_sketch() -> dict[str, Any]:
    case_id = st.session_state.get("est_case_id")
    if not case_id:
        return {}
    try:
        from database import get_case

        payload = get_case(int(case_id)) or {}
    except Exception:
        return {}
    sketch = payload.get("sketch") or {}
    return sketch if isinstance(sketch, dict) else {}


def _sketch_uri() -> str:
    for key in (
        "sketch_data_url",
        "uploaded_sketch_data_url",
        "external_sketch_data_url",
        "aerial_sketch_data_url",
        "aerial_data_url",
    ):
        value = str(st.session_state.get(key) or "").strip()
        if value.startswith("data:image"):
            return value
    stored = str(_saved_case_sketch().get("image_data_uri") or "").strip()
    if stored.startswith("data:image"):
        st.session_state.sketch_data_url = stored
        return stored
    return ""


def _sketch_svg() -> str:
    for key in ("sketch_svg", "kroky_svg", "asphalt_svg"):
        value = str(st.session_state.get(key) or "").strip()
        if "<svg" in value.lower():
            return value
    stored = str(_saved_case_sketch().get("svg_markup") or "").strip()
    if "<svg" in stored.lower():
        st.session_state.sketch_svg = stored
        return stored
    return ""


def _legend_keys() -> list[str]:
    keys = []
    for index in range(1, 11):
        text = str(st.session_state.get(f"legend_key_{index}") or "").strip()
        if text:
            keys.append(text)
    return keys


def _filtered_reasons_text(text: Any) -> str:
    raw = str(text or "")
    if _accident_is_stray_animal():
        return raw
    kept = [line for line in raw.splitlines() if line.strip() and not _line_is_stray_animal_statute(line)]
    return "\n".join(kept).strip()


def _accident_is_stray_animal() -> bool:
    blob = " ".join(
        str(_ss(key) or "")
        for key in ("p1_acc_type_choice", "p1_acc_type", "p1_acc_cause", "saved_acc_cause")
    )
    return ("حيوان" in blob) or ("مواشي" in blob)


def _line_is_stray_animal_statute(text: str) -> bool:
    raw = str(text or "")
    markers = (
        "يحظر ترك هذه الحيوانات قرب الطريق",
        "50/1/9",
        "ترك الحيوانات قرب",
    )
    if any(marker in raw for marker in markers):
        return True
    return "حيوان" in raw and ("حرم الطريق" in raw or "سائب" in raw or "بدون حراسة" in raw)


def _legal_texts() -> list[str]:
    texts: list[str] = []
    keys = (
        "p1_reasons",
        "p2_reasons",
        "saved_p1_reasons_text",
        "saved_p2_reasons_text",
        "_persisted_p1_reasons",
        "_persisted_p2_reasons",
    )
    seen: set[str] = set()
    animal_case = _accident_is_stray_animal()
    for key in keys:
        raw = str(_ss(key) or "").strip()
        if not raw:
            continue
        for line in raw.splitlines():
            line = line.strip()
            if not line or line in seen:
                continue
            if not animal_case and _line_is_stray_animal_statute(line):
                continue
            seen.add(line)
            texts.append(line)
    return texts


def _response_minutes_from_session() -> int:
    try:
        value = int(_ss("p1_response_minutes", 10))
    except (TypeError, ValueError):
        value = 10
    return value if value >= 0 else 10


def _hospital_name_from_session() -> str:
    declarations = st.session_state.get("est_declarations") or {}
    if isinstance(declarations, dict):
        for row in declarations.get("injured") or declarations.get("injuries") or []:
            if isinstance(row, dict):
                name = str(row.get("hospital") or "").strip()
                if name:
                    return name
        body = declarations.get("body") or declarations.get("deceased") or {}
        if isinstance(body, dict):
            name = str(body.get("hospital_morgue") or body.get("hospital") or "").strip()
            if name:
                return name
    for record in st.session_state.get("est_death_records") or []:
        if isinstance(record, dict):
            name = str(record.get("hospital_morgue") or record.get("hospital") or "").strip()
            if name:
                return name
    for block in st.session_state.get("est_interrogations") or []:
        if isinstance(block, dict):
            name = str(block.get("hospital_name") or "").strip()
            if name:
                return name
    return str(st.session_state.get("est_decl_body_place") or "").strip()


def _investigation_context() -> dict[str, Any]:
    return {
        "location": str(_ss("p1_acc_location") or "موقع الحادث"),
        "date": str(_ss("p1_acc_date") or _ss("hijri_date") or ""),
        "time": str(_ss("p1_acc_time") or ""),
        "weather": str(_ss("p1_acc_weather_choice") or _ss("p1_acc_weather") or ""),
        "cause": str(_ss("p1_acc_cause") or ""),
        "accident_type": str(_ss("p1_acc_type_choice") or _ss("p1_acc_type") or ""),
        "road_speed": str(_ss("p1_road_speed") or _ss("speed_p1_limit") or ""),
        "injuries": int(_ss("p1_acc_injuries", 0) or 0),
        "deaths": int(_ss("p1_acc_deaths", 0) or 0),
    }


def _companion_vehicle_index(row: dict[str, Any], parties_src: list[dict[str, Any]]) -> int | None:
    role = str(row.get("المشاركة") or row.get("نوع المشاركة") or row.get("role") or "")
    if "مشاة" in role or "عابر" in role or "شاهد" in role:
        return None
    if "مرافق" not in role and "راكب" not in role:
        return None
    saved = st.session_state.get("_persisted_companion_vehicles") or {}
    if not isinstance(saved, dict):
        saved = {}
    label = str(row.get("الطرف") or row.get("label") or "").strip()
    name = str(row.get("الاسم") or row.get("name") or "").strip()
    raw = saved.get(label) if label else None
    if raw is None and name:
        raw = saved.get(name)
    if raw is not None:
        try:
            ordinal = int(raw)
        except (TypeError, ValueError):
            ordinal = 1
        return max(0, ordinal - 1)
    stored = row.get("vehicle_index")
    try:
        index = int(stored)
    except (TypeError, ValueError):
        return 0
    return max(0, index)


def _session_vehicle_index(row: dict[str, Any], parties: list[dict[str, Any]], vehicles: list[dict[str, Any]]) -> int | None:
    companion = _companion_vehicle_index(row, parties)
    probe = dict(row)
    if companion is not None:
        probe["vehicle_index"] = companion
        probe["role"] = str(row.get("المشاركة") or row.get("role") or probe.get("role") or "")
        probe["name"] = str(row.get("الاسم") or row.get("name") or "")
        probe["id_number"] = str(row.get("الهوية") or row.get("id_number") or "")
    return resolve_vehicle_index(probe, parties, vehicles)


def generate_interrogations_from_session() -> list[dict[str, Any]]:
    parties = []
    consciousness = dict(st.session_state.get("est_party_consciousness") or {})
    source_rows = _party_rows()
    vehicles_preview = [{"plate": str(row.get("رقم اللوحة") or "")} for row in _vehicle_rows()]
    for index, row in enumerate(source_rows):
        party = {
            "name": str(row.get("الاسم") or ""),
            "id_number": str(row.get("الهوية") or ""),
            "role": str(row.get("المشاركة") or row.get("نوع المشاركة") or "طرف"),
            "license_number": str(row.get("التأهيل") or ""),
            "health_status": str(row.get("الحالة") or row.get("الحالة الصحية") or row.get("health") or row.get("status") or row.get("injury") or ""),
            "consciousness": str(consciousness.get(str(index)) or consciousness.get(index) or row.get("حالة الوعي") or ""),
            "nationality": str(row.get("الجنسية") or ""),
            "age": str(row.get("العمر") or ""),
            "occupation": str(row.get("المهنة") or ""),
            "address": str(row.get("السكن") or row.get("مقر السكن") or ""),
            "phone": str(row.get("الجوال") or row.get("رقم الجوال") or ""),
            "label": str(row.get("الطرف") or ""),
            "المشاركة": str(row.get("المشاركة") or row.get("نوع المشاركة") or "طرف"),
            "الاسم": str(row.get("الاسم") or ""),
            "الطرف": str(row.get("الطرف") or ""),
        }
        party["vehicle_index"] = _session_vehicle_index(row, source_rows, vehicles_preview)
        parties.append(party)
    vehicles = []
    for row in _vehicle_rows():
        vehicles.append(
            {
                "plate": str(row.get("رقم اللوحة") or ""),
                "vehicle_type": str(row.get("نوع المركبة") or ""),
                "owner": str(row.get("ملكية المركبة") or ""),
                "insurance_status": str(row.get("التأمين") or ""),
            }
        )
    context = _investigation_context()
    context["deaths"] = sync_death_count(parties, context.get("deaths") or 0)
    selected = str(st.session_state.get("est_investigation_scenario") or "").strip()
    scenario = selected or infer_scenario(
        context["accident_type"],
        context["injuries"],
        context["deaths"],
        context["cause"],
    )
    st.session_state.est_investigation_scenario = scenario
    return generate_interrogations(parties, vehicles, scenario, context)


def build_case_from_session() -> dict[str, Any]:
    settings = settings_for_print()
    parties_src = _party_rows()
    vehicles_src = _vehicle_rows()
    parties = []
    consciousness = dict(st.session_state.get("est_party_consciousness") or {})
    for index, row in enumerate(parties_src):
        party = {
            "role": str(row.get("المشاركة") or row.get("نوع المشاركة") or "طرف"),
            "label": str(row.get("الطرف") or ""),
            "name": str(row.get("الاسم") or ""),
            "id_number": str(row.get("الهوية") or ""),
            "nationality": str(row.get("الجنسية") or ""),
            "phone": str(row.get("الجوال") or row.get("رقم الجوال") or ""),
            "license_number": "",
            "license_type": str(row.get("التأهيل") or ""),
            "health_status": str(row.get("الحالة") or row.get("الحالة الصحية") or row.get("health") or row.get("status") or row.get("injury") or ""),
            "consciousness": str(consciousness.get(str(index)) or consciousness.get(index) or ""),
            "address": "",
            "المشاركة": str(row.get("المشاركة") or row.get("نوع المشاركة") or "طرف"),
            "الاسم": str(row.get("الاسم") or ""),
            "الطرف": str(row.get("الطرف") or ""),
        }
        parties.append(party)
    vehicles_preview = [{"plate": str(row.get("رقم اللوحة") or "")} for row in vehicles_src]
    for index, row in enumerate(parties_src):
        parties[index]["vehicle_index"] = _session_vehicle_index(row, parties, vehicles_preview)
    vehicles = []
    for row in vehicles_src:
        vehicles.append(
            {
                "plate": str(row.get("رقم اللوحة") or ""),
                "vehicle_type": str(row.get("نوع المركبة") or ""),
                "make": str(row.get("الشركة") or row.get("make") or ""),
                "model": str(row.get("الموديل") or row.get("model") or ""),
                "year": str(row.get("سنة الصنع") or row.get("year") or ""),
                "color": str(row.get("اللون") or ""),
                "owner": str(row.get("ملكية المركبة") or ""),
                "insurance_company": "",
                "insurance_policy": "",
                "insurance_expiry": "",
                "insurance_status": str(row.get("التأمين") or ""),
                "registration_expiry": str(row.get("نوع الترخيص") or ""),
                "damages": str(row.get("التلفيات") or row.get("مواضع التلفيات") or row.get("damages") or ""),
                "driver_name": "",
            }
        )
    cover = dict(st.session_state.get("est_cover") or {})
    interrogations = list(st.session_state.get("est_interrogations") or [])
    if not interrogations:
        interrogations = generate_interrogations_from_session()
    interrogations, _changed = normalize_interrogation_blocks(interrogations)
    declarations = normalize_declarations(st.session_state.get("est_declarations"), parties)
    interrogations, declarations, _purged = purge_ineligible_statements(parties, interrogations, declarations)
    death_records = normalize_death_records(
        st.session_state.get("est_death_records") or declarations.get("death_records") or [],
        parties,
    )
    declarations["death_records"] = death_records
    declarations["party_consciousness"] = consciousness
    chief_review = dict(st.session_state.get("est_chief_review") or empty_chief_review())
    declarations = sync_smart_declarations(
        declarations,
        parties,
        vehicles,
        {
            "accident_number": str(_ss("p1_acc_number") or ""),
            "accident_date": str(_ss("p1_acc_date") or _ss("hijri_date") or ""),
            "road_name": str(_ss("sketch_road_name") or _ss("p1_acc_location") or ""),
            "officer_rank": str(_ss("officer_1_rank") or settings.get("investigator_rank") or ""),
            "officer_name": str(_ss("officer_1_name") or settings.get("investigator_name") or ""),
            "liability_approved": bool(chief_review.get("approved")),
            "liability": [
                {"party_name": parties[0]["name"] if parties else "", "percent": int(_ss("p1_ratio", 0) or 0)},
                {"party_name": parties[1]["name"] if len(parties) > 1 else "", "percent": int(_ss("p2_ratio", 0) or 0)},
            ],
        },
        death_records,
    )
    st.session_state.est_interrogations = interrogations
    st.session_state.est_declarations = declarations
    st.session_state.est_death_records = death_records
    synced_deaths = sync_death_count(parties, st.session_state.get("p1_acc_deaths") or 0)
    workflow = dict(st.session_state.get("est_workflow") or {})
    workflow.setdefault("status", FILE_STATUS_DRAFT)
    actions = dict(st.session_state.get("est_actions") or {})
    closing = dict(st.session_state.get("est_closing") or {})
    p1_ratio = int(_ss("p1_ratio", 0) or 0)
    p2_ratio = int(_ss("p2_ratio", 0) or 0)
    p1_name = parties[0]["name"] if parties else "الطرف الأول"
    p2_name = parties[1]["name"] if len(parties) > 1 else "الطرف الثاني"
    liability = [
        {
            "party_name": p1_name or "الطرف الأول",
            "percent": p1_ratio,
            "cause_class": "تحديد المسؤولية ونسبتها",
            "reasons": _filtered_reasons_text(_ss("p1_reasons") or ""),
        },
        {
            "party_name": p2_name or "الطرف الثاني",
            "percent": p2_ratio,
            "cause_class": "تحديد المسؤولية ونسبتها",
            "reasons": _filtered_reasons_text(_ss("p2_reasons") or ""),
        },
    ]
    opinion_text = str(_ss("structured_opinion_text") or _ss("liability_html") or "")
    if "<" in opinion_text:
        opinion_text = (
            f"تحديد المسؤولية ونسبتها: {p1_name} بنسبة {p1_ratio}٪، "
            f"و{p2_name} بنسبة {p2_ratio}٪."
        )
    return normalize_road_terms({
        "cover": {
            "security_registry": cover.get("security_registry", ""),
            "agency_code": cover.get("agency_code") or settings.get("agency_code") or "",
            "security_day": cover.get("security_day") or str(_ss("p1_acc_day") or ""),
            "security_month": cover.get("security_month") or str(_ss("p1_acc_month") or ""),
            "security_year": cover.get("security_year") or str(_ss("p1_acc_year") or "")[-2:],
            "accident_number": cover.get("accident_number") or str(_ss("p1_acc_number") or ""),
            "criminal_case_number": cover.get("criminal_case_number", ""),
            "assignments": cover.get("assignments") or [],
        },
        "report": {
            "report_date": str(_ss("p1_report_date") or _ss("p1_acc_date") or _ss("hijri_date") or _ss("p1_hdr_date") or ""),
            "report_time": str(_ss("p1_report_time") or _ss("p1_acc_time") or ""),
            "dispatch_time": str(_ss("p1_dispatch_time") or _ss("p1_acc_time") or _ss("p1_report_time") or ""),
            "response_minutes": _response_minutes_from_session(),
            "vehicles_arrival": str(_ss("p1_vehicles_arrival") or ""),
            "casualty_arrival": str(_ss("p1_casualty_arrival") or ""),
            "hospital_name": _hospital_name_from_session(),
            "scene_geometry": str(_ss("p1_scene_geometry") or ""),
            "scene_clues": list(_ss("p1_scene_clues") or []) if isinstance(_ss("p1_scene_clues"), list) else [],
            "report_source": str(_ss("p1_report_source") or "مباشرة ميدانية"),
            "reporter_name": "",
            "reporter_phone": "",
            "location": str(_ss("p1_acc_location") or ""),
            "city": str(_ss("p1_dept_branch") or settings.get("department_name") or ""),
            "road_name": str(_ss("sketch_road_name") or _ss("p1_acc_location") or ""),
            "road_speed": str(_ss("p1_road_speed") or _ss("speed_p1_limit") or ""),
            "accident_date": str(_ss("p1_acc_date") or _ss("hijri_date") or ""),
            "accident_time": str(_ss("p1_acc_time") or ""),
            "accident_class": str(_ss("accident_nature") or _ss("p1_acc_type") or ""),
            "scenario_id": str(_ss("p1_acc_type_choice") or ""),
            "weather": [str(_ss("p1_acc_weather_choice") or _ss("p1_acc_weather") or "")],
            "road_condition": [],
            "lighting": [str(_ss("p1_acc_lighting") or "")] if str(_ss("p1_acc_lighting") or "").strip() else [],
            "road_surface": str(_ss("p1_road_surface") or ""),
            "injuries_count": int(sync_injury_count(parties, _ss("p1_acc_injuries", 0) or 0)),
            "deaths_count": int(sync_death_count(parties, synced_deaths or 0)),
            "narrative": str(_ss("technical_description") or _ss("p1_acc_cause") or ""),
            "inspection_notes": str(_ss("p1_inspection_notes") or ""),
            "results_text": str(_ss("accident_results") or _ss("saved_accident_results_text") or ""),
            "cause": str(_ss("p1_acc_cause") or ""),
            "saher_status": str(_ss("p1_saher_status") or "لا يوجد رصد آلي في موقع الحادث"),
            "saher_notes": str(_ss("p1_saher_notes") or ""),
            "vehicles_moved": False,
            "seized_items": "",
            "safety_measures": "",
            "witnesses_found": "",
        },
        "sketch": {
            "image_data_uri": _sketch_uri(),
            "svg_markup": _sketch_svg(),
            "legend_keys": _legend_keys(),
            "latitude": str(st.session_state.get("est_latitude") or ""),
            "longitude": str(st.session_state.get("est_longitude") or ""),
            "direction_v1": str(st.session_state.get("narrative_travel_direction") or ""),
            "direction_v2": "",
            "impact_point": str(st.session_state.get("narrative_impact_point") or ""),
            "notes": str(_ss("p1_acc_location") or ""),
            "road_name": str(_ss("sketch_road_name") or _ss("p1_acc_location") or ""),
            "road_speed": str(_ss("p1_road_speed") or _ss("speed_p1_limit") or ""),
            "accident_number": str(_ss("p1_acc_number") or ""),
        },
        "parties": parties,
        "vehicles": vehicles,
        "interrogations": interrogations,
        "declarations": declarations,
        "chief_review": chief_review,
        "workflow": workflow,
        "actions": {
            "damage_estimate": bool(actions.get("damage_estimate")),
            "medical_reports": bool(actions.get("medical_reports")),
            "technical_inspection": bool(actions.get("technical_inspection")),
            "bail": bool(actions.get("bail")),
            "temporary_detention": bool(actions.get("temporary_detention")),
            "waiver": bool(actions.get("waiver")),
            "letters": actions.get("letters") or [],
            "notes": actions.get("notes") or "",
        },
        "technical_opinion": {
            "causes": str(_ss("p1_acc_cause") or ""),
            "how_occurred": str(_ss("technical_description") or ""),
            "legal_article_ids": [],
            "legal_texts": _legal_texts(),
            "liability": liability,
            "opinion_text": opinion_text
            or str((chief_review or {}).get("liability_text") or "")
            or (
                f"بعد استكمال المعاينة والكروكي وأقوال الأطراف، يتقرر تحديد المسؤولية ونسبتها "
                f"على {p1_name} بنسبة {p1_ratio}٪ وعلى {p2_name} بنسبة {p2_ratio}٪."
            ),
            "structured_opinion": str(_ss("structured_opinion_text") or (chief_review or {}).get("liability_text") or ""),
        },
        "closing": {
            "show_investigator": bool(closing.get("show_investigator", True)),
            "show_unit_head": bool(closing.get("show_unit_head", True)),
            "show_director": bool(closing.get("show_director", True)),
            "close_date": closing.get("close_date") or str(_ss("p1_acc_date") or ""),
            "close_time": closing.get("close_time") or str(_ss("p1_acc_time") or ""),
            "notes": closing.get("notes") or "",
        },
        "meta": {
            "investigator_rank": str(_ss("officer_1_rank") or settings.get("investigator_rank") or ""),
            "investigator_name": str(
                _ss("officer_1_name")
                or settings.get("investigator_name")
                or _staff_fallback().get("officer_name")
                or ""
            ),
            "investigator_job": str(_ss("officer_report_title") or "ضابط الخفر"),
            "unit_head_rank": str(_ss("officer_2_rank") or settings.get("unit_head_rank") or ""),
            "unit_head_name": str(_ss("officer_2_name") or settings.get("unit_head_name") or ""),
            "director_rank": str(_ss("manager_rank") or settings.get("director_rank") or ""),
            "director_name": str(_ss("manager_name") or settings.get("director_name") or ""),
            "opened_date": str(_ss("p1_file_open_date") or _ss("p1_acc_date") or ""),
            "opened_time": str(_ss("p1_acc_time") or ""),
            "place": str(_ss("p1_acc_location") or settings.get("department_name") or ""),
            "mandate": "مباشرة حادث مروري واستكمال إجراءات الاستدلال",
        },
        "include_sketch": bool(st.session_state.get("include_sketch", True)) and not bool(st.session_state.get("_omit_sketch_page")),
        "omit_sketch_page": bool(st.session_state.get("_omit_sketch_page")) or st.session_state.get("include_sketch") is False,
    })


def _staff_fallback() -> dict[str, Any]:
    try:
        from pathlib import Path
        import json

        dept = str(st.session_state.get("active_dept_id") or "ardah").strip() or "ardah"
        root = Path(__file__).resolve().parent
        path = root / ".bayyinah_dept_staff.json" if dept == "ardah" else root / dept / ".bayyinah_dept_staff.json"
        if not path.is_file():
            return {}
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def settings_for_print() -> dict[str, Any]:
    settings = get_settings()
    staff = _staff_fallback()
    cover = dict(st.session_state.get("est_cover") or {})
    settings["region_police_1"] = cover.get("region_police_1", settings.get("region_police_1") or "")
    settings["region_police_2"] = cover.get("region_police_2", settings.get("region_police_2") or "")
    settings["region_police_3"] = cover.get("region_police_3", settings.get("region_police_3") or "")
    settings["admin_line"] = cover.get("admin_line") or settings.get("admin_line") or (
        "للمرور / مرور منطقة جازان / قسم مرور العارضة"
    )
    if cover.get("logo_data_uri"):
        settings["logo_data_uri"] = cover.get("logo_data_uri")
    if "logo_grayscale" in cover:
        settings["logo_grayscale"] = bool(cover.get("logo_grayscale"))
    elif "logo_grayscale" not in settings:
        settings["logo_grayscale"] = True
    settings["investigator_name"] = str(
        st.session_state.get("officer_1_name")
        or settings.get("investigator_name")
        or staff.get("officer_name")
        or ""
    )
    settings["investigator_rank"] = str(
        st.session_state.get("officer_1_rank")
        or settings.get("investigator_rank")
        or staff.get("officer_rank")
        or ""
    )
    settings["unit_head_name"] = str(
        st.session_state.get("officer_2_name")
        or settings.get("unit_head_name")
        or staff.get("supervisor_name")
        or ""
    )
    settings["unit_head_rank"] = str(
        st.session_state.get("officer_2_rank")
        or settings.get("unit_head_rank")
        or staff.get("supervisor_rank")
        or ""
    )
    settings["director_name"] = str(
        st.session_state.get("manager_name")
        or settings.get("director_name")
        or staff.get("director_name")
        or ""
    )
    settings["director_rank"] = str(
        st.session_state.get("manager_rank")
        or settings.get("director_rank")
        or staff.get("director_rank")
        or ""
    )
    branch = str(st.session_state.get("p1_dept_branch") or "").strip()
    if branch:
        settings["department_name"] = branch
    settings["investigator_job"] = str(
        st.session_state.get("officer_report_title") or settings.get("investigator_job") or "ضابط الخفر"
    )
    settings["unit_head_job"] = str(
        st.session_state.get("supervisor_report_title") or settings.get("unit_head_job") or "رئيس الحوادث"
    )
    settings["director_job"] = str(
        st.session_state.get("manager_report_title") or settings.get("director_job") or "مدير القسم"
    )
    return settings
