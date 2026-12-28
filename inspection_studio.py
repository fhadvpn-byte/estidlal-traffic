# -*- coding: utf-8 -*-
"""محرك صياغة المعاينة الميدانية: قرائن الموقع، توليد هندسي مدمج، وصقل اختياري عبر Groq."""

from __future__ import annotations

from typing import Any

import requests
import streamlit as st

from road_terms import normalize_road_terms

SCENE_GEOMETRY_OPTIONS = (
    "طريق مزدوج مفصول بجزيرة وسطية",
    "طريق مفرد باتجاهين",
    "تقاطع رباعي منظم",
    "تقاطع فرعي مع طريق رئيسي",
    "منحنى طرق جبلي",
    "دوار مروري",
)
ROAD_SURFACE_OPTIONS = (
    "أسفلت جاف سليم المعالم",
    "سطح مبلل بمياه الأمطار",
    "وجود أتربة وعوائق سطحية",
    "منطقة أعمال طريق وتحويلة مرورية",
)
VEHICLE_POSITION_OPTIONS = (
    "المركبات في وضعها النهائي وقت الحادث دون تحريك",
    "تم تحريك المركبات لتأمين السير مع وضوح نقطة الالتقاء",
    "مغادرة إحدى المركبات لموقع الحادث قبل وصول الدورية",
)
SCENE_CLUE_OPTIONS = (
    "آثار فرملة وإطارات ظاهرة على سطح الأسفلت قبل نقطة الالتقاء",
    "عدم رصد آثار فرملة قبل نقطة الاصطدام",
    "تناثر أجزاء زجاجية وبلاستيكية في مركز نقطة الالتقاء",
    "تسرب سوائل تبريد وزيوت ميكانيكية أسفل المركبة",
    "آثار احتكاك وانبعاج معدني متطابق بين المركبتين",
    "انحراف وخروج عن المسار النظامي واستقرار خارج نهر الطريق",
    "تضرر ممتلكات عامة في الموقع",
)
INSPECTION_STYLE_OPTIONS = (
    "صياغة فنية مفصلة للنيابة العامة",
    "صياغة ميدانية مركزة",
)
INSPECTION_STUDIO_KEYS = (
    "p1_scene_geometry",
    "p1_road_surface",
    "p1_vehicles_position",
    "p1_scene_clues",
    "p1_inspection_style",
    "narrative_travel_direction",
    "narrative_maneuver_type",
    "narrative_impact_point",
)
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
IMPACT_POINT_OPTIONS = (
    "اصطدام بالمقدمة",
    "اصطدام بالمؤخرة",
    "اصطدام بالجانب الأيمن",
    "اصطدام بالجانب الأيسر",
    "اصطدام بزاوية أمامية يمنى",
    "اصطدام بزاوية أمامية يسرى",
    "دهس عند ممر المشاة",
    "ارتطام في منتصف التقاطع",
)
GEOMETRY_DIRECTION_DEFAULT = {
    "طريق مزدوج مفصول بجزيرة وسطية": "اتجاه واحد — مساران متجاوران",
    "طريق مفرد باتجاهين": "اتجاهان متقابلان على طريق مفرد",
    "تقاطع رباعي منظم": "تقاطع رباعي متكافئ",
    "تقاطع فرعي مع طريق رئيسي": "تقاطع طريق فرعي مع طريق رئيسي",
    "منحنى طرق جبلي": "اتجاهان متقابلان على طريق مفرد",
    "دوار مروري": "دخول ومنطقة دوران (دوار مروري)",
}
GEOMETRY_COMPATIBLE_DIRECTIONS = {
    "طريق مزدوج مفصول بجزيرة وسطية": (
        "اتجاه واحد — نفس المسار (أمام وخلف)",
        "اتجاه واحد — مساران متجاوران",
        "مسار منفرد (حادث مركبة واحدة)",
    ),
    "طريق مفرد باتجاهين": (
        "اتجاهان متقابلان على طريق مفرد",
        "اتجاه واحد — نفس المسار (أمام وخلف)",
        "مسار منفرد (حادث مركبة واحدة)",
    ),
    "تقاطع رباعي منظم": (
        "تقاطع رباعي متكافئ",
        "مسار منفرد (حادث مركبة واحدة)",
    ),
    "تقاطع فرعي مع طريق رئيسي": (
        "تقاطع طريق فرعي مع طريق رئيسي",
        "مسار منفرد (حادث مركبة واحدة)",
    ),
    "منحنى طرق جبلي": (
        "اتجاهان متقابلان على طريق مفرد",
        "اتجاه واحد — نفس المسار (أمام وخلف)",
        "مسار منفرد (حادث مركبة واحدة)",
    ),
    "دوار مروري": (
        "دخول ومنطقة دوران (دوار مروري)",
        "مسار منفرد (حادث مركبة واحدة)",
    ),
}
DIRECTION_GEOMETRY_MAP = {
    "تقاطع طريق فرعي مع طريق رئيسي": "تقاطع فرعي مع طريق رئيسي",
    "تقاطع رباعي متكافئ": "تقاطع رباعي منظم",
    "اتجاهان متقابلان على طريق مفرد": "طريق مفرد باتجاهين",
    "دخول ومنطقة دوران (دوار مروري)": "دوار مروري",
    "اتجاه واحد — نفس المسار (أمام وخلف)": "طريق مزدوج مفصول بجزيرة وسطية",
    "اتجاه واحد — مساران متجاوران": "طريق مزدوج مفصول بجزيرة وسطية",
}
_ADMIN_CAUSE_MARKERS = (
    "تأمين",
    "رخصة قيادة",
    "رخصة القيادة",
    "رخصة سير",
    "رخصة السير",
    "بدون رخصة",
)
_VEHICLE_ORDINALS = {1: "الأولى", 2: "الثانية", 3: "الثالثة", 4: "الرابعة"}
_PARTY_ORDINALS = {1: "الأول", 2: "الثاني", 3: "الثالث", 4: "الرابع"}
OLD_INSPECTION_OPENING = "إنه في يوم المعاينة الميدانية"
OLD_INSPECTION_CLOSING = "مع إبقاء هذه المعاينة قابلة للاستكمال"


