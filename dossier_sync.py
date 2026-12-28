# -*- coding: utf-8 -*-
"""خريطة مفاتيح موحّدة وأنبوب حفظ/استرجاع ملف الاستدلال."""

from __future__ import annotations

import math
from datetime import datetime
from typing import Any, Callable

PARTY_TEXT_FIELDS = ("الهوية", "الجوال", "العمر", "الجنسية")
VEHICLE_TEXT_FIELDS = ("رقم اللوحة", "الرقم التسلسلي", "وثيقة التأمين", "الموديل", "owner_id")

__all__ = [
    "PARTY_TEXT_FIELDS",
    "VEHICLE_TEXT_FIELDS",
    "as_text",
    "register_flush_hook",
    "register_load_hook",
    "coerce_party_row",
    "coerce_vehicle_row",
    "party_session_to_bridge",
    "party_bridge_to_session",
    "vehicle_session_to_bridge",
    "vehicle_bridge_to_session",
    "safe_set_ss",
    "apply_deferred_session_updates",
    "rerun_app",
    "flush_widgets_to_session_state",
    "sync_dependent_engines",
    "parties_health_signature",
    "sync_casualty_counts_if_health_changed",
    "casualty_count_mismatch_note",
    "persist_dossier_to_sqlite",
    "commit_and_save_dossier",
    "load_dossier_into_session",
]

_FLUSH_HOOKS: list[Callable[[], None]] = []
_LOAD_HOOKS: list[Callable[[dict[str, Any]], None]] = []


def as_text(value: Any) -> str:
    """حوّل أي قيمة رقمية أو فارغة إلى نص يحفظ الأصفار ولا يعيد NaN."""
    if value is None:
        return ""
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return ""
        if value.is_integer():
            return str(int(value))
        return str(value).strip()
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    text = str(value).strip()
    if text.lower() in {"none", "nan", "nat", "<na>"}:
        return ""
    if text.endswith(".0") and text[:-2].replace("-", "", 1).isdigit():
        return text[:-2]
    return text


def _first_text(row: dict[str, Any], *keys: str) -> str:
    for key in keys:
        text = as_text(row.get(key))
        if text:
            return text
    return ""


def register_flush_hook(callback: Callable[[], None]) -> None:
    if callback not in _FLUSH_HOOKS:
        _FLUSH_HOOKS.append(callback)


def register_load_hook(callback: Callable[[dict[str, Any]], None]) -> None:
    if callback not in _LOAD_HOOKS:
        _LOAD_HOOKS.append(callback)


def coerce_party_row(row: dict[str, Any] | None) -> dict[str, Any]:
    item = dict(row or {})
    item["الطرف"] = as_text(item.get("الطرف") or item.get("label"))
    item["الاسم"] = _first_text(item, "الاسم", "name")
    item["الهوية"] = _first_text(item, "الهوية", "الهوية / الإقامة", "id_number", "national_id", "party_id")
    item["الجنسية"] = _first_text(item, "الجنسية", "nationality")
    item["الجوال"] = _first_text(item, "الجوال", "رقم الجوال", "phone")
    item["العمر"] = _first_text(item, "العمر", "age")
    item["المشاركة"] = _first_text(item, "المشاركة", "نوع المشاركة", "role")
    item["الحالة"] = _first_text(item, "الحالة", "الحالة الصحية", "health_status")
    item["التأهيل"] = _first_text(item, "التأهيل", "الأهلية / الرخصة", "license_status", "license_type")
    raw_index = item.get("vehicle_index", item.get("المركبة التابع لها"))
    if raw_index is None or as_text(raw_index) == "":
        item["vehicle_index"] = item.get("vehicle_index")
    else:
        try:
            item["vehicle_index"] = int(float(str(raw_index).strip()))
        except (TypeError, ValueError):
            item["vehicle_index"] = raw_index
    return item


