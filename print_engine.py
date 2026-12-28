# -*- coding: utf-8 -*-
"""محرك طباعة ملف الاستدلال: ترقيم متصل بلا صفحات فارغة، بنسختي A4 المتسلسلة وملزمة A3."""

from __future__ import annotations

import html
import importlib
import json
import re
from pathlib import Path
from typing import Any

_OPINION_PRINT_EXPORTS = (
    "companion_opinion_paragraphs",
    "liability_case_kind",
    "opinion_print_lines",
    "real_vehicle_rows",
)


def _load_opinion_engine():
    import opinion_engine as module

    missing = [name for name in _OPINION_PRINT_EXPORTS if not hasattr(module, name)]
    if missing:
        module = importlib.reload(module)
    return module


_opinion_engine = _load_opinion_engine()
companion_opinion_paragraphs = _opinion_engine.companion_opinion_paragraphs
liability_case_kind = _opinion_engine.liability_case_kind
opinion_print_lines = _opinion_engine.opinion_print_lines
real_vehicle_rows = _opinion_engine.real_vehicle_rows
from investigation_engine import (
    FILE_STATUS_APPROVED,
    INJURED_UNABLE,
    MODE_PAPER,
    MODE_UNABLE,
    PLACE_HOSPITAL,
    capture_context_lines,
    death_proof_prose,
    align_interrogation_block,
    declaration_print_blocks,
    deduplicate_interrogation_blocks,
    fleeing_proof_prose,
    injured_consciousness,
    injured_unable_prose,
    is_deceased_party,
    is_fleeing_party,
    is_injured_party,
    is_party_eligible_for_interrogation,
    match_party_for_statement,
    normalize_capture,
    normalize_death_records,
    normalize_interrogation_blocks,
    purge_ineligible_statements,
)
from public_security_logo import resolve_print_logo_data_uri
from road_terms import normalize_road_terms

ARABIC_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
LINES_PER_PAGE = 24

INSTRUCTION_ITEMS = [
    "القيام بإجراءات السلامة اللازمة التي تكفل حماية مستخدمي الطريق جراء وقوع الحادث المروري.",
    "جمع المعلومات الأولية من موقع الحادث وتحديد درجة خطورته وإبلاغ الجهات المعنية أو التأكد من تواجدها في حال تم طلبها مسبقاً.",
    "إبعاد الفضوليين من موقع الحادث مع مراعاة البحث عن الشهود وضبط إفادتهم في الموقع إن أمكن ذلك.",
    "تسجيل كل ما يحيط بالحادث مما له علاقة بوقوعه.",
    "معاينة وتصوير موقع الحادث وتحديد الآثار المترتبة عليه ووصفها وصفاً دقيقاً.",
    "بيان موقع الحادث ووقت وقوعه وحالة الطقس والطريق وعدد أطرافه وحالتهم الصحية وتحديد السائقين ومعلومات المركبات المشتركة في الحادث وأماكن استقرارها بعد الحادث ومواقع التلفيات بها وتحديد أسباب الحادث وكيفية وقوعه.",
    "سماع أقوال الأطراف بموقع الحادث، وإذا تعذر ذلك فيتم سماع أقوالهم في المكان الذي يتم نقلهم إليه.",
    "إعداد رسم كروكي للحادث بالأجهزة والأدوات المساعدة وتوثيقه تقنياً.",
    "التأكد من خلو موقع الحادث من جميع الآثار المترتبة عليه سواءً أشخاص، أو أشياء أو ما في حكمهما، بما يضمن سلامة مستخدمي الطريق بالتعاون مع الجهات ذات العلاقة.",
    "تسجيل المضبوطات التي تم العثور عليها في موقع الحادث داخل أو خارج المركبة.",
    "إذا تم تحريك المركبات من موقع الحادث قبل مباشرته فيشار إلى ذلك ويعد رسم كروكي للحادث وفقاً للآثار بالموقع وأقوال الأطراف والشهود.",
    "عند انتهاء الإجراءات المتعلقة بمباشرة موقع الحادث يسمح لسائقي المركبات المشتركة في الحادث أو من ينوب عنهم بتسلم المركبات بما يضمن إبعادها عن الطريق، وفي حال تعذر ذلك فيتم التحفظ عليها وحجزها مع سرعة اتخاذ التدابير اللازمة لتسليمها.",
]


def to_arabic_digits(value: Any) -> str:
    return str(value).translate(ARABIC_DIGITS)


def esc(value: Any) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def ltr(value: Any) -> str:
    text = "" if value is None else str(value)
    if not text:
        return ""
    return f"\u2066{text}\u2069"


def _digits_only(value: Any) -> str:
    eastern = str(value).translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    return "".join(ch for ch in eastern if ch.isdigit())


def _pad_boxes(value: Any, count: int, align: str = "right", fill_zeros: bool = False) -> list[str]:
    digits = _digits_only(value)[-count:]
    if fill_zeros and digits:
        digits = digits.zfill(count)
    cells = [""] * count
    if align == "right":
        start = count - len(digits)
        for i, ch in enumerate(digits):
            cells[start + i] = to_arabic_digits(ch)
    else:
        for i, ch in enumerate(digits):
            cells[i] = to_arabic_digits(ch)
    return cells


def prose_piece(value: Any) -> str:
    """يفرغ النص في جملة واحدة دون قص وبدون أسطر جديدة."""
    return " ".join(str(value or "").replace("\r", " ").replace("\n", " ").split())


def join_prose(*parts: Any) -> str:
    """يربط مقاطع المحضر بفواصل عربية في فقرة واحدة تملأ عرض السطر."""
    pieces = [prose_piece(part) for part in parts]
    pieces = [piece for piece in pieces if piece]
    if not pieces:
        return ""
    merged = pieces[0]
    for piece in pieces[1:]:
        if merged[-1] in "،,.;:؛":
            merged = f"{merged} {piece}"
        else:
            merged = f"{merged}، {piece}"
    return merged


def _join_list(values: Any) -> str:
    if isinstance(values, (list, tuple)):
        return "، ".join(str(v) for v in values if str(v).strip())
    return str(values or "")


SAHER_STATUS_NONE = "لا يوجد رصد آلي في موقع الحادث"
SAHER_STATUS_FIXED = "يوجد رصد آلي ثابت في موقع الحادث"
SAHER_STATUS_MOBILE = "يوجد رصد آلي متحرك في موقع الحادث"
SAHER_STATUS_CAMERAS = "موقع الحادث مغطى بكاميرات الرصد والمراقبة المرورية"
SAHER_STATUS_OPTIONS = (
    SAHER_STATUS_NONE,
    SAHER_STATUS_FIXED,
    SAHER_STATUS_MOBILE,
    SAHER_STATUS_CAMERAS,
)
SAHER_NOTES_DEFAULTS = {
    SAHER_STATUS_NONE: "لم يُرصد وجود جهاز رصد آلي في موقع الحادث أثناء المعاينة الميدانية.",
    SAHER_STATUS_FIXED: "يوجد جهاز رصد آلي ثابت في موقع الحادث، ولم تُدوَّن ملاحظات إضافية حول رقم الكاميرا أو السرعة المرصودة.",
    SAHER_STATUS_MOBILE: "يوجد رصد آلي متحرك في موقع الحادث، ولم تُدوَّن ملاحظات إضافية حول بيانات الرصد.",
    SAHER_STATUS_CAMERAS: "موقع الحادث مغطى بكاميرات الرصد والمراقبة المرورية، ولم تُدوَّن ملاحظات إضافية حول التسجيلات.",
}
SAHER_LEGACY_STATUS = {
    "لا يوجد رصد آلي (ساهر) في موقع الحادث": SAHER_STATUS_NONE,
    "يوجد رصد آلي (ساهر) ثابت في موقع الحادث": SAHER_STATUS_FIXED,
    "يوجد رصد آلي (ساهر) متحرك في موقع الحادث": SAHER_STATUS_MOBILE,
    "موقع الحادث مغطى بكاميرات مراقبة مرورية": SAHER_STATUS_CAMERAS,
}


def clean_monitoring_text(value: Any) -> str:
    text = prose_piece(value)
    if not text:
        return ""
    if text in SAHER_LEGACY_STATUS:
        return SAHER_LEGACY_STATUS[text]
    text = text.replace("الرصد الآلي (ساهر)", "الرصد الآلي")
    text = text.replace("الرصد (ساهر)", "الرصد الآلي")
    text = text.replace("(ساهر)", "")
    text = text.replace("ساهر", "")
    text = re.sub(r"\s{2,}", " ", text).strip(" -–—")
    return SAHER_LEGACY_STATUS.get(text, text)


def unique_place(*parts: Any) -> str:
    """يعرض اسم الموقع أو الطريق مرة واحدة إذا تطابقت الحقول."""
    seen: set[str] = set()
    ordered: list[str] = []
    for part in parts:
        text = prose_piece(part)
        key = text.replace(" ", "")
        if not text or key in seen:
            continue
        seen.add(key)
        ordered.append(text)
    return " ".join(ordered)


_PARTY_ORDINALS = (
    "الأول",
    "الثاني",
    "الثالث",
    "الرابع",
    "الخامس",
    "السادس",
    "السابع",
    "الثامن",
    "التاسع",
    "العاشر",
)
_VEHICLE_ORDINALS = (
    "الأولى",
    "الثانية",
    "الثالثة",
    "الرابعة",
    "الخامسة",
    "السادسة",
    "السابعة",
    "الثامنة",
    "التاسعة",
    "العاشرة",
)
_ANIMAL_STATUTE_MARKERS = (
    "يحظر ترك هذه الحيوانات قرب الطريق",
    "50/1/9",
    "ترك الحيوانات قرب",
    "ترك حيوان سائب",
)


def format_print_time(value: Any) -> str:
    """يعرض الوقت بالرقم أولاً ثم الفترة كاملة: 08:00 مساءً."""
    raw = prose_piece(value)
    if not raw:
        return ""
    eastern = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
    cleaned = raw.translate(eastern)
    period = ""
    if any(token in cleaned for token in ("مساء", "مساءً", "pm", "PM")) or re.search(r"(^|\s)م(\s|$)", cleaned):
        period = "مساءً"
    elif any(token in cleaned for token in ("صباح", "صباحاً", "am", "AM")) or re.search(r"(^|\s)ص(\s|$)", cleaned):
        period = "صباحاً"
    numbers = re.findall(r"\d+", cleaned)
    if len(numbers) == 1 and len(numbers[0]) in (3, 4):
        packed = numbers[0].zfill(4)
        hour, minute = int(packed[:2]), int(packed[2:])
    elif len(numbers) >= 2:
        hour, minute = int(numbers[0]), int(numbers[1])
    else:
        return raw
    if hour > 12:
        period = period or "مساءً"
        hour = hour % 12 or 12
    elif hour == 0:
        period = period or "صباحاً"
        hour = 12
    clock = f"{hour:02d}:{minute:02d}"
    return f"{clock} {period}".strip()


def format_print_time_phrase(value: Any) -> str:
    """الرقم أولاً ثم الفترة، مع عزل الرقم فقط حتى لا ينقلب الترتيب: 08:00 مساءً."""
    formatted = format_print_time(value)
    if not formatted:
        return ""
    parts = formatted.split(" ", 1)
    clock = ltr(parts[0])
    period = parts[1] if len(parts) > 1 else ""
    return f"{clock} {period}".strip()


def accident_involves_stray_animal(case: dict[str, Any]) -> bool:
    report = case.get("report") or {}
    opinion = case.get("technical_opinion") or {}
    blob = " ".join(
        str(part or "")
        for part in (
            report.get("scenario_id"),
            report.get("accident_class"),
            report.get("cause"),
            opinion.get("causes"),
        )
    )
    return ("حيوان" in blob) or ("مواشي" in blob)


def filter_legal_texts_for_cause(texts: Any, case: dict[str, Any]) -> list[str]:
    rows = [str(item).strip() for item in (texts or []) if str(item).strip()]
    if accident_involves_stray_animal(case):
        return rows
    kept: list[str] = []
    for text in rows:
        if any(marker in text for marker in _ANIMAL_STATUTE_MARKERS):
            continue
        if "حيوان" in text and ("حرم الطريق" in text or "سائب" in text or "بدون حراسة" in text):
            continue
        kept.append(text)
    return kept


def _party_ordinal(index: int, party: dict[str, Any]) -> str:
    label = prose_piece(party.get("label") or party.get("الطرف") or "")
    if label:
        return label
    if 1 <= index <= len(_PARTY_ORDINALS):
        return f"الطرف {_PARTY_ORDINALS[index - 1]}"
    return f"الطرف {to_arabic_digits(index)}"


def _health_word(status: Any) -> str:
    text = prose_piece(status)
    if any(token in text for token in ("متوف", "وفاة", "متوفى")):
        return "متوفى"
    if "مصاب" in text:
        return "مصاب"
    if "سليم" in text or not text:
        return "سليم"
    return text


def _party_role_kind(role: Any) -> str:
    text = prose_piece(role)
    if any(token in text for token in ("مشاة", "عابر", "ماشي", "ماشٍ")):
        return "pedestrian"
    if "مرافق" in text:
        return "companion"
    if any(token in text for token in ("سائق", "قائد")):
        return "driver"
    return "other"


def _identity_bit(party: dict[str, Any]) -> str:
    ident = prose_piece(party.get("id_number") or party.get("national_id") or party.get("الهوية") or party.get("الهوية / الإقامة") or "")
    if not ident:
        return ""
    return f" وهويته {ltr(ident)}"


def party_inspection_clause(index: int, party: dict[str, Any]) -> str:
    label = _party_ordinal(index, party)
    name = prose_piece(party.get("name") or party.get("الاسم") or "")
    role = prose_piece(party.get("role") or party.get("المشاركة") or "")
    health = _health_word(party.get("health_status") or party.get("الحالة") or "")
    who = f"{name}" if name else label
    identity = _identity_bit(party)
    kind = _party_role_kind(role)
    if kind == "pedestrian":
        return f"وعابر الطريق المشاة / {who}{identity} وحالته الصحية {health}"
    if kind == "companion":
        return f"ويرافقه {label} المرافق / {who}{identity} وحالته الصحية {health}"
    if kind == "driver":
        return f"بقيادة {label} السائق / {who}{identity} وحالته الصحية {health}"
    role_bit = f" {role}" if role else ""
    return f"و{label}{role_bit} / {who}{identity} وحالته الصحية {health}"


def inferred_vehicle_damage(case: dict[str, Any]) -> str:
    report = case.get("report") or {}
    blob = " ".join(
        str(part or "")
        for part in (
            report.get("scenario_id"),
            report.get("accident_class"),
            report.get("cause"),
            report.get("narrative"),
        )
    )
    if "انقلاب" in blob:
        return "تضرر وانقلاب بهيكل المركبة واستقرارها في موضعها النهائي"
    if any(token in blob for token in ("دهس", "مشاة")):
        return "آثار ارتطام بالمقدمة أو الجانب المواجه لعابر الطريق"
    if "جسم ثابت" in blob:
        return "تضرر وانبعاج بالمقدمة جراء الارتطام بالجسم الثابت"
    if "حيوان" in blob:
        return "تضرر بمقدمة المركبة جراء الاصطدام بالحيوان السائب"
    return "تضرر وانبعاج بمقدمة وهيكل المركبة جراء الارتطام"


def vehicle_inspection_clause(index: int, vehicle: dict[str, Any], case: dict[str, Any]) -> str:
    kind = prose_piece(vehicle.get("vehicle_type") or vehicle.get("نوع المركبة") or "مركبة")
    model = prose_piece(vehicle.get("model") or "")
    year = prose_piece(vehicle.get("year") or "")
    plate = prose_piece(vehicle.get("plate") or vehicle.get("plate_no") or vehicle.get("رقم اللوحة") or "")
    serial = prose_piece(vehicle.get("serial_no") or vehicle.get("الرقم التسلسلي") or "")
    damage = prose_piece(vehicle.get("damages") or vehicle.get("التلفيات") or vehicle.get("مواضع التلفيات") or "")
    if not damage:
        damage = inferred_vehicle_damage(case)
    extras = []
    if model and model not in kind:
        extras.append(f"موديل {model}")
    if year and year not in kind and year not in model:
        extras.append(f"موديل {year}")
    model_bit = (" " + " ".join(extras)) if extras else ""
    plate_bit = f" ولوحتها {ltr(plate)}" if plate else ""
    serial_bit = f" ورقمها التسلسلي {ltr(serial)}" if serial else ""
    real_count = len(_print_vehicle_rows(case)) if "_print_vehicle_rows" in globals() else 0
    if real_count <= 1:
        return f"المركبة نوعها {kind}{model_bit}{plate_bit}{serial_bit} وقد لحق بها {damage}"
    ordinal = _VEHICLE_ORDINALS[index - 1] if 1 <= index <= len(_VEHICLE_ORDINALS) else to_arabic_digits(index)
    return f"المركبة {ordinal} نوعها {kind}{model_bit}{plate_bit}{serial_bit} وقد لحق بها {damage}"


def _clean_inspection_notes(value: Any) -> str:
    text = dedupe_prose(value)
    if not text:
        return ""
    banned = (
        "وتلفياتها تثبت حسب المعاينة",
        "وتلفياتها تُثبت حسب المعاينة",
        "تلفياتها تثبت حسب المعاينة",
        "تلفياتها تُثبت حسب المعاينة",
        "تُثبت حسب المعاينة",
        "تثبت حسب المعاينة",
        "مع إبقاء هذه المعاينة قابلة للاستكمال بما يظهر من آثار فنية لاحقة.",
        "مع إبقاء هذه المعاينة قابلة للاستكمال بما يظهر من آثار فنية لاحقة",
    )
    for phrase in banned:
        text = text.replace(phrase, "")
    text = re.sub(r"السائق/الطرف\s*\([^)]*\)\s*", "", text)
    text = re.sub(r"وهويته\s*(?=و|،|\.|$)", "", text)
    text = re.sub(
        r"إنه في يوم المعاينة الميدانية،?\s*وبعد الانتقال إلى مسرح الحادث المروري في [^،.]+،?\s*",
        "",
        text,
    )
    drop_markers = (
        "وسرعة الطريق المحددة غير مثبتة في الملف",
        "وسرعة الطريق المحددة",
        "كما أُثبت في المحضر وضع الرصد الآلي",
        "وحالة الرصد الآلي",
        "وبلغ عدد الإصابات",
        "وحصر النتائج المادية والبشرية",
        "1- وفاة",
        "2- إصابة",
        "4- تلفيات",
    )
    chunks = [chunk.strip() for chunk in re.split(r"(?<=[\.\!\?؟])\s+", text) if chunk.strip()]
    kept = []
    for chunk in chunks:
        if any(marker in chunk for marker in drop_markers):
            continue
        kept.append(chunk)
    text = " ".join(kept) if kept else text
    return prose_piece(text)


def dedupe_prose(value: Any) -> str:
    """يحذف الجمل أو المقاطع المكررة دون قص أي كلمة."""
    text = prose_piece(value)
    if not text:
        return ""
    chunks = [chunk.strip() for chunk in re.split(r"(?<=[\.\!\?؟])\s+|،\s+", text) if chunk.strip()]
    if not chunks:
        return text
    seen: set[str] = set()
    kept: list[str] = []
    for chunk in chunks:
        key = re.sub(r"\s+", "", chunk)
        if key in seen:
            continue
        seen.add(key)
        kept.append(chunk)
    if not kept:
        return text
    merged = kept[0]
    for chunk in kept[1:]:
        if merged[-1] in "،,.;:؛.!?؟":
            merged = f"{merged} {chunk}"
        else:
            merged = f"{merged}، {chunk}"
    return merged