def _ss(key: str, default: Any = "") -> Any:
    value = st.session_state.get(key, default)
    return default if value is None else value


def _clean(value: Any) -> str:
    return str(value or "").strip()


def _ratio_value(key: str) -> int:
    try:
        return int(st.session_state.get(key) or 0)
    except (TypeError, ValueError):
        return 0


def _one_paragraph(text: str) -> str:
    import re

    cleaned = re.sub(r"\s+", " ", str(text or "")).strip()
    cleaned = cleaned.replace(" .", ".").replace(" ،", "،")
    return cleaned


def _is_admin_cause(text: str) -> bool:
    return any(marker in str(text or "") for marker in _ADMIN_CAUSE_MARKERS)


def _is_companion_role(role: str) -> bool:
    text = _clean(role)
    if not text or "مشاة" in text or "عابر" in text:
        return False
    return "مرافق" in text or "راكب" in text


def _is_driver_role(role: str) -> bool:
    text = _clean(role)
    if _is_companion_role(text) or "مشاة" in text or "عابر" in text or "مالك" in text or "شاهد" in text or "ممتلكات" in text:
        return False
    return (not text) or any(token in text for token in ("سائق", "قائد"))


def _companion_vehicle_ordinal(party: dict[str, Any], driver_count: int) -> int:
    saved = st.session_state.get("_persisted_companion_vehicles") or {}
    if not isinstance(saved, dict):
        saved = {}
    label = _clean(party.get("الطرف"))
    name = _clean(party.get("الاسم"))
    raw = saved.get(label) if label else None
    if raw is None and name:
        raw = saved.get(name)
    try:
        number = int(raw)
    except (TypeError, ValueError):
        number = 1
    if number < 1 or (driver_count and number > driver_count):
        number = 1
    return number


def _vehicle_phrase(vehicle: dict[str, Any]) -> str:
    kind = _clean(vehicle.get("type")) or "مركبة"
    model = _clean(vehicle.get("model"))
    if model and "موديل" not in kind and model not in kind:
        kind = f"{kind} موديل {model}"
    plate = _clean(vehicle.get("plate"))
    if plate and plate != "غير مثبتة":
        return f"{kind} لوحة رقم ({plate})"
    return kind


def _party_active(row: dict[str, Any]) -> bool:
    return any(_clean(row.get(key)) for key in ("الاسم", "name", "الهوية", "id_number", "المشاركة", "role"))


def _driver_rows(parties: list[dict[str, Any]]) -> list[dict[str, Any]]:
    drivers = [
        row for row in parties
        if isinstance(row, dict) and _party_active(row) and _is_driver_role(row.get("المشاركة") or row.get("role"))
    ]
    active = [row for row in parties if isinstance(row, dict) and _party_active(row)]
    return drivers or active[:1]