def coerce_vehicle_row(row: dict[str, Any] | None) -> dict[str, Any]:
    item = dict(row or {})
    item["الطرف"] = as_text(item.get("الطرف") or item.get("label"))
    item["نوع المركبة"] = _first_text(item, "نوع المركبة", "vehicle_type")
    item["الموديل"] = _first_text(item, "الموديل", "model", "year")
    item["رقم اللوحة"] = _first_text(item, "رقم اللوحة", "plate_no", "plate")
    item["الرقم التسلسلي"] = _first_text(item, "الرقم التسلسلي", "serial_no", "serial")
    item["نوع الترخيص"] = _first_text(item, "نوع الترخيص", "license_type", "registration_expiry")
    item["التأمين"] = _first_text(item, "التأمين", "insurance_status")
    item["وثيقة التأمين"] = _first_text(item, "وثيقة التأمين", "insurance_policy")
    item["ملكية المركبة"] = _first_text(item, "ملكية المركبة", "owner")
    item["owner_name"] = _first_text(item, "owner_name", "اسم المالك")
    item["owner_id"] = _first_text(item, "owner_id", "هوية المالك")
    item["auth_status"] = _first_text(item, "auth_status", "authorization", "حالة التفويض")
    item["اسم المالك"] = item["owner_name"]
    item["هوية المالك"] = item["owner_id"]
    item["حالة التفويض"] = item["auth_status"]
    return item


def party_session_to_bridge(row: dict[str, Any] | None) -> dict[str, Any]:
    item = coerce_party_row(row)
    identity = item.get("الهوية") or ""
    license_status = item.get("التأهيل") or ""
    return {
        "label": item.get("الطرف") or "",
        "name": item.get("الاسم") or "",
        "id_number": identity,
        "national_id": identity,
        "nationality": item.get("الجنسية") or "",
        "phone": item.get("الجوال") or "",
        "age": item.get("العمر") or "",
        "role": item.get("المشاركة") or "طرف",
        "health_status": item.get("الحالة") or "",
        "license_status": license_status,
        "license_type": license_status,
        "license_number": as_text((row or {}).get("license_number")),
        "vehicle_index": item.get("vehicle_index"),
        "الطرف": item.get("الطرف") or "",
        "الاسم": item.get("الاسم") or "",
        "الهوية": identity,
        "الجنسية": item.get("الجنسية") or "",
        "الجوال": item.get("الجوال") or "",
        "العمر": item.get("العمر") or "",
        "المشاركة": item.get("المشاركة") or "طرف",
        "الحالة": item.get("الحالة") or "",
        "التأهيل": license_status,
    }


def party_bridge_to_session(party: dict[str, Any] | None) -> dict[str, Any]:
    return coerce_party_row(party or {})


def vehicle_session_to_bridge(row: dict[str, Any] | None) -> dict[str, Any]:
    item = coerce_vehicle_row(row)
    plate = item.get("رقم اللوحة") or ""
    serial = item.get("الرقم التسلسلي") or ""
    owner_name = item.get("owner_name") or ""
    owner_id = item.get("owner_id") or ""
    auth_status = item.get("auth_status") or ""
    ownership = item.get("ملكية المركبة") or ""
    return {
        "label": item.get("الطرف") or "",
        "vehicle_type": item.get("نوع المركبة") or "",
        "model": item.get("الموديل") or "",
        "plate": plate,
        "plate_no": plate,
        "serial_no": serial,
        "license_type": item.get("نوع الترخيص") or "",
        "insurance_status": item.get("التأمين") or "",
        "insurance_policy": item.get("وثيقة التأمين") or "",
        "owner": ownership,
        "owner_name": owner_name,
        "owner_id": owner_id,
        "auth_status": auth_status,
        "authorization": auth_status,
        "make": as_text((row or {}).get("الشركة") or (row or {}).get("make")),
        "year": as_text((row or {}).get("سنة الصنع") or (row or {}).get("year")),
        "color": as_text((row or {}).get("اللون") or (row or {}).get("color")),
        "damages": as_text((row or {}).get("التلفيات") or (row or {}).get("مواضع التلفيات") or (row or {}).get("damages")),
        "registration_expiry": item.get("نوع الترخيص") or "",
        "insurance_company": as_text((row or {}).get("insurance_company")),
        "insurance_expiry": as_text((row or {}).get("insurance_expiry")),
        "driver_name": as_text((row or {}).get("driver_name")),
        "الطرف": item.get("الطرف") or "",
        "نوع المركبة": item.get("نوع المركبة") or "",
        "الموديل": item.get("الموديل") or "",
        "رقم اللوحة": plate,
        "الرقم التسلسلي": serial,
        "نوع الترخيص": item.get("نوع الترخيص") or "",
        "التأمين": item.get("التأمين") or "",
        "وثيقة التأمين": item.get("وثيقة التأمين") or "",
        "ملكية المركبة": ownership,
        "اسم المالك": owner_name,
        "هوية المالك": owner_id,
        "حالة التفويض": auth_status,
    }