def saher_status_text(report: dict[str, Any]) -> str:
    status = clean_monitoring_text(report.get("saher_status") or "")
    if status in SAHER_STATUS_OPTIONS:
        return status
    return SAHER_STATUS_NONE


def saher_notes_text(report: dict[str, Any]) -> str:
    notes = clean_monitoring_text(dedupe_prose(report.get("saher_notes") or ""))
    status = saher_status_text(report)
    default_notes = SAHER_NOTES_DEFAULTS.get(status, SAHER_NOTES_DEFAULTS[SAHER_STATUS_NONE])
    compact_notes = re.sub(r"\s+", "", notes)
    compact_status = re.sub(r"\s+", "", status)
    compact_default = re.sub(r"\s+", "", default_notes)
    if not notes or compact_notes in {compact_status, compact_default}:
        return ""
    if compact_status and compact_status in compact_notes and len(compact_notes) <= len(compact_status) + 12:
        return ""
    return notes


def saher_section_text(report: dict[str, Any]) -> str:
    status = saher_status_text(report)
    notes = saher_notes_text(report)
    if notes:
        return join_prose(status, notes)
    return status


def statement_opening(
    case: dict[str, Any],
    settings: dict[str, Any],
    title: str,
    capture: dict[str, Any] | None = None,
) -> str:
    data = normalize_capture(capture)
    if data.get("place") != PLACE_HOSPITAL:
        return officer_opening(case, settings, f"سماع أقوال {title}")
    meta = case.get("meta") or {}
    job, rank, name = _file_open_officer(case, settings)
    report = case.get("report") or {}
    date = meta.get("opened_date") or report.get("accident_date") or "............"
    time = format_print_time_phrase(meta.get("opened_time") or report.get("accident_time") or "")
    bed = str(data.get("bed_or_file") or "").strip()
    bed_text = f" رقم السرير أو الملف الطبي {bed}." if bed else ""
    text = (
        f"إنه في يوم {date} الساعة {time}، انتقلتُ أنا {rank} / {name} بصفتي {job} "
        f"إلى {data.get('hospital_name')} — {data.get('hospital_ward')} لسماع أقوال {title}، "
        f"وذلك انتقالاً ميدانياً لاستكمال إجراءات الاستدلال. وبعد معاينة المصاب والتأكد من قدرته "
        f"الصحية على الإدلاء بأقواله،{bed_text} أفتح هذا المحضر وأثبت ما يلي:"
    )
    return prose_piece(text)


def officer_opening(case: dict[str, Any], settings: dict[str, Any], title: str) -> str:
    meta = case.get("meta") or {}
    job, rank, name = _file_open_officer(case, settings)
    date = meta.get("opened_date") or (case.get("report") or {}).get("accident_date") or "............... "
    time = format_print_time_phrase(meta.get("opened_time") or (case.get("report") or {}).get("accident_time") or "")
    place = meta.get("place") or settings.get("department_name") or "قسم المرور"
    mandate = meta.get("mandate") or "مباشرة حادث مروري واستكمال إجراءات الاستدلال"
    if name in {"", "................"}:
        name = ""
    identity = f"{rank} / {name}".strip(" /") if (rank or name) else "ضابط الخفر"
    time_bit = f" الساعة {time}" if time else ""
    text = (
        f"إنه في يوم {date}{time_bit} في موقع {place}، أنا {identity} "
        f"بصفتي {job}، وبناءً على {mandate}، أفتح هذا المحضر الخاص بـ{title}، وأثبت ما يلي:"
    )
    return prose_piece(text)


def _css() -> str:
    return """
    @page a4 { size: A4 portrait; margin: 0; }
    @page a3 { size: A3 landscape; margin: 0; }
    * { box-sizing: border-box; }
    :root { --line-h: 10.2mm; }
    html, body {
        margin: 0; padding: 0; background: #d9d9d9; color: #111;
        font-family: 'Noto Naskh Arabic', 'Traditional Arabic', 'Simplified Arabic', serif !important;
        direction: rtl;
    }
    .toolbar {
        position: sticky; top: 0; z-index: 20;
        background: #111; color: #fff; padding: 10px 16px;
        display: flex; gap: 12px; align-items: center; justify-content: space-between;
        font-family: Arial, Tahoma, sans-serif; direction: rtl;
    }
    .toolbar button {
        background: #0b5d1e; color: #fff; border: 0; padding: 8px 16px;
        font-size: 15px; cursor: pointer; font-weight: 700;
    }
    .sheet-a4 { page: a4; width: 210mm; height: 297mm; margin: 8px auto; background: #fff;
        position: relative; overflow: hidden; box-sizing: border-box; page-break-after: always; }
    .sheet-a3 { page: a3; width: 420mm; height: 297mm; margin: 8px auto; background: #fff;
        position: relative; overflow: hidden; box-sizing: border-box; page-break-after: always; direction: ltr; }
    .sheet-a3 .slot { position: absolute; top: 0; width: 210mm; height: 297mm; overflow: hidden; box-sizing: border-box; }
    .sheet-a3 .slot.left { left: 0; }
    .sheet-a3 .slot.right { left: 210mm; }
    .face { width: 210mm; height: 297mm; position: relative; background: #FFFFFF; color: #000000; overflow: hidden; box-sizing: border-box; }
    .face, .face * {
        font-family: 'Noto Naskh Arabic', 'Traditional Arabic', 'Simplified Arabic', serif !important;
    }
    .cover {
        padding-top: 10mm; padding-right: 18mm; padding-bottom: 8mm; padding-left: 12mm;
        direction: rtl;
    }
    .cover-head { text-align: center; font-weight: 700; line-height: 1.35; font-size: 16.5pt; }
    .cover-dept {
        margin-top: 4mm; text-align: right; font-size: 13.5pt; font-weight: 700; line-height: 1.7;
        padding-right: 1mm; overflow: visible; white-space: normal;
    }
    .logo-wrap { text-align: center; margin: 3mm 0 2mm; }
    .logo-wrap img.ps-emblem {
        height: 120px; width: auto; max-width: 46mm; object-fit: contain;
        display: inline-block; vertical-align: middle;
    }
    .logo-wrap img.ps-emblem.grayscale { filter: grayscale(100%) contrast(1.05); }
    .cover-title {
        text-align: center; font-size: 20pt; font-weight: 800; margin: 2mm 0 0;
    }
    .face .cover-title {
        font-family: "Noto Kufi Arabic", "Noto Naskh Arabic", sans-serif !important;
    }
    .cover-sub { text-align: center; font-size: 12.5pt; font-weight: 700; margin: 1mm 0 3mm; }
    .sec-labels {
        display: flex; flex-direction: row; direction: rtl;
        justify-content: center; gap: 0; margin-top: 2mm;
    }
    .sec-group { text-align: center; }
    .sec-group .lbl { font-size: 8.5pt; font-weight: 700; min-height: 8mm; display: flex; align-items: flex-end; justify-content: center; }
    .boxes, .case-boxes {
        display: flex !important;
        flex-direction: row !important;
        direction: ltr !important;
        unicode-bidi: isolate;
        justify-content: center;
    }
    .digit-table {
        border-collapse: collapse !important;
        direction: ltr !important;
        margin: 0 auto;
    }
    .digit-table td {
        border: 1.4px solid #000000 !important;
        width: 8.5mm;
        height: 9.5mm;
        text-align: center;
        vertical-align: middle;
        font-weight: 800;
        font-size: 12pt;
        background: #fff;
        color: #111;
        padding: 0;
    }
    .box {
        width: 8.5mm; height: 9.5mm; border: 1.4px solid #000000 !important;
        display: flex; align-items: center; justify-content: center;
        font-size: 12pt; font-weight: 800; background: #fff; color: #111;
    }
    .box.sep { width: 6.2mm; font-size: 13pt; border: none !important; }
    .assign { width: 100%; border-collapse: collapse; margin-top: 5mm; font-size: 11pt; }
    .assign th, .assign td { border: 1.2px solid #111; height: 11mm; text-align: center; padding: 1mm; color: #111; background: #fff; }
    .assign th { font-weight: 800; background: #f3f3f3; }
    .case-no-title { text-align: center; font-weight: 800; font-size: 13.5pt; margin-top: 6mm; }
    .case-boxes { justify-content: center; margin-top: 2mm; }
    .case-boxes .digit-table { margin: 0 auto; }
    .instructions {
        padding: 11mm 13mm; font-size: 12.4pt; line-height: 1.62;
        font-family: 'Noto Naskh Arabic', 'Traditional Arabic', 'Simplified Arabic', serif !important;
    }
    .instructions h1 { text-align: center; font-size: 20pt; font-weight: 700; margin: 0 0 3.5mm; }
    .instructions h2 { font-size: 14.2pt; font-weight: 700; margin: 3mm 0 1.4mm; }
    .instructions p { margin: 0 0 2mm; text-align: justify; }
    .instructions ol { margin: 1mm 6mm 0 0; padding: 0 6mm 0 0; }
    .instructions li { margin: 0 0 1.2mm; text-align: justify; }
    .lined-page, .face.inner-face {
        height: 297mm; padding: 10mm 13mm 8mm 13mm; box-sizing: border-box;
        display: flex; flex-direction: column;
    }
    .lined-frame {
        flex: 1 1 auto; width: 100%; border: 1.5px solid #000000;
        display: grid; grid-template-rows: repeat(24, minmax(0, 1fr));
        background-image: none !important; padding: 0; box-sizing: border-box; overflow: hidden;
    }
    .sheet-row {
        min-height: 0; border-bottom: 1.1px dotted #334155;
        display: flex; align-items: center; box-sizing: border-box;
        padding: 0 2.2mm; overflow: visible;
    }
    .sheet-row-last { border-bottom: none; }
    .sheet-line {
        width: 100%; white-space: nowrap; display: flex; align-items: center;
        direction: rtl; text-align: justify; text-align-last: justify;
        font-size: 12pt; line-height: 1.15; color: #000000;
        font-family: 'Noto Naskh Arabic', 'Traditional Arabic', 'Simplified Arabic', serif !important;
    }
    .sheet-line.sheet-line-last, .sheet-line.sheet-line-start { text-align: right; text-align-last: right; justify-content: flex-start; }
    .sheet-line.sheet-line-title { justify-content: center; text-align: center; font-weight: 700; }
    .sheet-line.sheet-line-sign {
        justify-content: stretch; text-align: right; text-align-last: right;
    }
    .sheet-line.sheet-line-duty { justify-content: flex-end; text-align: left; text-align-last: left; }
    .sheet-line.sheet-line-duty-right {
        direction: rtl; justify-content: flex-start !important; text-align: right !important;
        text-align-last: right !important; margin-inline-start: 0 !important; margin-inline-end: auto !important;
    }
    .sheet-sign-grid {
        width: 100%; display: grid; grid-template-columns: 1fr 1fr 1fr;
        direction: rtl; align-items: center;
    }
    .sheet-sign-grid .sheet-sign-cell {
        white-space: nowrap; text-align: right; text-align-last: right;
    }
    .sheet-sign-grid .sheet-sign-cell.center { text-align: center; text-align-last: center; }
    .sheet-sign-grid .sheet-sign-cell.left { text-align: left; text-align-last: left; }
    .lined-page-body {
        display: none !important;
    }
    .page-num-bar {
        flex: 0 0 6mm; margin-top: 1.5mm; position: relative;
    }
    .lined-title {
        display: block;
        width: 100%;
        height: var(--line-h) !important;
        line-height: var(--line-h) !important;
        margin: 0 !important;
        padding: 0 !important;
        text-align: center;
        font-family: 'Noto Naskh Arabic', 'Traditional Arabic', 'Simplified Arabic', serif !important;
        font-weight: 700;
        font-size: 1.2em;
        color: #000000;
        -webkit-text-stroke: 0.35px #000000;
    }
    .section-heading-line {
        display: block !important;
        font-family: 'Noto Naskh Arabic', 'Traditional Arabic', 'Simplified Arabic', serif !important;
        font-size: 1.2em !important;
        font-weight: 700 !important;
        color: #000000 !important;
        -webkit-text-stroke: 0.35px #000000;
        line-height: var(--line-h) !important;
        height: var(--line-h) !important;
        margin: 0 !important;
        padding: 0 !important;
        text-align: right !important;
    }
    .section-heading-line span {
        text-decoration: underline;
        text-underline-offset: 3px;
        text-decoration-thickness: 1.6px;
        padding: 0 !important;
    }
    .opinion-line .section-heading-line {
        display: inline !important;
        height: auto !important;
        line-height: var(--line-h) !important;
    }
    .opinion-line {
        display: block !important;
        width: 100% !important;
        margin: 0 !important;
        padding: 0 !important;
        direction: rtl !important;
        text-align: justify !important;
        text-align-last: right !important;
        line-height: var(--line-h) !important;
        font-size: 12pt;
        color: #000000 !important;
        word-break: normal !important;
        overflow-wrap: break-word !important;
        white-space: normal !important;
    }
    .continuous-prose {
        display: block !important;
        width: 100% !important;
        max-width: 100% !important;
        margin: 0 !important;
        padding: 0 !important;
        direction: rtl !important;
        text-align: justify !important;
        text-justify: inter-word !important;
        text-align-last: right !important;
        height: auto !important;
        line-height: var(--line-h) !important;
        margin: 0 !important;
        padding: 0 !important;
        font-size: 12pt;
        color: #000000 !important;
        word-break: normal !important;
        overflow-wrap: break-word !important;
        white-space: normal !important;
    }
    .section-head, .closing-line {
        display: block !important;
        width: 100% !important;
        height: var(--line-h);
        line-height: var(--line-h) !important;
        margin: 0 !important;
        padding: 0 !important;
        direction: rtl !important;
        text-align: right !important;
        color: #000000 !important;
        font-weight: 800;
        white-space: nowrap !important;
    }
    .closing-line { font-weight: 700; }
    .duty-sign, .officer-sign, .sign-grid, .sign-col, .sign-stack,
    .party-sign, .receipt-sign, .receipt-sign-right, .receipt-sign-left,
    .auth-wrap, .fingerprint-box, .thumb-box, .pen-space,
    .auth-table, .auth-table th, .auth-table td, .sign-row, .sign-cell {
        border: none !important;
        background: transparent !important;
        box-shadow: none !important;
        padding: 0 !important;
        outline: none !important;
    }
    .duty-sign, .officer-sign {
        position: static;
        width: fit-content;
        max-width: 100%;
        margin: 0 !important;
        margin-inline-start: auto !important;
        margin-inline-end: 0 !important;
        text-align: right;
        direction: rtl;
        line-height: var(--line-h) !important;
    }
    .duty-sign.duty-sign-right {
        direction: rtl;
        justify-content: flex-start !important;
        text-align: right !important;
        margin-inline-start: 0 !important;
        margin-inline-end: auto !important;
    }
    .duty-sign-line, .sign-line, .officer-left {
        display: block;
        min-height: var(--line-h);
        height: auto;
        line-height: var(--line-h) !important;
        margin: 0 !important;
        padding: 0 !important;
        border: none !important;
        background: transparent !important;
        font-weight: 700;
        font-size: 0.92em;
        color: #000000;
        white-space: normal;
        overflow-wrap: break-word;
    }
    .lined-page-body[data-flow="inspection"] .continuous-prose,
    .lined-page-body[data-flow="inspection"] .closing-line {
        font-size: 12pt;
        line-height: var(--line-h) !important;
    }
    .lined-page-body[data-flow="inspection"] .section-head,
    .lined-page-body[data-flow="inspection"] .section-heading-line,
    .lined-page-body[data-flow="inspection"] .lined-title {
        font-size: 1.15em;
        font-weight: 700;
        line-height: var(--line-h) !important;
    }
    .page-foot { display: none; }
    .decl-card { break-inside: avoid; page-break-inside: avoid; background: transparent; border: none; }
    .sign-grid, .body-witness-sign {
        display: grid;
        grid-template-columns: 1fr 1fr 1fr;
        direction: rtl;
        width: 100%;
        margin: 0 !important;
        margin-top: 0 !important;
        line-height: var(--line-h) !important;
        border: none !important;
        background: transparent !important;
        box-shadow: none !important;
        padding: 0 !important;
    }
    .sign-col { margin: 0 !important; }
    .sign-col.right { text-align: right; }
    .sign-col.center { text-align: center; }
    .sign-col.left { text-align: left; }
    .sign-col.left .sign-stack { display: inline-block; text-align: right; direction: rtl; }
    .party-sign {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        width: 100%;
        margin: 0 !important;
        margin-top: 0 !important;
        padding: 0 !important;
        direction: rtl;
        overflow: visible;
        height: auto;
        max-height: none;
    }
    .party-sign-right, .party-sign-left {
        margin: 0 !important;
        padding: 0 !important;
        border: none !important;
        background: transparent !important;
    }
    .party-sign-right { text-align: right; position: relative; }
    .party-sign-left { text-align: right; margin-inline-start: auto !important; }
    .party-touch { position: relative; }
    .party-touch img, .party-sign .sign-live {
        position: absolute; inset-inline-start: 18mm; top: 0;
        height: calc(var(--line-h) * 1.6); width: auto; max-width: 42mm;
        object-fit: contain; background: transparent !important; border: none !important;
        box-shadow: none !important; padding: 0 !important; opacity: 0.92;
    }
    .officer-left { text-align: left; direction: rtl; }
    .body-witness-sign .sign-col { text-align: right; }
    .body-witness-sign .sign-col.left { text-align: left; }
    .body-witness-sign .sign-col.left .sign-stack { display: inline-block; text-align: right; direction: rtl; }
    .receipt-sign {
        display: flex; direction: rtl; justify-content: space-between; align-items: flex-start;
        width: 100%; margin: 0 !important; margin-top: 0 !important;
        border: none !important; background: transparent !important; box-shadow: none !important; padding: 0 !important;
    }
    .receipt-sign-right, .receipt-sign-left { margin: 0 !important; padding: 0 !important; border: none !important; background: transparent !important; }
    .receipt-sign-right { text-align: right; }
    .receipt-sign-left { text-align: right; margin-inline-start: auto !important; }
    .receipt-touch { position: relative; }
    .receipt-touch img, .receipt-sign .sign-live {
        position: absolute; inset-inline-start: 18mm; top: 0;
        height: var(--line-h); width: auto; max-width: 34mm;
        object-fit: contain; background: transparent !important; border: none !important;
        box-shadow: none !important; padding: 0 !important;
    }
    .lined-title, .continuous-prose, .sign-line, .duty-sign-line, .receipt-sign {
        color: #000000 !important;
    }
    .page-num { position: absolute; bottom: 0; font-size: 13pt; font-weight: 800; }
    .page-num.odd { left: 0; }
    .page-num.even { right: 0; }
    .sketch-page {
        height: 297mm; padding: 10mm 13mm 8mm 13mm; box-sizing: border-box;
        display: flex; flex-direction: column;
    }
    .sketch-frame {
        flex: 1 1 auto; border: 1.5px solid #000000; padding: 3mm 3.5mm;
        display: flex; flex-direction: column; box-sizing: border-box; overflow: hidden; min-height: 0;
    }
    .sketch-meta {
        display: grid; grid-template-columns: 1fr 1fr; gap: 1.2mm 4mm; align-items: center;
        border: none; padding: 0 0 1.5mm 0; margin: 0 0 1.5mm 0;
        font-size: 10pt; font-weight: 700; white-space: normal;
    }
    .sketch-meta .coord-pair { direction: ltr; unicode-bidi: isolate; display: inline-block; }
    .sketch-box {
        flex: 1 1 auto; border: none; background: #fff;
        display: flex; flex-direction: column; align-items: stretch; justify-content: flex-start;
        gap: 2mm; overflow: hidden; min-height: 0;
    }
    .sketch-box .sketch-drawing, .sketch-box .aerial-drawing {
        flex: 1 1 0; min-height: 0; display: flex; align-items: center; justify-content: center; overflow: hidden;
    }
    .sketch-box.with-aerial .sketch-drawing { flex: 1.15 1 0; }
    .sketch-box.with-aerial .aerial-drawing { flex: 0.95 1 0; }
    .sketch-box.aerial-beside { flex-direction: row; align-items: stretch; }
    .sketch-box.aerial-beside .sketch-drawing, .sketch-box.aerial-beside .aerial-drawing { flex: 1 1 0; }
    .sketch-box img, .sketch-box svg {
        display: block; width: 100%; height: 100%; max-width: 100%; max-height: 100%; object-fit: contain;
    }
    .sketch-box svg { width: 100% !important; height: 100% !important; }
    .sketch-missing {
        font-size: 11pt; font-weight: 700; text-align: center; padding: 4mm;
    }
    .sketch-legend {
        margin-top: 1.5mm; border: none; padding-top: 1mm;
        font-size: 9pt; line-height: 1.35;
    }
    .blank-face { background: #fff; }
    .back-cover { display: flex; flex-direction: column; align-items: center; }
    .back-cover .mid {
        position: absolute; top: 50%; left: 0; right: 0; transform: translateY(-50%);
        text-align: center; font-size: 22pt; font-weight: 800;
    }
    .back-cover .item-no {
        position: absolute; top: 66.6%; left: 0; right: 0;
        text-align: center; font-size: 16pt; font-weight: 800;
    }
    @media screen {
        html, body { overflow-x: hidden; }
    }
    @media print {
        html, body { background: #fff; zoom: 1 !important; }
        .toolbar { display: none !important; }
        .sheet-a4, .sheet-a3 { margin: 0; }
        .sheet-a4 { page: a4; }
        .sheet-a3 { page: a3; }
    }
    """