def _single_vehicle_case(data: dict[str, Any]) -> bool:
    drivers = _driver_rows(data.get("party_rows") or data.get("parties") or [])
    vehicles = [row for row in (data.get("vehicles") or []) if isinstance(row, dict)]
    pedestrians = [
        row for row in (data.get("party_rows") or data.get("parties") or [])
        if isinstance(row, dict) and any(token in _clean(row.get("المشاركة") or row.get("role")) for token in ("مشاة", "عابر"))
    ]
    return len(drivers) <= 1 and len(vehicles) <= 1 and not pedestrians


def _vehicle_narrative_clause(slot: int, data: dict[str, Any]) -> str:
    parties = data.get("party_rows") or []
    drivers = _driver_rows(parties)
    driver = drivers[slot - 1] if 0 < slot <= len(drivers) else {}
    vehicles = data.get("vehicles") or []
    vehicle = vehicles[slot - 1] if 0 < slot <= len(vehicles) else {}
    ordinal = _VEHICLE_ORDINALS.get(slot, str(slot))
    party_ord = _PARTY_ORDINALS.get(slot, str(slot))
    identity = _vehicle_phrase(vehicle) if vehicle else "مركبة"
    driver_name = _clean(driver.get("الاسم") or driver.get("name"))
    single = len(drivers) <= 1
    if single and driver_name:
        driver_bit = f"بقيادة السائق / {driver_name}"
    else:
        driver_bit = f"بقيادة الطرف {party_ord} السائق / {driver_name}" if driver_name else "بقيادة قائدها"
    companions = []
    for party in parties:
        if not isinstance(party, dict) or not _is_companion_role(party.get("المشاركة") or party.get("role")):
            continue
        if _companion_vehicle_ordinal(party, len(drivers)) != slot:
            continue
        companion_name = _clean(party.get("الاسم"))
        companions.append(f"المرافق / {companion_name}" if companion_name else "المرافق")
    companion_bit = (" وبرفقته " + "، و".join(companions)) if companions else ""
    vehicle_word = "المركبة" if single else f"المركبة {ordinal}"
    return f"{vehicle_word} {identity} {driver_bit}{companion_bit}"


def _physical_cause(data: dict[str, Any]) -> str:
    cause = _clean(data.get("cause"))
    if cause and not _is_admin_cause(cause):
        return cause
    maneuver = _clean(data.get("maneuver"))
    if maneuver and maneuver not in {"دهس مشاة", "اصطدام بجسم ثابت", "انقلاب"} and not _is_admin_cause(maneuver):
        return maneuver
    return ""


def _scene_pillar(data: dict[str, Any]) -> str:
    road = data.get("road_name") or data.get("location") or "موقع الحادث"
    place = road if str(road).startswith("طريق ") else f"طريق {road}"
    clues = data.get("clues") or []
    if clues:
        clue_bit = "ومن القرائن والآثار المادية المرصودة في مسرح الحادث: " + _join_ar(list(clues))
    else:
        clue_bit = (
            "ولم تُرصد قرائن مادية إضافية خارج آثار الفرملة والاحتكاك وتناثر الأجزاء "
            "وتسرب السوائل التي جرى تتبعها في مسرح الحادث"
        )
    impact = _clean(data.get("impact"))
    impact_bit = f" عند موضع {impact}" if impact else ""
    return (
        f"بمعاينة مسرح الحادث على ({place}) تبيّن أن مستوى الإضاءة {data.get('lighting') or 'نهار'}، "
        f"وأن طبيعة وهندسة الموقع {data.get('geometry')}، "
        f"وأن حالة سطح الأسفلت {data.get('surface')}، "
        f"وكان وضع {'المركبة' if _single_vehicle_case(data) else 'المركبات'} عند المباشرة: {data.get('vehicles_position')}. "
        f"{clue_bit}. "
        f"وحُدد مركز نقطة الالتقاء{impact_bit} استناداً إلى آثار الفرملة والاحتكاك وتناثر الأجزاء وتسرب السوائل المرصودة في المسرح"
    )