def vehicle_bridge_to_session(vehicle: dict[str, Any] | None) -> dict[str, Any]:
    return coerce_vehicle_row(vehicle or {})


def _session():
    import streamlit as st

    return st.session_state


def safe_set_ss(ss, key: str, value):
    """اكتب مفتاح جلسة حتى لو كان الودجت المرسوم يمنع التعيين في هذه الدورة."""
    try:
        ss[key] = value
    except Exception:
        pending = ss.setdefault("_deferred_ss_updates", {})
        pending[key] = value


def apply_deferred_session_updates() -> None:
    """طبّق التحديثات المؤجلة قبل رسم أي ودجت في دورة التشغيل."""
    ss = _session()
    deferred = ss.pop("_deferred_ss_updates", None)
    if not isinstance(deferred, dict):
        return
    for key, value in deferred.items():
        ss[key] = value


def rerun_app() -> None:
    import streamlit as st

    try:
        st.rerun(scope="app")
    except TypeError:
        st.rerun()


def _editor_rows(editor_value: Any, base_rows: list[dict[str, Any]]) -> list[dict[str, Any]] | None:
    try:
        import pandas as pd
    except Exception:
        pd = None
    if pd is not None and isinstance(editor_value, pd.DataFrame):
        return [dict(row) for row in editor_value.to_dict("records")]
    if isinstance(editor_value, list):
        return [dict(row) for row in editor_value if isinstance(row, dict)]
    if isinstance(editor_value, dict) and any(key in editor_value for key in ("edited_rows", "added_rows", "deleted_rows")):
        edited = editor_value.get("edited_rows") or {}
        added = editor_value.get("added_rows") or []
        deleted = editor_value.get("deleted_rows") or []
        if not edited and not added and not deleted:
            return None
        rows = [dict(row) for row in base_rows if isinstance(row, dict)]
        for index_key, patch in edited.items():
            if str(index_key).isdigit() and int(index_key) < len(rows) and isinstance(patch, dict):
                rows[int(index_key)].update(patch)
        for index in sorted({int(item) for item in deleted if str(item).isdigit()}, reverse=True):
            if index < len(rows):
                rows.pop(index)
        for row in added:
            if isinstance(row, dict) and any(as_text(value) for value in row.values()):
                rows.append(dict(row))
        return rows
    return None


