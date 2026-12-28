# -*- coding: utf-8 -*-
"""بنك أسئلة التحقيق العميق ونماذج الإقرارات الرسمية لملف الاستدلال."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from road_terms import normalize_road_terms

INVESTIGATION_SCENARIOS = [
    "تصادم مركبتين — انحراف وتغيير مسار",
    "تصادم مركبتين — تقاطع وأولوية مرور",
    "تصادم من الخلف — عدم ترك مسافة أمان",
    "تصادم وجهاً لوجه — تجاوز خاطئ وعكس سير",
    "حادث دهس مشاة",
    "حادث مروري نتج عنه وفاة",
    "حادث مروري نتج عنه إصابات",
    "حادث انقلاب ذاتي",
    "اصطدام بجسم ثابت وممتلكات عامة",
    "حادث مع هروب من الموقع",
    "قيادة مركبة بدون رخصة — استجواب السائق ومالك المركبة",
    "اصطدام بحيوان سائب",
    "إفادة شاهد عيان",
]

FILE_STATUS_DRAFT = "مسودة — قيد استدلال ضابط الخفر"
FILE_STATUS_REFERRED = "محال إلى رئيس الحوادث — بانتظار الرأي والمسؤولية"
FILE_STATUS_APPROVED = "معتمد ومُقفل — جاهز للرفع"

CONVICTION_OPTIONS = [
    "مقتنع بنسبة المسؤولية والإجراء المروري المتخذ",
    "غير مقتنع بنسبة المسؤولية ويطلب إحالة الاعتراض لجهة الاختصاص",
]
LEGACY_CONVICTION_MAP = {
    "مقتنع بالإجراء المبدئي": CONVICTION_OPTIONS[0],
    "غير مقتنع ويطلب الإحالة لجهة الاختصاص": CONVICTION_OPTIONS[1],
}
PROCEDURE_RECEIPT_ITEMS = [
    "إشعار مراجعة وتقدير أضرار",
    "خطاب إطلاق سراح المركبة",
    "وثائق المركبة والإثباتات الشخصية",
    "لم يستلم شيئاً لبقاء المركبة بالحجز",
]
BODY_RELATION_FATHER = "والد المتوفى (ولي الدم)"
BODY_RELATION_AGENT = "وكيل شرعي عن ورثة المتوفى"
BODY_RELATION_DELEGATE = "مفوض رسمي عن ذوي المتوفى المقيم"
BODY_RELATION_OPTIONS = [
    BODY_RELATION_FATHER,
    "ابن المتوفى البالغ",
    "شقيق المتوفى",
    "عم المتوفى",
    "زوج المتوفاة",
    BODY_RELATION_AGENT,
    BODY_RELATION_DELEGATE,
]
DEATH_CONVICTION_YES = (
    "مقتنع تاماً بأن الوفاة ناتجة عن الحادث المروري قضاءً وقدراً دون شبهة جنائية ولا يطلب التشريح"
)
DEATH_CONVICTION_NO = "غير مقتنع ويشتبه بوجود شبهة جنائية ويطلب إحالة الجثمان للطب الشرعي"
DEATH_CONVICTION_OPTIONS = [DEATH_CONVICTION_YES, DEATH_CONVICTION_NO]
PRIVATE_RIGHT_OPTIONS = [
    "المطالبة بالحق الخاص شرعاً أمام المحكمة المختصة",
    "الاحتفاظ بالحق الخاص لحين اجتماع الورثة والفصل الشرعي",
    "التنازل التام لوجه الله تعالى عن الحق الخاص",
]
BODY_PLACE_OPTIONS = [
    "مقر قسم المرور",
    "ثلاجة الموتى بالمستشفى",
]
BODY_RECEIPT_TITLE = "إقرار قناعة بسبب الوفاة وسند استلام جثمان"
PROCEDURE_RECEIPT_TITLE = "إقرار قناعة بالإجراء المروري وسند استلام"
BODY_HOLD_WARNING = (
    "⚠️ تنبيه إجرائي: عند عدم القناعة بسبب الوفاة يُتحفظ على الجثمان بالثلاجة "
    "ويُحال الملف فوراً للنيابة العامة والطب الشرعي ولا يُسلّم للدفن."
)

REFERRAL_DESTINATIONS = [
    "النيابة العامة",
    "إدارة مرور منطقة جازان",
]

CLOSING_QUESTION = "هل لديك أقوال أخرى؟"
NARRATIVE_QUESTION = "اشرح كيف وقع الحادث بالتفصيل؟"
IDENTITY_QUESTION = (
    "ما اسمك الكامل وجنسيتك ورقم هويتك وعمرك ومهنتك ومقر سكنك ورقم جوالك؟"
)

STATEMENT_PLACES = [
    "مقر قسم المرور",
    "المستشفى — انتقال ميداني",
    "موقع الحادث",
]
HOSPITAL_WARDS = [
    "قسم الطوارئ",
    "قسم التنويم",
    "العناية المركزة",
]
AUTH_MODES = [
    "توقيع وبصمة ورقية بعد الطباعة (في المكتب)",
    "توقيع لمسي على شاشة الجوال + بصمة إلكترونية (قارئ OTG)",
    "توقيع لمسي على شاشة الجوال + مسح بصمة بالكاميرا (تصفية تلقائية)",
    "تعذر التوقيع والبصمة للحالة الصحية للمصاب",
]
UNABLE_REASONS = [
    "إصابة باليدين",
    "ضمادات تمنع التوقيع والبصمة",
    "حالة حرجة",
]
WITNESS_ROLES = [
    "طبيب مناوب",
    "ممرض مناوب",
    "مرافق",
]
DEFAULT_HOSPITAL = "مستشفى العارضة العام"
PLACE_HOSPITAL = STATEMENT_PLACES[1]
MODE_PAPER = AUTH_MODES[0]
MODE_TOUCH_OTG = AUTH_MODES[1]
MODE_TOUCH_CAMERA = AUTH_MODES[2]
MODE_UNABLE = AUTH_MODES[3]


def empty_capture() -> dict[str, Any]:
    return {
        "place": STATEMENT_PLACES[0],
        "hospital_name": DEFAULT_HOSPITAL,
        "hospital_ward": HOSPITAL_WARDS[0],
        "bed_or_file": "",
        "health_note": "",
        "auth_mode": MODE_PAPER,
        "signature_png": "",
        "fingerprint_png": "",
        "unable_reason": UNABLE_REASONS[0],
        "unable_detail": "",
        "witness_name": "",
        "witness_role": WITNESS_ROLES[0],
        "witness_id": "",
        "witness_signature_png": "",
    }


def normalize_capture(raw: dict[str, Any] | None) -> dict[str, Any]:
    data = empty_capture()
    if isinstance(raw, dict):
        data.update(raw)
    if data.get("place") not in STATEMENT_PLACES:
        data["place"] = STATEMENT_PLACES[0]
    if data.get("hospital_ward") not in HOSPITAL_WARDS:
        data["hospital_ward"] = HOSPITAL_WARDS[0]
    if data.get("auth_mode") not in AUTH_MODES:
        data["auth_mode"] = MODE_PAPER
    if data.get("unable_reason") not in UNABLE_REASONS:
        data["unable_reason"] = UNABLE_REASONS[0]
    if data.get("witness_role") not in WITNESS_ROLES:
        data["witness_role"] = WITNESS_ROLES[0]
    data["hospital_name"] = str(data.get("hospital_name") or DEFAULT_HOSPITAL)
    for key in (
        "bed_or_file",
        "health_note",
        "signature_png",
        "fingerprint_png",
        "unable_detail",
        "witness_name",
        "witness_id",
        "witness_signature_png",
    ):
        data[key] = str(data.get(key) or "")
    return data


def capture_context_lines(capture: dict[str, Any] | None) -> list[str]:
    data = normalize_capture(capture)
    lines = [f"مكان سماع الأقوال: {data['place']}"]
    if data["place"] == PLACE_HOSPITAL:
        lines.append(
            f"المستشفى: {data['hospital_name']} — القسم: {data['hospital_ward']}"
        )
        if data["bed_or_file"]:
            lines.append(f"رقم السرير أو الملف الطبي: {data['bed_or_file']}")
    if data["health_note"]:
        lines.append(f"الحالة الصحية: {data['health_note']}")
    if data["auth_mode"] == MODE_UNABLE:
        reason = data["unable_reason"]
        if data["unable_detail"]:
            reason = f"{reason} — {data['unable_detail']}"
        lines.append(
            "تعذر أخذ التوقيع والبصمة من المقر بسبب حالته الصحية "
            f"({reason}). وأُثبت ذلك بحضور الشاهد: "
            f"{data['witness_name'] or '............'} بصفته {data['witness_role']}، "
            f"ورقم هويته أو رقمه الوظيفي {data['witness_id'] or '............'}."
        )
    return lines


def empty_injured_waiver() -> dict[str, Any]:
    return {
        "enabled": True,
        "injured_name": "",
        "injured_id": "",
        "injury_type": "",
        "hospital": "",
        "waived_to": "",
        "waiver_text": (
            "أقر أنا المصاب المذكور أعلاه، وأنا بكامل أهليتي المعتبرة شرعاً، "
            "بأنني أتنازل تنازلاً صريحاً عن حقي الخاص والأرش والتعويض قبل المتنازل له، "
            "وذلك بعد علمي بحقيقة الإصابة وما ترتب عليها، ودون إكراه."
        ),
        "witness_1_name": "",
        "witness_1_id": "",
        "witness_2_name": "",
        "witness_2_id": "",
        "capture": empty_capture(),
    }


def empty_heirs_waiver() -> dict[str, Any]:
    return {
        "enabled": False,
        "deceased_name": "",
        "agent_or_heirs": "",
        "id_number": "",
        "heirs_deed_no": "",
        "heirs_deed_date": "",
        "agency_no": "",
        "agency_date": "",
        "waiver_text": (
            "نقر نحن الورثة أو الوكيل الشرعي المخول، وبكامل الأهلية المعتبرة شرعاً، "
            "بالتنازل عن الحق الخاص في هذه الواقعة. ونقر بأن هذا التنازل لا يسقط الحق العام، "
            "ويبقى الحق العام قائماً وفق الاختصاص النظامي."
        ),
        "witness_1_name": "",
        "witness_1_id": "",
        "witness_2_name": "",
        "witness_2_id": "",
        "capture": empty_capture(),
    }


def empty_body_receipt() -> dict[str, Any]:
    return {
        "enabled": True,
        "party_index": 0,
        "deceased_name": "",
        "deceased_id": "",
        "nationality": "",
        "accident_number": "",
        "accident_date": "",
        "road_name": "",
        "hospital_morgue": DEFAULT_HOSPITAL,
        "officer_rank": "",
        "officer_name": "",
        "recipient_name": "",
        "recipient_id": "",
        "recipient_relation": BODY_RELATION_FATHER,
        "recipient_phone": "",
        "inferred_recipient_name": "",
        "agency_no": "",
        "agency_date": "",
        "heirs_deed_no": "",
        "delegation_no": "",
        "burial_destination": "",
        "death_conviction": DEATH_CONVICTION_YES,
        "private_right": PRIVATE_RIGHT_OPTIONS[0],
        "delivery_letter_no": "",
        "delivery_letter_date": "",
        "burial_permit_no": "",
        "burial_permit_date": "",
        "document_place": BODY_PLACE_OPTIONS[0],
        "identifier_name": "",
        "identifier_id": "",
        "witness_1_name": "",
        "witness_1_id": "",
        "witness_1_phone": "",
        "witness_2_name": "",
        "witness_2_id": "",
        "witness_2_phone": "",
        "text_manual": False,
        "receipt_text": "",
        "capture": empty_capture(),
    }


def empty_conviction_row(party_name: str = "", party_id: str = "", role: str = "") -> dict[str, Any]:
    return {
        "party_name": party_name,
        "party_id": party_id,
        "role": role,
        "vehicle_type": "",
        "plate": "",
        "liability_percent": None,
        "liability_approved": False,
        "status": CONVICTION_OPTIONS[0],
        "reason": "",
        "received_items": [],
        "text_manual": False,
        "receipt_text": "",
        "capture": empty_capture(),
    }


def empty_declarations() -> dict[str, Any]:
    return {
        "conviction_enabled": False,
        "convictions": [],
        "injured_waivers": [],
        "heirs_waiver": empty_heirs_waiver(),
        "body_receipt": empty_body_receipt(),
        "body_receipts": [],
    }


def empty_chief_review() -> dict[str, Any]:
    return {
        "opinion_text": "",
        "causes": "",
        "legal_texts": "",
        "liability_text": "",
        "destination": REFERRAL_DESTINATIONS[0],
        "destination_detail": "",
        "approved": False,
        "approved_date": "",
        "pin_unlocked": False,
    }


def infer_scenario(accident_type: str, injuries: int = 0, deaths: int = 0, cause: str = "") -> str:
    blob = f"{accident_type} {cause}".strip()
    if deaths:
        return "حادث مروري نتج عنه وفاة"
    if "شاهد" in blob:
        return "إفادة شاهد عيان"
    if "هروب" in blob or "هارب" in blob:
        return "حادث مع هروب من الموقع"
    if "رخصة" in blob and ("بدون" in blob or "عدم" in blob):
        return "قيادة مركبة بدون رخصة — استجواب السائق ومالك المركبة"
    if "حيوان" in blob:
        return "اصطدام بحيوان سائب"
    if "دهس" in blob or "مشاة" in blob:
        return "حادث دهس مشاة"
    if "انقلاب" in blob:
        return "حادث انقلاب ذاتي"
    if "جسم ثابت" in blob or "ممتلكات" in blob:
        return "اصطدام بجسم ثابت وممتلكات عامة"
    if "خلف" in blob or "مسافة أمان" in blob:
        return "تصادم من الخلف — عدم ترك مسافة أمان"
    if "تقاطع" in blob or "أولوية" in blob:
        return "تصادم مركبتين — تقاطع وأولوية مرور"
    if "تجاوز" in blob or "عكس" in blob:
        return "تصادم وجهاً لوجه — تجاوز خاطئ وعكس سير"
    if "انحراف" in blob or "تغيير مسار" in blob or "مسار" in blob:
        return "تصادم مركبتين — انحراف وتغيير مسار"
    if injuries:
        return "حادث مروري نتج عنه إصابات"
    if "تصادم" in blob:
        return "تصادم مركبتين — انحراف وتغيير مسار"
    return INVESTIGATION_SCENARIOS[0]


def _qa(question: str, answer: str = "") -> dict[str, str]:
    return {"q": question, "a": answer}


def _party_field(party: dict[str, Any], *keys: str) -> str:
    for key in keys:
        value = str(party.get(key) or "").strip()
        if value:
            return value
    return ""


DEATH_STATUS_MARKERS = ("متوفي", "متوفى", "متوفية", "وفاة")
FLEEING_STATUS_MARKERS = ("هارب", "مجهول البيانات")
INJURED_CONSCIOUS = "مصاب واعٍ وقادر على الإدلاء بأقواله"
INJURED_UNABLE = "مصاب يتعذر استجوابه طبياً وقت الانتقال"
INJURED_CONSCIOUSNESS_OPTIONS = (INJURED_CONSCIOUS, INJURED_UNABLE)
DEATH_LIVING_QUESTIONS = (
    "ما صلة قرابتك أو معرفتك بالمتوفى إن وجدت؟",
    "هل وقع بينكما تسابق أو مطاردة أو خلاف سابق قبل الحادث؟",
    "هل بادر الحاضرون إلى إسعاف المصابين أو إبلاغ الجهات فور وقوع الحادث؟",
)
HEIR_QUESTIONS = (
    "ما بياناتك بصفتك الوكيل الشرعي أو ولي الدم، وما صلة قرابتك بالمتوفى، وما رقم صك حصر الورثة ورقم الوكالة؟",
    "ما معلوماتك ومطالبتك حيال حادث وفاة مورثكم؟",
    "هل تطالبون بالحق الخاص أم ترغبون بالتنازل؟",
    "هل لديك أقوال أخرى؟",
)


def normalize_health_text(value: Any) -> str:
    return str(value or "").strip().replace("ى", "ي").replace("ة", "ه")


def party_health_status(party: dict[str, Any] | None) -> str:
    row = party or {}
    for key in ("health_status", "الحالة", "الحالة الصحية", "health", "status", "injury", "الإصابة"):
        value = str(row.get(key) or "").strip()
        if value:
            return value
    return ""


def party_display_name(party: dict[str, Any] | None) -> str:
    return _party_field(party or {}, "name", "الاسم", "party_name")


def party_display_id(party: dict[str, Any] | None) -> str:
    return _party_field(party or {}, "id_number", "national_id", "الهوية", "الهوية / الإقامة", "party_id")


def party_display_role(party: dict[str, Any] | None) -> str:
    return _party_field(party or {}, "role", "المشاركة", "نوع المشاركة", "الطرف") or "طرف"


def is_deceased_party(party: dict[str, Any] | None) -> bool:
    health = normalize_health_text(party_health_status(party))
    if not health:
        return False
    if "متوف" in health or "وفاه" in health or health == "وفاه":
        return True
    raw = party_health_status(party)
    return any(marker in raw for marker in DEATH_STATUS_MARKERS)


def is_fleeing_party(party: dict[str, Any] | None) -> bool:
    row = party or {}
    blob = " ".join(
        str(row.get(key) or "")
        for key in ("health_status", "الحالة", "role", "المشاركة", "name", "الاسم", "الطرف", "vehicle_type", "نوع المركبة")
    )
    return any(marker in blob for marker in FLEEING_STATUS_MARKERS)


def is_injured_party(party: dict[str, Any] | None) -> bool:
    health = normalize_health_text(party_health_status(party))
    return "مصاب" in health


def injured_consciousness(party: dict[str, Any] | None) -> str:
    row = party or {}
    value = str(row.get("consciousness") or row.get("حالة الوعي") or "").strip()
    if value in INJURED_CONSCIOUSNESS_OPTIONS:
        return value
    return INJURED_CONSCIOUS


def is_party_eligible_for_interrogation(party: dict[str, Any] | None) -> bool:
    """بوابة الأهلية: المتوفى والهارب والمصاب المتعذر استجوابه لا يُولَّد لهم س/ج."""
    if not party:
        return False
    if is_deceased_party(party) or is_fleeing_party(party):
        return False
    if is_injured_party(party) and injured_consciousness(party) == INJURED_UNABLE:
        return False
    return True


def deceased_count(parties: list[dict[str, Any]] | None) -> int:
    return sum(1 for party in parties or [] if isinstance(party, dict) and is_deceased_party(party))


def injured_count(parties: list[dict[str, Any]] | None) -> int:
    return sum(1 for party in parties or [] if isinstance(party, dict) and is_injured_party(party) and not is_deceased_party(party))


def _as_count(value: Any) -> int:
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def _registered_parties(parties: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    rows = []
    for party in parties or []:
        if not isinstance(party, dict):
            continue
        if party_display_name(party) or party_health_status(party) or party_display_role(party):
            rows.append(party)
    return rows


def sync_death_count(parties: list[dict[str, Any]] | None, current_deaths: Any = 0) -> int:
    rows = _registered_parties(parties)
    if rows:
        return deceased_count(rows)
    return _as_count(current_deaths)


def sync_injury_count(parties: list[dict[str, Any]] | None, current_injuries: Any = 0) -> int:
    rows = _registered_parties(parties)
    if rows:
        return injured_count(rows)
    return _as_count(current_injuries)


def _same_person(name: str, ident: str, party: dict[str, Any]) -> bool:
    party_name = party_display_name(party)
    party_id = party_display_id(party)
    if ident and party_id and ident == party_id:
        return True
    if name and party_name and name == party_name:
        return True
    return False


def match_party_for_statement(
    parties: list[dict[str, Any]] | None,
    name: str = "",
    ident: str = "",
    index: int | None = None,
) -> dict[str, Any] | None:
    rows = [row for row in parties or [] if isinstance(row, dict)]
    if index is not None and 0 <= index < len(rows):
        candidate = rows[index]
        if not name or not party_display_name(candidate) or party_display_name(candidate) == name:
            return candidate
    for row in rows:
        if _same_person(name, ident, row):
            return row
    return None


def empty_death_record(party: dict[str, Any] | None = None, index: int = 0) -> dict[str, Any]:
    row = party or {}
    return {
        "party_index": index,
        "party_label": str(row.get("الطرف") or row.get("party_label") or f"الطرف {index + 1}"),
        "deceased_name": party_display_name(row),
        "deceased_id": party_display_id(row),
        "deceased_role": party_display_role(row),
        "hospital_morgue": "",
        "death_report_no": "",
        "death_report_date": "",
        "heir_enabled": False,
        "heir_name": "",
        "heir_id": "",
        "heir_relation": "",
        "heir_deed_no": "",
        "heir_agency_no": "",
        "heir_qa": [_qa(question, "") for question in HEIR_QUESTIONS],
        "heir_capture": empty_capture(),
    }


def normalize_death_records(
    raw: list[Any] | None,
    parties: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    existing = [dict(item) for item in raw or [] if isinstance(item, dict)]
    records: list[dict[str, Any]] = []
    for index, party in enumerate(parties or []):
        if not isinstance(party, dict) or not is_deceased_party(party):
            continue
        base = empty_death_record(party, index)
        previous = next(
            (
                item
                for item in existing
                if item.get("party_index") == index
                or _same_person(str(item.get("deceased_name") or ""), str(item.get("deceased_id") or ""), party)
            ),
            {},
        )
        base.update({key: previous.get(key, base.get(key)) for key in base})
        base["party_index"] = index
        base["deceased_name"] = party_display_name(party) or base["deceased_name"]
        base["deceased_id"] = party_display_id(party) or base["deceased_id"]
        base["deceased_role"] = party_display_role(party) or base["deceased_role"]
        qa = []
        incoming_qa = previous.get("heir_qa") or base["heir_qa"]
        for q_index, question in enumerate(HEIR_QUESTIONS):
            answer = ""
            if q_index < len(incoming_qa) and isinstance(incoming_qa[q_index], dict):
                answer = str(incoming_qa[q_index].get("a") or "")
            qa.append(_qa(question, answer))
        base["heir_qa"] = qa
        base["heir_capture"] = normalize_capture(previous.get("heir_capture") or base.get("heir_capture"))
        base["heir_enabled"] = bool(previous.get("heir_enabled"))
        records.append(base)
    return records


def purge_ineligible_statements(
    parties: list[dict[str, Any]] | None,
    interrogations: list[Any] | None,
    declarations: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any], bool]:
    """يمسح أسئلة س/ج وإقرار القناعة لأي طرف حالته الحالية متوفى أو هارب."""
    rows = [row for row in parties or [] if isinstance(row, dict)]
    blocked = [row for row in rows if is_deceased_party(row) or is_fleeing_party(row)]
    changed = False
    kept: list[dict[str, Any]] = []
    for raw in interrogations or []:
        if not isinstance(raw, dict):
            changed = True
            continue
        block = dict(raw)
        if str(block.get("kind") or "") == "heir":
            kept.append(block)
            continue
        party = match_party_for_statement(
            rows,
            str(block.get("party_name") or ""),
            str(block.get("party_id") or ""),
            block.get("party_index") if isinstance(block.get("party_index"), int) else None,
        )
        if party and (is_deceased_party(party) or is_fleeing_party(party)):
            changed = True
            continue
        if party is None and blocked:
            name = str(block.get("party_name") or "")
            ident = str(block.get("party_id") or "")
            if any(_same_person(name, ident, item) for item in blocked):
                changed = True
                continue
        kept.append(block)
    data = normalize_declarations(declarations, rows)
    convictions = []
    for row in data.get("convictions") or []:
        party = match_party_for_statement(rows, str(row.get("party_name") or ""), str(row.get("party_id") or ""))
        if party and is_deceased_party(party):
            changed = True
            continue
        if party is None and any(
            _same_person(str(row.get("party_name") or ""), str(row.get("party_id") or ""), item)
            for item in rows
            if is_deceased_party(item)
        ):
            changed = True
            continue
        convictions.append(row)
    data["convictions"] = convictions
    waivers = []
    for row in data.get("injured_waivers") or []:
        party = match_party_for_statement(rows, str(row.get("injured_name") or ""), str(row.get("injured_id") or ""))
        if party and is_deceased_party(party):
            changed = True
            continue
        waivers.append(row)
    data["injured_waivers"] = waivers
    return kept, data, changed


def death_proof_prose(
    party: dict[str, Any],
    record: dict[str, Any] | None = None,
    context: dict[str, Any] | None = None,
) -> str:
    info = record or {}
    ctx = context or {}
    name = party_display_name(party) or str(info.get("deceased_name") or "").strip() or "المتوفى"
    role = party_display_role(party) or str(info.get("deceased_role") or "طرف")
    ident = party_display_id(party) or str(info.get("deceased_id") or "").strip()
    nationality = str(
        (party or {}).get("nationality")
        or (party or {}).get("الجنسية")
        or info.get("nationality")
        or ""
    ).strip()
    hospital = str(info.get("hospital_morgue") or ctx.get("hospital_name") or "").strip() or DEFAULT_HOSPITAL
    date = str(ctx.get("date") or info.get("opened_date") or "").strip() or "تاريخ المباشرة"
    time = str(ctx.get("time") or "").strip() or "وقت المباشرة"
    officer = str(ctx.get("officer") or "").strip() or "ضابط الخفر"
    accident_no = str(ctx.get("accident_number") or info.get("accident_number") or "").strip() or "المقيد بالملف"
    road = str(ctx.get("road_name") or info.get("road_name") or "").strip() or "موقع الحادث"
    vehicle = str(ctx.get("vehicle") or "").strip() or "المركبة المشتركة في الحادث"
    party_label = str(ctx.get("party_label") or "").strip() or "الطرف"
    role_phrase = str(ctx.get("role_phrase") or "").strip() or role
    identity_bits = []
    if nationality:
        identity_bits.append(nationality)
    if ident:
        identity_bits.append(f"حامل الهوية رقم ({ident})")
    identity = f" ({' — '.join(identity_bits)})" if identity_bits else ""
    return normalize_road_terms(
        f"إنه في يوم {date} الساعة {time}، وبمقر قسم مرور محافظة العارضة، أنا ضابط الخفر {officer}، "
        f"وبناءً على مباشرتنا الميدانية لإجراءات الاستدلال في الحادث المروري رقم ({accident_no}) "
        f"الواقع على ({road})، والذي اشتركت فيه المركبة ({vehicle})؛ "
        f"أُثبت بموجب هذا المحضر أنه بالوقوف الميداني على مسرح الحادث وإجراء المعاينة الأولية "
        f"والتثبت من الحالة الصحية للأطراف المشتركين، تبيّن وفاة {role_phrase} / {party_label} "
        f"المدعو / {name}{identity} متأثراً بالإصابات البالغة التي لحقت به جراء هذا الحادث المروري، "
        f"حيث جرى نقل وإيداع جثمانه في ثلاجة الموتى بـ ({hospital}) وفق الإجراءات الرسمية المتبعة؛ "
        f"وعليه فقد تعذر نظاماً وواقعاً استجوابه أو سماع أقواله في محضر التحقيق المروري لوفاته ـ رحمه الله ـ، "
        f"وجرى استكمال إجراءات إشعار ذويه وولي دمه وتوثيق إقرار القناعة بسبب الوفاة وسند استلام الجثمان ضمن أوراق هذا الملف. "
        f"وحفظاً للواقع وإثباتاً لحالة الوفاة وتعذر الاستجواب جرى تحرير هذا المحضر والتوقيع عليه في حينه ،،،"
    )

def fleeing_proof_prose(party: dict[str, Any]) -> str:
    name = party_display_name(party) or "مجهول البيانات"
    role = party_display_role(party)
    return (
        f"ثبت غياب الطرف ({role}) / {name} لكونه هارباً مجهول البيانات وقت المباشرة، "
        f"وجارٍ البحث والتحري عنه، ولا يُفتح له محضر استجواب س/ج ما دام في حالة الهروب."
    )


def injured_unable_prose(party: dict[str, Any], capture: dict[str, Any] | None = None) -> str:
    data = normalize_capture(capture)
    name = party_display_name(party) or "المصاب"
    role = party_display_role(party)
    ident = party_display_id(party) or "............"
    doctor = str(data.get("witness_name") or "").strip() or "الطبيب المناوب"
    doctor_id = str(data.get("witness_id") or "").strip() or "............"
    return (
        f"انتقل ضابط الخفر إلى {data.get('hospital_name')} — {data.get('hospital_ward')} "
        f"لإثبات حالة المصاب ({role}) / {name} حامل الهوية {ident}، "
        f"وثبت تعذر سماع أقواله طبياً وقت الانتقال لحالته الصحية، "
        f"وبحضور الطبيب المناوب {doctor} ورقمه {doctor_id}، "
        f"وجرى إثبات ذلك بتوقيع ضابط الخفر دون فتح محضر س/ج."
    )


def _identity_answer(party: dict[str, Any]) -> str:
    fields = (
        ("الاسم", _party_field(party, "name", "الاسم")),
        ("الجنسية", _party_field(party, "nationality", "الجنسية")),
        ("الهوية", _party_field(party, "id_number", "الهوية")),
        ("العمر", _party_field(party, "age", "العمر")),
        ("المهنة", _party_field(party, "occupation", "profession", "المهنة")),
        ("السكن", _party_field(party, "address", "residence", "السكن", "مقر السكن")),
        ("الجوال", _party_field(party, "phone", "mobile", "الجوال", "رقم الجوال")),
    )
    bits = [f"{label}: {value}" for label, value in fields if value and set(value) - set(".…- ")]
    return " — ".join(bits) + ("." if bits else "")


def _is_narrative_question(question: str) -> bool:
    return str(question or "").strip().startswith("اشرح كيف وقع الحادث بالتفصيل")


def ensure_narrative_question(qa: list[Any] | None) -> tuple[list[dict[str, str]], bool]:
    items: list[dict[str, str]] = []
    for raw in qa or []:
        if isinstance(raw, dict):
            items.append({"q": str(raw.get("q") or ""), "a": str(raw.get("a") or "")})
    if len(items) > 1 and _is_narrative_question(items[1].get("q") or ""):
        return items, False
    found_index = next(
        (index for index, item in enumerate(items) if _is_narrative_question(item.get("q") or "")),
        None,
    )
    if found_index is not None:
        narrative = items.pop(found_index)
        insert_at = 1 if items else 0
        items.insert(insert_at, narrative)
        return items, True
    insert_at = 1 if items else 0
    items.insert(insert_at, _qa(NARRATIVE_QUESTION, ""))
    return items, True


def _interrogation_identity_key(block: dict[str, Any] | None) -> str:
    row = block or {}
    name = " ".join(str(row.get("party_name") or row.get("name") or "").split())
    role = " ".join(str(row.get("role") or "").split())
    index = row.get("party_index")
    try:
        index_key = str(int(index))
    except (TypeError, ValueError):
        index_key = ""
    ident = str(row.get("party_id") or row.get("id_number") or "").strip()
    if index_key:
        return f"idx:{index_key}|{name}|{role}"
    if ident:
        return f"id:{ident}|{name}|{role}"
    return f"name:{name}|{role}"


def deduplicate_interrogation_blocks(blocks: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    kept: list[dict[str, Any]] = []
    seen: set[str] = set()
    for block in blocks or []:
        if not isinstance(block, dict):
            continue
        key = _interrogation_identity_key(block)
        if key in seen:
            continue
        seen.add(key)
        kept.append(block)
    return kept


def normalize_interrogation_blocks(blocks: list[Any] | None) -> tuple[list[dict[str, Any]], bool]:
    normalized: list[dict[str, Any]] = []
    changed = False
    for raw in blocks or []:
        if not isinstance(raw, dict):
            continue
        block = dict(raw)
        aligned = align_interrogation_block(block)
        if aligned.get("qa") != block.get("qa"):
            changed = True
        block = aligned
        if role_question_bank(_role_kind(str(block.get("role") or ""))):
            normalized.append(block)
            continue
        qa, qa_changed = ensure_narrative_question(block.get("qa") or [])
        block["qa"] = qa
        changed = changed or qa_changed
        normalized.append(block)
    unique = deduplicate_interrogation_blocks(normalized)
    if len(unique) != len(normalized):
        changed = True
    return unique, changed


def _role_kind(role: str) -> str:
    text = str(role or "")
    if "شاهد" in text:
        return "witness"
    if "مالك" in text:
        return "owner"
    if "ماش" in text or "مشاة" in text or "دهس" in text or "عابر" in text:
        return "pedestrian"
    if "مرافق" in text or "راكب" in text:
        return "passenger"
    return "driver"


PASSENGER_QUESTIONS = (
    IDENTITY_QUESTION,
    "اشرح كيف وقع الحادث بالتفصيل أثناء مرافقتك لقائد المركبة؟",
    "في أي مركبة كنت مرافقاً وقت الحادث، وفي أي مقعد كنت تجلس، ومن كان يقودها، وما صلة علاقتك به؟",
    "كيف كانت قيادة سائق المركبة التي كنت بداخلها وسرعته التقديرية ومدى التزامه بمساره قبل وقوع الحادث؟",
    "هل كنت رابطاً لحزام الأمان وقت الحادث، وما الإصابات التي لحقت بك وفي أي مستشفى تلقيت العلاج؟",
    "هل لاحظت انشغال السائق بالجوال أو وجود تسابق أو خلاف سابق قبل وقوع الحادث؟",
    "هل تطالب بشيء في الحق الخاص تجاه المتسبب في الحادث أم ترغب بالتنازل؟",
    CLOSING_QUESTION,
)
PEDESTRIAN_QUESTIONS = (
    IDENTITY_QUESTION,
    NARRATIVE_QUESTION,
    "من أي اتجاه كنت تعبر الطريق وقت الحادث؟",
    "هل كان عبورك من ممر مشاة أو جسر أو نفق، أم من موضع آخر؟",
    "كيف كانت إضاءة الموقع وقت العبور؟",
    "هل توقف السائق بعد الحادث، وما الذي شاهدته من حركته؟",
    "ما الإصابات التي لحقت بك، وفي أي مستشفى تلقيت العلاج؟",
    "هل تطالب بالحق الخاص أم ترغب بالتنازل؟",
    CLOSING_QUESTION,
)
WITNESS_QUESTIONS = (
    IDENTITY_QUESTION,
    "اشرح كيف وقع الحادث بالتفصيل حسب مشاهدتك؟",
    "أين كان موقع مشاهدتك لحظة وقوع الحادث؟",
    "ما المسافة التي كانت تفصلك عن موقع الحادث، وكيف كانت الرؤية؟",
    "ما علاقتك بأطراف الحادث إن وجدت؟",
    CLOSING_QUESTION,
)
DRIVER_ONLY_MARKERS = (
    "رخصة قيادة",
    "المركبة التي كنت تقودها",
    "ما سرعتك التقديرية",
    "منشغلاً بالجوال",
)


def role_question_bank(role_kind: str) -> tuple[str, ...] | None:
    if role_kind == "passenger":
        return PASSENGER_QUESTIONS
    if role_kind == "pedestrian":
        return PEDESTRIAN_QUESTIONS
    if role_kind == "witness":
        return WITNESS_QUESTIONS
    return None


def questions_for_role(party: dict[str, Any], role_kind: str) -> list[dict[str, str]]:
    bank = role_question_bank(role_kind) or ()
    items = []
    for index, question in enumerate(bank):
        answer = _identity_answer(party) if index == 0 else ""
        items.append(_qa(question, answer))
    return items


def block_has_driver_questions(qa: list[Any] | None) -> bool:
    blob = " ".join(str((item or {}).get("q") or "") for item in qa or [] if isinstance(item, dict))
    return any(marker in blob for marker in DRIVER_ONLY_MARKERS)


def align_interrogation_block(block: dict[str, Any], party: dict[str, Any] | None = None) -> dict[str, Any]:
    item = dict(block or {})
    role = str(item.get("role") or (party or {}).get("role") or (party or {}).get("المشاركة") or "")
    role_kind = _role_kind(role)
    bank = role_question_bank(role_kind)
    if not bank:
        return item
    current = [row for row in (item.get("qa") or []) if isinstance(row, dict)]
    current_questions = [str(row.get("q") or "") for row in current]
    if current_questions == list(bank) and not block_has_driver_questions(current):
        return item
    if role_kind == "passenger" and any("مرافقتك" in question for question in current_questions) and not block_has_driver_questions(current):
        return item
    previous = {str(row.get("q") or ""): str(row.get("a") or "") for row in current}
    rebuilt = questions_for_role(party or {"name": item.get("party_name"), "id_number": item.get("party_id")}, role_kind)
    for row in rebuilt:
        kept = previous.get(row["q"])
        if kept:
            row["a"] = kept
    item["qa"] = rebuilt
    item["role"] = role or item.get("role")
    return item


def _foundation_questions(party: dict[str, Any], vehicle: dict[str, Any], role_kind: str) -> list[dict[str, str]]:
    license_no = str(party.get("license_number") or party.get("التأهيل") or "").strip()
    owner = str(vehicle.get("owner") or vehicle.get("ملكية المركبة") or "").strip()
    plate = str(vehicle.get("plate") or vehicle.get("رقم اللوحة") or "").strip()
    insurance = str(vehicle.get("insurance_status") or vehicle.get("التأمين") or "").strip()
    items = [
        _qa(
            IDENTITY_QUESTION,
            _identity_answer(party),
        )
    ]
    if role_kind == "driver":
        items.extend(
            [
                _qa(
                    "هل تحمل رخصة قيادة سارية، وما نوعها ورقمها وتاريخ انتهائها؟",
                    f"التأهيل المدون: {license_no}." if license_no else "",
                ),
                _qa(
                    "من مالك المركبة التي كنت تقودها، ومن الذي سلّمك إياها، وبأي صفة؟",
                    " — ".join(bit for bit in (f"المالك المدون: {owner}" if owner else "", f"اللوحة: {plate}" if plate else "") if bit),
                ),
                _qa(
                    "ما حالة تأمين المركبة، وما اسم شركة التأمين ورقم الوثيقة وتاريخ انتهائها؟",
                    f"حالة التأمين المدونة: {insurance}." if insurance else "",
                ),
            ]
        )
    elif role_kind == "owner":
        items.extend(
            [
                _qa("ما صفتك تجاه المركبة، وهل أنت مالكها أو المفوض نظاماً بالتصرف فيها؟", ""),
                _qa("لمن سلّمت المركبة قبل الحادث، وهل تعلم بوجود رخصة قيادة سارية لدى المستلم؟", ""),
                _qa("ما حالة تأمين المركبة ووثيقتها وقت التسليم؟", f"حالة التأمين المدونة: {insurance or ''}."),
            ]
        )
    elif role_kind == "passenger":
        items.extend(
            [
                _qa("في أي مركبة كنت راكباً، وأين كان موضع جلوسك، وهل كنت تربط حزام الأمان؟", ""),
                _qa("ما علاقتك بقائد المركبة، ومن الذي أذن لك بالركوب؟", ""),
            ]
        )
    elif role_kind == "pedestrian":
        items.extend(
            [
                _qa("ما سبب وجودك في موقع الحادث، ومن أي جهة كنت قادماً؟", ""),
                _qa("هل كنت تعبر من ممر المشاة أو من موضع آخر؟ بيّن ذلك.", ""),
            ]
        )
    else:
        items.append(_qa("ما صفتك في الحضور، وكيف علمت بالواقعة أو شاهدتها؟", ""))
    return items


def _occurrence_questions(context: dict[str, Any], role_kind: str) -> list[dict[str, str]]:
    location = str(context.get("location") or "موقع الحادث")
    date = str(context.get("date") or "")
    time = str(context.get("time") or "")
    road_speed = str(context.get("road_speed") or "")
    items = [
        _qa(
            "أين ومتى وقع الحادث، وما المسار الذي كنت تسلكه قبل الوقوع مباشرة؟",
            " — ".join(bit for bit in (f"الموقع المدون: {location}" if location else "", f"التاريخ: {date}" if date else "", f"الوقت: {time}" if time else "") if bit),
        )
    ]
    if role_kind == "driver":
        items.extend(
            [
                _qa(
                    "ما سرعتك التقديرية لحظة الخطر، وما سرعة الطريق المحددة في الموقع؟",
                    f"سرعة الطريق المدونة: {road_speed} كم/س." if road_speed and road_speed not in {"0", "0.0"} else "",
                ),
                _qa("على أي مسافة رأيت الخطر لأول مرة، وما الذي قمت به لمحاولة التلافي؟", ""),
                _qa("ما حالة مركبتك الفنية قبل الحادث من فرامل وأنوار وإطارات ومقود؟", ""),
                _qa("هل كنت منشغلاً بالجوال أو بأي شاغل آخر أثناء القيادة؟", ""),
                _qa("هل كنت تربط حزام الأمان، وهل كان الركاب كذلك؟", ""),
            ]
        )
    elif role_kind in {"passenger", "witness"}:
        if context.get("single_vehicle"):
            items.extend(
                [
                    _qa("ماذا شاهدت من حركة المركبة التي كنت ترافق قائدها قبل وقوع الحادث مباشرة؟", ""),
                    _qa("هل سمعت تنبيهاً أو فرملة أو شاهدت انحرافاً أو انقلاباً أو اصطداماً بجسم ثابت قبل الوقوع؟", ""),
                ]
            )
        else:
            items.extend(
                [
                    _qa("ماذا شاهدت من حركة المركبات أو المشاة قبل الاصطدام مباشرة؟", ""),
                    _qa("هل سمعت تنبيهاً أو فرملة أو شاهدت انحرافاً قبل الوقوع؟", ""),
                ]
            )
    return items


def _scenario_questions(scenario: str, role_kind: str, context: dict[str, Any]) -> list[dict[str, str]]:
    deaths = int(context.get("deaths") or 0)
    injuries = int(context.get("injuries") or 0)
    if context.get("single_vehicle") and role_kind == "driver" and scenario not in {
        "حادث انقلاب ذاتي",
        "اصطدام بجسم ثابت وممتلكات عامة",
        "اصطدام بحيوان سائب",
        "حادث دهس مشاة",
        "قيادة مركبة بدون رخصة — استجواب السائق ومالك المركبة",
    }:
        return [
            _qa("ما سبب انحراف مركبتك أو انقلابها أو اصطدامها وفق إفادتك؟", ""),
            _qa("هل كان في الطريق حفر أو زيت أو عائق أو جسم ثابت أثر في مسار المركبة؟", ""),
            _qa("ما إجراء التلافي الذي اتخذته قبل فقدان السيطرة أو وقوع الاصطدام؟", ""),
        ]
    if scenario == "تصادم مركبتين — انحراف وتغيير مسار":
        return [
            _qa("من أي مسار كنت تسير، وإلى أي مسار انتقلت قبل الاصطدام؟", ""),
            _qa("هل أعطيت أفضلية للمركبة التي كانت تسير في المسار المراد الانتقال إليه؟", ""),
            _qa("هل استخدمت إشارة الانتقال، وما المسافة الجانبية التي كانت تفصلك عن المركبة الأخرى؟", ""),
        ]
    if scenario == "تصادم مركبتين — تقاطع وأولوية مرور":
        return [
            _qa("من أي اتجاه دخلت التقاطع، وما نوع تنظيم الأولوية فيه من إشارة أو لوحة أو أفضلية؟", ""),
            _qa("هل توقفت أو خففت السرعة قبل دخول التقاطع، وهل كانت المركبة الأخرى ظاهرة لك؟", ""),
            _qa("لمن كانت أولوية المرور وفق مشاهدتك وتنظيم الموقع؟", ""),
        ]
    if scenario == "تصادم من الخلف — عدم ترك مسافة أمان":
        return [
            _qa("ما المسافة التقريبية التي كنت تتركها بينك وبين المركبة التي أمامك؟", ""),
            _qa("هل توقفت المركبة الأمامية فجأة، وما سبب توقفها وفق مشاهدتك؟", ""),
            _qa("متى بدأت الفرملة، وهل كانت المسافة كافية لتفادي الاصطدام؟", ""),
        ]
    if scenario == "تصادم وجهاً لوجه — تجاوز خاطئ وعكس سير":
        return [
            _qa("هل كنت تتجاوز مركبة أخرى، وما حالة الرؤية في الاتجاه المقابل؟", ""),
            _qa("هل كان التجاوز في موضع نظامي، وهل التزمت بالجهة اليمنى بعد انتهائه؟", ""),
            _qa("هل شاهدت المركبة المقابلة قبل بدء التجاوز، وما المسافة التي كانت تفصلك عنها؟", ""),
        ]
    if scenario == "حادث دهس مشاة":
        return [
            _qa("أين كان موضع عبور المصاب، وهل يوجد ممر مشاة أو جسر أو نفق قريب؟", ""),
            _qa("ما اتجاه عبور المصاب بالنسبة لاتجاه سير المركبة؟", ""),
            _qa("هل توجد معرفة سابقة أو خلاف سابق بينك وبين المصاب؟", "أنفي وجود معرفة سابقة أو خلاف سابق ما لم يثبت خلاف ذلك."),
            _qa("متى رأيت المصاب لأول مرة، وما إجراء التلافي الذي اتخذته؟", ""),
        ]
    if scenario == "حادث مروري نتج عنه وفاة":
        items = [
            _qa("ما صلة قرابتك أو معرفتك بالمتوفى إن وجدت؟", ""),
            _qa("هل وقع بينكما تسابق أو مطاردة أو استفزاز قبل الحادث؟", "أنفي وقوع تسابق أو مطاردة ما لم يثبت خلاف ذلك."),
            _qa("متى علمت بوقوع الوفاة، وما الإسعافات أو البلاغ الذي بادر إليه الحاضرون؟", ""),
        ]
        if deaths:
            items.append(_qa("كم عدد المتوفين وفق علمك، وهل نُقلوا قبل وصول فرق الاستدلال؟", f"عدد الوفيات المدون: {deaths}."))
        return items
    if scenario == "حادث مروري نتج عنه إصابات":
        return [
            _qa("من المصابون في الحادث، وما نوع إصابة كل منهم وفق مشاهدتك؟", f"عدد الإصابات المدون: {injuries}."),
            _qa("هل قُدمت إسعافات أولية في الموقع، ومن الجهة التي نقلت المصابين؟", ""),
            _qa("هل غادر أي مصاب الموقع قبل إثبات حالته؟", ""),
        ]
    if scenario == "حادث انقلاب ذاتي":
        return [
            _qa("ما سبب فقدان السيطرة الذي أدى إلى الانقلاب وفق إفادتك؟", ""),
            _qa("هل كان في الطريق حفر أو زيت أو عائق أو انحناء أثر في ثبات المركبة؟", ""),
            _qa("كم عدد الركاب، وأين استقرت المركبة بعد الانقلاب؟", ""),
        ]
    if scenario == "اصطدام بجسم ثابت وممتلكات عامة":
        return [
            _qa("ما الجسم الثابت أو الممتلكات العامة التي وقع الاصطدام بها؟", ""),
            _qa("هل كان الجسم ظاهراً ومضاءً، وهل توجد لوحات تحذيرية في الموقع؟", ""),
            _qa("ما التلفيات الظاهرة في المركبة وفي الممتلكات بعد الاصطدام؟", ""),
        ]
    if scenario == "حادث مع هروب من الموقع":
        return [
            _qa("هل توقفت بعد الحادث، وما سبب مغادرة الموقع إن حصلت؟", ""),
            _qa("هل أبلغت الجهة المختصة فور التمكن من ذلك؟", ""),
            _qa("هل أُجري إصلاح للمركبة أو تغيير لمعالمها بعد المغادرة؟", ""),
            _qa("أين كانت المركبة بعد مغادرة الموقع، ومن كان يقودها؟", ""),
        ]
    if scenario == "قيادة مركبة بدون رخصة — استجواب السائق ومالك المركبة":
        if role_kind == "owner":
            return [
                _qa("هل كنت تعلم أن مستلم المركبة لا يحمل رخصة قيادة سارية؟", ""),
                _qa("ما سبب تسليمك المركبة له، وهل كان ذلك بأجر أو بغير أجر؟", ""),
                _qa("هل اتخذت ما يلزم للتحقق من أهليته قبل التسليم؟", ""),
            ]
        return [
            _qa("هل سبق أن حصلت على رخصة قيادة، وما سبب قيادتك المركبة دون رخصة سارية؟", ""),
            _qa("من سلّمك المركبة، وهل كان يعلم بعدم وجود رخصة لديك؟", ""),
            _qa("هل سبق ضبطك لقيادة مركبة دون رخصة؟", ""),
        ]
    if scenario == "اصطدام بحيوان سائب":
        return [
            _qa("ما نوع الحيوان، ومن أي جهة ظهر على الطريق؟", ""),
            _qa("هل كان الحيوان سائباً دون راعٍ ظاهر، وهل توجد مزارع أو حظائر قريبة؟", ""),
            _qa("ما سرعتك وإجراء التلافي عند ظهور الحيوان؟", ""),
        ]
    if scenario == "إفادة شاهد عيان":
        return [
            _qa("أين كنت لحظة وقوع الحادث، وما الذي لفت انتباهك إليه؟", ""),
            _qa("صف حركة أطراف الحادث قبل الاصطدام وبعده وفق مشاهدتك المباشرة.", ""),
            _qa("هل توجد معرفة سابقة بينك وبين أي طرف، وهل غادرت المركبات قبل وصول رجال الاستدلال؟", ""),
        ]
    return [_qa("أذكر الوقائع التفصيلية التي شاهدتها أو باشرتها في هذا الحادث.", "")]


def generate_party_interrogation(
    party: dict[str, Any],
    vehicle: dict[str, Any] | None,
    scenario: str,
    context: dict[str, Any],
    index: int = 0,
) -> dict[str, Any]:
    vehicle = vehicle or {}
    role = str(party.get("role") or party.get("المشاركة") or "طرف")
    name = str(party.get("name") or party.get("الاسم") or f"الطرف {index + 1}").strip() or f"الطرف {index + 1}"
    role_kind = _role_kind(role)
    if scenario == "إفادة شاهد عيان" and role_kind == "driver":
        role_kind = "witness"
        role = role or "شاهد"
    if role_question_bank(role_kind):
        qa = questions_for_role(party, role_kind)
        if role_kind == "passenger" and context.get("single_vehicle"):
            driver_name = str(context.get("driver_name") or "").strip()
            companion_q = (
                f"اشرح كيف وقع الحادث أثناء مرافقتك لقائد المركبة / {driver_name}؟"
                if driver_name
                else "اشرح كيف وقع الحادث أثناء مرافقتك لقائد المركبة؟"
            )
            rebuilt = []
            for item in qa:
                question = str(item.get("q") or "")
                if question.startswith("اشرح كيف وقع الحادث"):
                    item = dict(item)
                    item["q"] = companion_q
                rebuilt.append(item)
            qa = rebuilt
    else:
        qa = []
        qa.extend(_foundation_questions(party, vehicle, role_kind))
        qa.extend(_occurrence_questions(context, role_kind))
        qa.extend(_scenario_questions(scenario, role_kind, context))
        if int(context.get("deaths") or 0) and scenario != "حادث مروري نتج عنه وفاة":
            existing = {str(item.get("q") or "") for item in qa}
            for question in DEATH_LIVING_QUESTIONS:
                if question not in existing:
                    qa.append(_qa(question, "أنفي وقوع تسابق أو مطاردة أو خلاف سابق ما لم يثبت خلاف ذلك." if "تسابق" in question else ""))
        qa.append(_qa(CLOSING_QUESTION, ""))
        qa, _changed = ensure_narrative_question(qa)
    return {
        "party_index": index,
        "party_name": name,
        "party_id": str(party.get("id_number") or party.get("الهوية") or ""),
        "role": role,
        "scenario": scenario,
        "qa": qa,
        "capture": empty_capture(),
    }


def resolve_vehicle_index(
    party: dict[str, Any] | None,
    parties: list[dict[str, Any]] | None,
    vehicles: list[dict[str, Any]] | None,
) -> int | None:
    """يربط السائق بترتيب السائقين، والمرافق بمركبته، والمشاة والشاهد بلا مركبة."""
    row = party or {}
    role = str(row.get("role") or row.get("المشاركة") or "")
    kind = _role_kind(role)
    vehicle_rows = [item for item in vehicles or [] if isinstance(item, dict)]
    if kind in {"pedestrian", "witness"}:
        return None
    if kind == "passenger":
        raw = row.get("vehicle_index")
        try:
            index = int(raw)
        except (TypeError, ValueError):
            index = 0
        if 0 <= index < len(vehicle_rows):
            return index
        return 0 if vehicle_rows else None
    driver_index = 0
    target_name = party_display_name(row)
    target_id = party_display_id(row)
    for item in parties or []:
        if not isinstance(item, dict):
            continue
        item_kind = _role_kind(str(item.get("role") or item.get("المشاركة") or ""))
        if item_kind != "driver":
            continue
        same = item is row or (
            (target_id and party_display_id(item) == target_id)
            or (target_name and party_display_name(item) == target_name)
        )
        if same:
            return driver_index if driver_index < len(vehicle_rows) else None
        driver_index += 1
    raw = row.get("vehicle_index")
    try:
        index = int(raw)
    except (TypeError, ValueError):
        index = -1
    if 0 <= index < len(vehicle_rows):
        return index
    return 0 if vehicle_rows else None


def generate_interrogations(
    parties: list[dict[str, Any]],
    vehicles: list[dict[str, Any]],
    scenario: str,
    context: dict[str, Any],
) -> list[dict[str, Any]]:
    context = dict(context or {})
    context["deaths"] = sync_death_count(parties, context.get("deaths") or 0)
    context["injuries"] = sync_injury_count(parties, context.get("injuries") or 0)
    driver_names = []
    pedestrian_found = False
    real_vehicles = []
    for vehicle in vehicles or []:
        if not isinstance(vehicle, dict):
            continue
        blob = " ".join(
            str(vehicle.get(key) or "").strip()
            for key in ("vehicle_type", "نوع المركبة", "plate", "plate_no", "رقم اللوحة", "serial_no", "الرقم التسلسلي")
        )
        if blob.strip():
            real_vehicles.append(vehicle)
    for party in parties or []:
        if not isinstance(party, dict):
            continue
        role = str(party.get("role") or party.get("المشاركة") or "")
        name = str(party.get("name") or party.get("الاسم") or "").strip()
        if any(token in role for token in ("مشاة", "عابر", "ماش")):
            pedestrian_found = True
        elif role and not any(token in role for token in ("مرافق", "راكب", "شاهد", "ممتلكات", "مالك")):
            if name:
                driver_names.append(name)
    context["single_vehicle"] = len(driver_names) <= 1 and not pedestrian_found and len(real_vehicles) <= 1
    context["driver_name"] = driver_names[0] if driver_names else ""
    scenario = scenario if scenario in INVESTIGATION_SCENARIOS else infer_scenario(
        str(context.get("accident_type") or ""),
        int(context.get("injuries") or 0),
        int(context.get("deaths") or 0),
        str(context.get("cause") or ""),
    )
    blocks: list[dict[str, Any]] = []
    for index, party in enumerate(parties):
        if not is_party_eligible_for_interrogation(party):
            continue
        vehicle_index = resolve_vehicle_index(party, parties, vehicles)
        vehicle = vehicles[vehicle_index] if vehicle_index is not None and vehicle_index < len(vehicles) else {}
        blocks.append(generate_party_interrogation(party, vehicle, scenario, context, index))
    if scenario == "قيادة مركبة بدون رخصة — استجواب السائق ومالك المركبة":
        owners_present = any(_role_kind(str(p.get("role") or p.get("المشاركة") or "")) == "owner" for p in parties)
        if not owners_present:
            for index, vehicle in enumerate(vehicles):
                owner_name = str(vehicle.get("owner_name") or vehicle.get("اسم المالك") or "").strip()
                ownership_phrase = str(vehicle.get("owner") or vehicle.get("ملكية المركبة") or "").strip()
                if not owner_name and ownership_phrase and ownership_phrase not in {
                    "السائق هو المالك",
                    "السائق هو مالك المركبة",
                    "السائق ليس المالك",
                }:
                    owner_name = ownership_phrase
                if not owner_name:
                    continue
                owner_party = {
                    "name": owner_name,
                    "role": "مالك المركبة",
                    "id_number": str(vehicle.get("owner_id") or vehicle.get("هوية المالك") or ""),
                }
                blocks.append(
                    generate_party_interrogation(owner_party, vehicle, scenario, context, len(blocks))
                )
    if scenario == "إفادة شاهد عيان":
        witnesses = [p for p in parties if _role_kind(str(p.get("role") or p.get("المشاركة") or "")) == "witness"]
        if not witnesses:
            blocks.append(
                generate_party_interrogation(
                    {"name": "شاهد العيان", "role": "شاهد عيان", "id_number": ""},
                    {},
                    scenario,
                    context,
                    len(blocks),
                )
            )
    return normalize_road_terms(blocks)


_DIGIT_MAP = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def digits_only(value: Any) -> str:
    return "".join(ch for ch in str(value or "").translate(_DIGIT_MAP) if ch.isdigit())


def identity_length_warning(value: Any) -> str:
    digits = digits_only(value)
    if not digits:
        return ""
    if len(digits) != 10:
        return f"رقم الهوية يجب أن يكون 10 أرقام. العدد الحالي {len(digits)}."
    return ""


def phone_length_warning(value: Any) -> str:
    digits = digits_only(value)
    if not digits:
        return ""
    if len(digits) != 10 or not digits.startswith("05"):
        return f"رقم الجوال يجب أن يكون 10 أرقام ويبدأ بـ 05. المدخل الحالي {digits or 'فارغ'}."
    return ""


def infer_father_name(deceased_name: str) -> str:
    parts = [part for part in str(deceased_name or "").split() if part]
    if len(parts) < 2:
        return ""
    return " ".join(parts[1:])


def _blank(value: Any, fallback: str = "................") -> str:
    text = str(value or "").strip()
    return text or fallback


def build_body_receipt_text(record: dict[str, Any] | None) -> str:
    row = dict(record or {})
    relation = str(row.get("recipient_relation") or BODY_RELATION_FATHER)
    conviction = str(row.get("death_conviction") or DEATH_CONVICTION_YES)
    hospital = str(row.get("hospital_morgue") or DEFAULT_HOSPITAL).strip() or DEFAULT_HOSPITAL
    road = str(row.get("road_name") or "").strip()
    road_phrase = road if road.startswith("طريق") else (f"طريق {road}" if road else "................")
    parts = [
        (
            f"أقر أنا {_blank(row.get('recipient_name'))} حامل الهوية رقم {_blank(row.get('recipient_id'))} "
            f"وجوال رقم {_blank(row.get('recipient_phone'))} بصفتي {relation}، "
            f"وبعد توثيق هذا الإقرار والسند في {_blank(row.get('document_place'), BODY_PLACE_OPTIONS[0])}، بما يلي."
        )
    ]
    if relation == BODY_RELATION_AGENT:
        parts.append(
            f"وذلك بموجب الوكالة الشرعية رقم {_blank(row.get('agency_no'))} "
            f"وتاريخها {_blank(row.get('agency_date'))}، "
            f"وصك حصر الورثة رقم {_blank(row.get('heirs_deed_no'))}."
        )
    if relation == BODY_RELATION_DELEGATE:
        parts.append(
            f"وذلك بموجب خطاب التفويض الرسمي / السفارة رقم {_blank(row.get('delegation_no'))}، "
            f"وجهة الدفن أو الترحيل {_blank(row.get('burial_destination'))}."
        )
    parts.append(
        f"بأنني حضرت وعاينت جثمان المتوفى {_blank(row.get('deceased_name'))} "
        f"وجنسيته {_blank(row.get('nationality'))} حامل الهوية رقم {_blank(row.get('deceased_id'))}، "
        f"وتعرّفت عليه تعرّفاً تاماً، وهو المتوفى في الحادث المروري رقم {_blank(row.get('accident_number'))} "
        f"بتاريخ {_blank(row.get('accident_date'))} على {road_phrase}، "
        f"والمودع جثمانه في ثلاجة الموتى لدى {hospital}."
    )
    if conviction == DEATH_CONVICTION_NO:
        parts.append(
            "وأقر بأنني غير مقتنع بسبب الوفاة وأشتبه بوجود شبهة جنائية، "
            "وأطلب إحالة الجثمان للطب الشرعي."
        )
    else:
        parts.append(
            "وأقر بأنني مقتنع تاماً بأن الوفاة ناتجة عن الحادث المروري قضاءً وقدراً "
            "دون شبهة جنائية، ولا أطلب التشريح."
        )
    parts.append(f"وموقفي من الحق الخاص هو {_blank(row.get('private_right'), PRIVATE_RIGHT_OPTIONS[0])}.")
    if conviction == DEATH_CONVICTION_NO:
        parts.append(
            f"ويُتحفظ على الجثمان في ثلاجة الموتى لدى {hospital} "
            "لحين إحالة الملف إلى النيابة العامة والطب الشرعي، ولا يُسلّم للدفن."
        )
    else:
        parts.append(
            f"وقد استلمت الجثمان بموجب خطاب التسليم رقم {_blank(row.get('delivery_letter_no'))} "
            f"وتاريخه {_blank(row.get('delivery_letter_date'))}، "
            f"وتصريح الدفن رقم {_blank(row.get('burial_permit_no'))} "
            f"وتاريخه {_blank(row.get('burial_permit_date'))}، "
            f"من ثلاجة الموتى لدى {hospital} لاستكمال إجراءات الغسل والصلاة والدفن وفق الأنظمة المتبعة."
        )
    parts.append(
        "الشاهد الأول / "
        f"{_blank(row.get('witness_1_name'))} حامل الهوية رقم {_blank(row.get('witness_1_id'))} "
        f"وجوال رقم {_blank(row.get('witness_1_phone'))}، "
        "والشاهد الثاني / "
        f"{_blank(row.get('witness_2_name'))} حامل الهوية رقم {_blank(row.get('witness_2_id'))} "
        f"وجوال رقم {_blank(row.get('witness_2_phone'))}."
    )
    parts.append("وعلى ذلك جرى الإقرار والاستلام والتوقيع بحضور الشهود أدناه.")
    return " ".join(parts)


def build_procedure_receipt_text(record: dict[str, Any] | None) -> str:
    row = dict(record or {})
    status = str(row.get("status") or CONVICTION_OPTIONS[0])
    parts = [
        (
            f"أقر أنا {_blank(row.get('party_name'))} حامل الهوية رقم {_blank(row.get('party_id'))} "
            f"بصفتي {_blank(row.get('role'), 'طرف')}"
        )
    ]
    vehicle = str(row.get("vehicle_type") or "").strip()
    plate = str(row.get("plate") or "").strip()
    if vehicle or plate:
        parts[0] += f"، والمرتبط بالمركبة {_blank(vehicle, 'غير محددة')} ذات اللوحة {_blank(plate)}"
    parts[0] += "."
    if row.get("liability_approved") and row.get("liability_percent") is not None:
        parts.append(f"وبعد اطلاعي على نسبة المسؤولية المحددة لي وقدرها {row.get('liability_percent')}٪.")
    if status == CONVICTION_OPTIONS[1]:
        parts.append(
            "وأقر بأنني غير مقتنع بنسبة المسؤولية وأطلب إحالة الاعتراض لجهة الاختصاص، "
            f"وأسباب الاعتراض بالتفصيل: {_blank(row.get('reason'))}."
        )
    else:
        parts.append("وأقر بأنني مقتنع بنسبة المسؤولية والإجراء المروري المتخذ.")
    received = [str(item).strip() for item in (row.get("received_items") or []) if str(item).strip()]
    if received:
        parts.append("وقد استلمت بموجب هذا السند: " + "، ".join(received) + ".")
    else:
        parts.append("ولم يُحدد في هذا السند ما تم استلامه.")
    parts.append("وعليه جرى التوقيع بعد تلاوة هذا الإقرار والسند.")
    return " ".join(parts)


def _vehicle_for_party(vehicles: list[dict[str, Any]] | None, index: int) -> dict[str, Any]:
    rows = [row for row in vehicles or [] if isinstance(row, dict)]
    if 0 <= index < len(rows):
        return rows[index]
    return rows[0] if rows else {}


def sync_smart_declarations(
    declarations: dict[str, Any] | None,
    parties: list[dict[str, Any]] | None,
    vehicles: list[dict[str, Any]] | None = None,
    context: dict[str, Any] | None = None,
    death_records: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    data = dict(declarations or empty_declarations())
    rows = [row for row in parties or [] if isinstance(row, dict)]
    info = dict(context or {})
    records = [row for row in death_records or [] if isinstance(row, dict)]
    existing_receipts = [dict(item) for item in (data.get("body_receipts") or []) if isinstance(item, dict)]
    legacy = dict(data.get("body_receipt") or {})
    if not existing_receipts and (legacy.get("deceased_name") or legacy.get("recipient_name") or legacy.get("enabled")):
        existing_receipts = [legacy]
    receipts: list[dict[str, Any]] = []
    for index, party in enumerate(rows):
        if not is_deceased_party(party):
            continue
        previous = next(
            (
                item
                for item in existing_receipts
                if item.get("party_index") == index
                or _same_person(str(item.get("deceased_name") or ""), str(item.get("deceased_id") or ""), party)
            ),
            {},
        )
        receipt = empty_body_receipt()
        receipt.update(previous)
        receipt["enabled"] = True
        receipt["party_index"] = index
        receipt["deceased_name"] = party_display_name(party) or receipt.get("deceased_name") or ""
        receipt["deceased_id"] = party_display_id(party) or receipt.get("deceased_id") or ""
        nationality = _party_field(party, "nationality", "الجنسية")
        if nationality:
            receipt["nationality"] = nationality
        receipt["accident_number"] = str(info.get("accident_number") or receipt.get("accident_number") or "")
        receipt["accident_date"] = str(info.get("accident_date") or receipt.get("accident_date") or "")
        receipt["road_name"] = str(info.get("road_name") or receipt.get("road_name") or "")
        death = next((item for item in records if item.get("party_index") == index), {})
        hospital = str(receipt.get("hospital_morgue") or death.get("hospital_morgue") or "").strip()
        receipt["hospital_morgue"] = hospital or DEFAULT_HOSPITAL
        receipt["officer_rank"] = str(info.get("officer_rank") or receipt.get("officer_rank") or "")
        receipt["officer_name"] = str(info.get("officer_name") or receipt.get("officer_name") or "")
        if receipt.get("recipient_relation") not in BODY_RELATION_OPTIONS:
            receipt["recipient_relation"] = BODY_RELATION_FATHER
        if receipt.get("death_conviction") not in DEATH_CONVICTION_OPTIONS:
            receipt["death_conviction"] = DEATH_CONVICTION_YES
        if receipt.get("private_right") not in PRIVATE_RIGHT_OPTIONS:
            receipt["private_right"] = PRIVATE_RIGHT_OPTIONS[0]
        if receipt.get("document_place") not in BODY_PLACE_OPTIONS:
            receipt["document_place"] = BODY_PLACE_OPTIONS[0]
        inferred = infer_father_name(str(receipt.get("deceased_name") or ""))
        current_name = str(receipt.get("recipient_name") or "").strip()
        previous_inferred = str(receipt.get("inferred_recipient_name") or "").strip()
        if receipt.get("recipient_relation") == BODY_RELATION_FATHER and inferred:
            if not current_name or current_name == previous_inferred:
                receipt["recipient_name"] = inferred
        receipt["inferred_recipient_name"] = inferred
        receipt["capture"] = normalize_capture(receipt.get("capture"))
        if not receipt.get("text_manual") or not str(receipt.get("receipt_text") or "").strip():
            receipt["receipt_text"] = build_body_receipt_text(receipt)
        receipts.append(receipt)
    data["body_receipts"] = receipts
    data["body_receipt"] = receipts[0] if receipts else empty_body_receipt()

    data["convictions"] = []
    data["conviction_enabled"] = False
    return data


def declaration_print_blocks(declarations: dict[str, Any] | None) -> list[dict[str, Any]]:
    data = declarations or empty_declarations()
    blocks: list[dict[str, Any]] = []
    for index, row in enumerate(data.get("injured_waivers") or [], start=1):
        if not row or row.get("enabled") is False:
            continue
        name = str(row.get("injured_name") or f"مصاب {index}")
        lines = [
            f"إقرار تنازل مصاب رقم {index}",
            f"اسم المصاب: {name} — الهوية: {row.get('injured_id') or '............'}",
            f"نوع الإصابة: {row.get('injury_type') or '............'} — المستشفى: {row.get('hospital') or '............'}",
            f"المتنازل له: {row.get('waived_to') or '............'}",
            str(row.get("waiver_text") or ""),
            (
                f"الشاهد الأول: {row.get('witness_1_name') or '............'} — "
                f"هويته: {row.get('witness_1_id') or '............'}"
            ),
            (
                f"الشاهد الثاني: {row.get('witness_2_name') or '............'} — "
                f"هويته: {row.get('witness_2_id') or '............'}"
            ),
        ]
        capture = normalize_capture(row.get("capture"))
        lines.extend(capture_context_lines(capture))
        blocks.append(
            {
                "kind": "injured_waiver",
                "title": f"إقرار تنازل مصاب — {name}",
                "party_name": name,
                "party_id": str(row.get("injured_id") or ""),
                "lines": lines,
                "witness_1_name": str(row.get("witness_1_name") or ""),
                "witness_1_id": str(row.get("witness_1_id") or ""),
                "witness_2_name": str(row.get("witness_2_name") or ""),
                "witness_2_id": str(row.get("witness_2_id") or ""),
                "capture": capture,
            }
        )
    heirs = data.get("heirs_waiver") or {}
    if heirs.get("enabled"):
        lines = [
            "إقرار تنازل ذوي المتوفى عن الحق الخاص",
            f"اسم المتوفى: {heirs.get('deceased_name') or '............'}",
            f"الوكيل الشرعي أو الورثة: {heirs.get('agent_or_heirs') or '............'}",
            f"رقم الهوية: {heirs.get('id_number') or '............'}",
            (
                f"صك حصر الورثة رقم: {heirs.get('heirs_deed_no') or '............'} "
                f"وتاريخه: {heirs.get('heirs_deed_date') or '............'}"
            ),
            (
                f"الوكالة الشرعية رقم: {heirs.get('agency_no') or '............'} "
                f"وتاريخها: {heirs.get('agency_date') or '............'}"
            ),
            str(heirs.get("waiver_text") or ""),
            "ونؤكد أن التنازل عن الحق الخاص لا يسقط الحق العام.",
        ]
        capture = normalize_capture(heirs.get("capture"))
        lines.extend(capture_context_lines(capture))
        blocks.append(
            {
                "kind": "heirs_waiver",
                "title": "إقرار تنازل ذوي المتوفى",
                "party_name": str(heirs.get("agent_or_heirs") or "الورثة"),
                "party_id": str(heirs.get("id_number") or ""),
                "lines": lines,
                "witness_1_name": str(heirs.get("witness_1_name") or ""),
                "witness_1_id": str(heirs.get("witness_1_id") or ""),
                "witness_2_name": str(heirs.get("witness_2_name") or ""),
                "witness_2_id": str(heirs.get("witness_2_id") or ""),
                "capture": capture,
            }
        )
    receipts = [item for item in (data.get("body_receipts") or []) if isinstance(item, dict)]
    if not receipts:
        legacy = data.get("body_receipt") or {}
        if legacy.get("enabled") or legacy.get("deceased_name") or legacy.get("recipient_name"):
            receipts = [legacy]
    for body in receipts:
        if body.get("enabled") is False:
            continue
        text = build_body_receipt_text(body)
        if body.get("text_manual") and str(body.get("receipt_text") or "").strip():
            manual = str(body.get("receipt_text") or "").strip()
            if ".............." not in manual:
                text = manual
        capture = normalize_capture(body.get("capture"))
        blocks.append(
            {
                "kind": "body_receipt",
                "title": BODY_RECEIPT_TITLE,
                "party_name": str(body.get("recipient_name") or "المستلم"),
                "party_id": str(body.get("recipient_id") or ""),
                "lines": [text],
                "body_text": text,
                "signer_label": "المُقر والمستلم",
                "witness_1_name": str(body.get("witness_1_name") or ""),
                "witness_1_id": str(body.get("witness_1_id") or ""),
                "witness_2_name": str(body.get("witness_2_name") or ""),
                "witness_2_id": str(body.get("witness_2_id") or ""),
                "capture": capture,
            }
        )
    return blocks


def normalize_declarations(raw: dict[str, Any] | None, parties: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    data = empty_declarations()
    incoming = dict(raw or {})
    data["conviction_enabled"] = False
    data["convictions"] = []
    data["injured_waivers"] = [_with_capture(item) for item in (incoming.get("injured_waivers") or [])]
    heirs = empty_heirs_waiver()
    heirs.update(dict(incoming.get("heirs_waiver") or {}))
    data["heirs_waiver"] = _with_capture(heirs)
    body = empty_body_receipt()
    body.update(dict(incoming.get("body_receipt") or {}))
    data["body_receipt"] = _with_capture(body)
    receipts = []
    for item in incoming.get("body_receipts") or []:
        if not isinstance(item, dict):
            continue
        receipt = empty_body_receipt()
        receipt.update(item)
        receipts.append(_with_capture(receipt))
    data["body_receipts"] = receipts
    data["death_records"] = [dict(item) for item in (incoming.get("death_records") or []) if isinstance(item, dict)]
    data["party_consciousness"] = dict(incoming.get("party_consciousness") or {})
    if parties:
        data = sync_smart_declarations(
            data,
            parties,
            death_records=data.get("death_records") or [],
        )
    return data


def _with_capture(row: dict[str, Any] | None) -> dict[str, Any]:
    item = dict(row or {})
    item["capture"] = normalize_capture(item.get("capture"))
    return item


def clone_declarations(data: dict[str, Any] | None) -> dict[str, Any]:
    return deepcopy(normalize_declarations(data))