def _approach_clause(data: dict[str, Any]) -> str:
    direction = _clean(data.get("direction"))
    maneuver = _clean(data.get("maneuver"))
    first = _vehicle_narrative_clause(1, data)
    drivers = _driver_rows(data.get("party_rows") or [])
    second = _vehicle_narrative_clause(2, data) if len(drivers) >= 2 or len(data.get("vehicles") or []) >= 2 else ""
    if "فرعي" in direction and second:
        return (
            f"حيث كانت {first} قادمة من الطريق الفرعي نحو الطريق الرئيسي، "
            f"بينما كانت {second} سائرة على الطريق الرئيسي في مسارها النظامي"
        )
    if "رباعي" in direction and second:
        return f"حيث اقتربت {first} و{second} من تقاطع رباعي متكافئ من اتجاهين متقاطعين"
    if ("أمام وخلف" in direction or "خلفي" in maneuver) and second:
        return f"حيث كانت {first} تسير خلف {second} في المسار نفسه"
    if ("متجاور" in direction or "جانبي" in maneuver) and second:
        return f"حيث كانت {first} و{second} تسيران في اتجاه واحد على مسارين متجاورين"
    if "دوار" in direction and second:
        return f"حيث دخلت {first} منطقة دوران الدوار بينما كانت {second} داخل منطقة الدوران"
    if ("متقابل" in direction or "وجهاً" in maneuver) and second:
        return f"حيث كانت {first} و{second} تسيران باتجاهين متقابلين"
    if "منفرد" in direction or not second:
        return f"حيث كانت {first} سائرة في مسارها"
    return f"حيث كانت {first}، بينما كانت {second}"


def _danger_clause(data: dict[str, Any]) -> str:
    cause = _physical_cause(data)
    ratio_1 = int(data.get("ratio_1") or 0)
    ratio_2 = int(data.get("ratio_2") or 0)
    if _single_vehicle_case(data):
        if ratio_1 <= 0:
            return "ونشأ الحادث عن عارض مفاجئ أو سبب خارجي لا يد لقائد المركبة فيه"
        return f"ونشأ الخطر في المسافة الحرجة بسبب {cause or 'انحراف المركبة أو فقد السيطرة عليها'} من قائد المركبة"
    if ratio_1 > 0 and ratio_2 <= 0:
        return (
            f"ونشأ الخطر في المسافة الحرجة بسبب {cause or 'اعتراض المركبة الأولى للمسار'} من قائد المركبة الأولى، "
            "ففوجئ قائد المركبة الثانية وهو سالك مساره النظامي بذلك الاعتراض دون تمكنه من تلافي الاصطدام"
        )
    if ratio_2 > 0 and ratio_1 <= 0:
        return (
            f"ونشأ الخطر في المسافة الحرجة بسبب {cause or 'اعتراض المركبة الثانية للمسار'} من قائد المركبة الثانية، "
            "ففوجئ قائد المركبة الأولى وهو سالك مساره النظامي بذلك الاعتراض دون تمكنه من تلافي الاصطدام"
        )
    if ratio_1 > 0 and ratio_2 > 0 and cause:
        higher = "الأولى" if ratio_1 >= ratio_2 else "الثانية"
        lower = "الثانية" if higher == "الأولى" else "الأولى"
        return (
            f"ونشأ الخطر في المسافة الحرجة بسبب {cause} من قائد المركبة {higher}، "
            f"واقترن ذلك بتقصير تفاعلي من قائد المركبة {lower} حال دون تلافي الاصطدام"
        )
    if cause:
        return f"ونشأ الخطر في المسافة الحرجة بسبب {cause}"
    return "ونشأ الخطر في المسافة الحرجة قبيل نقطة الالتقاء"


def _damage_clause(data: dict[str, Any]) -> str:
    vehicles = data.get("vehicles") or []
    if not vehicles:
        return "ولحقت بالمركبات تلفيات مادية مشاهدة جراء الارتطام"
    bits = []
    for index, vehicle in enumerate(vehicles, start=1):
        ordinal = _VEHICLE_ORDINALS.get(index, str(index))
        damage = _clean(vehicle.get("damages")) or "تلفيات مادية مشاهدة في مواضع الارتطام"
        vehicle_word = "المركبة" if len(vehicles) <= 1 else f"المركبة {ordinal}"
        bits.append(f"{vehicle_word} {_vehicle_phrase(vehicle)} لحق بها {damage}")
    return "والتلفيات المادية المشاهدة جراء الارتطام: " + _join_ar(bits)


def _insurance_tail(data: dict[str, Any]) -> str:
    uninsured = []
    for vehicle in data.get("vehicles") or []:
        insurance = _clean(vehicle.get("insurance"))
        if "غير مؤمن" in insurance or "بدون تأمين" in insurance:
            plate = _clean(vehicle.get("plate"))
            uninsured.append(f"لوحة رقم ({plate})" if plate and plate != "غير مثبتة" else "إحدى المركبات")
    if not uninsured:
        return ""
    return "، كما تبيّن من التدقيق النظامي عدم سريان تأمين " + _join_ar(uninsured) + " وقت الحادث"