def _apply_owner_widgets(vehicles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ss = _session()
    saved = dict(ss.get("_persisted_vehicle_ownership") or {})
    updated = []
    for index, vehicle in enumerate(vehicles, start=1):
        item = coerce_vehicle_row(vehicle)
        label = item.get("الطرف") or f"الطرف {index}"
        safe = "_".join(str(label).split()) or str(index)
        name_key = f"veh_owner_name_{safe}"
        id_key = f"veh_owner_id_{safe}"
        auth_key = f"veh_owner_auth_{safe}"
        entry = dict(saved.get(label) or {})
        if name_key in ss:
            entry["owner_name"] = as_text(ss.get(name_key))
        if id_key in ss:
            entry["owner_id"] = as_text(ss.get(id_key))
        if auth_key in ss:
            entry["authorization"] = as_text(ss.get(auth_key))
            entry["auth_status"] = entry["authorization"]
        if entry:
            item["owner_name"] = as_text(entry.get("owner_name") or item.get("owner_name"))
            item["owner_id"] = as_text(entry.get("owner_id") or item.get("owner_id"))
            item["auth_status"] = as_text(
                entry.get("auth_status") or entry.get("authorization") or item.get("auth_status")
            )
            item["اسم المالك"] = item["owner_name"]
            item["هوية المالك"] = item["owner_id"]
            item["حالة التفويض"] = item["auth_status"]
            saved[label] = {
                "ownership": item.get("ملكية المركبة") or entry.get("ownership") or "",
                "owner_name": item["owner_name"],
                "owner_id": item["owner_id"],
                "authorization": item["auth_status"],
                "auth_status": item["auth_status"],
            }
        updated.append(item)
    safe_set_ss(ss, "_persisted_vehicle_ownership", saved)
    return updated


def _apply_companion_links(parties: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ss = _session()
    saved = dict(ss.get("_persisted_companion_vehicles") or {})
    driver_count = 0
    for party in parties:
        role = as_text((party or {}).get("المشاركة") or (party or {}).get("role"))
        if role and not any(token in role for token in ("مرافق", "راكب", "مشاة", "عابر", "شاهد", "ممتلكات")):
            driver_count += 1
    updated = []
    for party in parties:
        item = coerce_party_row(party)
        role = item.get("المشاركة") or ""
        if "مرافق" in role or "راكب" in role:
            label = item.get("الطرف") or ""
            name = item.get("الاسم") or ""
            widget_key = "companion_vehicle_choice_" + "_".join(label.split())
            raw = None
            if widget_key in ss:
                choice = as_text(ss.get(widget_key))
                digits = "".join(ch for ch in choice if ch.isdigit())
                raw = digits or saved.get(label) or saved.get(name)
            if raw is None:
                raw = saved.get(label) if label else None
            if raw is None and name:
                raw = saved.get(name)
            if raw is None:
                raw = item.get("vehicle_index")
            try:
                ordinal = int(raw)
            except (TypeError, ValueError):
                ordinal = 1
            if ordinal <= 0:
                ordinal = 1
            if driver_count <= 1:
                ordinal = 1
            # الخريطة تحفظ الترتيب بدءاً من 1، وvehicle_index يبدأ من 0
            if label and saved.get(label) is None and ordinal >= 1:
                saved[label] = ordinal if ordinal >= 1 else 1
            if isinstance(saved.get(label), int) or as_text(saved.get(label)).isdigit():
                try:
                    stored = int(saved.get(label))
                except (TypeError, ValueError):
                    stored = ordinal
                item["vehicle_index"] = max(0, stored - 1) if stored >= 1 else max(0, stored)
            else:
                item["vehicle_index"] = max(0, ordinal - 1)
                if label:
                    saved[label] = ordinal
                if name:
                    saved[name] = ordinal
            if driver_count <= 1:
                item["vehicle_index"] = 0
                if label:
                    saved[label] = 1
                if name:
                    saved[name] = 1
            item["المركبة التابع لها"] = item["vehicle_index"]
        updated.append(item)
    safe_set_ss(ss, "_persisted_companion_vehicles", saved)
    return updated


def flush_widgets_to_session_state() -> None:
    """اسحب أحدث قيم الجداول والحقول الحية إلى مصدر الجلسة المعتمد."""
    ss = _session()
    for hook in list(_FLUSH_HOOKS):
        try:
            hook()
        except Exception:
            pass
    live_parties = ss.get("_live_parties_records")
    live_vehicles = ss.get("_live_vehicles_records")
    parties = [coerce_party_row(row) for row in (ss.get("parties") or ss.get("p1_parties_records") or []) if isinstance(row, dict)]
    vehicles = [coerce_vehicle_row(row) for row in (ss.get("vehicles") or ss.get("p1_vehicles_records") or []) if isinstance(row, dict)]
    if isinstance(live_parties, list) and live_parties:
        parties = [coerce_party_row(row) for row in live_parties if isinstance(row, dict)]
    extracted_parties = _editor_rows(ss.get("p1_parties_editor"), parties)
    if extracted_parties is not None:
        parties = [coerce_party_row(row) for row in extracted_parties]
    if isinstance(live_vehicles, list) and live_vehicles:
        vehicles = [coerce_vehicle_row(row) for row in live_vehicles if isinstance(row, dict)]
    extracted_vehicles = _editor_rows(ss.get("p1_vehicles_editor"), vehicles)
    if extracted_vehicles is not None:
        vehicles = [coerce_vehicle_row(row) for row in extracted_vehicles]
    parties = _apply_companion_links(parties)
    vehicles = _apply_owner_widgets(vehicles)
    safe_set_ss(ss, "parties", parties)
    safe_set_ss(ss, "p1_parties_records", [dict(row) for row in parties])
    safe_set_ss(ss, "vehicles", vehicles)
    safe_set_ss(ss, "p1_vehicles_records", [dict(row) for row in vehicles])
    preview = as_text(ss.get("est_structured_opinion_preview"))
    if preview:
        safe_set_ss(ss, "structured_opinion_text", preview)
    opinion = as_text(ss.get("est_chief_opinion"))
    if opinion:
        review = dict(ss.get("est_chief_review") or {})
        review["opinion_text"] = opinion
        safe_set_ss(ss, "est_chief_review", review)


def _party_health_text(party: dict[str, Any] | None) -> str:
    row = party or {}
    return as_text(row.get("health_status") or row.get("الحالة") or row.get("الحالة الصحية") or row.get("health"))


def _party_role_text(party: dict[str, Any] | None) -> str:
    row = party or {}
    return as_text(row.get("role") or row.get("المشاركة") or row.get("نوع المشاركة"))


def parties_health_signature(parties: list[dict[str, Any]] | None) -> tuple[tuple[str, str], ...]:
    """بصمة توزيع الحالات الصحية وأدوار الأطراف."""
    rows = []
    for party in parties or []:
        if not isinstance(party, dict):
            continue
        rows.append((_party_health_text(party), _party_role_text(party)))
    return tuple(rows)


def _as_nonneg_int(value: Any) -> int:
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def sync_casualty_counts_if_health_changed(ss=None, *, force: bool = False) -> bool:
    """حدّث عدادي الإصابات والوفيات فقط عند تغيّر بصمة الحالات الصحية."""
    if ss is None:
        ss = _session()
    from investigation_engine import injured_count, deceased_count

    parties = [row for row in (ss.get("parties") or ss.get("p1_parties_records") or []) if isinstance(row, dict)]
    signature = parties_health_signature(parties)
    previous = ss.get("_last_parties_health_sig")
    if not force and previous == signature:
        return False
    safe_set_ss(ss, "p1_acc_injuries", int(injured_count(parties)))
    safe_set_ss(ss, "p1_acc_deaths", int(deceased_count(parties)))
    safe_set_ss(ss, "_last_parties_health_sig", signature)
    safe_set_ss(ss, "_casualty_counts_manual", False)
    return True


def casualty_count_mismatch_note(ss=None) -> str:
    """ملاحظة إرشادية إذا اختلف العدّاد اليدوي عن مجموع حالات الأطراف."""
    if ss is None:
        ss = _session()
    from investigation_engine import injured_count, deceased_count

    parties = [row for row in (ss.get("parties") or ss.get("p1_parties_records") or []) if isinstance(row, dict)]
    if not parties:
        return ""
    manual_injuries = _as_nonneg_int(ss.get("p1_acc_injuries"))
    manual_deaths = _as_nonneg_int(ss.get("p1_acc_deaths"))
    party_injuries = int(injured_count(parties))
    party_deaths = int(deceased_count(parties))
    if manual_injuries == party_injuries and manual_deaths == party_deaths:
        return ""
    return (
        f"ملاحظة: القيمة المدخلة يدوياً (إصابات {manual_injuries}، وفيات {manual_deaths}) "
        f"تختلف عن مجموع الحالات الصحية للأطراف (إصابات {party_injuries}، وفيات {party_deaths}). "
        "اعتُمدت القيمة اليدوية ولن تُعاد كتابتها ما لم تتغير الحالة الصحية لأحد الأطراف."
    )


def sync_dependent_engines() -> dict[str, Any]:
    """حدّث العدادات والجسر دون مسح إجابات التحقيق التي حرّرها المستخدم."""
    ss = _session()
    parties = [party_session_to_bridge(row) for row in (ss.get("parties") or []) if isinstance(row, dict)]
    sync_casualty_counts_if_health_changed(ss)
    synced_deaths = _as_nonneg_int(ss.get("p1_acc_deaths"))
    synced_injuries = _as_nonneg_int(ss.get("p1_acc_injuries"))
    previous_interrogations = ss.get("est_interrogations")
    previous_declarations = ss.get("est_declarations")
    previous_deaths = ss.get("est_death_records")
    from estidlal_bridge import build_case_from_session

    case = build_case_from_session()
    report = dict(case.get("report") or {})
    report["deaths_count"] = synced_deaths
    report["injuries_count"] = synced_injuries
    case["report"] = report
    if previous_interrogations:
        safe_set_ss(ss, "est_interrogations", previous_interrogations)
        case["interrogations"] = previous_interrogations
    if isinstance(previous_declarations, dict) and previous_declarations:
        merged = dict(case.get("declarations") or {})
        for key, value in previous_declarations.items():
            if value not in (None, "", [], {}):
                merged[key] = value
        # أعد ملء هوية المتوفى إن عادت فارغة بعد المزامنة
        receipts = []
        for receipt in merged.get("body_receipts") or []:
            if not isinstance(receipt, dict):
                continue
            item = dict(receipt)
            if not as_text(item.get("deceased_id")):
                index = item.get("party_index")
                try:
                    party = parties[int(index)]
                except (TypeError, ValueError, IndexError):
                    party = {}
                item["deceased_id"] = as_text(party.get("id_number"))
            receipts.append(item)
        if receipts:
            merged["body_receipts"] = receipts
        safe_set_ss(ss, "est_declarations", merged)
        case["declarations"] = merged
    if previous_deaths:
        safe_set_ss(ss, "est_death_records", previous_deaths)
    safe_set_ss(ss, "_bridge_case", case)
    return case


def persist_dossier_to_sqlite() -> int | None:
    ss = _session()
    case = ss.get("_bridge_case")
    if not isinstance(case, dict) or not case:
        from estidlal_bridge import build_case_from_session

        case = build_case_from_session()
    from database import save_case

    case_id = ss.get("active_record_id") or ss.get("est_case_id")
    try:
        case_id = int(case_id) if case_id else None
    except (TypeError, ValueError):
        case_id = None
    saved_id = save_case(case, case_id)
    safe_set_ss(ss, "est_case_id", saved_id)
    safe_set_ss(ss, "active_record_id", saved_id)
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    safe_set_ss(ss, "last_saved_at", stamp)
    safe_set_ss(ss, "last_saved_time", stamp)
    return saved_id


def commit_and_save_dossier(trigger_source: str, persist_db: bool = True) -> dict[str, Any]:
    """أنبوب الحفظ الموحّد: تفريغ الحقول، مزامنة المحركات، ثم الأرشيف عند الطلب."""
    ss = _session()
    safe_set_ss(ss, "_save_trigger", str(trigger_source or ""))
    flush_widgets_to_session_state()
    case = sync_dependent_engines()
    if persist_db:
        persist_dossier_to_sqlite()
    safe_set_ss(ss, "_bridge_case", case)
    return case


def load_dossier_into_session(payload: dict[str, Any] | None) -> None:
    """أعد تعبئة الجلسة من ملف محفوظ بنفس مفاتيح الجداول والحقول."""
    if not payload:
        return
    ss = _session()
    from road_terms import normalize_road_terms

    data = normalize_road_terms(dict(payload))
    parties = [party_bridge_to_session(row) for row in (data.get("parties") or []) if isinstance(row, dict)]
    vehicles = [vehicle_bridge_to_session(row) for row in (data.get("vehicles") or []) if isinstance(row, dict)]
    companion_map = {}
    for party in parties:
        role = party.get("المشاركة") or ""
        if "مرافق" not in role and "راكب" not in role:
            continue
        try:
            index = int(party.get("vehicle_index"))
        except (TypeError, ValueError):
            index = 0
        ordinal = index + 1 if index >= 0 else 1
        if party.get("الطرف"):
            companion_map[party["الطرف"]] = ordinal
        if party.get("الاسم"):
            companion_map[party["الاسم"]] = ordinal
    owner_map = {}
    for vehicle in vehicles:
        label = vehicle.get("الطرف") or ""
        if not label:
            continue
        owner_map[label] = {
            "ownership": vehicle.get("ملكية المركبة") or "",
            "owner_name": vehicle.get("owner_name") or "",
            "owner_id": vehicle.get("owner_id") or "",
            "authorization": vehicle.get("auth_status") or "",
            "auth_status": vehicle.get("auth_status") or "",
        }
        safe = "_".join(label.split())
        safe_set_ss(ss, f"veh_owner_name_{safe}", vehicle.get("owner_name") or "")
        safe_set_ss(ss, f"veh_owner_id_{safe}", vehicle.get("owner_id") or "")
        if vehicle.get("auth_status"):
            safe_set_ss(ss, f"veh_owner_auth_{safe}", vehicle.get("auth_status"))
    if parties:
        safe_set_ss(ss, "parties", parties)
        safe_set_ss(ss, "p1_parties_records", [dict(row) for row in parties])
        safe_set_ss(ss, "_live_parties_records", [dict(row) for row in parties])
    if vehicles:
        safe_set_ss(ss, "vehicles", vehicles)
        safe_set_ss(ss, "p1_vehicles_records", [dict(row) for row in vehicles])
        safe_set_ss(ss, "_live_vehicles_records", [dict(row) for row in vehicles])
    if companion_map:
        safe_set_ss(ss, "_persisted_companion_vehicles", companion_map)
    if owner_map:
        safe_set_ss(ss, "_persisted_vehicle_ownership", owner_map)
    ss.pop("p1_parties_editor", None)
    ss.pop("p1_vehicles_editor", None)
    report = data.get("report") or {}
    cover = data.get("cover") or {}
    if cover.get("accident_number") or report.get("accident_number"):
        safe_set_ss(ss, "p1_acc_number", cover.get("accident_number") or report.get("accident_number"))
    if report.get("location"):
        safe_set_ss(ss, "p1_acc_location", report.get("location"))
    if report.get("inspection_notes"):
        safe_set_ss(ss, "p1_inspection_notes", report.get("inspection_notes"))
    if report.get("cause"):
        safe_set_ss(ss, "p1_acc_cause", report.get("cause"))
    if report.get("narrative"):
        safe_set_ss(ss, "technical_description", report.get("narrative"))
    if report.get("results_text"):
        safe_set_ss(ss, "accident_results", report.get("results_text"))
    if "deaths_count" in report:
        safe_set_ss(ss, "p1_acc_deaths", report.get("deaths_count") or 0)
    if "injuries_count" in report:
        safe_set_ss(ss, "p1_acc_injuries", report.get("injuries_count") or 0)
    # ثبّت البصمة بعد التحميل حتى لا تُطمس القيم المحفوظة في أول دورة، ثم تُحدَّث العدادات فقط إذا تغيّرت الحالات لاحقاً
    safe_set_ss(ss, "_last_parties_health_sig", parties_health_signature(parties))
    safe_set_ss(ss, "_casualty_counts_manual", False)
    sketch = data.get("sketch") or {}
    sketch_uri = as_text(sketch.get("image_data_uri"))
    if sketch_uri.startswith("data:image"):
        safe_set_ss(ss, "sketch_data_url", sketch_uri)
    sketch_svg = as_text(sketch.get("svg_markup"))
    if "<svg" in sketch_svg.lower():
        safe_set_ss(ss, "sketch_svg", sketch_svg)
    scene = sketch.get("kroky_scene_json")
    if isinstance(scene, str) and scene.strip():
        try:
            import json

            scene = json.loads(scene)
        except Exception:
            scene = {}
    if isinstance(scene, dict) and scene:
        safe_set_ss(ss, "kroky_scene_json", scene)
        safe_set_ss(ss, "_saved_asphalt_state", dict(scene))
        safe_set_ss(ss, "saved_asphalt_state", dict(scene))
    if data.get("interrogations") is not None:
        safe_set_ss(ss, "est_interrogations", data.get("interrogations") or [])
    if data.get("declarations") is not None:
        safe_set_ss(ss, "est_declarations", data.get("declarations") or {})
        safe_set_ss(ss, "est_death_records", (data.get("declarations") or {}).get("death_records") or data.get("death_records") or [])
    opinion = data.get("technical_opinion") or {}
    if opinion.get("structured_opinion") or opinion.get("opinion_text"):
        safe_set_ss(ss, "structured_opinion_text", opinion.get("structured_opinion") or opinion.get("opinion_text"))
    liability = opinion.get("liability") or []
    if isinstance(liability, list) and liability:
        if isinstance(liability[0], dict) and "percent" in liability[0]:
            safe_set_ss(ss, "p1_ratio", liability[0].get("percent") or 0)
        if len(liability) > 1 and isinstance(liability[1], dict):
            safe_set_ss(ss, "p2_ratio", liability[1].get("percent") or 0)
    meta = data.get("meta") or {}
    if meta.get("investigator_name"):
        safe_set_ss(ss, "officer_1_name", meta.get("investigator_name"))
    if meta.get("investigator_rank"):
        safe_set_ss(ss, "officer_1_rank", meta.get("investigator_rank"))
    if meta.get("unit_head_name"):
        safe_set_ss(ss, "officer_2_name", meta.get("unit_head_name"))
    if meta.get("unit_head_rank"):
        safe_set_ss(ss, "officer_2_rank", meta.get("unit_head_rank"))
    if meta.get("director_name"):
        safe_set_ss(ss, "manager_name", meta.get("director_name"))
    if meta.get("director_rank"):
        safe_set_ss(ss, "manager_rank", meta.get("director_rank"))
    if data.get("id"):
        safe_set_ss(ss, "est_case_id", data.get("id"))
        safe_set_ss(ss, "active_record_id", data.get("id"))
    safe_set_ss(ss, "_loaded_dossier", data)
    for hook in list(_LOAD_HOOKS):
        try:
            hook(data)
        except Exception:
            pass