def _logo_html(settings: dict[str, Any]) -> str:
    data_uri = resolve_print_logo_data_uri(settings)
    if not data_uri.startswith("data:image"):
        return ""
    grayscale = True
    css_class = "ps-emblem grayscale" if grayscale else "ps-emblem"
    return f'<img class="{css_class}" src="{esc(data_uri)}" alt="شعار الأمن العام">'


def _digit_table(cells: list[str]) -> str:
    body = "".join(f"<td>{esc(cell)}</td>" for cell in cells)
    return f'<table class="digit-table" dir="ltr"><tr>{body}</tr></table>'


def _security_boxes(cover: dict[str, Any]) -> str:
    groups = [
        ("رقم القيد في سجل البلاغات", _pad_boxes(cover.get("security_registry"), 6, fill_zeros=True), False),
        ("", ["-"], True),
        ("رمز الجهة", _pad_boxes(cover.get("agency_code"), 4, fill_zeros=True), False),
        ("", ["-"], True),
        ("اليوم", _pad_boxes(cover.get("security_day"), 2, fill_zeros=True), False),
        ("", ["-"], True),
        ("الشهر", _pad_boxes(cover.get("security_month"), 2, fill_zeros=True), False),
        ("", ["-"], True),
        ("السنة", _pad_boxes(cover.get("security_year"), 2, fill_zeros=True), False),
    ]
    html_parts = ['<div class="sec-labels">']
    for label, cells, is_sep in groups:
        html_parts.append('<div class="sec-group">')
        html_parts.append(f'<div class="lbl">{esc(label)}</div>')
        if is_sep:
            html_parts.append('<div class="boxes"><div class="box sep">-</div></div>')
        else:
            html_parts.append(_digit_table(cells))
        html_parts.append("</div>")
    html_parts.append("</div>")
    return "".join(html_parts)


def face_front_cover(case: dict[str, Any], settings: dict[str, Any]) -> str:
    cover = case.get("cover") or {}
    region = " / ".join(
        [
            str(settings.get("region_police_1") or "..............."),
            str(settings.get("region_police_2") or "..............."),
            str(settings.get("region_police_3") or "..............."),
        ]
    )
    admin = str(settings.get("admin_line") or "للمرور / مرور منطقة جازان / قسم مرور العارضة")
    rows = list(cover.get("assignments") or [])
    while len(rows) < 5:
        rows.append({})
    body_rows = []
    for i, row in enumerate(rows[:5], start=1):
        body_rows.append(
            "<tr>"
            f"<td>{to_arabic_digits(i)}</td>"
            f"<td>{esc(_assignment_rank_name(row, i, settings, case))}</td>"
            f"<td>{esc(row.get('assign_date'))}</td>"
            f"<td>{esc(row.get('assign_sign'))}</td>"
            f"<td>{esc(row.get('complete_date'))}</td>"
            f"<td>{esc(row.get('complete_sign'))}</td>"
            "</tr>"
        )
    accident_cells = _pad_boxes(cover.get("accident_number") or cover.get("criminal_case_number"), 18, align="left")
    accident_html = _digit_table(accident_cells)
    return f"""
    <div class="face cover">
      <div class="cover-head">
        المملكة العربية السعودية<br>وزارة الداخلية<br>الأمن العام
      </div>
      <div class="cover-dept">
        شرطة منطقة : {esc(region)}<br>
        الإدارة العامة : {esc(admin)}
      </div>
      <div class="logo-wrap">{_logo_html(settings)}</div>
      <div class="cover-title">ملف إستكمال محاضر إجراءات الاستدلال</div>
      <div class="cover-sub">( أو إستكمال محاضر اجراءات التحقيق في حال الاختصاص )</div>
      <div style="text-align:center;font-weight:800;font-size:13.5pt;margin-bottom:1mm;">رقم الحالة الأمنية</div>
      {_security_boxes(cover)}
      <table class="assign">
        <thead>
          <tr>
            <th>تسلسل</th>
            <th>رتبة واسم المكلف بالإجراء</th>
            <th>تاريخ التكليف</th>
            <th>التوقيع</th>
            <th>تاريخ الإنجاز</th>
            <th>التوقيع</th>
          </tr>
        </thead>
        <tbody>
          {''.join(body_rows)}
        </tbody>
      </table>
      <div class="case-no-title">( رقم القضية الجنائية / رقم الحادث المروري )</div>
      <div class="case-boxes">{accident_html}</div>
    </div>
    """


def face_instructions() -> str:
    items = "".join(f"<li>{esc(item)}</li>" for item in INSTRUCTION_ITEMS)
    return f"""
    <div class="face instructions">
      <h1>تعليمات</h1>
      <p>يستخدم هذا الملف لاستكمال محاضر إجراءات الاستدلال في الحوادث المرورية، ويحفظ فيه كل إجراء يتم اتخاذه بحسب تسلسله الزمني، مع ترقيم صفحات المتن تسلسلياً متصلاً وإثبات اسم مُعد الإجراء وتوقيعه في ختام كل محضر.</p>
      <h2>في القضايا الجنائية</h2>
      <p>إذا تبين أن الواقعة تخرج عن وصف الحادث المروري غير العمدي، أو قامت شبهة جنائية، تستكمل إجراءات التحقيق وفق الاختصاص النظامي، ويحال الملف إلى الجهة المختصة مع فهرسة الأوراق والمرفقات، دون إخلال بما تم ضبطه من معاينة وأقوال وآثار.</p>
      <h2>في الحوادث المرورية</h2>
      <p>تباشر الإدارة المختصة إجراءات الاستدلال فور وقوع الحادث وفق النموذج المعتمد، ويثبت في هذا الملف البلاغ والمعاينة والرسم الكروكي وبيانات الأطراف والمركبات وأقوال ذوي الشأن والإجراءات الملحقة والتقرير الفني وتحديد المسؤولية ونسبتها، ثم يقفل الملف بعد اكتمال إجراءاته.</p>
      <h2>البنود الإجرائية</h2>
      <ol>{items}</ol>
    </div>
    """


def face_blank() -> str:
    return '<div class="face blank-face"></div>'


def face_back_cover() -> str:
    return """
    <div class="face back-cover">
      <div class="mid">مطابع الأمن العام</div>
      <div class="item-no">رقم الصنف ٧٦٣٠٧٠٠٠٠١٢٢٩</div>
    </div>
    """


def _signer_identity(rank: Any, name: Any) -> str:
    rank_text = str(rank or "").strip()
    name_text = str(name or "").strip()
    if rank_text and name_text:
        return f"{rank_text} / {name_text}"
    if name_text:
        return f"الاسم / {name_text}"
    if rank_text:
        return f"{rank_text} /"
    return "الاسم /"


def _plain_sign_stack(job: str, rank: Any, name: Any) -> str:
    return (
        "<div class='sign-stack'>"
        f"<div class='sign-line'>{esc(job)}</div>"
        f"<div class='sign-line'>{esc(_signer_identity(rank, name))}</div>"
        "<div class='sign-line'>التوقيع /</div>"
        "</div>"
    )


def _duty_job_title(settings: dict[str, Any], job: Any = "") -> str:
    title = str(job or settings.get("investigator_job") or "ضابط الخفر").strip() or "ضابط الخفر"
    station = _traffic_station_phrase(settings)
    if station and station not in title:
        return f"{title} {station}".strip()
    return title


def _signer_cells(settings: dict[str, Any], closing: dict[str, Any] | None = None, case: dict[str, Any] | None = None) -> str:
    return _opinion_sign_html(settings, case, force_page4=True)


def _sheet_rows_html() -> str:
    rows = []
    for index in range(1, 25):
        last = " sheet-row-last" if index == 24 else ""
        rows.append(f'<div class="sheet-row{last}" data-row="{index}"></div>')
    return "".join(rows)


def face_lined_shell(
    page_no: int,
    flow_id: str,
    role: str,
    inner: str = "",
    signatures_html: str = "",
    marker: str = "",
) -> str:
    num_class = "odd" if page_no % 2 else "even"
    return f"""
    <div class="face lined-page inner-face">
      <div class="lined-frame">
        {_sheet_rows_html()}
      </div>
      <div class="lined-page-body" data-flow="{esc(flow_id)}" data-flow-role="{esc(role)}" data-flow-order="{page_no}">
        {inner}
        {signatures_html}
      </div>
      {marker}
      <div class="page-num-bar"><div class="page-num {num_class}">{to_arabic_digits(page_no)}</div></div>
    </div>
    """


def face_prose(page_no: int, flow_id: str, title: str, prose: str, role: str = "source", signatures_html: str = "") -> str:
    title_html = f'<div class="lined-title">{esc(title)}</div>' if title and role == "source" else ""
    prose_html = f'<div class="continuous-prose">{esc(prose)}</div>' if prose and role == "source" else ""
    return face_lined_shell(page_no, flow_id, role, title_html + prose_html, signatures_html)


def face_blank_lined(page_no: int) -> str:
    return face_lined_shell(page_no, f"blank-{page_no}", "source")


def _security_number(cover: dict[str, Any]) -> str:
    return "-".join(
        [
            str(cover.get("security_registry") or "......"),
            str(cover.get("agency_code") or "...."),
            str(cover.get("security_day") or ".."),
            str(cover.get("security_month") or ".."),
            str(cover.get("security_year") or ".."),
        ]
    )


def _plain_identity(value: Any) -> str:
    text = str(value or "").strip()
    if not text or all(char in ".…-‐–—" for char in text):
        return ""
    return text


def _traffic_station_phrase(settings: dict[str, Any]) -> str:
    raw = str(settings.get("department_name") or "").strip()
    if not raw:
        admin = str(settings.get("admin_line") or "").strip()
        raw = admin.split("/")[-1].strip() if admin else ""
    raw = re.split(r"\s*[-–—]\s*", raw, maxsplit=1)[0].strip()
    place = raw
    for prefix in (
        "قسم مرور محافظة",
        "شعبة مرور محافظة",
        "إدارة مرور محافظة",
        "مرور محافظة",
        "قسم مرور",
        "شعبة مرور",
        "إدارة مرور",
    ):
        if place.startswith(prefix):
            place = place[len(prefix):].strip()
            break
    place = re.sub(r"^(?:قسم|شعبة|إدارة|محافظة)\s+", "", place).strip()
    if not place:
        place = "العارضة"
    return f"بمرور {place}"


def _first_identity(*values: Any) -> str:
    for value in values:
        text = _plain_identity(value)
        if text:
            return text
    return ""


def _load_dept_staff() -> dict[str, Any]:
    path = Path(__file__).resolve().parent / ".bayyinah_dept_staff.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def _with_saved_signers(settings: dict[str, Any] | None) -> dict[str, Any]:
    merged = dict(settings or {})
    staff = _load_dept_staff()
    pairs = (
        ("investigator_name", ("investigator_name", "officer_1_name", "officer_name"), "officer_name"),
        ("investigator_rank", ("investigator_rank", "officer_1_rank", "officer_rank"), "officer_rank"),
        ("unit_head_name", ("unit_head_name", "officer_2_name", "supervisor_name"), "supervisor_name"),
        ("unit_head_rank", ("unit_head_rank", "officer_2_rank", "supervisor_rank"), "supervisor_rank"),
        ("director_name", ("director_name", "manager_name"), "director_name"),
        ("director_rank", ("director_rank", "manager_rank"), "director_rank"),
    )
    for dest, keys, staff_key in pairs:
        if _plain_identity(merged.get(dest)):
            continue
        value = _first_identity(*(merged.get(key) for key in keys), staff.get(staff_key))
        if value:
            merged[dest] = value
    return merged


def _file_open_officer(case: dict[str, Any], settings: dict[str, Any]) -> tuple[str, str, str]:
    meta = case.get("meta") or {}
    settings = _with_saved_signers(settings)
    rank = _first_identity(
        meta.get("investigator_rank"),
        settings.get("investigator_rank"),
        settings.get("officer_rank"),
        settings.get("officer_1_rank"),
    )
    name = _first_identity(
        meta.get("investigator_name"),
        settings.get("investigator_name"),
        settings.get("officer_name"),
        settings.get("officer_1_name"),
    )
    job = _first_identity(meta.get("investigator_job"), settings.get("investigator_job")) or "ضابط الخفر"
    return job, rank, name


def _file_open_prose(case: dict[str, Any], settings: dict[str, Any]) -> str:
    report = case.get("report") or {}
    cover = case.get("cover") or {}
    meta = case.get("meta") or {}
    parties = case.get("parties") or []
    job, rank, name = _file_open_officer(case, settings)
    opener = job
    if rank:
        opener = f"{opener} {rank}"
    if name:
        opener = f"{opener} / {name}"
    date = meta.get("opened_date") or report.get("accident_date") or "............"
    time = format_print_time_phrase(meta.get("opened_time") or report.get("accident_time") or "")
    vehicles = [row for row in (case.get("vehicles") or []) if isinstance(row, dict)]
    case_kind = liability_case_kind(parties, vehicles)
    if parties and case_kind == "single":
        driver = next((party for party in parties if isinstance(party, dict) and "سائق" in str(party.get("role") or party.get("المشاركة") or "")), None)
        if driver is None:
            driver = next((party for party in parties if isinstance(party, dict)), {})
        companions = [
            party for party in parties
            if isinstance(party, dict) and any(token in str(party.get("role") or party.get("المشاركة") or "") for token in ("مرافق", "راكب"))
        ]
        vehicle = (real_vehicle_rows(vehicles) or vehicles or [{}])[0]
        veh_label = " ".join(
            bit for bit in (
                str(vehicle.get("vehicle_type") or vehicle.get("نوع المركبة") or "").strip(),
                str(vehicle.get("model") or vehicle.get("الموديل") or "").strip(),
            ) if bit
        ) or "المركبة"
        plate = str(vehicle.get("plate") or vehicle.get("plate_no") or vehicle.get("رقم اللوحة") or "").strip()
        plate_bit = f" لوحة ({plate})" if plate else ""
        driver_name = str((driver or {}).get("name") or (driver or {}).get("الاسم") or "................")
        companion_bits = []
        for companion in companions:
            c_name = str(companion.get("name") or companion.get("الاسم") or "................")
            companion_bits.append(f"المرافق / {c_name}")
        companion_text = (" وبرفقته " + "، و".join(companion_bits)) if companion_bits else ""
        parties_text = (
            f"والحادث لمركبة واحدة ({veh_label}{plate_bit}) بقيادة السائق / {driver_name}{companion_text}"
        )
    elif parties:
        party_bits = [
            f"الطرف ({to_arabic_digits(index)}) {party.get('role') or ''} / {party.get('name') or '................'}"
            for index, party in enumerate(parties, start=1)
        ]
        parties_text = "والأطراف لمباشرة إجراءات الاستدلال هم " + "، ".join(party_bits)
    else:
        parties_text = "ولم تُثبت بيانات الأطراف بعد"
    return join_prose(
        f"إنه في يوم {date} الساعة {time} فُتح ملف الاستدلال من قِبل {opener} وذلك لمباشرة إجراءات الاستدلال في الحادث المروري",
        f"ورقم الحادث المروري {ltr(cover.get('accident_number') or '...............')} ورقم الحالة الأمنية {ltr(_security_number(cover))}",
        (
            f"وموجز البلاغ الأولي أنه ورد البلاغ بتاريخ {ltr(report.get('report_date') or date)} "
            f"الساعة {format_print_time_phrase(report.get('report_time') or time)} ومصدره {report.get('report_source') or 'مباشرة ميدانية'}"
        ),
        (
            f"وموقع الحادث {unique_place(report.get('city'), report.get('road_name'), report.get('location'))} "
            f"وتاريخ الوقوع {ltr(report.get('accident_date') or '')} الساعة {format_print_time_phrase(report.get('accident_time') or '')} "
            f"والتصنيف {report.get('accident_class') or ''}"
        ),
        parties_text,
        f"ووصف البلاغ الأولي {normalize_road_terms(report.get('cause') or report.get('narrative') or (case.get('technical_opinion') or {}).get('causes') or 'وفق بيانات البلاغ المسجلة')}",
        "وحفظاً للواقع تم فتح هذا الملف.",
    )


def _duty_officer_sign_html(case: dict[str, Any], settings: dict[str, Any], align_right: bool = False) -> str:
    job, rank, name = _file_open_officer(case, settings)
    if not name:
        name = _plain_identity(settings.get("investigator_name"))
    if not rank:
        rank = _plain_identity(settings.get("investigator_rank"))
    align = " duty-sign-right" if align_right else ""
    return (
        f'<div class="duty-sign{align}" data-sign-close="1">'
        f'<div class="duty-sign-line">{esc(_duty_job_title(settings, job))}</div>'
        f'<div class="duty-sign-line">{esc(_signer_identity(rank, name))}</div>'
        '<div class="duty-sign-line">التوقيع /</div>'
        "</div>"
    )


def _file_open_inner(case: dict[str, Any], settings: dict[str, Any]) -> str:
    return (
        '<div class="lined-title">محضر فتح ملف الاستدلال</div>'
        f'<div class="continuous-prose">{esc(_file_open_prose(case, settings))}</div>'
        f"{_duty_officer_sign_html(case, settings, align_right=True)}"
    )