def compose_unified_inspection(context: dict[str, Any] | None = None) -> str:
    """فقرة فنية واحدة: مسرح الحادث، ثم كيفية الوقوع، ثم الارتطام والاستقرار."""
    data = context or collect_inspection_context()
    impact = _clean(data.get("impact"))
    impact_bit = f" في {impact}" if impact else ""
    scene = _scene_pillar(data)
    how = (
        (
            "ومن واقع المعاينة الميدانية وتتبع مسار المركبة والقرائن المادية اتضحت كيفية وقوع الحادث؛ "
            if _single_vehicle_case(data)
            else "ومن واقع المعاينة الميدانية وتتبع مسارات المركبات والقرائن المادية اتضحت كيفية وقوع الحادث؛ "
        )
        + _approach_clause(data)
        + "، "
        + _danger_clause(data)
    )
    settle = (
        f"ووقع الاصطدام في نقطة الالتقاء{(' بموضع ' + impact) if impact else ''}، "
        + _damage_clause(data)
        + (
            "، ثم استقرت المركبة في موضعها النهائي الموقّع بالأبعاد والاتجاهات في الرسم الكروكي المعتمد بالصفحة رقم (٢)"
            if _single_vehicle_case(data)
            else "، ثم استمرت حركة المركبات وفق محصلة الدفع الحركي وزاوية الاصطدام حتى استقرارها "
            "في موضعها النهائي الموقّع بالأبعاد والاتجاهات في الرسم الكروكي المعتمد بالصفحة رقم (٢)"
        )
        + _insurance_tail(data)
        + "."
    )
    return _one_paragraph(f"{scene}. {how}. {settle}")


def _road_speed_text() -> str:
    raw = _clean(_ss("p1_road_speed") or _ss("speed_p1_limit"))
    if not raw or raw in {"0", "0.0"}:
        return ""
    return raw


def _join_ar(items: list[str]) -> str:
    cleaned = [item.strip() for item in items if str(item or "").strip()]
    if not cleaned:
        return ""
    if len(cleaned) == 1:
        return cleaned[0]
    return "، ".join(cleaned[:-1]) + "، و" + cleaned[-1]


def _party_rows() -> list[dict[str, Any]]:
    rows = st.session_state.get("p1_parties_records") or st.session_state.get("parties") or []
    return [dict(row) for row in rows if isinstance(row, dict)]


def _vehicle_rows() -> list[dict[str, Any]]:
    rows = st.session_state.get("p1_vehicles_records") or st.session_state.get("vehicles") or []
    return [dict(row) for row in rows if isinstance(row, dict)]


