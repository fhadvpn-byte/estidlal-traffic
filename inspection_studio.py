# -*- coding: utf-8 -*-
"""محرك صياغة المعاينة الميدانية: قرائن الموقع، توليد هندسي مدمج، وصقل اختياري عبر Groq."""

from __future__ import annotations

from typing import Any

import requests
import streamlit as st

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
)


def _ss(key: str, default: Any = "") -> Any:
    value = st.session_state.get(key, default)
    return default if value is None else value


def _clean(value: Any) -> str:
    return str(value or "").strip()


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
        damages = _clean(row.get("التلفيات") or row.get("مواضع التلفيات") or row.get("damages"))
        if not any((vtype, plate, serial)):
            continue
        vehicles.append(
            {
                "party": party,
                "type": vtype or "مركبة",
                "plate": plate or "غير مثبتة",
                "serial": serial,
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
        "saher_status": _clean(_ss("p1_saher_status")) or "لا يوجد رصد آلي (ساهر) في موقع الحادث",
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
        base = "والمركبات المشتركة " + _join_ar(bits)
    if results_text:
        trimmed = results_text.rstrip(" .،")
        return base + f". وحصر النتائج المادية والبشرية المسجل في الملف: {trimmed}"
    return base


def _clue_sentence(clues: list[str]) -> str:
    if not clues:
        return "ولم تُحدد قرائن مادية إضافية خارج ما أثبتته المعاينة العامة للموقع"
    return "ومن القرائن والآثار المادية المرصودة بالموقع: " + _join_ar(clues)


def compose_local_inspection(context: dict[str, Any] | None = None, style: str = "") -> str:
    data = context or collect_inspection_context()
    chosen_style = style or data.get("style") or INSPECTION_STYLE_OPTIONS[0]
    road = data["road_name"]
    location = data["location"]
    place = road if road == location or not location else f"{location} على {road}"
    saher = data["saher_status"]
    if data["saher_notes"]:
        saher = f"{saher}، وملاحظات الرصد: {data['saher_notes']}"
    speed_bit = (
        f"وسرعة الطريق المحددة {data['road_speed']} كم/س"
        if data["road_speed"]
        else "وسرعة الطريق المحددة غير مثبتة في الملف"
    )
    casualties = (
        f"وبلغ عدد الإصابات {data['injuries']} وعدد الوفيات {data['deaths']}"
    )
    sketch = "وقد استقرت المركبات في مواضعها النهائية الموقّعة بالأبعاد والاتجاهات في الرسم الكروكي الميداني بالصفحة رقم (٢)"
    if chosen_style == INSPECTION_STYLE_OPTIONS[1]:
        return (
            f"بمعاينة موقع الحادث في {place} تبيّن أن طبيعة الموقع {data['geometry']}، "
            f"وأن سطح الطريق {data['surface']}، والطقس {data['weather']}، والإضاءة {data['lighting']}، "
            f"{speed_bit}. "
            f"وعند المباشرة كان وضع المركبات: {data['vehicles_position']}. "
            f"{_clue_sentence(data['clues'])}. "
            f"{_vehicle_sentence(data['vehicles'], '')}. "
            f"{_party_sentence(data['parties'])}. "
            f"{casualties}. وحالة الرصد الآلي: {saher}. {sketch}."
        )
    return (
        f"إنه في يوم المعاينة الميدانية، وبعد الانتقال إلى مسرح الحادث المروري في {place}، "
        f"جرى الوقوف على طبيعة وهندسة الموقع فتبيّن أنه {data['geometry']}، "
        f"وأن حالة سطح الطريق {data['surface']}، مع ثبوت حالة الطقس {data['weather']} "
        f"وحالة الإضاءة {data['lighting']}، {speed_bit}. "
        f"وبمباشرة الموقع وُجد أن {data['vehicles_position']}. "
        f"{_clue_sentence(data['clues'])}. "
        f"{_vehicle_sentence(data['vehicles'], data['results_text'])}. "
        f"{_party_sentence(data['parties'])}. "
        f"{casualties}. "
        f"كما أُثبت في المحضر وضع الرصد الآلي ساهر على النحو الآتي: {saher}. "
        f"{sketch}، مع إبقاء هذه المعاينة قابلة للاستكمال بما يظهر من آثار فنية لاحقة."
    )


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


def generate_inspection_text(*, use_ai: bool, api_key: str = "", base_url: str = "") -> str:
    style = _clean(st.session_state.get("p1_inspection_style")) or INSPECTION_STYLE_OPTIONS[0]
    draft = compose_local_inspection(style=style)
    if not use_ai or not str(api_key or "").strip():
        return draft
    try:
        polished = _groq_rewrite(draft, style, api_key.strip(), base_url or "https://api.groq.com/openai/v1")
        return polished or draft
    except Exception:
        return draft


def apply_generated_inspection(*, use_ai: bool, api_key: str = "", base_url: str = "") -> None:
    st.session_state["p1_inspection_notes"] = generate_inspection_text(
        use_ai=use_ai,
        api_key=api_key,
        base_url=base_url,
    )


def ensure_initial_inspection_draft() -> None:
    current = _clean(st.session_state.get("p1_inspection_notes"))
    if current:
        return
    st.session_state["p1_inspection_notes"] = compose_local_inspection()


def _ensure_studio_defaults() -> None:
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
        st.multiselect(
            "القرائن والآثار المادية المرصودة بالموقع",
            SCENE_CLUE_OPTIONS,
            key="p1_scene_clues",
            persist_state="session",
        )
        st.segmented_control(
            "📋 نمط الصياغة",
            INSPECTION_STYLE_OPTIONS,
            key="p1_inspection_style",
            persist_state="session",
            width="stretch",
        )
        b1, b2 = st.columns(2, gap="medium")
        with b1:
            st.button(
                "✨ صياغة المعاينة الفخمة بالذكاء الاصطناعي",
                key="p1_inspection_ai_btn",
                width="stretch",
                on_click=apply_generated_inspection,
                kwargs={"use_ai": True, "api_key": api_key, "base_url": base_url},
            )
        with b2:
            st.button(
                "⚡ توليد فوري من بيانات المركبات والكروكي",
                key="p1_inspection_instant_btn",
                width="stretch",
                on_click=apply_generated_inspection,
                kwargs={"use_ai": False, "api_key": "", "base_url": ""},
            )