def _inspection_section_html(title: str, body: str, force_page4: bool = False) -> str:
    force = ' data-force-page="4"' if force_page4 else ""
    return (
        f'<div class="section-head section-heading-line"{force}><span>{esc(title)}</span></div>'
        f'<div class="continuous-prose"{force}>{esc(body)}</div>'
    )


def _inspection_source_html(case: dict[str, Any], settings: dict[str, Any]) -> str:
    report = case.get("report") or {}
    parties = case.get("parties") or []
    vehicles = [
        row for row in (case.get("vehicles") or [])
        if isinstance(row, dict) and any(
            str(row.get(key) or "").strip()
            for key in ("vehicle_type", "نوع المركبة", "plate", "plate_no", "رقم اللوحة", "serial_no", "الرقم التسلسلي")
        )
    ]
    opinion = case.get("technical_opinion") or {}
    sketch = case.get("sketch") or {}
    party_bits = [
        party_inspection_clause(index, party)
        for index, party in enumerate(parties, start=1)
        if isinstance(party, dict)
    ]
    vehicle_bits = [
        vehicle_inspection_clause(index, vehicle, case)
        for index, vehicle in enumerate(vehicles, start=1)
        if isinstance(vehicle, dict)
    ]
    liability_bits = []
    for item in opinion.get("liability") or []:
        liability_bits.append(
            f"{item.get('party_name') or ''} بنسبة {to_arabic_digits(item.get('percent') or 0)}٪"
        )
    inspection_notes = _clean_inspection_notes(report.get("inspection_notes") or "")
    narrative = dedupe_prose(report.get("narrative") or "")
    if narrative and narrative == inspection_notes:
        narrative = ""
    causes = dedupe_prose(opinion.get("causes") or report.get("cause") or "")
    if causes and not accident_involves_stray_animal(case):
        causes = prose_piece(
            causes.replace(
                "يحظر ترك هذه الحيوانات قرب الطريق بدون حراسة إلا إذا كانت مقيدة بإحكام وبعيدة عن حرم الطريق.",
                "",
            )
        )
    how_occurred = dedupe_prose(opinion.get("how_occurred") or "")
    how_occurred = how_occurred.replace("على طريق / موقع", "على").replace("وفي المقابل / المسار الآخر", "بينما")
    how_occurred = re.sub(r"وبصحبته\s*\(\d+\)\s*من المرافقين[^،.]*", "", how_occurred)
    how_occurred = prose_piece(how_occurred)
    if how_occurred and how_occurred in {causes, inspection_notes, narrative}:
        how_occurred = ""
    if how_occurred and not accident_involves_stray_animal(case):
        how_occurred = how_occurred.replace(
            "يحظر ترك هذه الحيوانات قرب الطريق بدون حراسة إلا إذا كانت مقيدة بإحكام وبعيدة عن حرم الطريق.",
            "",
        ).strip()
    results_text = dedupe_prose(report.get("results_text") or "")
    if results_text and ("الوفيات: 0" in results_text or "الوفيات : 0" in results_text):
        results_text = results_text.replace("الوفيات: 0", "").replace("الوفيات : 0", "")
    place = unique_place(report.get("location"), report.get("road_name"), sketch.get("road_name"))
    road_speed_raw = str(report.get("road_speed") or sketch.get("road_speed") or "").strip()
    road_speed_digits = _digits_only(road_speed_raw)
    speed_unset = (not road_speed_raw) or road_speed_raw in {"0", "0.0", "......", "—"} or road_speed_digits in {"", "0"}
    weather = _join_list(report.get("weather")) or "صحو"
    lighting = _join_list(report.get("lighting")) or "نهار"
    geometry = prose_piece(report.get("scene_geometry") or "") or "طريق قائم المعالم"
    surface = prose_piece(report.get("road_surface") or _join_list(report.get("road_condition")) or "") or "أسفلت جاف سليم المعالم"
    clues = report.get("scene_clues") or []
    if not isinstance(clues, list):
        clues = [clues] if str(clues).strip() else []
    clue_text = "، ".join(prose_piece(item) for item in clues if prose_piece(item))
    impact = prose_piece(sketch.get("impact_point") or "")
    accident_kind = prose_piece(report.get("scenario_id") or report.get("accident_class") or "حادث مروري")
    report_time = format_print_time(report.get("report_time") or report.get("accident_time") or "")
    report_date = prose_piece(report.get("report_date") or report.get("accident_date") or "")
    meta = case.get("meta") or {}
    _job, rank, officer_name = _file_open_officer(case, settings)
    officer_identity = f"{rank} / {officer_name}".strip(" /") if (rank or officer_name) else "المناوب"
    source = prose_piece(report.get("report_source") or "مباشرة ميدانية")
    report_body = (
        f"جرى إبلاغي أنا ضابط الخفر {officer_identity} عن طريق {source} بوجود حادث مروري عبارة عن {accident_kind} "
        f"على {place or 'موقع الحادث'} في تمام الساعة {ltr(report_time) if report_time else '........'} "
        f"من يوم {ltr(report_date) if report_date else '............'}، "
        f"وعلى الفور تم التعامل مع البلاغ وتمرير التوجيه الميداني والانتقال المباشر للموقع."
    )
    try:
        response_minutes = int(report.get("response_minutes") or 10)
    except (TypeError, ValueError):
        response_minutes = 10
    if response_minutes < 0:
        response_minutes = 10
    vehicles_arrival = prose_piece(report.get("vehicles_arrival") or "") or "مستقرة في موضعها النهائي داخل نهر الطريق"
    from investigation_engine import sync_death_count, sync_injury_count

    def _report_count(key: str, fallback) -> int:
        raw = report.get(key)
        if raw in (None, ""):
            return int(fallback or 0)
        try:
            return max(0, int(raw))
        except (TypeError, ValueError):
            return int(fallback or 0)

    injuries_n = _report_count("injuries_count", sync_injury_count(parties, report.get("injuries_count") or 0))
    deaths_n = _report_count("deaths_count", sync_death_count(parties, report.get("deaths_count") or 0))
    casualty_arrival = prose_piece(report.get("casualty_arrival") or "")
    no_injury_default = "لا توجد إصابات بشرية والأطراف متواجدون بالموقع بحالة سليمة"
    if (not casualty_arrival) or (casualty_arrival == no_injury_default and (deaths_n or injuries_n)):
        if deaths_n and injuries_n:
            casualty_arrival = "وجود حالة وفاة ومصابين جرى التعامل معهم وإسعاف المصابين للمستشفى"
        elif deaths_n:
            casualty_arrival = "وجود حالة وفاة في الموقع جرى التحفظ عليها واستكمال إجراءات النقل الرسمي للمستشفى"
        elif injuries_n:
            casualty_arrival = "وجود مصابين جرى إسعافهم ونقلهم للمستشفى لتلقي العلاج"
        else:
            casualty_arrival = no_injury_default
    hospital_name = prose_piece(report.get("hospital_name") or "")
    if hospital_name and hospital_name not in casualty_arrival:
        casualty_arrival = f"{casualty_arrival} إلى {hospital_name}"
    dispatch_body = (
        f"وبعد تلقي البلاغ جرى الانتقال الفوري لموقع الحادث واستغرق الوقت للوصول حوالي ({to_arabic_digits(response_minutes)}) دقائق، "
        f"وعند الوصول للموقع وُجد الحادث عبارة عن ({accident_kind}) وكانت {'المركبة' if len(vehicles) <= 1 else 'المركبات'} ({vehicles_arrival})، "
        f"كما تبيّن ({casualty_arrival})، "
        f"وعلى الفور جرى تأمين مسرح الحادث بوسائل السلامة التحذيرية وتنظيم حركة السير للمحافظة على معالم الموقع والآثار المادية."
    )
    if inspection_notes and causes and re.sub(r"\s+", "", inspection_notes) == re.sub(r"\s+", "", causes):
        inspection_notes = ""
    if how_occurred and causes and re.sub(r"\s+", "", how_occurred) == re.sub(r"\s+", "", causes):
        how_occurred = ""
    notes_blob = inspection_notes or _clean_inspection_notes(how_occurred or narrative)
    if notes_blob and causes and re.sub(r"\s+", "", notes_blob) == re.sub(r"\s+", "", causes):
        notes_blob = ""
    if not notes_blob:
        visibility = f"مستوى الإضاءة {lighting}" if lighting else "مستوى الإضاءة واضح"
        clue_bit = (
            f"ومن القرائن والآثار المادية المرصودة في مسرح الحادث: {clue_text}"
            if clue_text
            else "وجرى تتبع آثار الفرملة والاحتكاك وتناثر الأجزاء وتسرب السوائل في مسرح الحادث"
        )
        party_text = "، ".join(bit for bit in party_bits if bit) or "الأطراف المسجلة في الملف"
        vehicle_text = "، ".join(bit for bit in vehicle_bits if bit) or ("المركبة محل الحادث" if len(vehicles) <= 1 else "المركبات المشتركة في الحادث")
        how_bit = how_occurred or narrative or (
            "ومن واقع المعاينة الميدانية وتتبع مسارات المركبات والقرائن المادية اتضحت كيفية وقوع الحادث"
        )
        notes_blob = join_prose(
            (
                f"بمعاينة مسرح الحادث على {place or 'موقع الحادث'} تبيّن أن {visibility}، "
                f"وأن طبيعة وهندسة الموقع {geometry}، وأن حالة سطح الطريق {surface}"
            ),
            f"والأطراف هم {party_text}",
            f"{'والمركبة هي' if len(vehicles) <= 1 else 'والمركبات هي'} {vehicle_text}",
            clue_bit,
            (
                f"وحُدد مركز نقطة الالتقاء"
                f"{(' عند ' + impact) if impact else ''} "
                "استناداً إلى القرائن المادية المرصودة"
            ),
            how_bit,
            (
                "وقد استقرت المركبة في موضعها النهائي الموقّع بالأبعاد والاتجاهات في الرسم الكروكي المعتمد بالصفحة رقم (٢)"
                if len(vehicles) <= 1
                else "وقد استقرت المركبات في موضعها النهائي الموقّع بالأبعاد والاتجاهات في الرسم الكروكي المعتمد بالصفحة رقم (٢)"
            ),
        )
    inspection_body = notes_blob
    missing_party_bits = []
    for index, party in enumerate(parties, start=1):
        if not isinstance(party, dict):
            continue
        ident = prose_piece(party.get("id_number") or party.get("national_id") or party.get("الهوية") or "")
        if ident and ident not in inspection_body:
            missing_party_bits.append(party_inspection_clause(index, party))
    missing_vehicle_bits = []
    for index, vehicle in enumerate(vehicles, start=1):
        if not isinstance(vehicle, dict):
            continue
        serial = prose_piece(vehicle.get("serial_no") or vehicle.get("الرقم التسلسلي") or "")
        if serial and serial not in inspection_body:
            missing_vehicle_bits.append(vehicle_inspection_clause(index, vehicle, case))
    if missing_party_bits:
        inspection_body = join_prose(inspection_body, "والأطراف هم " + "، ".join(missing_party_bits))
    if missing_vehicle_bits:
        inspection_body = join_prose(
            inspection_body,
            ("والمركبة هي " if len(vehicles) <= 1 else "والمركبات هي ") + "، ".join(missing_vehicle_bits),
        )
    legal_texts = " ".join(filter_legal_texts_for_cause(opinion.get("legal_texts") or [], case))
    causes_body = join_prose(
        causes or "تُحدد أسباب الحادث وفق المعاينة وأقوال الأطراف.",
        f"والمواد النظامية {legal_texts}" if legal_texts else "",
        "ونسب المسؤولية " + "، ".join(liability_bits) if liability_bits else "",
    )
    results_body = join_prose(
        f"الإصابات {to_arabic_digits(injuries_n)}",
        f"والوفيات {to_arabic_digits(deaths_n)}",
        results_text,
        (
            "والتلفيات المادية وفق معاينة المركبة والموقع"
            if (not results_text and len(vehicles) <= 1)
            else ("والتلفيات المادية وفق معاينة المركبات والموقع" if not results_text else "")
        ),
    )
    speed_body = (
        "سرعة الطريق غير محددة بلوحة إرشادية بالموقع"
        if speed_unset
        else f"سرعة الطريق المحددة في موقع الحادث {ltr(road_speed_raw)} كم/س"
    )
    weather_body = join_prose(
        f"حالة الطقس وقت الحادث والمعاينة {weather}",
    )
    saher_body = saher_section_text(report)
    parts = [
        '<div class="lined-title">محضر البلاغ والانتقال والمعاينة والأسباب والنتائج</div>',
        f'<div class="continuous-prose">{esc(officer_opening(case, settings, "البلاغ والانتقال والمعاينة"))}</div>',
        _inspection_section_html("البلاغ :", report_body),
        _inspection_section_html("الانتقال :", dispatch_body),
        _inspection_section_html("المعاينة :", inspection_body),
        _inspection_section_html("أسباب الحادث :", causes_body),
        _inspection_section_html("نتائج الحادث :", results_body, force_page4=True),
        _inspection_section_html("سرعة الطريق :", speed_body, force_page4=True),
        _inspection_section_html("حالة الطقس :", weather_body, force_page4=True),
        _inspection_section_html("الرصد الآلي :", saher_body, force_page4=True),
        '<div class="closing-line" data-force-page="4">وحفظاً للواقع تم إعداد هذا المحضر وعليه جرى التوقيع ،،،</div>',
        _signer_cells(settings, case.get("closing") or {}, case),
    ]
    return "".join(parts)


def _kroky_road_kind(case: dict[str, Any]) -> str:
    sketch = case.get("sketch") or {}
    report = case.get("report") or {}
    scene = sketch.get("kroky_scene_json") or {}
    if isinstance(scene, str):
        try:
            import json
            scene = json.loads(scene)
        except Exception:
            scene = {}
    road_code = str((scene or {}).get("road") or report.get("scene_geometry") or "")
    blob = " ".join(
        str(part or "")
        for part in (
            road_code,
            report.get("scene_geometry"),
            report.get("accident_class"),
            report.get("cause"),
            sketch.get("road_name"),
            sketch.get("notes"),
        )
    )
    if any(token in blob for token in ("دوار", "roundabout")):
        return "roundabout"
    if any(token in blob for token in ("مزدوج", "جزيرة", "divided")):
        return "divided"
    if any(token in blob for token in ("تقاطع", "فرعي", "رئيسي", "t_junction", "cross")):
        return "junction"
    return "single"


def _kroky_vehicle_svg(index: int, x: float, y: float, angle: float, vehicle: dict[str, Any]) -> str:
    plate = esc(vehicle.get("plate") or vehicle.get("plate_no") or vehicle.get("رقم اللوحة") or "بدون لوحة")
    kind = esc(vehicle.get("vehicle_type") or vehicle.get("نوع المركبة") or f"المركبة {index}")
    number = to_arabic_digits(index)
    card_x = 16 if index == 1 else 584
    card_y = 78 if index == 1 else 468
    card_w = 320
    return (
        f'<g transform="translate({x} {y}) rotate({angle})">'
        '<rect x="-34" y="-16" width="68" height="32" rx="8" fill="#1e3a5f" stroke="#0f172a" stroke-width="1.4"/>'
        '<rect x="-18" y="-12" width="16" height="24" rx="2" fill="#dbeafe"/>'
        '<rect x="8" y="-12" width="14" height="24" rx="2" fill="#bfdbfe"/>'
        '<rect x="-30" y="-20" width="12" height="6" rx="1.5" fill="#111827"/>'
        '<rect x="18" y="-20" width="12" height="6" rx="1.5" fill="#111827"/>'
        '<rect x="-30" y="14" width="12" height="6" rx="1.5" fill="#111827"/>'
        '<rect x="18" y="14" width="12" height="6" rx="1.5" fill="#111827"/>'
        f'<text x="0" y="5" text-anchor="middle" font-size="13" font-weight="700" fill="#ffffff">{number}</text>'
        "</g>"
        f'<polygon points="{x + 46},{y} {x + 34},{y - 6} {x + 34},{y + 6}" fill="#0f172a" transform="rotate({angle} {x} {y})"/>'
        f'<rect x="{card_x}" y="{card_y}" width="{card_w}" height="64" rx="6" fill="#ffffff" stroke="#334155" stroke-width="1.2"/>'
        f'<text x="{card_x + card_w / 2}" y="{card_y + 18}" text-anchor="middle" font-size="12" font-weight="700">المركبة ({number})</text>'
        f'<text x="{card_x + card_w / 2}" y="{card_y + 36}" text-anchor="middle" font-size="11">{kind}</text>'
        f'<text x="{card_x + card_w / 2}" y="{card_y + 52}" text-anchor="middle" font-size="11">اللوحة {plate}</text>'
    )


def _kroky_road_svg(kind: str) -> str:
    asphalt = "#E2E8F0"
    curb = "#64748b"
    if kind == "roundabout":
        return (
            f'<circle cx="460" cy="300" r="168" fill="{asphalt}" stroke="{curb}" stroke-width="8"/>'
            '<circle cx="460" cy="300" r="62" fill="#f8fafc" stroke="#94a3b8" stroke-width="3"/>'
            f'<rect x="430" y="40" width="60" height="120" fill="{asphalt}" stroke="{curb}" stroke-width="4"/>'
            f'<rect x="430" y="440" width="60" height="120" fill="{asphalt}" stroke="{curb}" stroke-width="4"/>'
            f'<rect x="160" y="270" width="140" height="60" fill="{asphalt}" stroke="{curb}" stroke-width="4"/>'
            f'<rect x="620" y="270" width="140" height="60" fill="{asphalt}" stroke="{curb}" stroke-width="4"/>'
            '<circle cx="460" cy="300" r="118" fill="none" stroke="#ffffff" stroke-width="2" stroke-dasharray="14 10"/>'
        )
    if kind == "divided":
        return (
            f'<rect x="70" y="210" width="780" height="180" fill="{asphalt}" stroke="{curb}" stroke-width="6"/>'
            '<rect x="70" y="286" width="780" height="28" fill="#cbd5e1" stroke="#94a3b8" stroke-width="1.5"/>'
            '<line x1="80" y1="248" x2="840" y2="248" stroke="#ffffff" stroke-width="3" stroke-dasharray="22 14"/>'
            '<line x1="80" y1="352" x2="840" y2="352" stroke="#ffffff" stroke-width="3" stroke-dasharray="22 14"/>'
            '<line x1="250" y1="214" x2="250" y2="282" stroke="#ffffff" stroke-width="4"/>'
        )
    if kind == "junction":
        return (
            f'<rect x="70" y="230" width="780" height="150" fill="{asphalt}" stroke="{curb}" stroke-width="6"/>'
            f'<rect x="390" y="70" width="140" height="460" fill="{asphalt}" stroke="{curb}" stroke-width="6"/>'
            '<line x1="80" y1="305" x2="380" y2="305" stroke="#ffffff" stroke-width="3" stroke-dasharray="20 12"/>'
            '<line x1="540" y1="305" x2="840" y2="305" stroke="#ffffff" stroke-width="3" stroke-dasharray="20 12"/>'
            '<line x1="460" y1="80" x2="460" y2="220" stroke="#ffffff" stroke-width="3" stroke-dasharray="18 12"/>'
            '<line x1="392" y1="228" x2="528" y2="228" stroke="#ffffff" stroke-width="5"/>'
            '<text x="460" y="58" text-anchor="middle" font-size="13">طريق فرعي</text>'
            '<text x="150" y="220" text-anchor="middle" font-size="13">طريق رئيسي</text>'
        )
    return (
        f'<rect x="70" y="200" width="780" height="200" fill="{asphalt}" stroke="{curb}" stroke-width="6"/>'
        '<line x1="80" y1="300" x2="840" y2="300" stroke="#ffffff" stroke-width="3" stroke-dasharray="22 14"/>'
        '<line x1="250" y1="204" x2="250" y2="396" stroke="#ffffff" stroke-width="4"/>'
    )