def collect_inspection_context() -> dict[str, Any]:
    parties = []
    for index, row in enumerate(_party_rows(), start=1):
        name = _clean(row.get("الاسم"))
        role = _clean(row.get("المشاركة")) or "طرف"
        health = _clean(row.get("الحالة"))
        label = _clean(row.get("الطرف")) or f"الطرف {index}"
        if not any((name, health, _clean(row.get("الهوية")))):
            continue
        parties.append(
            {
                "label": label,
                "name": name or label,
                "role": role,
                "health": health or "غير مثبتة",
            }
        )
    vehicles = []
    for index, row in enumerate(_vehicle_rows(), start=1):
        vtype = _clean(row.get("نوع المركبة"))
        plate = _clean(row.get("رقم اللوحة"))
        serial = _clean(row.get("الرقم التسلسلي"))
        party = _clean(row.get("الطرف")) or f"الطرف {index}"
        model = _clean(row.get("الموديل") or row.get("موديل") or row.get("سنة الصنع"))
        insurance = _clean(row.get("التأمين"))
        damages = _clean(row.get("التلفيات") or row.get("مواضع التلفيات") or row.get("damages"))
        if not any((vtype, plate, serial)):
            continue
        vehicles.append(
            {
                "party": party,
                "type": vtype or "مركبة",
                "model": model,
                "plate": plate or "غير مثبتة",
                "serial": serial,
                "insurance": insurance,
                "damages": damages,
            }
        )
    clues = st.session_state.get("p1_scene_clues") or []
    if not isinstance(clues, list):
        clues = []
    results_text = _clean(_ss("accident_results") or _ss("saved_accident_results_text"))
    return {
        "road_name": _clean(_ss("sketch_road_name") or _ss("p1_acc_location")) or "موقع الحادث",
        "location": _clean(_ss("p1_acc_location")) or "موقع الحادث",
        "road_speed": _road_speed_text(),
        "weather": _clean(_ss("p1_acc_weather_choice") or _ss("p1_acc_weather")) or "صحو",
        "lighting": _clean(_ss("p1_acc_lighting")) or "نهار",
        "saher_status": _clean(_ss("p1_saher_status")) or "لا يوجد رصد آلي في موقع الحادث",
        "saher_notes": _clean(_ss("p1_saher_notes")),
        "geometry": _clean(_ss("p1_scene_geometry")) or SCENE_GEOMETRY_OPTIONS[0],
        "surface": _clean(_ss("p1_road_surface")) or ROAD_SURFACE_OPTIONS[0],
        "vehicles_position": _clean(_ss("p1_vehicles_position")) or VEHICLE_POSITION_OPTIONS[0],
        "clues": [str(item).strip() for item in clues if str(item).strip()],
        "parties": parties,
        "vehicles": vehicles,
        "injuries": int(_ss("p1_acc_injuries", 0) or 0),
        "deaths": int(_ss("p1_acc_deaths", 0) or 0),
        "results_text": results_text,
        "accident_date": _clean(_ss("p1_acc_date") or _ss("hijri_date")),
        "accident_time": _clean(_ss("p1_acc_time")),
        "style": _clean(_ss("p1_inspection_style")) or INSPECTION_STYLE_OPTIONS[0],
        "direction": _clean(_ss("narrative_travel_direction")),
        "maneuver": _clean(_ss("narrative_maneuver_type")),
        "impact": _clean(_ss("narrative_impact_point") or _ss("sketch_impact_point")),
        "cause": _clean(_ss("p1_acc_cause")),
        "ratio_1": _ratio_value("p1_ratio"),
        "ratio_2": _ratio_value("p2_ratio"),
        "party_rows": _party_rows(),
    }


def _party_sentence(parties: list[dict[str, Any]]) -> str:
    if not parties:
        return "ولم تُستكمل بيانات السائقين بعد في سجل الأطراف"
    bits = []
    for party in parties:
        role = str(party.get("role") or "")
        health = str(party.get("health") or "سليم")
        if any(token in health for token in ("متوف", "وفاة")):
            health = "متوفى"
        name = party.get("name") or party.get("label")
        label = party.get("label") or ""
        if any(token in role for token in ("مشاة", "عابر", "ماشي", "ماشٍ")):
            bits.append(f"عابر الطريق المشاة / {name} وحالته الصحية {health}")
        elif "مرافق" in role:
            bits.append(f"يرافقه {label} المرافق / {name} وحالته الصحية {health}")
        elif any(token in role for token in ("سائق", "قائد")):
            bits.append(f"بقيادة {label} السائق / {name} وحالته الصحية {health}")
        else:
            bits.append(f"{label} {role} / {name} وحالته الصحية {health}")
    return "والأطراف " + _join_ar(bits)


def _vehicle_sentence(vehicles: list[dict[str, Any]], results_text: str) -> str:
    if not vehicles:
        base = "ولم تُستكمل بيانات المركبات المشتركة بعد"
    else:
        bits = []
        for index, vehicle in enumerate(vehicles, start=1):
            damage = vehicle["damages"] or "تضرر وانبعاج بمقدمة وهيكل المركبة جراء الارتطام"
            serial_bit = f" والرقم التسلسلي {vehicle['serial']}" if vehicle["serial"] else ""
            bits.append(
                f"المركبة العائدة لـ {vehicle['party']} نوعها {vehicle['type']} "
                f"ولوحتها {vehicle['plate']}{serial_bit} وقد لحق بها {damage}"
            )
        base = ("والمركبة " if len(vehicles) <= 1 else "والمركبات المشتركة ") + _join_ar(bits)
    if results_text:
        trimmed = results_text.rstrip(" .،")
        return base + f". وحصر النتائج المادية والبشرية المسجل في الملف: {trimmed}"
    return base


def _clue_sentence(clues: list[str]) -> str:
    if not clues:
        return "ولم تُحدد قرائن مادية إضافية خارج ما أثبتته المعاينة العامة للموقع"
    return "ومن القرائن والآثار المادية المرصودة بالموقع: " + _join_ar(clues)


