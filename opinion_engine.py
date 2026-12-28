# -*- coding: utf-8 -*-
"""محرك الرأي والمسؤولية بالترتيب النظامي المعتمد."""

from __future__ import annotations

from typing import Any

from road_terms import normalize_road_terms
from traffic_law_db import (
    SPEED_BANDS_8A,
    SPEED_BANDS_8B,
    TRAFFIC_LAW_BY_ID,
    TRAFFIC_STATUTORY_TEXTS,
    violation_text,
)

OPINION_PREAMBLE = (
    "بعد المعاينة واستكمال إجراءات الاستدلال، واستناداً إلى المادة (60) من نظام المرور "
    "والفقرة (60/2) من لائحته التنفيذية، تتحدد مسؤولية الحادث على النحو الآتي:"
)
DECEASED_ADMIN_LINE = (
    "علماً بأن المخالفات المرورية الإدارية تسقط عن المتوفى بموجب المادة (79/2) من نظام المرور، "
    "دون إخلال بما يتقرر للحقوق الخاصة شرعاً ونظاماً."
)
INSURANCE_OWNER_LINE = (
    "المادة (8/ج) من نظام المرور والفقرة (3) من جدول المخالفات رقم (1) الملحق بالنظام، "
    "والتي تنص على: ( يلزم كل مالك مركبة بالتأمين على مركبته، وتحدد اللائحة الأحكام المنظمة لذلك )، "
    "وذلك بصفته مالكاً للمركبة لعدم وجود تأمين سارٍ لها."
)
INSURANCE_ADMIN_LINE = (
    "مخالفة مرورية إدارية لعدم وجود تأمين سارٍ على مالك المركبة بموجب المادة (8/ج) من نظام المرور "
    "والفقرة (3) من جدول المخالفات رقم (1) الملحق بالنظام، دون إعمال تضامن المادة (17) "
    "والفقرة (17/1) من اللائحة التنفيذية؛ إذ لم تترتب على سائقها نسبة مسؤولية في وقوع الحادث."
)
SPEED_ADMIN_LINE = (
    "مخالفة مرورية إدارية لتجاوز السرعة النظامية بموجب المادة (68) من نظام المرور، "
    "باستقلال عن سبب وقوع الحادث ودون تحميل السائق نسبة من مسؤولية وقوعه."
)
OWNERSHIP_OWNER = "السائق هو مالك المركبة"
OWNERSHIP_NOT_OWNER = "السائق ليس مالكاً للمركبة"
TAADDI_NONE = "لا يوجد — انتفاء صور التعدي والتفريط"
TAADDI_OPTIONS = (
    TAADDI_NONE,
    "قيادة تحت تأثير مسكر/مخدر",
    "تفحيط",
    "تجاوز إشارة حمراء",
    "سير عكس الاتجاه",
    "قيادة مركبة خالية من المكابح أو الأنوار ليلاً",
)
PARTY_ORDS = (
    "أولاً",
    "ثانياً",
    "ثالثاً",
    "رابعاً",
    "خامساً",
    "سادساً",
    "سابعاً",
    "ثامناً",
    "تاسعاً",
    "عاشراً",
)
VEHICLE_ORDS = (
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
LETTER_MARKS = (
    "أ",
    "ب",
    "ج",
    "د",
    "هـ",
    "و",
    "ز",
    "ح",
    "ط",
    "ي",
    "ك",
    "ل",
    "م",
    "ن",
    "س",
    "ع",
    "ف",
    "ص",
    "ق",
    "ر",
    "ش",
    "ت",
    "ث",
    "خ",
    "ذ",
    "ض",
    "ظ",
    "غ",
)
_NON_DRIVER_MARKERS = ("راكب", "مرافق", "مشاة", "عابر", "شاهد", "ممتلكات")
_ANIMAL_MARKERS = ("50/1/9", "حيوانات", "حيوان سائب", "الحيوانات السائبة")
SINGLE_RATIO_FULL = "قائد المركبة (100%) — مسؤولية كاملة (حادث طرف واحد)"
SINGLE_RATIO_NONE = "قائد المركبة (0%) — عارض مفاجئ / سبب خارجي لا يد للسائق فيه"


def _text(value: Any) -> str:
    return str(value or "").strip()


def _int(value: Any) -> int:
    try:
        if value is None or value == "":
            return 0
        return int(float(str(value).strip()))
    except (TypeError, ValueError):
        return 0


def party_role_text(party: dict[str, Any] | None) -> str:
    row = party or {}
    return _text(row.get("المشاركة") or row.get("role"))


def is_companion_party(party: dict[str, Any] | None) -> bool:
    role = party_role_text(party)
    return "مرافق" in role or "راكب" in role


def is_pedestrian_party_row(party: dict[str, Any] | None) -> bool:
    role = party_role_text(party)
    return "مشاة" in role or "عابر" in role or "ماش" in role


def is_witness_party(party: dict[str, Any] | None) -> bool:
    return "شاهد" in party_role_text(party)


def is_property_party(party: dict[str, Any] | None) -> bool:
    role = party_role_text(party)
    return "ممتلكات" in role or "صاحب ممتلكات" in role


def is_driver_party(party: dict[str, Any]) -> bool:
    role = party_role_text(party)
    if not role:
        return True
    if is_companion_party(party) or is_pedestrian_party_row(party) or is_witness_party(party) or is_property_party(party):
        return False
    return not any(marker in role for marker in _NON_DRIVER_MARKERS)


def _named_party(party: dict[str, Any] | None) -> bool:
    row = party or {}
    return bool(_text(row.get("الاسم") or row.get("name")) or _text(row.get("الهوية") or row.get("id_number")))


def _active_party(party: dict[str, Any] | None) -> bool:
    row = party or {}
    return isinstance(row, dict) and (_named_party(row) or bool(party_role_text(row)))


def driver_party_rows(parties: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    return [row for row in parties or [] if _active_party(row) and is_driver_party(row)]


def pedestrian_party_rows(parties: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    return [row for row in parties or [] if _active_party(row) and is_pedestrian_party_row(row)]


def companion_party_rows(parties: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    return [row for row in parties or [] if _active_party(row) and is_companion_party(row)]


def real_vehicle_rows(vehicles: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    rows = []
    for vehicle in vehicles or []:
        if not isinstance(vehicle, dict):
            continue
        blob = " ".join(
            _text(vehicle.get(key))
            for key in ("نوع المركبة", "vehicle_type", "رقم اللوحة", "plate", "plate_no", "الرقم التسلسلي", "serial_no")
        )
        if blob.strip():
            rows.append(vehicle)
    return rows


def liability_case_kind(parties: list[dict[str, Any]] | None, vehicles: list[dict[str, Any]] | None = None) -> str:
    """single: سائق واحد بلا مشاة. pedestrian: سائق ومركبة واحدة مع مشاة. multi: غير ذلك."""
    drivers = driver_party_rows(parties)
    pedestrians = pedestrian_party_rows(parties)
    vehicles_n = len(real_vehicle_rows(vehicles))
    if len(drivers) <= 1 and not pedestrians and vehicles_n <= 1:
        return "single"
    if len(drivers) == 1 and pedestrians and vehicles_n <= 1:
        return "pedestrian"
    return "multi"


def _health_label(party: dict[str, Any] | None) -> str:
    health = _text((party or {}).get("الحالة") or (party or {}).get("health_status") or (party or {}).get("health"))
    if "متوف" in health or "وفاة" in health:
        return "متوفى"
    if "مصاب" in health:
        return "مصاب"
    return "سليم"


def _waiver_recorded(party: dict[str, Any], declarations: dict[str, Any] | None) -> bool:
    name = _text(party.get("الاسم") or party.get("name"))
    ident = _text(party.get("الهوية") or party.get("id_number"))
    data = declarations or {}
    injured = data.get("injured") or data.get("injuries") or data.get("injured_waivers") or []
    if isinstance(injured, dict):
        injured = [injured]
    for row in injured:
        if not isinstance(row, dict):
            continue
        same = (name and _text(row.get("injured_name") or row.get("name")) == name) or (
            ident and _text(row.get("injured_id") or row.get("id_number")) == ident
        )
        if same and (row.get("enabled") is not False) and _text(row.get("waiver_text") or row.get("waived_to") or "تنازل"):
            if row.get("enabled") or _text(row.get("waiver_text")):
                return True
    heirs = data.get("heirs") or data.get("heirs_waiver") or {}
    if isinstance(heirs, dict) and heirs.get("enabled"):
        deceased = _text(heirs.get("deceased_name"))
        if not deceased or deceased == name:
            return True
    blob = _text(party.get("الحق الخاص") or party.get("waiver") or party.get("تنازل"))
    return "تنازل" in blob or "قناعة" in blob


def companion_opinion_paragraph(
    party: dict[str, Any],
    vehicle: dict[str, Any] | None = None,
    declarations: dict[str, Any] | None = None,
) -> str:
    name = _text(party.get("الاسم") or party.get("name")) or "غير مسمى"
    ident = _text(party.get("الهوية") or party.get("id_number") or party.get("national_id"))
    ident_bit = f" حامل الهوية رقم ({ident})" if ident else ""
    veh = vehicle_label(vehicle)
    plate = _text((vehicle or {}).get("رقم اللوحة") or (vehicle or {}).get("plate") or (vehicle or {}).get("plate_no"))
    plate_bit = f" لوحة ({plate})" if plate else ""
    health = _health_label(party)
    rights = (
        "وقد دُوّن في ملف الاستدلال تنازل أو قناعة ذوي الشأن في الحق الخاص."
        if _waiver_recorded(party, declarations)
        else "والحق الخاص قائم لم يُبت فيه."
    )
    role = "المرافق" if "مرافق" in party_role_text(party) else "الراكب"
    return (
        f"{role} / {name}{ident_bit} كان مرافقاً داخل المركبة ({veh}{plate_bit}) "
        f"ولا تترتب عليه مسؤولية مرورية في وقوع الحادث، وحالته الصحية {health}. {rights}"
    )


def companion_opinion_paragraphs(
    parties: list[dict[str, Any]] | None,
    vehicles: list[dict[str, Any]] | None = None,
    declarations: dict[str, Any] | None = None,
) -> list[str]:
    vehicles = real_vehicle_rows(vehicles) or [row for row in vehicles or [] if isinstance(row, dict)]
    lines = []
    for party in companion_party_rows(parties):
        index = 0
        try:
            index = int(party.get("vehicle_index") or 0)
        except (TypeError, ValueError):
            index = 0
        vehicle = vehicles[index] if 0 <= index < len(vehicles) else (vehicles[0] if vehicles else {})
        lines.append(companion_opinion_paragraph(party, vehicle, declarations))
    return lines


def driver_is_owner(ownership: Any) -> bool:
    text = _text(ownership)
    if not text:
        return True
    if any(token in text for token in ("ليس مالكاً", "ليس مالك", "غير المالك", "غير مالك", "مفوض", "مملوكة للغير", "للغير")):
        return False
    return True


def vehicle_uninsured(vehicle: dict[str, Any] | None) -> bool:
    if not isinstance(vehicle, dict):
        return False
    ins = _text(vehicle.get("التأمين") or vehicle.get("insurance_status") or vehicle.get("insurance"))
    return any(token in ins for token in ("غير مؤمن", "غير مؤمنة", "منته"))


def party_deceased(party: dict[str, Any]) -> bool:
    health = _text(party.get("الحالة") or party.get("health_status") or party.get("health") or party.get("الحالة الصحية"))
    return "متوف" in health


def vehicle_label(vehicle: dict[str, Any] | None) -> str:
    if not isinstance(vehicle, dict):
        return "غير محدد"
    kind = _text(vehicle.get("نوع المركبة") or vehicle.get("type"))
    model = _text(vehicle.get("الموديل") or vehicle.get("الطراز") or vehicle.get("model"))
    joined = " ".join(part for part in (kind, model) if part)
    return joined or "غير محدد"


def match_speed_band(limit: Any, actual: Any) -> dict[str, Any] | None:
    road = _int(limit)
    driven = _int(actual)
    if road <= 0 or driven <= 0:
        return None
    excess = driven - road
    if excess <= 0:
        return None
    table = "8/ب" if road >= 140 else "8/أ"
    bands = SPEED_BANDS_8B if table == "8/ب" else SPEED_BANDS_8A
    ceiling = 30 if table == "8/ب" else 50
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
        "over_ceiling": excess > ceiling,
        "road_phrase": (
            "الطرق المحددة سرعتها بـ (140 كلم/ساعة)"
            if table == "8/ب"
            else "الطرق المحددة سرعتها بـ (120 كلم/ساعة فأقل)"
        ),
    }


def _article_is_animal(article: dict[str, Any]) -> bool:
    blob = " ".join(
        [
            _text(article.get("id")),
            _text(article.get("label")),
            " ".join(str(key) for key in (article.get("statuteKeys") or [])),
        ]
    )
    return any(marker in blob for marker in _ANIMAL_MARKERS)


def _statute_quote(article: dict[str, Any]) -> str:
    keys = [str(key) for key in (article.get("statuteKeys") or [])]
    for key in reversed(keys):
        text = _text(TRAFFIC_STATUTORY_TEXTS.get(key))
        if text:
            return text
    table = article.get("violationTable")
    para = article.get("violationParagraph")
    table_text = violation_text(table, para) if table and para else ""
    if table_text:
        return table_text
    return _text(article.get("resultPoint") or article.get("label"))


def format_violation_line(article_id: str) -> str:
    article = TRAFFIC_LAW_BY_ID.get(article_id) or {}
    if not article:
        return ""
    keys = [str(key) for key in (article.get("statuteKeys") or [])]
    system_key = next((key for key in keys if "/" not in key or key in {"8/ج", "79/2"}), keys[0] if keys else "")
    reg_key = next((key for key in keys if "/" in key and key not in {"8/ج", "79/2"}), "")
    bits = []
    if system_key:
        bits.append(f"المادة ({system_key}) من نظام المرور")
    if reg_key:
        bits.append(f"الفقرة ({reg_key}) من اللائحة التنفيذية")
    table = _text(article.get("violationTable"))
    para = _text(article.get("violationParagraph"))
    if table and para:
        bits.append(f"الفقرة ({para}) من جدول المخالفات رقم ({table}) الملحق بالنظام")
    head = " و".join(bits) if bits else _text(article.get("code") or article.get("label"))
    quote = _statute_quote(article)
    return f"{head}، والتي تنص على: ( {quote} )."


def format_speed_line(band: dict[str, Any], proof: str = "إفادته") -> str:
    if not band or not band.get("para"):
        return ""
    proof_word = "الرصد الفني" if "رصد" in _text(proof) else "إفادته"
    return (
        f"المادة (68) من نظام المرور والفقرة (8) من المادة (68) والفقرة ({band['para']}) "
        f"من جدول المخالفات رقم ({band['table']}) الملحق بالنظام، "
        f"والتي تنص على: ( {band['body']} )؛ وذلك حسب {proof_word} بقيادة مركبته بسرعة "
        f"({band['actual']}) كلم/ساعة على طريق محددة سرعته النظامية بـ ({band['limit']}) كلم/ساعة."
    )


def ownership_insurance_ruling(vehicle_ordinal: str, vehicle: dict[str, Any] | None = None) -> str:
    row = vehicle or {}
    owner_name = _text(row.get("owner_name") or row.get("اسم المالك"))
    owner_id = _text(row.get("owner_id") or row.get("هوية المالك"))
    auth_status = _text(row.get("auth_status") or row.get("authorization") or row.get("حالة التفويض"))
    owner_bit = ""
    if owner_name or owner_id:
        owner_bit = " ومالكها"
        if owner_name:
            owner_bit += f" / {owner_name}"
        if owner_id:
            owner_bit += f" حامل الهوية رقم ({owner_id})"
        if auth_status:
            owner_bit += f" وحالة التفويض ({auth_status})"
        owner_bit += "،"
    return (
        f"حكم ملكية وتأمين المركبة{(' ' + vehicle_ordinal) if _text(vehicle_ordinal) else ''}: حيث إن قائد المركبة ليس مالكاً لها{owner_bit} والمركبة غير مؤمنة وقت الحادث، "
        "فتثبت مخالفة عدم وجود تأمين سارٍ للمركبة على مالك المركبة بموجب المادة (8/ج) من نظام المرور "
        "التي تنص على: ( يلزم كل مالك مركبة بالتأمين على مركبته، وتحدد اللائحة الأحكام المنظمة لذلك ) "
        "والفقرة (3) من جدول المخالفات رقم (1) الملحق بالنظام، مع قيام مسؤولية وتضامن مالك المركبة مع سائقها "
        "فيما يترتب على الحادث من التزامات وحقوق استناداً للمادة (17) والفقرة (17/1) من اللائحة التنفيذية لنظام المرور، "
        "وفق ما تقرره المحكمة المختصة."
    )


def _driver_slots(parties: list[dict[str, Any]], vehicles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    slots = []
    vehicle_index = 0
    for party in parties:
        if not isinstance(party, dict):
            continue
        name = _text(party.get("الاسم") or party.get("name"))
        if not name and not _text(party.get("الهوية")):
            continue
        if not is_driver_party(party):
            continue
        vehicle = vehicles[vehicle_index] if vehicle_index < len(vehicles) else {}
        vehicle_index += 1
        slots.append({"party": party, "vehicle": vehicle if isinstance(vehicle, dict) else {}, "name": name or "غير مسمى"})
    return slots


def build_structured_opinion(payload: dict[str, Any]) -> str:
    parties = [row for row in (payload.get("parties") or []) if isinstance(row, dict)]
    vehicles = [row for row in (payload.get("vehicles") or []) if isinstance(row, dict)]
    controls = payload.get("controls") or {}
    road_speed = _int(payload.get("road_speed") or controls.get("road_speed"))
    destination = _text(payload.get("destination") or "النيابة العامة")
    detail = _text(payload.get("destination_detail"))
    target = destination if not detail else f"{destination} — {detail}"
    taaddi_selected = [
        item
        for item in (controls.get("taaddi_forms") or [])
        if _text(item) and _text(item) != TAADDI_NONE
    ]
    lines = [OPINION_PREAMBLE]
    slots = _driver_slots(parties, vehicles)
    case_kind = liability_case_kind(parties, vehicles)
    single_vehicle = case_kind == "single"
    speed_rows = []
    insurance_rulings = []
    for index, slot in enumerate(slots):
        party = slot["party"]
        vehicle = slot["vehicle"]
        control = (controls.get("drivers") or {}).get(str(index)) or (controls.get("drivers") or {}).get(index) or {}
        ratio = _int(control.get("ratio"))
        ownership = _text(control.get("ownership")) or (
            OWNERSHIP_OWNER if driver_is_owner(vehicle.get("ملكية المركبة")) else OWNERSHIP_NOT_OWNER
        )
        owner = ownership == OWNERSHIP_OWNER or (
            ownership != OWNERSHIP_NOT_OWNER and driver_is_owner(ownership or vehicle.get("ملكية المركبة"))
        )
        ordinal = PARTY_ORDS[index] if index < len(PARTY_ORDS) else str(index + 1)
        veh_ord = "" if single_vehicle else (VEHICLE_ORDS[index] if index < len(VEHICLE_ORDS) else str(index + 1))
        veh_desc = vehicle_label(vehicle)
        driver_label = f"قائد المركبة ({veh_desc})" if single_vehicle else f"قائد المركبة {veh_ord} ({veh_desc})"
        name = slot["name"]
        speed = _int(control.get("speed"))
        band = match_speed_band(road_speed, speed)
        speed_row = None
        if band and band.get("para"):
            speed_row = {**band, "name": name, "veh_ord": veh_ord, "proof": control.get("proof") or "إفادته"}
        elif speed > 0 and road_speed > 0 and speed > road_speed:
            speed_row = {
                **(band or {}),
                "excess": speed - road_speed,
                "limit": road_speed,
                "actual": speed,
                "over_ceiling": (speed - road_speed) > (30 if road_speed >= 140 else 50),
                "ceiling": 30 if road_speed >= 140 else 50,
                "road_phrase": (
                    "الطرق المحددة سرعتها بـ (140 كلم/ساعة)"
                    if road_speed >= 140
                    else "الطرق المحددة سرعتها بـ (120 كلم/ساعة فأقل)"
                ),
                "name": name,
                "veh_ord": veh_ord,
                "proof": control.get("proof") or "إفادته",
            }
        if speed_row:
            speed_rows.append(speed_row)
        deceased = party_deceased(party)
        owner_deceased = deceased and owner
        qualification = _text(party.get("التأهيل") or party.get("license_status") or party.get("license_type"))
        if ratio <= 0:
            if single_vehicle:
                zero_reason = "لثبوت أن سبب الحادث عارض مفاجئ أو سبب خارجي لا يد لقائد المركبة فيه"
            else:
                zero_reason = "لثبوت التزامه بمساره النظامي وعدم ثبوت خطأ مروري مسبب للحادث من جانبه"
            lines.append(
                f"{ordinal}: عدم تحميل {driver_label} / {name} "
                f"أي نسبة من مسؤولية وقوع الحادث (0%)؛ {zero_reason}."
            )
            if speed_row and not deceased:
                proof = "الرصد الفني" if "رصد" in _text(speed_row.get("proof")) else "إفادته"
                lines.append(
                    f"{SPEED_ADMIN_LINE} وذلك حسب {proof} بسرعة ({speed_row.get('actual')}) كلم/ساعة "
                    f"على طريق محددة سرعته النظامية بـ ({speed_row.get('limit')}) كلم/ساعة."
                )
            if vehicle_uninsured(vehicle) and not owner_deceased:
                lines.append(INSURANCE_ADMIN_LINE)
            if deceased and (speed_row or (vehicle_uninsured(vehicle) and owner)):
                lines.append(DECEASED_ADMIN_LINE)
        else:
            lines.append(
                f"{ordinal}: تحديد المسؤولية بنسبة ({ratio}%) على {driver_label} / {name}؛ "
                "وذلك للمخالفات النظامية الآتية:"
            )
            items: list[str] = []
            selected_ids = [str(item) for item in (control.get("violations") or []) if str(item).strip()]
            for article_id in selected_ids:
                if article_id in {"art_8_c"}:
                    continue
                line = format_violation_line(article_id)
                if line and line not in items:
                    items.append(line)
            if speed_row:
                speed_line = format_speed_line(speed_row, _text(control.get("proof") or "إفادته"))
                if not speed_line:
                    proof = "الرصد الفني" if "رصد" in _text(control.get("proof")) else "إفادته"
                    table = speed_row.get("table") or ("8/ب" if road_speed >= 140 else "8/أ")
                    speed_line = (
                        f"المادة (68) من نظام المرور وجدول المخالفات رقم ({table}) الملحق بالنظام؛ "
                        f"وذلك حسب {proof} بقيادة مركبته بسرعة ({speed_row.get('actual')}) كلم/ساعة "
                        f"على طريق محددة سرعته النظامية بـ ({speed_row.get('limit')}) كلم/ساعة."
                    )
                if speed_line not in items:
                    items.append(speed_line)
            if vehicle_uninsured(vehicle) and owner:
                items.append(INSURANCE_OWNER_LINE)
            elif vehicle_uninsured(vehicle) and not owner:
                insurance_rulings.append(ownership_insurance_ruling(veh_ord, vehicle))
            for letter_index, item in enumerate(items):
                mark = LETTER_MARKS[letter_index] if letter_index < len(LETTER_MARKS) else str(letter_index + 1)
                lines.append(f"{mark}. {item}")
        if qualification:
            lines.append(f"وبفحص أهلية {driver_label} / {name} للقيادة تبيّن أن تأهيله المدون: {qualification}.")
        if single_vehicle:
            ins_status = _text(vehicle.get("التأمين") or vehicle.get("insurance_status") or vehicle.get("insurance")) or "غير مدون"
            own_status = ownership or _text(vehicle.get("ملكية المركبة")) or "غير مدونة"
            auth_status = _text(vehicle.get("auth_status") or vehicle.get("authorization") or vehicle.get("حالة التفويض"))
            auth_bit = f"، وحالة التفويض ({auth_status})" if auth_status else ""
            if speed > 0:
                speed_bit = f"، والسرعة المدونة ({speed}) كلم/ساعة"
                if road_speed > 0:
                    speed_bit += f" مقابل سرعة طريق ({road_speed}) كلم/ساعة"
            else:
                speed_bit = "، ولم تُثبت سرعة فعلية مخالفة"
            lines.append(
                f"وبفحص مركبة {driver_label} تبيّن أن تأمينها ({ins_status}) وفق المادة (8/ج) من نظام المرور، "
                f"وأن ملكيتها ({own_status}){auth_bit}{speed_bit}."
            )
        if deceased and ratio > 0:
            lines.append(DECEASED_ADMIN_LINE)
    lines.extend(companion_opinion_paragraphs(parties, vehicles, payload.get("declarations") if isinstance(payload.get("declarations"), dict) else {}))
    lines.extend(insurance_rulings)
    lines.append(_taaddi_paragraph(speed_rows, taaddi_selected, road_speed))
    lines.append(f"ويُحال هذا الملف إلى {target} لاستكمال ما يلزم نظاماً.")
    text = "\n".join(line for line in lines if _text(line))
    return normalize_road_terms(text.replace("إدانة", "تحديد المسؤولية"))


def _taaddi_paragraph(speed_rows: list[dict[str, Any]], forms: list[str], road_speed: int) -> str:
    established = [row for row in speed_rows if row.get("over_ceiling")]
    head = (
        "التكييف النظامي للتعدي والتفريط (المادة 62): وبفحص وقائع الحادث استناداً إلى المادة (62) من نظام المرور "
        "والفقرة (62/1) من لائحته التنفيذية، "
    )
    if established or forms:
        bits = []
        for row in established:
            veh_bit = f" {row.get('veh_ord')}" if _text(row.get("veh_ord")) else ""
            bits.append(
                f"تجاوز السرعة من قائد المركبة{veh_bit} / {row.get('name')} "
                f"بواقع ({row.get('excess')}) كلم/ساعة فوق سرعة الطريق المحددة بـ ({row.get('limit')}) كلم/ساعة، "
                f"وهو ما زاد على ({row.get('ceiling')}) كلم/ساعة في {row.get('road_phrase')}"
            )
        bits.extend(forms)
        reason = "، و".join(bits)
        return head + f"تبيّن ثبوت حالة تعدٍّ أو تفريط موجبة للوصف الجنائي المشدد في هذه القضية؛ وذلك لـ{reason}، وذلك وفق حكم المادة (62) من نظام المرور."
    under = [row for row in speed_rows if _int(row.get("excess")) > 0 and not row.get("over_ceiling")]
    if under:
        clauses = []
        for row in under:
            proof = "الرصد الفني" if "رصد" in _text(row.get("proof")) else "المقرّ به"
            veh_bit = f" {row.get('veh_ord')}" if _text(row.get("veh_ord")) else ""
            clauses.append(
                f"مقدار تجاوز السرعة {proof} من قائد المركبة{veh_bit} / {row.get('name')} "
                f"(بواقع {row.get('excess')} كلم/ساعة فوق سرعة الطريق المحددة بـ {row.get('limit')} كلم/ساعة) "
                f"لم يتجاوز الحد النظامي الموجب للتعدي والتفريط في {row.get('road_phrase')} "
                f"وهو ما زاد على ({row.get('ceiling')}) كلم/ساعة"
            )
        joined = "، و".join(clauses)
        return (
            head
            + "تبيّن انتفاء حالات التعدي أو التفريط الموجبة للوصف الجنائي المشدد في هذه القضية؛ إذ إن "
            + joined
            + "، كما خلت الواقعة من سائر صور التعدي والتفريط المنصوص عليها نظاماً."
        )
    road_note = ""
    if road_speed > 0:
        road_note = "إذ لم يثبت تجاوز للسرعة النظامية، و"
    return (
        head
        + "تبيّن انتفاء حالات التعدي أو التفريط الموجبة للوصف الجنائي المشدد في هذه القضية؛ "
        + road_note
        + "خلت الواقعة من سائر صور التعدي والتفريط المنصوص عليها نظاماً."
    )


def opinion_print_lines(text: str) -> list[str]:
    return [normalize_road_terms(line.strip()) for line in str(text or "").splitlines() if line.strip()]