def _print_vehicle_rows(case: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for vehicle in case.get("vehicles") or []:
        if not isinstance(vehicle, dict):
            continue
        blob = " ".join(
            str(vehicle.get(key) or "").strip()
            for key in ("vehicle_type", "نوع المركبة", "plate", "plate_no", "رقم اللوحة", "serial_no", "الرقم التسلسلي")
        )
        if blob.strip():
            rows.append(vehicle)
    return rows


def build_kroky_svg(case: dict[str, Any]) -> str:
    sketch = case.get("sketch") or {}
    report = case.get("report") or {}
    vehicles = _print_vehicle_rows(case)
    road = esc(sketch.get("road_name") or report.get("road_name") or report.get("location") or "موقع الحادث")
    kind = _kroky_road_kind(case)
    first = vehicles[0] if vehicles else {}
    second = vehicles[1] if len(vehicles) > 1 else {}
    impact_x, impact_y = (460, 300) if kind != "single" else (470, 300)
    accident_blob = " ".join(
        str(part or "")
        for part in (report.get("accident_class"), report.get("scenario_id"), report.get("cause"), sketch.get("notes"))
    )
    single_vehicle = len(vehicles) <= 1
    if single_vehicle:
        if "انقلاب" in accident_blob:
            angle = 78
        elif "جسم" in accident_blob or "ثابت" in accident_blob:
            angle = 18
        else:
            angle = 32
        vehicle_svg = _kroky_vehicle_svg(1, impact_x - 18, impact_y + 6, angle, first)
        obstacle = ""
        if "جسم" in accident_blob or "ثابت" in accident_blob:
            obstacle = (
                f'<rect x="{impact_x + 54}" y="{impact_y - 28}" width="18" height="56" rx="3" fill="#78716c" stroke="#44403c" stroke-width="1.4"/>'
                f'<text x="{impact_x + 63}" y="{impact_y + 46}" text-anchor="middle" font-size="11">جسم ثابت</text>'
            )
    else:
        vehicle_svg = _kroky_vehicle_svg(1, impact_x - 92, impact_y + 8, 8, first) + _kroky_vehicle_svg(2, impact_x + 96, impact_y - 10, 188, second)
        obstacle = ""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 620" width="100%" height="100%" preserveAspectRatio="xMidYMid meet" role="img" aria-label="الرسم الكروكي الهندسي" font-family="Noto Naskh Arabic, Traditional Arabic, Simplified Arabic, serif">'
        '<rect x="0" y="0" width="920" height="620" fill="#ffffff"/>'
        f'<text x="460" y="36" text-anchor="middle" font-size="20" font-weight="700">{road}</text>'
        + _kroky_road_svg(kind)
        + vehicle_svg
        + obstacle
        + f'<polygon points="{impact_x},{impact_y - 16} {impact_x + 5},{impact_y - 5} {impact_x + 16},{impact_y - 5} {impact_x + 7},{impact_y + 2} {impact_x + 11},{impact_y + 14} {impact_x},{impact_y + 7} {impact_x - 11},{impact_y + 14} {impact_x - 7},{impact_y + 2} {impact_x - 16},{impact_y - 5} {impact_x - 5},{impact_y - 5}" fill="#b45309" stroke="#7c2d12" stroke-width="1"/>'
        + '<text x="860" y="40" text-anchor="middle" font-size="15" font-weight="700">شمال ↑</text>'
        + "</svg>"
    )


def _coord_text(value: Any) -> str:
    text = str(value or "").strip()
    if not text or set(text) <= {".", " "}:
        return ""
    return text


def _sketch_page_html(case: dict[str, Any], settings: dict[str, Any], page_no: int = 2) -> str:
    sketch = case.get("sketch") or {}
    report = case.get("report") or {}
    cover = case.get("cover") or {}
    accident_no = sketch.get("accident_number") or cover.get("accident_number") or "............"
    road_name = sketch.get("road_name") or report.get("road_name") or report.get("location") or "............"
    lat = _coord_text(sketch.get("latitude")) or ".........."
    lng = _coord_text(sketch.get("longitude")) or ".........."
    speed_raw = str(sketch.get("road_speed") or report.get("road_speed") or "").strip()
    speed = "غير محددة بلوحة إرشادية بالموقع" if (not speed_raw or _digits_only(speed_raw) in {"", "0"}) else f"{speed_raw} كم/س"
    include_sketch = case.get("include_sketch", True) is not False
    include_aerial = bool(case.get("include_aerial"))
    aerial = str(sketch.get("aerial_image_data_uri") or case.get("aerial_image_data_uri") or "").strip()
    aerial_place = str(sketch.get("aerial_place") or case.get("aerial_place") or "below").strip()
    svg = str(sketch.get("svg_markup") or "").strip()
    image = str(sketch.get("image_data_uri") or "").strip()
    uploaded = str(sketch.get("uploaded_image_data_uri") or "").strip()
    drawing = ""
    if include_sketch:
        if uploaded.startswith("data:image"):
            drawing = f'<img src="{esc(uploaded)}" alt="الرسم الكروكي المرفوع">'
        elif image.startswith("data:image"):
            drawing = f'<img src="{esc(image)}" alt="الرسم الكروكي الميداني للحادث">'
        elif svg.lower().startswith("<svg") or "<svg" in svg.lower():
            drawing = svg
        else:
            drawing = build_kroky_svg(case)
    aerial_html = ""
    if include_aerial and aerial.startswith("data:image"):
        aerial_html = f'<img src="{esc(aerial)}" alt="التصوير الجوي لموقع الحادث">'
    box_class = "sketch-box"
    if drawing and aerial_html:
        box_class += " with-aerial"
        if aerial_place == "beside":
            box_class += " aerial-beside"
    parts = []
    if drawing:
        parts.append(f'<div class="sketch-drawing">{drawing}</div>')
    if aerial_html:
        parts.append(f'<div class="aerial-drawing">{aerial_html}</div>')
    if not parts:
        parts.append('<div class="sketch-missing">لا يوجد رسم كروكي أو تصوير جوي معتمد</div>')
    legend_items = [str(item).strip() for item in (sketch.get("legend_keys") or []) if str(item).strip()]
    if not legend_items:
        if len(_print_vehicle_rows(case)) <= 1:
            legend_items = [
                "المركبة (قائد المركبة)",
                "موضع الانحراف أو الانقلاب أو الاصطدام",
                "اتجاه سير المركبة قبل الحادث",
                "موضع استقرار المركبة النهائي",
            ]
        else:
            legend_items = [
                "المركبة الأولى (الطرف الأول)",
                "المركبة الثانية (الطرف الثاني)",
                "نقطة الاصطدام والالتقاء",
                "اتجاه سير المركبات قبل الحادث",
            ]
    legend_html = " — ".join(
        f"({to_arabic_digits(index)}) {esc(text)}" for index, text in enumerate(legend_items, start=1)
    )
    legend_block = (
        f'<div class="sketch-legend"><strong>مفتاح الدلالات:</strong> {legend_html}</div>'
        if include_sketch
        else ""
    )
    return f"""
    <div class="face sketch-page" data-no-rows="1">
      <div class="sketch-frame">
        <div class="sketch-meta">
          <span>رقم الحادث: {esc(ltr(accident_no))}</span>
          <span>اسم الطريق: {esc(road_name)}</span>
          <span>الإحداثيات: <span class="coord-pair">{esc(lat)} / {esc(lng)}</span></span>
          <span>سرعة الطريق: {esc(speed)}</span>
        </div>
        <div class="{box_class}">{''.join(parts)}</div>
        {legend_block}
      </div>
      <div class="page-num-bar"><div class="page-num {'odd' if page_no % 2 else 'even'}">{to_arabic_digits(page_no)}</div></div>
    </div>
    """


def _print_image(src: str, css_class: str) -> str:
    value = str(src or "").strip()
    if not value.startswith("data:image"):
        return ""
    return f'<img class="{css_class}" src="{esc(value)}" alt="">'


def live_auth_table(
    party_name: str,
    party_id: str,
    settings: dict[str, Any],
    case: dict[str, Any],
    caption: str,
    capture: dict[str, Any] | None = None,
) -> str:
    meta = case.get("meta") or {}
    _job, rank, name = _file_open_officer(case, settings)
    job = meta.get("investigator_job") or settings.get("investigator_job") or "ضابط الخفر"
    data = normalize_capture(capture)
    digital = data.get("auth_mode") != MODE_PAPER and data.get("auth_mode") != MODE_UNABLE
    signature = _print_image(data.get("signature_png") if digital else "", "sign-live")
    if data.get("auth_mode") == MODE_UNABLE:
        signature = _print_image(data.get("witness_signature_png") or "", "sign-live")
    if not name:
        name = str(settings.get("investigator_name") or "").strip()
    if not rank:
        rank = str(settings.get("investigator_rank") or "").strip()
    job = _duty_job_title(settings, job)
    return (
        '<div class="party-sign" data-sign-close="1">'
        '<div class="party-sign-right">'
        f'<div class="sign-line">المُقر بما فيه / {esc(party_name or "................")}</div>'
        f'<div class="sign-line party-touch">التوقيع /{signature}</div>'
        "</div>"
        '<div class="party-sign-left">'
        f'<div class="sign-line">{esc(job)}</div>'
        f'<div class="sign-line">{esc(_signer_identity(rank, name))}</div>'
        '<div class="sign-line">التوقيع /</div>'
        "</div>"
        "</div>"
    )


def _witness_stack(title: str, name: str, ident: str) -> str:
    return (
        "<div class='sign-stack'>"
        f"<div class='sign-line'>{esc(title)}</div>"
        f"<div class='sign-line'>الاسم / {esc(name or '................')}</div>"
        f"<div class='sign-line'>الهوية / {esc(ident or '................')}</div>"
        "<div class='sign-line'>التوقيع /</div>"
        "</div>"
    )


def _body_receipt_sign_html(item: dict[str, Any]) -> str:
    recipient = _witness_stack(
        "المُقر والمستلم",
        str(item.get("party_name") or ""),
        str(item.get("party_id") or ""),
    )
    first = _witness_stack(
        "الشاهد الأول",
        str(item.get("witness_1_name") or ""),
        str(item.get("witness_1_id") or ""),
    )
    second = _witness_stack(
        "الشاهد الثاني",
        str(item.get("witness_2_name") or ""),
        str(item.get("witness_2_id") or ""),
    )
    return (
        "<div class='body-witness-sign sign-grid' data-sign-close='1'>"
        f"<div class='sign-col right'>{recipient}</div>"
        f"<div class='sign-col center'>{first}</div>"
        f"<div class='sign-col left'>{second}</div>"
        "</div>"
    )


def _waiver_sign_html(item: dict[str, Any]) -> str:
    declarant = _witness_stack(
        "المُقر بالتنازل",
        str(item.get("party_name") or ""),
        str(item.get("party_id") or ""),
    )
    first = _witness_stack(
        "الشاهد الأول",
        str(item.get("witness_1_name") or ""),
        str(item.get("witness_1_id") or ""),
    )
    second = _witness_stack(
        "الشاهد الثاني",
        str(item.get("witness_2_name") or ""),
        str(item.get("witness_2_id") or ""),
    )
    return (
        "<div class='body-witness-sign sign-grid' data-sign-close='1'>"
        f"<div class='sign-col right'>{declarant}</div>"
        f"<div class='sign-col center'>{first}</div>"
        f"<div class='sign-col left'>{second}</div>"
        "</div>"
    )


def _officer_only_sign(case: dict[str, Any], settings: dict[str, Any]) -> str:
    return _duty_officer_sign_html(case, settings)


def _qa_lines_html(qa_items: list[Any]) -> list[str]:
    parts: list[str] = []
    for index, item in enumerate(qa_items or [], start=1):
        if not isinstance(item, dict):
            continue
        q_no = to_arabic_digits(index)
        question = prose_piece(item.get("q") or "")
        answer = prose_piece(item.get("a") or "")
        parts.append(f'<div class="continuous-prose qa-line">{esc(f"س{q_no}: {question}")}</div>')
        if answer and "......" not in answer and "................" not in answer:
            parts.append(f'<div class="continuous-prose qa-line">{esc(f"ج{q_no}: {answer}")}</div>')
        else:
            parts.append(f'<div class="continuous-prose qa-line">{esc(f"ج{q_no}:")}</div>')
    return parts


def _death_proof_context(
    case: dict[str, Any],
    settings: dict[str, Any],
    party: dict[str, Any],
    index: int,
    record: dict[str, Any] | None = None,
) -> dict[str, Any]:
    report = case.get("report") or {}
    cover = case.get("cover") or {}
    meta = case.get("meta") or {}
    vehicles = [row for row in (case.get("vehicles") or []) if isinstance(row, dict)]
    vehicle_index = party.get("vehicle_index")
    try:
        vehicle_index = int(vehicle_index)
    except (TypeError, ValueError):
        vehicle_index = 0
    vehicle = vehicles[vehicle_index] if 0 <= vehicle_index < len(vehicles) else (vehicles[0] if vehicles else {})
    kind = prose_piece(vehicle.get("vehicle_type") or vehicle.get("نوع المركبة") or "مركبة")
    model = prose_piece(vehicle.get("model") or vehicle.get("year") or vehicle.get("الموديل") or "")
    plate = prose_piece(vehicle.get("plate") or vehicle.get("plate_no") or vehicle.get("رقم اللوحة") or "")
    serial = prose_piece(vehicle.get("serial_no") or vehicle.get("الرقم التسلسلي") or "")
    ordinal = _VEHICLE_ORDINALS[vehicle_index] if 0 <= vehicle_index < len(_VEHICLE_ORDINALS) else to_arabic_digits(vehicle_index + 1)
    vehicle_bits = [ordinal, kind]
    if model and model not in kind:
        vehicle_bits.append(f"موديل {model}")
    if plate:
        vehicle_bits.append(f"لوحة {plate}")
    if serial:
        vehicle_bits.append(f"الرقم التسلسلي {serial}")
    role = str(party.get("role") or party.get("المشاركة") or "طرف")
    party_ordinal = _PARTY_ORDINALS[index] if 0 <= index < len(_PARTY_ORDINALS) else to_arabic_digits(index + 1)
    if _party_role_kind(role) == "driver":
        role_phrase = f"قائد المركبة {ordinal}"
    else:
        role_phrase = role
    _job, rank, name = _file_open_officer(case, settings)
    officer = f"{rank} / {name}".strip(" /") if (rank or name) else "المناوب"
    hospital = str((record or {}).get("hospital_morgue") or report.get("hospital_name") or "").strip()
    return {
        "date": meta.get("opened_date") or report.get("accident_date") or "",
        "time": format_print_time_phrase(meta.get("opened_time") or report.get("accident_time") or report.get("report_time") or ""),
        "officer": officer,
        "accident_number": cover.get("accident_number") or report.get("accident_number") or "",
        "road_name": report.get("road_name") or report.get("location") or "",
        "vehicle": " ".join(vehicle_bits),
        "role_phrase": role_phrase,
        "party_label": f"الطرف {party_ordinal}",
        "hospital_name": hospital,
    }