def compose_local_inspection(context: dict[str, Any] | None = None, style: str = "") -> str:
    return compose_unified_inspection(context)


def _groq_rewrite(draft: str, style: str, api_key: str, base_url: str) -> str:
    prompt = (
        "أعد صياغة محضر المعاينة الميدانية التالي بلغة مرورية جنائية سعودية رفيعة، "
        "فقرة متصلة واحدة صالحة لمحضر رسمي، دون عناوين ودون تعداد نقطي، "
        "ودون اختراع وقائع غير واردة في النص. "
        f"نمط الصياغة المطلوب: {style}.\n\n"
        f"{draft}"
    )
    response = requests.post(
        f"{base_url.rstrip('/')}/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": "llama-3.3-70b-versatile",
            "temperature": 0.2,
            "messages": [
                {
                    "role": "system",
                    "content": "أنت محقق حوادث مرورية سعودي تصوغ معاينة فنية دقيقة لمحضر استدلال.",
                },
                {"role": "user", "content": prompt},
            ],
        },
        timeout=25,
    )
    response.raise_for_status()
    payload = response.json()
    text = str(payload["choices"][0]["message"]["content"] or "").strip()
    return text


def generate_inspection_text(*, use_ai: bool = False, api_key: str = "", base_url: str = "") -> str:
    style = _clean(st.session_state.get("p1_inspection_style")) or INSPECTION_STYLE_OPTIONS[0]
    draft = compose_unified_inspection()
    if not use_ai or not str(api_key or "").strip():
        return draft
    try:
        polished = _one_paragraph(_groq_rewrite(draft, style, api_key.strip(), base_url or "https://api.groq.com/openai/v1"))
        return polished or draft
    except Exception:
        return draft


def _write_unified_inspection(text: str) -> None:
    paragraph = _one_paragraph(text)
    st.session_state["p1_inspection_notes"] = paragraph
    st.session_state["technical_description"] = paragraph
    st.session_state["saved_technical_description_text"] = paragraph
    st.session_state["_persisted_technical_description"] = paragraph
    st.session_state["technical_description_is_manual"] = False
    st.session_state["p1_inspection_notes_is_manual"] = False


def apply_generated_inspection(*, use_ai: bool = False, api_key: str = "", base_url: str = "") -> None:
    _write_unified_inspection(generate_inspection_text(use_ai=use_ai, api_key=api_key, base_url=base_url))


def _strip_how_marker(text: str) -> str:
    return _one_paragraph(str(text or "").replace("===كيفية وقوع الحادث===", " "))


def migrate_unified_inspection_text() -> str:
    """يرحّل نص المعاينة وكيفية الوقوع المحفوظين إلى الحقل الموحد دون فقد بيانات."""
    notes = _strip_how_marker(st.session_state.get("p1_inspection_notes"))
    how = _strip_how_marker(
        st.session_state.get("technical_description")
        or st.session_state.get("saved_technical_description_text")
        or st.session_state.get("_persisted_technical_description")
    )
    if notes and how:
        if how in notes:
            unified = notes
        elif notes in how:
            unified = how
        else:
            unified = _one_paragraph(notes.rstrip(" .،") + " " + how)
    else:
        unified = notes or how
    if unified:
        st.session_state["p1_inspection_notes"] = unified
        st.session_state["technical_description"] = unified
        st.session_state["saved_technical_description_text"] = unified
        st.session_state["_persisted_technical_description"] = unified
    return unified


def ensure_initial_inspection_draft() -> None:
    migrate_unified_inspection_text()


def sync_geometry_from_direction() -> None:
    direction = _clean(st.session_state.get("narrative_travel_direction"))
    geometry = _clean(st.session_state.get("p1_scene_geometry"))
    mapped = DIRECTION_GEOMETRY_MAP.get(direction)
    if not mapped:
        return
    allowed = GEOMETRY_COMPATIBLE_DIRECTIONS.get(geometry) or ()
    if direction not in allowed:
        st.session_state["p1_scene_geometry"] = mapped


def sync_direction_from_geometry() -> None:
    geometry = _clean(st.session_state.get("p1_scene_geometry"))
    direction = _clean(st.session_state.get("narrative_travel_direction"))
    allowed = GEOMETRY_COMPATIBLE_DIRECTIONS.get(geometry) or ()
    if direction and allowed and direction not in allowed:
        st.session_state["narrative_travel_direction"] = GEOMETRY_DIRECTION_DEFAULT.get(geometry) or allowed[0]