def _statement_source_html(case: dict[str, Any], settings: dict[str, Any]) -> str:
    parts: list[str] = []
    parties = [row for row in (case.get("parties") or []) if isinstance(row, dict)]
    interrogations, _changed = normalize_interrogation_blocks(case.get("interrogations") or [])
    interrogations = deduplicate_interrogation_blocks(interrogations)
    interrogations, declarations, _purged = purge_ineligible_statements(
        parties,
        interrogations,
        case.get("declarations") or {},
    )
    interrogations = deduplicate_interrogation_blocks(interrogations)
    death_records = normalize_death_records(
        (case.get("declarations") or {}).get("death_records") or case.get("death_records") or [],
        parties,
    )
    printed_names: set[str] = set()
    printed_keys: set[str] = set()
    for index, party in enumerate(parties):
        name = str(party.get("name") or party.get("الاسم") or f"الطرف {index + 1}")
        role = str(party.get("role") or party.get("المشاركة") or "طرف")
        if is_deceased_party(party):
            record = next((item for item in death_records if item.get("party_index") == index), {})
            parts.append(f'<div class="lined-title" data-break-before="1">{esc("محضر إثبات حالة وفاة وتعذر سماع أقوال")}</div>')
            parts.append(f'<div class="continuous-prose">{esc(death_proof_prose(party, record, _death_proof_context(case, settings, party, index, record)))}</div>')
            parts.append(_officer_only_sign(case, settings))
            if record.get("heir_enabled"):
                heir_name = str(record.get("heir_name") or "ولي الدم / الوكيل الشرعي")
                heir_id = str(record.get("heir_id") or "")
                capture = normalize_capture(record.get("heir_capture"))
                parts.append(
                    f'<div class="lined-title" data-break-before="1">{esc(f"محضر إفادة ولي الدم / الوكيل الشرعي / {heir_name}")}</div>'
                )
                parts.append(
                    f'<div class="continuous-prose statement-opening">{esc(statement_opening(case, settings, heir_name, capture))}</div>'
                )
                parts.extend(_qa_lines_html(record.get("heir_qa") or []))
                parts.append(
                    live_auth_table(
                        heir_name,
                        heir_id,
                        settings,
                        case,
                        f"توثيق إفادة ولي الدم / الوكيل الشرعي {heir_name}",
                        capture,
                    )
                )
            continue
        if is_fleeing_party(party):
            parts.append(f'<div class="lined-title">{esc("إثبات غياب طرف هارب :")}</div>')
            parts.append(f'<div class="continuous-prose">{esc(fleeing_proof_prose(party))}</div>')
            parts.append(_officer_only_sign(case, settings))
            continue
        if is_injured_party(party) and injured_consciousness(party) == INJURED_UNABLE:
            block = next(
                (
                    item
                    for item in interrogations
                    if str(item.get("party_name") or "") == name
                ),
                {},
            )
            capture = normalize_capture(block.get("capture"))
            capture["place"] = PLACE_HOSPITAL
            parts.append(f'<div class="lined-title">{esc("محضر انتقال للمستشفى وتعذر سماع الأقوال :")}</div>')
            parts.append(f'<div class="continuous-prose">{esc(injured_unable_prose(party, capture))}</div>')
            parts.append(_officer_only_sign(case, settings))
            continue
        if not is_party_eligible_for_interrogation(party):
            continue
        block = next(
            (
                item
                for item in interrogations
                if str(item.get("party_name") or "") == name
                or (
                    str(item.get("party_id") or "")
                    and str(item.get("party_id") or "") == str(party.get("id_number") or "")
                )
            ),
            None,
        )
        if not block:
            continue
        block = align_interrogation_block(block, party)
        identity_key = f"{index}|{' '.join(name.split())}|{' '.join(role.split())}"
        if identity_key in printed_keys:
            continue
        printed_keys.add(identity_key)
        printed_names.add(name)
        capture = normalize_capture(block.get("capture"))
        opening = join_prose(
            statement_opening(case, settings, name, capture),
            *capture_context_lines(capture),
            f"وسيناريو التحقيق {block.get('scenario')}" if block.get("scenario") else "",
        )
        parts.append(f'<div class="lined-title" data-break-before="1">{esc(f"محضر تحقيق وسماع أقوال {role} / {name}")}</div>')
        parts.append(f'<div class="continuous-prose statement-opening">{esc(opening)}</div>')
        parts.extend(_qa_lines_html(block.get("qa") or []))
        parts.append(
            live_auth_table(
                str(name),
                str(block.get("party_id") or party.get("id_number") or ""),
                settings,
                case,
                f"توثيق محضر تحقيق {role} / {name}",
                capture,
            )
        )
    for block in interrogations:
        name = str(block.get("party_name") or "المقر")
        role_probe = str(block.get("role") or "طرف")
        identity_key = f"{block.get('party_index')}|{' '.join(name.split())}|{' '.join(role_probe.split())}"
        if name in printed_names or identity_key in printed_keys:
            continue
        printed_keys.add(identity_key)
        party = match_party_for_statement(parties, name, str(block.get("party_id") or ""))
        if party and not is_party_eligible_for_interrogation(party):
            continue
        if party and is_deceased_party(party):
            continue
        if not party and any(is_deceased_party(row) and str(row.get("name") or "") == name for row in parties):
            continue
        block = align_interrogation_block(block, party)
        role = block.get("role") or "طرف"
        capture = normalize_capture(block.get("capture"))
        opening = join_prose(
            statement_opening(case, settings, name, capture),
            *capture_context_lines(capture),
            f"وسيناريو التحقيق {block.get('scenario')}" if block.get("scenario") else "",
        )
        parts.append(f'<div class="lined-title" data-break-before="1">{esc(f"محضر تحقيق وسماع أقوال {role} / {name}")}</div>')
        parts.append(f'<div class="continuous-prose statement-opening">{esc(opening)}</div>')
        parts.extend(_qa_lines_html(block.get("qa") or []))
        parts.append(
            live_auth_table(
                str(name),
                str(block.get("party_id") or ""),
                settings,
                case,
                f"توثيق محضر تحقيق {role} / {name}",
                capture,
            )
        )
    declaration_items = declaration_print_blocks(declarations)
    for decl_index, item in enumerate(declaration_items):
        title = str(item.get("title") or "إقرار")
        item_name = str(item.get("party_name") or "")
        item_id = str(item.get("party_id") or "")
        matched = match_party_for_statement(parties, item_name, item_id)
        deceased_names = {str(row.get("name") or row.get("الاسم") or "") for row in parties if is_deceased_party(row)}
        if item.get("kind") == "conviction":
            continue
        if item.get("kind") == "injured_waiver" and matched and is_deceased_party(matched):
            continue
        smart_receipt = item.get("kind") == "body_receipt"
        body = str(item.get("body_text") or "").strip() or join_prose(*(item.get("lines") or []))
        break_attr = ' data-break-before="1"' if smart_receipt or decl_index == 0 else ""
        keep_attr = ""
        parts.append(f'<div class="decl-card"{keep_attr}{break_attr}>')
        parts.append(f'<div class="lined-title">{esc(title)}</div>')
        parts.append(f'<div class="continuous-prose">{esc(body)}</div>')
        if smart_receipt:
            parts.append(_body_receipt_sign_html(item))
        elif item.get("kind") in {"injured_waiver", "heirs_waiver"}:
            parts.append(_waiver_sign_html(item))
        else:
            parts.append(
                live_auth_table(
                    item_name,
                    item_id,
                    settings,
                    case,
                    f"توثيق {title}",
                    normalize_capture(item.get("capture")),
                )
            )
        parts.append("</div>")
    return "".join(parts)


def _opinion_referral_prose(case: dict[str, Any], settings: dict[str, Any]) -> str:
    opinion = case.get("technical_opinion") or {}
    review = case.get("chief_review") or {}
    meta = case.get("meta") or {}
    cover = case.get("cover") or {}
    destination = str(review.get("destination") or "النيابة العامة")
    detail = str(review.get("destination_detail") or "").strip()
    target = destination if not detail else f"{destination} — {detail}"
    rank = settings.get("unit_head_rank") or ""
    name = settings.get("unit_head_name") or meta.get("unit_head_name") or "................"
    legal = str(review.get("legal_texts") or "").strip()
    if not legal:
        legal = " ".join(str(item) for item in (opinion.get("legal_texts") or []) if str(item).strip())
    liability = str(review.get("liability_text") or "").strip()
    if not liability:
        bits = []
        for item in opinion.get("liability") or []:
            bits.append(
                f"{item.get('party_name') or ''} نسبة المسؤولية {to_arabic_digits(item.get('percent') or 0)}٪ {item.get('reasons') or ''}"
            )
        liability = "، ".join(bits)
    return join_prose(
        (
            f"بعد دراسة ملف الاستدلال رقم {ltr(cover.get('accident_number') or '...............')} "
            f"أثبت رئيس الحوادث {rank} / {name} الرأي الفني التالي"
        ),
        f"والرأي الفني النهائي {review.get('opinion_text') or opinion.get('opinion_text') or ''}",
        f"وأسباب الحادث {review.get('causes') or opinion.get('causes') or ''}",
        f"والمواد النظامية بنصها {legal}",
        f"وتحديد المسؤولية ونسبتها {liability}",
        f"ويُحال هذا الملف إلى {target} لاستكمال ما يلزم نظاماً وذلك بعد اعتماد رئيس الحوادث ومدير القسم",
    )


def _structured_opinion_text(case: dict[str, Any]) -> str:
    opinion = case.get("technical_opinion") or {}
    review = case.get("chief_review") or {}
    text = str(
        opinion.get("structured_opinion")
        or review.get("liability_text")
        or review.get("opinion_text")
        or opinion.get("opinion_text")
        or ""
    ).strip()
    parties = [row for row in (case.get("parties") or []) if isinstance(row, dict)]
    vehicles = [row for row in (case.get("vehicles") or []) if isinstance(row, dict)]
    if liability_case_kind(parties, vehicles) != "single":
        return text
    kept = []
    for line in text.splitlines():
        if "قائد المركبة الثانية" in line or "الطرف الثاني بنسبة" in line:
            continue
        kept.append(line)
    cleaned = "\n".join(kept).strip()
    declarations = case.get("declarations") if isinstance(case.get("declarations"), dict) else {}
    for paragraph in companion_opinion_paragraphs(parties, vehicles, declarations):
        if paragraph and paragraph not in cleaned:
            cleaned = (cleaned + "\n" + paragraph).strip()
    return cleaned


_OPINION_HEADING_PREFIXES = (
    "أولاً:",
    "ثانياً:",
    "ثالثاً:",
    "رابعاً:",
    "خامساً:",
    "سادساً:",
    "سابعاً:",
    "ثامناً:",
    "تاسعاً:",
    "عاشراً:",
    "التكييف النظامي للتعدي والتفريط (المادة 62):",
)


def _opinion_heading_prefix(line: str) -> str:
    text = str(line or "").strip()
    for prefix in _OPINION_HEADING_PREFIXES:
        if text.startswith(prefix):
            return prefix
    if text.startswith("حكم ملكية وتأمين المركبة"):
        colon = text.find(":")
        if colon != -1:
            return text[: colon + 1]
    return ""


def _opinion_line_html(line: str) -> str:
    prefix = _opinion_heading_prefix(line)
    if not prefix:
        return f'<div class="continuous-prose opinion-line">{esc(line)}</div>'
    rest = str(line or "").strip()[len(prefix):].strip()
    heading = f'<span class="section-heading-line"><span>{esc(prefix)}</span></span>'
    body = f" {esc(rest)}" if rest else ""
    return f'<div class="continuous-prose opinion-line">{heading}{body}</div>'


def _opinion_lines_html(case: dict[str, Any]) -> str:
    text = _structured_opinion_text(case)
    parts = ['<div class="lined-title">محضر الرأي والمسؤولية والإحالة</div>']
    for line in opinion_print_lines(text):
        parts.append(_opinion_line_html(line))
    return "".join(parts)


def _director_sign_job(value: Any) -> str:
    text = re.sub(r"\s+", " ", str(value or "").replace("/", " ")).strip()
    if not text or text in {"مدير القسم", "مدير القسم مرور العارضة"}:
        return "مدير قسم مرور العارضة"
    if text.startswith("مدير القسم "):
        return "مدير قسم " + text[len("مدير القسم "):]
    return text


def _opinion_sign_html(settings: dict[str, Any], case: dict[str, Any] | None = None, force_page4: bool = False) -> str:
    case = case or {}
    closing = case.get("closing") or {}
    meta = case.get("meta") or {}
    active = []
    if closing.get("show_investigator", True):
        active.append(
            _plain_sign_stack(
                _duty_job_title(settings, settings.get("investigator_job") or meta.get("investigator_job") or "ضابط الخفر"),
                _first_identity(meta.get("investigator_rank"), settings.get("investigator_rank"), settings.get("officer_1_rank")),
                _first_identity(meta.get("investigator_name"), settings.get("investigator_name"), settings.get("officer_1_name"), settings.get("officer_name")),
            )
        )
    if closing.get("show_unit_head", True):
        active.append(
            _plain_sign_stack(
                str(settings.get("unit_head_job") or "رئيس الحوادث"),
                _first_identity(meta.get("unit_head_rank"), settings.get("unit_head_rank"), settings.get("officer_2_rank")),
                _first_identity(meta.get("unit_head_name"), settings.get("unit_head_name"), settings.get("officer_2_name"), settings.get("supervisor_name")),
            )
        )
    if closing.get("show_director", True):
        active.append(
            _plain_sign_stack(
                _director_sign_job(settings.get("director_job")),
                _first_identity(meta.get("director_rank"), settings.get("director_rank"), settings.get("manager_rank")),
                _first_identity(meta.get("director_name"), settings.get("director_name"), settings.get("manager_name")),
            )
        )
    if not active:
        return ""
    if len(active) == 1:
        slots = {"right": "", "center": "", "left": active[0]}
    elif len(active) == 2:
        slots = {"right": active[0], "center": "", "left": active[1]}
    else:
        slots = {"right": active[0], "center": active[1], "left": active[2]}
    force = ' data-force-page="4"' if force_page4 else ""
    return (
        f"<div class='sign-grid' data-sign-close='1'{force}>"
        f"<div class='sign-col right'>{slots['right']}</div>"
        f"<div class='sign-col center'>{slots['center']}</div>"
        f"<div class='sign-col left'>{slots['left']}</div>"
        "</div>"
    )


def _include_sketch_page(case: dict[str, Any]) -> bool:
    if case.get("omit_sketch_page") or case.get("_omit_sketch_page"):
        return bool(case.get("include_aerial"))
    include_sketch = True if "include_sketch" not in case else bool(case.get("include_sketch"))
    return include_sketch or bool(case.get("include_aerial"))


def build_inner_pages(case: dict[str, Any], settings: dict[str, Any]) -> list[str]:
    pages_html: list[str] = []
    page_no = 1
    pages_html.append(
        face_lined_shell(page_no, "file-open", "source", _file_open_inner(case, settings))
    )
    page_no += 1
    if _include_sketch_page(case):
        pages_html.append(_sketch_page_html(case, settings, page_no))
        page_no += 1

    pages_html.append(
        face_lined_shell(
            page_no,
            "inspection",
            "source",
            _inspection_source_html(case, settings),
        )
    )
    page_no += 1
    pages_html.append(
        face_lined_shell(
            page_no,
            "inspection",
            "continue",
        )
    )
    page_no += 1

    statement_html = _statement_source_html(case, settings)
    statement_marker = "<!-- محضر تحقيق إقرار محضر استلام -->"
    pages_html.append(
        face_lined_shell(
            page_no,
            "statements",
            "source",
            statement_html,
            marker=statement_marker,
        )
    )
    page_no += 1
    pages_html.append(
        face_lined_shell(page_no, "statements", "continue", marker=statement_marker)
    )
    page_no += 1

    workflow = case.get("workflow") or {}
    review = case.get("chief_review") or {}
    chief_ready = bool(review.get("approved")) or workflow.get("status") == FILE_STATUS_APPROVED
    structured = _structured_opinion_text(case)
    if structured or chief_ready:
        pages_html.append(
            face_lined_shell(
                page_no,
                "opinion",
                "source",
                _opinion_lines_html(case) if structured else (
                    '<div class="lined-title">محضر الرأي الفني وتحديد المسؤولية ونسبتها والإحالة</div>'
                    f'<div class="continuous-prose">{esc(_opinion_referral_prose(case, settings))}</div>'
                ),
                signatures_html=_opinion_sign_html(settings, case),
            )
        )
        page_no += 1
        pages_html.append(face_prose(page_no, "opinion", "", "", role="continue"))
    return pages_html


def _assignment_rank_name(row: dict[str, Any], index: int, settings: dict[str, Any], case: dict[str, Any]) -> str:
    current = str(row.get("rank_name") or "").strip()
    meta = case.get("meta") or {}
    if index == 1:
        rank = _first_identity(meta.get("investigator_rank"), settings.get("investigator_rank"), settings.get("officer_1_rank"))
        name = _first_identity(meta.get("investigator_name"), settings.get("investigator_name"), settings.get("officer_1_name"), settings.get("officer_name"))
    elif index == 2:
        rank = _first_identity(meta.get("unit_head_rank"), settings.get("unit_head_rank"), settings.get("officer_2_rank"))
        name = _first_identity(meta.get("unit_head_name"), settings.get("unit_head_name"), settings.get("officer_2_name"), settings.get("supervisor_name"))
    else:
        return current
    identity = " ".join(part for part in (rank, name) if part).strip()
    if not identity:
        return current
    if not current or current in {rank, "ضابط الخفر", "رئيس الحوادث", "مباشر الحادث"}:
        return identity
    if name and name not in current:
        return f"{current} {name}".strip()
    return current


def build_faces(case: dict[str, Any], settings: dict[str, Any]) -> list[str]:
    case = normalize_road_terms(case)
    settings = normalize_road_terms(_with_saved_signers(settings))
    inner = build_inner_pages(case, settings)
    return [
        face_front_cover(case, settings),
        face_instructions(),
        *inner,
        face_back_cover(),
    ]


def _document(title: str, body: str, page_css_name: str, print_group: str = "full") -> str:
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width={"794" if page_css_name == "a4" else "1588"}">
  <title>{esc(title)}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Noto+Kufi+Arabic:wght@700;800&family=Noto+Naskh+Arabic:wght@400;500;600;700&display=swap" rel="stylesheet">
  <style>
    {_css()}
    @page {{ size: {"A4 portrait" if page_css_name == "a4" else "A3 landscape"}; margin: 0; }}
  </style>
</head>
<body class="mode-{page_css_name}" data-print-group="{esc(print_group)}">
  <div class="toolbar">
    <div>{esc(title)}</div>
    <button type="button" onclick="window.print()">طباعة</button>
  </div>
  {body}
  <script>
    (function () {{
      function flowLinedPages() {{
        var ids = {{}};
        document.querySelectorAll("[data-flow]").forEach(function (body) {{
          ids[body.getAttribute("data-flow")] = true;
        }});
        Object.keys(ids).forEach(function (flowId) {{
          if (flowId === "inspection") return;
          Array.prototype.slice.call(document.querySelectorAll('[data-flow="' + flowId + '"][data-cloned="1"]')).forEach(function (cloned) {{
            var face = cloned.closest(".face");
            var sheet = face ? face.closest(".sheet-a4") : null;
            if (sheet) sheet.remove();
            else if (face) face.remove();
          }});
          var bodies = Array.prototype.slice.call(document.querySelectorAll('[data-flow="' + flowId + '"]'));
          bodies.sort(function (a, b) {{
            return Number(a.getAttribute("data-flow-order") || 0) - Number(b.getAttribute("data-flow-order") || 0);
          }});
          bodies.forEach(function (body) {{
            if (!window.__estidlalFlowOriginals) window.__estidlalFlowOriginals = {{}};
            var stamp = flowId + ":" + String(body.getAttribute("data-flow-order") || "") + ":" + String(body.getAttribute("data-flow-role") || "");
            if (!window.__estidlalFlowOriginals[stamp]) window.__estidlalFlowOriginals[stamp] = body.innerHTML;
            body.innerHTML = window.__estidlalFlowOriginals[stamp];
            body.style.fontSize = "";
            body.style.height = "";
            body.style.minHeight = "";
          }});
          if (bodies.length < 2) {{
            var only = bodies[0];
            if (only && only.scrollHeight > only.clientHeight + 1) {{
              only.style.overflow = "visible";
              var onlyFrame = only.closest(".lined-frame");
              if (onlyFrame) onlyFrame.style.overflow = "visible";
            }}
            return;
          }}
          var queue = [];
          bodies.forEach(function (body) {{
            Array.prototype.forEach.call(body.children, function (node) {{ queue.push(node); }});
            body.innerHTML = "";
          }});
          var index = 0;
          function isSignClose(node) {{
            if (!node) return false;
            if (node.getAttribute && node.getAttribute("data-sign-close") === "1") return true;
            return !!(node.querySelector && node.querySelector("[data-sign-close='1']"));
          }}
          function pageHasSign(body) {{
            if (!body || !body.children.length) return false;
            return isSignClose(body.children[body.children.length - 1]);
          }}
          function isBreakBefore(node) {{
            return !!(node && node.getAttribute && node.getAttribute("data-break-before") === "1");
          }}
          function isAtomicNode(node) {{
            if (!node || !node.classList) return true;
            return node.classList.contains("qa-line") || node.classList.contains("lined-title") || node.classList.contains("section-heading-line") || node.classList.contains("decl-card") || node.classList.contains("duty-sign") || node.classList.contains("party-sign") || isSignClose(node);
          }}
          function shrinkPageToFitSign(body, signNode) {{
            var size = parseFloat(getComputedStyle(body).fontSize) || 15;
            body.appendChild(signNode);
            for (var step = 0; step < 14; step++) {{
              if (body.scrollHeight <= body.clientHeight + 1) return true;
              size = Math.max(11.5, Math.round((size - 0.35) * 10) / 10);
              body.style.fontSize = size + "px";
              Array.prototype.forEach.call(body.querySelectorAll(".continuous-prose, .lined-title, .sign-line, .qa-line, .party-sign-line"), function (item) {{
                item.style.fontSize = size + "px";
                item.style.lineHeight = "var(--line-h)";
              }});
            }}
            if (body.scrollHeight <= body.clientHeight + 1) return true;
            body.removeChild(signNode);
            return false;
          }}
          function takeLastQaPair(body) {{
            var last = body.lastElementChild;
            var prev = last ? last.previousElementSibling : null;
            var lastText = last ? String(last.textContent || "").trim() : "";
            var prevText = prev ? String(prev.textContent || "").trim() : "";
            if (prev && /^ج/.test(lastText) && /^س/.test(prevText)) {{
              body.removeChild(last);
              body.removeChild(prev);
              return [prev, last];
            }}
            var one = takeLastTextLine(body);
            return one ? [one] : [];
          }}
          function cloneFlowPage(flowId, bodies) {{
            var lastBody = bodies[bodies.length - 1];
            var face = lastBody.closest(".face");
            if (!face) return lastBody;
            var sheet = face.closest(".sheet-a4");
            var newFace = document.createElement("div");
            newFace.className = "face lined-page inner-face";
            newFace.innerHTML = '<div class="lined-frame"></div><div class="lined-page-body" data-flow="' + flowId + '" data-flow-role="continue" data-cloned="1" data-flow-order="' + String(bodies.length + 1) + '"></div><div class="page-num-bar"><div class="page-num"></div></div>';
            var newBody = newFace.querySelector("[data-flow]");
            newBody.innerHTML = "";
            var newFrame = newFace.querySelector(".lined-frame");
            for (var rowNo = 1; rowNo <= 24; rowNo++) {{
              var row = document.createElement("div");
              row.className = "sheet-row" + (rowNo === 24 ? " sheet-row-last" : "");
              row.setAttribute("data-row", String(rowNo));
              newFrame.appendChild(row);
            }}
            if (sheet && sheet.parentNode) {{
              var newSheet = document.createElement("section");
              newSheet.className = "sheet-a4";
              newSheet.appendChild(newFace);
              sheet.parentNode.insertBefore(newSheet, sheet.nextSibling);
            }} else if (face.parentNode) {{
              face.parentNode.insertBefore(newFace, face.nextSibling);
            }}
            bodies.push(newBody);
            return newBody;
          }}
          function takeLastTextLine(body) {{
            var prev = body.lastElementChild;
            if (!prev) return null;
            var lineH = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--line-h")) || 38;
            var isProse = prev.classList && prev.classList.contains("continuous-prose");
            if (isProse && String(prev.textContent || "").trim()) {{
              var original = String(prev.textContent || "").replace(/\\s+/g, " ").trim();
              var words = original.split(" ");
              if (words.length > 1 && prev.scrollHeight > lineH + 2) {{
                var cut = words.length;
                var originalHeight = prev.scrollHeight;
                while (cut > 1) {{
                  prev.textContent = words.slice(0, cut - 1).join(" ");
                  if (originalHeight - prev.scrollHeight >= lineH * 0.55) {{
                    var lastLine = prev.cloneNode(false);
                    lastLine.textContent = words.slice(cut - 1).join(" ");
                    return lastLine;
                  }}
                  cut--;
                }}
                prev.textContent = original;
              }}
            }}
            body.removeChild(prev);
            return prev;
          }}
          var page = 0;
          var guard = 0;
          while (index < queue.length && guard < 4000) {{
            guard++;
            if (page >= bodies.length) cloneFlowPage(flowId, bodies);
            var body = bodies[page];
            var node = queue[index];
            if (!body) {{
              page++;
              continue;
            }}
            if (body.children.length && (pageHasSign(body) || isBreakBefore(node))) {{
              page++;
              continue;
            }}
            body.appendChild(node);
            if (body.scrollHeight <= body.clientHeight + 1) {{
              index++;
              if (isSignClose(node)) page++;
              continue;
            }}
            body.removeChild(node);
            if (!body.children.length) {{
              body.appendChild(node);
              index++;
              if (isSignClose(node)) page++;
              continue;
            }}
            if (isSignClose(node)) {{
              var last = body.lastElementChild;
              var prev = last ? last.previousElementSibling : null;
              var lastText = last ? String(last.textContent || "").trim() : "";
              var prevText = prev ? String(prev.textContent || "").trim() : "";
              if (prev && /^ج/.test(lastText) && /^س/.test(prevText)) {{
                body.removeChild(last);
                body.removeChild(prev);
                queue.splice(index, 0, prev, last);
              }} else if (last && !isSignClose(last)) {{
                body.removeChild(last);
                queue.splice(index, 0, last);
              }}
            }}
            page++;
          }}
        }});
      }}
      function inspectionBodies() {{
        var bodies = Array.prototype.slice.call(document.querySelectorAll('[data-flow="inspection"]'));
        bodies.sort(function (a, b) {{
          return Number(a.getAttribute("data-flow-order") || 0) - Number(b.getAttribute("data-flow-order") || 0);
        }});
        return bodies;
      }}
      function saveInspectionOriginals(bodies) {{
        bodies.forEach(function (body) {{
          if (!body.getAttribute("data-original-html")) {{
            body.setAttribute("data-original-html", body.innerHTML);
          }}
        }});
      }}
      function restoreInspectionOriginals(bodies) {{
        bodies.forEach(function (body) {{
          body.innerHTML = body.getAttribute("data-original-html") || "";
          body.style.overflow = "hidden";
          var frame = body.closest(".lined-frame");
          if (frame) frame.style.overflow = "hidden";
        }});
      }}
      function applyInspectionFont(bodies, sizePx) {{
        bodies.forEach(function (body) {{
          body.style.fontSize = sizePx + "px";
          Array.prototype.forEach.call(
            body.querySelectorAll(".continuous-prose, .closing-line"),
            function (node) {{
              node.style.fontSize = sizePx + "px";
              node.style.lineHeight = "var(--line-h)";
            }}
          );
          Array.prototype.forEach.call(
            body.querySelectorAll(".section-head, .section-heading-line, .lined-title"),
            function (node) {{
              node.style.fontSize = (sizePx * 1.2) + "px";
              node.style.fontWeight = "900";
              node.style.lineHeight = "var(--line-h)";
            }}
          );
        }});
      }}
      function fitsBody(body) {{
        return body.scrollHeight <= body.clientHeight + 2;
      }}
      function splitProseToFit(body, node) {{
        var original = String(node.textContent || "").replace(/\\s+/g, " ").trim();
        var words = original.split(" ");
        var lo = 0;
        var hi = words.length;
        while (lo < hi) {{
          var mid = Math.ceil((lo + hi) / 2);
          node.textContent = words.slice(0, mid).join(" ");
          if (fitsBody(body)) lo = mid;
          else hi = mid - 1;
        }}
        if (lo === 0) {{
          node.textContent = original;
          if (body.children.length <= 1) {{
            return null;
          }}
          body.removeChild(node);
          return node;
        }}
        node.textContent = words.slice(0, lo).join(" ");
        var rest = words.slice(lo).join(" ");
        if (!rest) return null;
        var clone = node.cloneNode(false);
        clone.textContent = rest;
        return clone;
      }}
      function fillInspectionPage(body, queue) {{
        while (queue.length) {{
          var node = queue[0];
          var next = queue[1];
          var closingPair = node.classList && node.classList.contains("closing-line") && next && next.getAttribute && next.getAttribute("data-sign-close") === "1";
          if (closingPair) {{
            body.appendChild(node);
            body.appendChild(next);
            if (fitsBody(body)) {{
              queue.shift();
              queue.shift();
              continue;
            }}
            body.removeChild(next);
            body.removeChild(node);
            return;
          }}
          var pairHead = node.classList && node.classList.contains("section-head") && next && next.classList && next.classList.contains("continuous-prose");
          if (pairHead) {{
            body.appendChild(node);
            body.appendChild(next);
            if (fitsBody(body)) {{
              queue.shift();
              queue.shift();
              continue;
            }}
            body.removeChild(next);
            if (fitsBody(body)) {{
              var lineH = parseFloat(getComputedStyle(body).getPropertyValue("--line-h")) || 38;
              var room = body.clientHeight - body.scrollHeight;
              if (room < lineH * 0.85) {{
                body.removeChild(node);
                return;
              }}
              queue.shift();
              body.appendChild(next);
              if (fitsBody(body)) {{
                queue.shift();
                continue;
              }}
              var restPair = splitProseToFit(body, next);
              queue.shift();
              if (restPair) queue.unshift(restPair);
              return;
            }}
            body.removeChild(node);
            return;
          }}
          body.appendChild(node);
          if (fitsBody(body)) {{
            queue.shift();
            continue;
          }}
          var isProse = node.classList && node.classList.contains("continuous-prose");
          if (isProse && String(node.textContent || "").trim()) {{
            var rest = splitProseToFit(body, node);
            queue.shift();
            if (rest) queue.unshift(rest);
            return;
          }}
          body.removeChild(node);
          return;
        }}
      }}
      function flowInspectionOnce(bodies) {{
        var page3 = bodies[0];
        var page4 = bodies[1];
        var page3Queue = [];
        var page4Queue = [];
        bodies.forEach(function (body) {{
          Array.prototype.forEach.call(body.children, function (node) {{
            if (node.getAttribute("data-force-page") === "4") page4Queue.push(node);
            else page3Queue.push(node);
          }});
          body.innerHTML = "";
        }});
        fillInspectionPage(page3, page3Queue);
        page4Queue = page3Queue.concat(page4Queue);
        page3Queue.length = 0;
        fillInspectionPage(page4, page4Queue);
        while (page4Queue.length) {{
          page4.appendChild(page4Queue.shift());
        }}
        return fitsBody(page3) && fitsBody(page4);
      }}
      function fitInspectionPages() {{
        var bodies = inspectionBodies();
        if (bodies.length < 2) return;
        saveInspectionOriginals(bodies);
        var size = 15;
        var fitted = false;
        while (size >= 6) {{
          restoreInspectionOriginals(bodies);
          applyInspectionFont(bodies, size);
          fitted = flowInspectionOnce(bodies);
          if (fitted) break;
          size = Math.round((size - 0.5) * 10) / 10;
        }}
        if (!fitted) {{
          restoreInspectionOriginals(bodies);
          applyInspectionFont(bodies, 6);
          flowInspectionOnce(bodies);
        }}
      }}
      function fitPreview() {{
        document.body.style.zoom = "1";
        var sheet = document.querySelector(".sheet-a4, .sheet-a3");
        if (!sheet) return;
        var viewW = (window.visualViewport && window.visualViewport.width) || window.innerWidth || document.documentElement.clientWidth;
        var avail = Math.max(viewW - 12, 160);
        var sheetW = Math.max(sheet.offsetWidth || 0, sheet.getBoundingClientRect().width || 0, 1);
        var scale = Math.min(1, avail / sheetW);
        document.body.style.zoom = String(scale);
        document.documentElement.style.overflowX = "hidden";
        document.body.style.overflowX = "hidden";
      }}
      function fitFileOpenPage() {{
        var body = document.querySelector('[data-flow="file-open"]');
        if (!body) return;
        var prose = body.querySelector(".continuous-prose");
        if (!prose) return;
        var size = 15;
        function apply(px) {{
          prose.style.fontSize = px + "px";
          prose.style.lineHeight = "var(--line-h)";
        }}
        apply(size);
        while (body.scrollHeight > body.clientHeight + 1 && size > 8) {{
          size = Math.round((size - 0.5) * 10) / 10;
          apply(size);
        }}
        var sign = body.querySelector(".duty-sign");
        if (sign) sign.style.marginTop = "0";
      }}
      function keepSignaturesAttached() {{
        ["opinion"].forEach(function (flowId) {{
          var bodies = Array.prototype.slice.call(document.querySelectorAll('[data-flow="' + flowId + '"]'));
          bodies.sort(function (a, b) {{
            return Number(a.getAttribute("data-flow-order") || 0) - Number(b.getAttribute("data-flow-order") || 0);
          }});
          function signed(node) {{
            if (!node) return false;
            if (node.getAttribute && node.getAttribute("data-sign-close") === "1") return true;
            return !!(node.querySelector && node.querySelector("[data-sign-close='1']"));
          }}
          for (var i = 1; i < bodies.length; i++) {{
            var body = bodies[i];
            var prev = bodies[i - 1];
            if (!body.children.length || !signed(body.children[0])) continue;
            var sign = body.children[0];
            prev.appendChild(sign);
            if (prev.scrollHeight <= prev.clientHeight + 2) continue;
            var size = parseFloat(getComputedStyle(prev).fontSize) || 15;
            var fitted = false;
            for (var step = 0; step < 14; step++) {{
              size = Math.max(11.5, Math.round((size - 0.35) * 10) / 10);
              prev.style.fontSize = size + "px";
              if (prev.scrollHeight <= prev.clientHeight + 2) {{ fitted = true; break; }}
            }}
            if (fitted) continue;
            body.insertBefore(sign, body.firstChild);
            var lastText = prev.lastElementChild;
            var beforeLast = lastText ? lastText.previousElementSibling : null;
            if (lastText && beforeLast && /^ج/.test(String(lastText.textContent || "").trim()) && /^س/.test(String(beforeLast.textContent || "").trim())) {{
              body.insertBefore(lastText, sign);
              body.insertBefore(beforeLast, lastText);
            }} else if (lastText && !signed(lastText)) {{
              body.insertBefore(lastText, sign);
            }}
          }}
        }});
      }}
      function fitOpinionPages() {{
        var bodies = Array.prototype.slice.call(document.querySelectorAll('[data-flow="opinion"]'));
        if (!bodies.length) return;
        var size = 15;
        function apply(px) {{
          bodies.forEach(function (body) {{
            body.style.fontSize = px + "px";
            Array.prototype.forEach.call(body.querySelectorAll(".continuous-prose, .opinion-line, .sign-line"), function (node) {{
              node.style.fontSize = px + "px";
            }});
            Array.prototype.forEach.call(body.querySelectorAll(".lined-title, .section-heading-line"), function (node) {{
              node.style.fontSize = (px * 1.2) + "px";
              node.style.fontWeight = "900";
              node.style.lineHeight = "var(--line-h)";
            }});
          }});
        }}
        function opinionFits() {{
          return bodies.every(function (body) {{ return body.scrollHeight <= body.clientHeight + 2; }});
        }}
        while (size >= 8) {{
          apply(size);
          keepSignaturesAttached();
          if (opinionFits()) break;
          size = Math.round((size - 0.5) * 10) / 10;
        }}
        keepSignaturesAttached();
      }}
      function unassembleBooklet() {{
        var source = document.getElementById("print-faces");
        var root = document.getElementById("booklet-root");
        if (!source || !root || !root.children.length) return;
        var faces = Array.prototype.slice.call(root.querySelectorAll(".face"));
        function rank(face) {{
          if (face.classList.contains("cover") && !face.classList.contains("back-cover")) return -2;
          if (face.classList.contains("instructions")) return -1;
          if (face.classList.contains("back-cover")) return 100000;
          var num = face.querySelector(".page-num");
          var text = num ? String(num.textContent || "") : "";
          var western = text.replace(/[٠-٩]/g, function (digit) {{
            return String("٠١٢٣٤٥٦٧٨٩".indexOf(digit));
          }});
          var value = parseInt(western, 10);
          return isNaN(value) ? 50000 : value;
        }}
        faces.sort(function (a, b) {{ return rank(a) - rank(b); }});
        source.innerHTML = "";
        faces.forEach(function (face) {{ source.appendChild(face); }});
        source.style.display = "";
        root.innerHTML = "";
      }}
      function resetPagination() {{
        document.body.dataset.paginated = "";
        unassembleBooklet();
      }}
      function paginateAllRows() {{
        var canvas = document.createElement("canvas");
        var ctx = canvas.getContext("2d");
        function measure(text, font) {{
          ctx.font = font;
          return ctx.measureText(String(text || "")).width;
        }}
        function splitLines(text, width, font) {{
          var words = String(text || "").replace(/\\s+/g, " ").trim().split(" ").filter(Boolean);
          if (!words.length) return [];
          var lines = [];
          var current = "";
          words.forEach(function (word) {{
            var trial = current ? current + " " + word : word;
            if (current && measure(trial, font) > width) {{
              lines.push(current);
              current = word;
            }} else current = trial;
          }});
          if (current) lines.push(current);
          return lines;
        }}
        function faceOf(body) {{ return body ? body.closest(".face") : null; }}
        function frameOf(body) {{
          var face = faceOf(body);
          return face ? face.querySelector(".lined-frame") : null;
        }}
        function rowsOf(body) {{
          var frame = frameOf(body);
          return frame ? Array.prototype.slice.call(frame.querySelectorAll(".sheet-row")) : [];
        }}
        function clearRows(body) {{
          rowsOf(body).forEach(function (row) {{ row.innerHTML = ""; }});
        }}
        function rowWidth(body) {{
          var row = rowsOf(body)[0];
          if (!row) return 640;
          var style = getComputedStyle(row);
          var pad = (parseFloat(style.paddingLeft) || 0) + (parseFloat(style.paddingRight) || 0);
          return Math.max(120, row.clientWidth - pad - 2);
        }}
        function isSign(node) {{
          if (!node || !node.getAttribute) return false;
          if (node.getAttribute("data-sign-close") === "1") return true;
          return !!(node.querySelector && node.querySelector("[data-sign-close='1']"));
        }}
        function stackLines(stack) {{
          if (!stack) return [];
          return Array.prototype.map.call(stack.querySelectorAll(".sign-line, .duty-sign-line"), function (line) {{
            return String(line.textContent || "").replace(/\\s+/g, " ").trim();
          }});
        }}
        function signItems(node) {{
          var items = [];
          if (!node) return items;
          if (node.classList.contains("duty-sign") || node.querySelector(".duty-sign")) {{
            var duty = node.classList.contains("duty-sign") ? node : node.querySelector(".duty-sign");
            var dutyCls = duty.classList.contains("duty-sign-right") ? "sheet-line-sign sheet-line-duty-right" : "sheet-line-sign sheet-line-duty";
            stackLines(duty).forEach(function (text) {{
              items.push({{kind: "sign", cls: dutyCls, text: text, close: false}});
            }});
          }} else if (node.classList.contains("party-sign") || node.querySelector(".party-sign")) {{
            var party = node.classList.contains("party-sign") ? node : node.querySelector(".party-sign");
            var right = stackLines(party.querySelector(".party-sign-right"));
            var left = stackLines(party.querySelector(".party-sign-left"));
            var count = Math.max(right.length, left.length, 3);
            for (var i = 0; i < count; i++) {{
              items.push({{
                kind: "sign-pair",
                right: right[i] || "",
                left: left[i] || "",
                close: false
              }});
            }}
          }} else {{
            var grid = node.classList.contains("sign-grid") || node.classList.contains("body-witness-sign") ? node : node.querySelector(".sign-grid, .body-witness-sign");
            if (!grid) return items;
            var cols = [
              stackLines(grid.querySelector(".sign-col.right")),
              stackLines(grid.querySelector(".sign-col.center")),
              stackLines(grid.querySelector(".sign-col.left"))
            ];
            var rows = Math.max(cols[0].length, cols[1].length, cols[2].length, 1);
            for (var r = 0; r < rows; r++) {{
              items.push({{
                kind: "sign-grid",
                right: cols[0][r] || "",
                center: cols[1][r] || "",
                left: cols[2][r] || "",
                close: false
              }});
            }}
          }}
          if (items.length) items[items.length - 1].close = true;
          return items;
        }}
        function textItems(node, width, bodyFont, titleFont) {{
          var items = [];
          if (!node) return items;
          if (node.classList && node.classList.contains("decl-card")) {{
            Array.prototype.forEach.call(node.children, function (child) {{
              items = items.concat(textItems(child, width, bodyFont, titleFont));
            }});
            return items;
          }}
          if (isSign(node)) return signItems(node);
          var force = node.getAttribute && node.getAttribute("data-force-page") === "4";
          var brk = node.getAttribute && node.getAttribute("data-break-before") === "1";
          var text = String(node.textContent || "").replace(/\\s+/g, " ").trim();
          if (!text) return items;
          var isTitle = node.classList.contains("lined-title");
          var isHead = node.classList.contains("section-head") || node.classList.contains("section-heading-line") || node.classList.contains("closing-line");
          if (isTitle || isHead) {{
            items.push({{
              kind: "text",
              text: text,
              cls: isTitle ? "sheet-line-title" : "sheet-line-start",
              font: isTitle || node.classList.contains("section-heading-line") || node.classList.contains("section-head") ? titleFont : bodyFont,
              heading: isTitle || node.classList.contains("section-head") || node.classList.contains("section-heading-line"),
              force4: force,
              breakBefore: brk
            }});
            return items;
          }}
          var lines = splitLines(text, width, bodyFont);
          lines.forEach(function (line, index) {{
            items.push({{
              kind: "text",
              text: line,
              cls: index === lines.length - 1 ? "sheet-line-last" : "",
              font: bodyFont,
              heading: false,
              force4: force,
              breakBefore: brk && index === 0
            }});
          }});
          return items;
        }}
        function collectItems(body, width, bodyFont, titleFont) {{
          var items = [];
          Array.prototype.forEach.call(body.children, function (node) {{
            items = items.concat(textItems(node, width, bodyFont, titleFont));
          }});
          return items;
        }}
        function putItem(row, item) {{
          row.innerHTML = "";
          if (!item) return;
          if (item.kind === "sign-grid") {{
            row.innerHTML = '<div class="sheet-line sheet-line-sign"><div class="sheet-sign-grid"><div class="sheet-sign-cell right">' + item.right + '</div><div class="sheet-sign-cell center">' + item.center + '</div><div class="sheet-sign-cell left">' + item.left + "</div></div></div>";
            return;
          }}
          if (item.kind === "sign-pair") {{
            row.innerHTML = '<div class="sheet-line sheet-line-sign"><div class="sheet-sign-grid"><div class="sheet-sign-cell right">' + item.right + '</div><div class="sheet-sign-cell center"></div><div class="sheet-sign-cell left">' + item.left + "</div></div></div>";
            return;
          }}
          var line = document.createElement("div");
          line.className = "sheet-line " + (item.cls || "");
          line.textContent = item.text || "";
          if (item.font) line.style.font = item.font;
          row.appendChild(line);
        }}
        function bodiesOf(flowId) {{
          var bodies = Array.prototype.slice.call(document.querySelectorAll('[data-flow="' + flowId + '"]'));
          bodies.sort(function (a, b) {{
            return Number(a.getAttribute("data-flow-order") || 0) - Number(b.getAttribute("data-flow-order") || 0);
          }});
          return bodies;
        }}
        function removeClones(flowId) {{
          Array.prototype.slice.call(document.querySelectorAll('[data-flow="' + flowId + '"][data-cloned="1"]')).forEach(function (cloned) {{
            var face = cloned.closest(".face");
            var sheet = face ? face.closest(".sheet-a4") : null;
            if (sheet) sheet.remove();
            else if (face) face.remove();
          }});
        }}
        function restoreBody(body) {{
          if (!window.__estidlalFlowOriginals) window.__estidlalFlowOriginals = {{}};
          var stamp = String(body.getAttribute("data-flow") || "") + ":" + String(body.getAttribute("data-flow-order") || "") + ":" + String(body.getAttribute("data-flow-role") || "");
          if (!window.__estidlalFlowOriginals[stamp]) window.__estidlalFlowOriginals[stamp] = body.innerHTML;
          body.innerHTML = window.__estidlalFlowOriginals[stamp];
        }}
        function clonePage(flowId, bodies) {{
          var lastBody = bodies[bodies.length - 1];
          var face = lastBody.closest(".face");
          if (!face) return lastBody;
          var sheet = face.closest(".sheet-a4");
          var newFace = document.createElement("div");
          newFace.className = "face lined-page inner-face";
          newFace.innerHTML = '<div class="lined-frame"></div><div class="lined-page-body" data-flow="' + flowId + '" data-flow-role="continue" data-cloned="1" data-flow-order="' + String(bodies.length + 1) + '"></div><div class="page-num-bar"><div class="page-num"></div></div>';
          var newBody = newFace.querySelector("[data-flow]");
          var newFrame = newFace.querySelector(".lined-frame");
          for (var rowNo = 1; rowNo <= 24; rowNo++) {{
            var row = document.createElement("div");
            row.className = "sheet-row" + (rowNo === 24 ? " sheet-row-last" : "");
            row.setAttribute("data-row", String(rowNo));
            newFrame.appendChild(row);
          }}
          if (sheet && sheet.parentNode) {{
            var newSheet = document.createElement("section");
            newSheet.className = "sheet-a4";
            newSheet.appendChild(newFace);
            sheet.parentNode.insertBefore(newSheet, sheet.nextSibling);
          }} else if (face.parentNode) {{
            face.parentNode.insertBefore(newFace, face.nextSibling);
          }}
          bodies.push(newBody);
          return newBody;
        }}
        function ensureBody(flowId, bodies, index) {{
          while (bodies.length <= index) clonePage(flowId, bodies);
          return bodies[index];
        }}
        function fontsFor(size) {{
          return {{
            body: "400 " + size + "pt 'Noto Naskh Arabic', 'Traditional Arabic', 'Simplified Arabic', serif",
            title: "700 " + (size * 1.15) + "pt 'Noto Naskh Arabic', 'Traditional Arabic', 'Simplified Arabic', serif",
            sign: "700 " + Math.max(10, size - 0.6) + "pt 'Noto Naskh Arabic', 'Traditional Arabic', 'Simplified Arabic', serif"
          }};
        }}
        function paint(body, items, startRow) {{
          var rows = rowsOf(body);
          var row = startRow || 0;
          items.forEach(function (item) {{
            if (row >= rows.length) return;
            putItem(rows[row], item);
            row += 1;
          }});
          return row;
        }}
        function layoutSimple(flowId, size) {{
          var bodies = bodiesOf(flowId);
          if (!bodies.length) return true;
          bodies.forEach(function (body) {{ restoreBody(body); clearRows(body); }});
          var fonts = fontsFor(size);
          var width = rowWidth(bodies[0]);
          var source = bodies[0];
          var items = collectItems(source, width, fonts.body, fonts.title);
          var text = items.filter(function (item) {{ return item.kind === "text"; }});
          var signs = items.filter(function (item) {{ return item.kind !== "text"; }});
          if (text.length + signs.length > 24) return false;
          bodies.forEach(clearRows);
          var used = paint(bodies[0], text, 0);
          paint(bodies[0], signs, used);
          return true;
        }}
        function layoutInspection(size) {{
          var bodies = bodiesOf("inspection");
          if (bodies.length < 2) return true;
          bodies.forEach(function (body) {{ restoreBody(body); clearRows(body); }});
          var fonts = fontsFor(size);
          var width = rowWidth(bodies[0]);
          var items = collectItems(bodies[0], width, fonts.body, fonts.title);
          var signs = items.filter(function (item) {{ return item.kind !== "text"; }});
          var open = items.filter(function (item) {{ return item.kind === "text" && !item.force4; }});
          var forced = items.filter(function (item) {{ return item.kind === "text" && item.force4; }});
          var page3 = [];
          var rest = [];
          open.forEach(function (item, index) {{
            if (page3.length < 24) {{
              if (item.heading && page3.length === 23) rest.push(item);
              else page3.push(item);
            }} else rest.push(item);
          }});
          var page4 = rest.concat(forced);
          if (page4.length + signs.length > 24) return false;
          paint(bodies[0], page3, 0);
          var used = paint(bodies[1], page4, 0);
          paint(bodies[1], signs, used);
          return true;
        }}
        function layoutFlow(flowId, size) {{
          var bodies = bodiesOf(flowId);
          if (!bodies.length) return true;
          removeClones(flowId);
          bodies = bodiesOf(flowId);
          bodies.forEach(function (body) {{ restoreBody(body); clearRows(body); }});
          var fonts = fontsFor(size);
          var width = rowWidth(bodies[0]);
          var sourceNodes = [];
          bodies.forEach(function (body) {{
            Array.prototype.forEach.call(body.children, function (node) {{ sourceNodes.push(node); }});
          }});
          var units = [];
          var current = [];
          sourceNodes.forEach(function (node) {{
            var brk = node.getAttribute && node.getAttribute("data-break-before") === "1";
            if (brk && current.length) {{
              units.push(current);
              current = [];
            }}
            current.push(node);
            if (isSign(node)) {{
              units.push(current);
              current = [];
            }}
          }});
          if (current.length) units.push(current);
          var pageIndex = 0;
          var row = 0;
          function bodyAt(index) {{
            var body = ensureBody(flowId, bodies, index);
            if (index > 0 && row === 0) clearRows(body);
            return body;
          }}
          function startNewPage() {{
            if (row === 0 && pageIndex === 0 && !rowsOf(bodies[0]).some(function (item) {{ return item.innerHTML; }})) return;
            if (row === 0) return;
            pageIndex += 1;
            row = 0;
            clearRows(ensureBody(flowId, bodies, pageIndex));
          }}
          units.forEach(function (unitNodes, unitIndex) {{
            if (unitIndex > 0) startNewPage();
            var items = [];
            unitNodes.forEach(function (node) {{
              items = items.concat(textItems(node, width, fonts.body, fonts.title));
            }});
            var text = items.filter(function (item) {{ return item.kind === "text"; }});
            var signs = items.filter(function (item) {{ return item.kind !== "text"; }});
            text.forEach(function (item, index) {{
              if (item.heading && row === 23 && index < text.length - 1) startNewPage();
              if (row >= 24) startNewPage();
              var body = bodyAt(pageIndex);
              putItem(rowsOf(body)[row], item);
              row += 1;
            }});
            if (signs.length) {{
              if (row + signs.length > 24) {{
                var move = Math.min(text.length, row);
                var keep = Math.max(0, 24 - signs.length);
                if (row > keep) {{
                  var bodyNow = bodyAt(pageIndex);
                  var rowsNow = rowsOf(bodyNow);
                  var carried = [];
                  for (var back = row - 1; back >= keep; back--) {{
                    carried.unshift(rowsNow[back].firstChild ? {{kind: "html", html: rowsNow[back].innerHTML}} : null);
                    rowsNow[back].innerHTML = "";
                  }}
                  startNewPage();
                  carried.forEach(function (saved) {{
                    if (!saved) return;
                    var target = rowsOf(bodyAt(pageIndex))[row];
                    target.innerHTML = saved.html;
                    row += 1;
                  }});
                }} else startNewPage();
              }}
              if (row + signs.length > 24) startNewPage();
              signs.forEach(function (item) {{
                putItem(rowsOf(bodyAt(pageIndex))[row], item);
                row += 1;
              }});
            }}
          }});
          return true;
        }}
        function fitSize(tester) {{
          var size = 12;
          while (size >= 9) {{
            if (tester(size)) return;
            size = Math.round((size - 0.3) * 10) / 10;
          }}
          tester(9);
        }}
        ["file-open"].forEach(function (flowId) {{
          fitSize(function (size) {{ return layoutSimple(flowId, size); }});
        }});
        fitSize(layoutInspection);
        layoutFlow("statements", 12);
        layoutFlow("opinion", 12);
        document.querySelectorAll(".lined-page-body").forEach(function (body) {{
          body.setAttribute("data-rows-ready", "1");
        }});
      }}
      function bootPrint() {{
        document.body.style.zoom = "1";
        paginateAllRows();
        compactAndPaginate();
        fitPreview();
      }}
      function arabicPageNo(value) {{
        return String(value).replace(/\\d/g, function (digit) {{
          return "٠١٢٣٤٥٦٧٨٩"[digit];
        }});
      }}
      function linedBodyText(face) {{
        var frame = face.querySelector(".lined-frame");
        if (frame && String(frame.innerText || "").replace(/\\s+/g, " ").trim()) {{
          return String(frame.innerText || "").replace(/\\s+/g, " ").trim();
        }}
        var body = face.querySelector(".lined-page-body");
        if (!body) return "";
        return String(body.innerText || "").replace(/\\s+/g, " ").trim();
      }}
      function collectFaces() {{
        var source = document.getElementById("print-faces");
        if (source) return Array.prototype.slice.call(source.querySelectorAll(":scope > .face"));
        return Array.prototype.slice.call(document.querySelectorAll(".sheet-a4 > .face"));
      }}
      function numberedInnerFaces() {{
        return collectFaces().filter(function (face) {{ return !!face.querySelector(".page-num"); }});
      }}
      function insertBlankInnerPage() {{
        var faces = collectFaces();
        var back = faces.length ? faces[faces.length - 1] : null;
        var blank = linedBlankFace(0);
        if (!back) return;
        if (document.getElementById("print-faces")) {{
          document.getElementById("print-faces").insertBefore(blank, back);
          return;
        }}
        var backSheet = back.closest(".sheet-a4");
        var sheet = document.createElement("section");
        sheet.className = "sheet-a4";
        sheet.appendChild(blank);
        if (backSheet && backSheet.parentNode) backSheet.parentNode.insertBefore(sheet, backSheet);
      }}
      function compactAndPaginate() {{
        if (window.__estidlalPaginated) return;
        var faces = collectFaces();
        faces.forEach(function (face) {{
          if (!face.classList.contains("lined-page")) return;
          var flow = face.querySelector("[data-flow]");
          var flowId = flow ? flow.getAttribute("data-flow") : "";
          if (flowId !== "statements" && flowId !== "opinion") return;
          if (linedBodyText(face)) return;
          var sheet = face.closest(".sheet-a4");
          if (sheet) sheet.remove();
          else face.remove();
        }});
        while (numberedInnerFaces().length < 16) insertBlankInnerPage();
        var pageNo = 0;
        collectFaces().forEach(function (face) {{
          var num = face.querySelector(".page-num");
          if (!num) return;
          pageNo += 1;
          num.textContent = arabicPageNo(pageNo);
          num.classList.toggle("odd", pageNo % 2 === 1);
          num.classList.toggle("even", pageNo % 2 === 0);
          var flow = face.querySelector("[data-flow]");
          if (flow) flow.setAttribute("data-flow-order", String(pageNo));
        }});
        if (document.body.classList.contains("mode-a3")) assembleBooklet();
        window.__estidlalPaginated = true;
        document.body.dataset.paginated = "1";
      }}
      function linedBlankFace(pageNo) {{
        var wrap = document.createElement("div");
        var rows = "";
        for (var rowNo = 1; rowNo <= 24; rowNo++) {{
          rows += '<div class="sheet-row' + (rowNo === 24 ? " sheet-row-last" : "") + '" data-row="' + rowNo + '"></div>';
        }}
        wrap.innerHTML = '<div class="face lined-page inner-face"><div class="lined-frame">' + rows + '</div><div class="lined-page-body" data-flow="pad-' + pageNo + '" data-flow-role="source" data-flow-order="' + pageNo + '"></div><div class="page-num-bar"><div class="page-num ' + (pageNo % 2 ? "odd" : "even") + '">' + arabicPageNo(pageNo) + "</div></div></div>";
        return wrap.firstChild;
      }}
      function assembleBooklet() {{
        var source = document.getElementById("print-faces");
        var root = document.getElementById("booklet-root");
        if (!source || !root) return;
        var faces = Array.prototype.slice.call(source.querySelectorAll(":scope > .face"));
        var back = faces.length ? faces[faces.length - 1] : null;
        var innerCount = 0;
        faces.forEach(function (face) {{
          if (face.querySelector(".page-num")) innerCount += 1;
        }});
        var total = faces.length;
        var pad = (4 - (total % 4)) % 4;
        if (back && pad) {{
          for (var i = 0; i < pad; i++) {{
            var blankWrap = document.createElement("div");
            blankWrap.innerHTML = '<div class="face blank-face"></div>';
            source.insertBefore(blankWrap.firstChild, back);
          }}
          faces = Array.prototype.slice.call(source.querySelectorAll(":scope > .face"));
        }}
        var group = document.body.getAttribute("data-print-group") || "full";
        var sheets = [];
        var sheetCount = faces.length / 4;
        for (var s = 0; s < sheetCount; s++) {{
          sheets.push({{left: faces[2 * s], right: faces[faces.length - 1 - 2 * s], side: "خارجي"}});
          sheets.push({{left: faces[faces.length - 2 - 2 * s], right: faces[2 * s + 1], side: "داخلي"}});
        }}
        root.innerHTML = "";
        sheets.forEach(function (spec, index) {{
          var text = (spec.left.innerText || "") + " " + (spec.right.innerText || "");
          var investigation = /محضر تحقيق|إثبات حالة|إثبات غياب|إقرار|محضر استلام|سند استلام/.test(text);
          var chief = /ملف إستكمال|تعليمات|الرسم الكروكي|محضر البلاغ|محضر الرأي/.test(text) || spec.left.classList.contains("cover") || spec.right.classList.contains("cover") || spec.left.classList.contains("back-cover") || spec.right.classList.contains("back-cover") || spec.left.classList.contains("instructions") || spec.right.classList.contains("instructions");
          if (group === "investigation" && !investigation) return;
          if (group === "chief" && !chief) return;
          var sheet = document.createElement("section");
          sheet.className = "sheet-a3";
          var left = document.createElement("div");
          left.className = "slot left";
          var right = document.createElement("div");
          right.className = "slot right";
          left.appendChild(spec.left);
          right.appendChild(spec.right);
          sheet.appendChild(left);
          sheet.appendChild(right);
          root.appendChild(sheet);
        }});
        source.style.display = "none";
      }}
      window.addEventListener("resize", fitPreview);
      if (window.visualViewport) window.visualViewport.addEventListener("resize", fitPreview);
      window.addEventListener("load", fitPreview);
      window.addEventListener("beforeprint", function () {{ document.body.style.zoom = "1"; }});
      window.addEventListener("afterprint", fitPreview);
      function scheduleLockedBoot() {{
        if (window.__estidlalBootScheduled) return;
        window.__estidlalBootScheduled = true;
        function runOnce() {{
          if (window.__estidlalPaginated) return;
          bootPrint();
        }}
        function afterFonts() {{
          setTimeout(runOnce, 300);
        }}
        if (document.fonts && document.fonts.ready) {{
          document.fonts.ready.then(afterFonts);
          setTimeout(afterFonts, 1200);
        }} else setTimeout(runOnce, 300);
      }}
      scheduleLockedBoot();
    }})();
  </script>