def _ensure_studio_defaults() -> None:
    for key in (
        "p1_scene_geometry",
        "narrative_travel_direction",
        "p1_scene_clues",
        "p1_inspection_style",
    ):
        if key not in st.session_state:
            continue
        current = st.session_state.get(key)
        normalized = normalize_road_terms(current)
        if normalized != current:
            try:
                st.session_state[key] = normalized
            except Exception:
                pass
    if st.session_state.get("p1_scene_geometry") not in SCENE_GEOMETRY_OPTIONS:
        st.session_state["p1_scene_geometry"] = SCENE_GEOMETRY_OPTIONS[0]
    if st.session_state.get("p1_road_surface") not in ROAD_SURFACE_OPTIONS:
        st.session_state["p1_road_surface"] = ROAD_SURFACE_OPTIONS[0]
    if st.session_state.get("p1_vehicles_position") not in VEHICLE_POSITION_OPTIONS:
        st.session_state["p1_vehicles_position"] = VEHICLE_POSITION_OPTIONS[0]
    clues = st.session_state.get("p1_scene_clues")
    if not isinstance(clues, list):
        st.session_state["p1_scene_clues"] = []
    else:
        st.session_state["p1_scene_clues"] = [item for item in clues if item in SCENE_CLUE_OPTIONS]
    if st.session_state.get("p1_inspection_style") not in INSPECTION_STYLE_OPTIONS:
        st.session_state["p1_inspection_style"] = INSPECTION_STYLE_OPTIONS[0]
    if st.session_state.get("narrative_travel_direction") not in TRAVEL_DIRECTION_OPTIONS:
        st.session_state.pop("narrative_travel_direction", None)
    if st.session_state.get("narrative_maneuver_type") not in MANEUVER_OPTIONS:
        st.session_state.pop("narrative_maneuver_type", None)
    if st.session_state.get("narrative_impact_point") not in IMPACT_POINT_OPTIONS:
        st.session_state.pop("narrative_impact_point", None)
    sync_direction_from_geometry()


def render_inspection_studio(*, api_key: str = "", base_url: str = "") -> None:
    _ensure_studio_defaults()
    with st.container(border=True, key="inspection_studio_card"):
        st.subheader("🔬 محرك المعاينة الفنية الذكية وصياغة مسرح الحادث")
        g1, g2, g3 = st.columns(3, gap="medium")
        with g1:
            st.selectbox(
                "طبيعة وهندسة الموقع",
                SCENE_GEOMETRY_OPTIONS,
                key="p1_scene_geometry",
                persist_state="session",
                on_change=sync_direction_from_geometry,
            )
        with g2:
            st.selectbox(
                "حالة سطح الطريق",
                ROAD_SURFACE_OPTIONS,
                key="p1_road_surface",
                persist_state="session",
            )
        with g3:
            st.selectbox(
                "وضع المركبات عند المباشرة",
                VEHICLE_POSITION_OPTIONS,
                key="p1_vehicles_position",
                persist_state="session",
            )
        d1, d2, d3 = st.columns(3, gap="medium")
        with d1:
            st.selectbox(
                "اتجاه السير",
                options=list(TRAVEL_DIRECTION_OPTIONS),
                index=None,
                placeholder="اختر اتجاه السير...",
                key="narrative_travel_direction",
                persist_state="session",
                on_change=sync_geometry_from_direction,
            )
        with d2:
            st.selectbox(
                "آلية التصادم والمناورة",
                options=list(MANEUVER_OPTIONS),
                index=None,
                placeholder="اختر آلية التصادم...",
                key="narrative_maneuver_type",
                persist_state="session",
            )
        with d3:
            st.selectbox(
                "موضع الاصطدام",
                options=list(IMPACT_POINT_OPTIONS),
                index=None,
                placeholder="اختر موضع الاصطدام...",
                key="narrative_impact_point",
                persist_state="session",
            )
        st.multiselect(
            "القرائن والآثار المادية المرصودة بالموقع",
            SCENE_CLUE_OPTIONS,
            key="p1_scene_clues",
            persist_state="session",
            placeholder="اختر القرائن المرصودة",
            wrap=True,
        )
        st.button(
            "✨ توليد صياغة المعاينة وكيفية وقوع الحادث",
            key="generate_unified_inspection",
            type="primary",
            width="stretch",
            on_click=apply_generated_inspection,
            kwargs={"use_ai": False, "api_key": "", "base_url": ""},
        )