</body>
</html>
"""


def build_a4_html(case: dict[str, Any], settings: dict[str, Any]) -> str:
    faces = build_faces(case, settings)
    sheets = "".join(f'<section class="sheet-a4">{face}</section>' for face in faces)
    return _document("طباعة ملف الاستدلال — A4 متسلسلة", sheets, "a4")


def build_a3_html(case: dict[str, Any], settings: dict[str, Any], group: str = "full") -> str:
    faces = build_faces(case, settings)
    source = '<div id="print-faces">' + "".join(faces) + "</div><div id='booklet-root'></div>"
    note = (
        "<div class='toolbar' style='position:static;background:#333;'>"
        "<div>للطباعة المزدوجة اختر A3 عرضي وقلب الحافة القصيرة (Short-Edge Flip) ثم التدبيس الوسطي.</div>"
        "</div>"
    )
    return _document("طباعة ملف الاستدلال — ملزمة A3", note + source, "a3", print_group=group)


def build_preview_html(case: dict[str, Any], settings: dict[str, Any], mode: str) -> str:
    if mode == "a3_investigation":
        return build_a3_html(case, settings, group="investigation")
    if mode == "a3_chief":
        return build_a3_html(case, settings, group="chief")
    if mode in {"a3", "a3_full"}:
        return build_a3_html(case, settings, group="full")
    return build_a4_html(case, settings)
