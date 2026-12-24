# -*- coding: utf-8 -*-
"""بنك أسئلة التحقيق العميق ونماذج الإقرارات الرسمية لملف الاستدلال."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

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
    "مقتنع بالإجراء المبدئي",
    "غير مقتنع ويطلب الإحالة لجهة الاختصاص",
]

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
        "capture": empty_capture(),
    }


def empty_body_receipt() -> dict[str, Any]:
    return {
        "enabled": False,
        "deceased_name": "",
        "deceased_id": "",
        "hospital_morgue": "",
        "delivery_letter_no": "",
        "burial_permit_no": "",
        "recipient_name": "",
        "recipient_id": "",
        "recipient_relation": "",
        "recipient_phone": "",
        "receipt_text": (
            "أقر أنا المستلم المذكور أعلاه بأنني استلمت جثمان المتوفى لاستكمال إجراءات الدفن، "
            "بعد التحقق من هويته ومطابقة بيانات خطاب التسليم وتصريح الدفن."
        ),
        "capture": empty_capture(),
    }


def empty_conviction_row(party_name: str = "", party_id: str = "", role: str = "") -> dict[str, Any]:
    return {
        "party_name": party_name,
        "party_id": party_id,
        "role": role,
        "status": CONVICTION_OPTIONS[0],
        "reason": "",
        "capture": empty_capture(),
    }


def empty_declarations() -> dict[str, Any]:
    return {
        "conviction_enabled": True,
        "convictions": [],
        "injured_waivers": [],
        "heirs_waiver": empty_heirs_waiver(),
        "body_receipt": empty_body_receipt(),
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


def _identity_answer(party: dict[str, Any]) -> str:
    name = _party_field(party, "name", "الاسم") or "................"
    nationality = _party_field(party, "nationality", "الجنسية") or "................"
    ident = _party_field(party, "id_number", "الهوية") or "................"
    age = _party_field(party, "age", "العمر") or "................"
    job = _party_field(party, "occupation", "profession", "المهنة") or "................"
    address = _party_field(party, "address", "residence", "السكن", "مقر السكن") or "................"
    phone = _party_field(party, "phone", "mobile", "الجوال", "رقم الجوال") or "................"
    return (
        f"الاسم: {name} — الجنسية: {nationality} — الهوية: {ident} — "
        f"العمر: {age} — المهنة: {job} — السكن: {address} — الجوال: {phone}."
    )


def _is_narrative_question(question: str) -> bool:
    return str(question or "").strip().startswith("اشرح كيف وقع الحادث بالتفصيل")


def ensure_narrative_question(qa: list[Any] | None) -> tuple[list[dict[str, str]], bool]:
    items: list[dict[str, str]] = []
    for raw in qa or []:
        if isinstance(raw, dict):
            items.append({"q": str(raw.get("q") or ""), "a": str(raw.get("a") or "")})
    if len(items) > 1 and _is_narrative_question(items[1].get("q") or ""):
        items[1]["q"] = NARRATIVE_QUESTION
        return items, False
    found_index = next(
        (index for index, item in enumerate(items) if _is_narrative_question(item.get("q") or "")),
        None,
    )
    if found_index is not None:
        narrative = items.pop(found_index)
        narrative["q"] = NARRATIVE_QUESTION
        insert_at = 1 if items else 0
        items.insert(insert_at, narrative)
        return items, True
    insert_at = 1 if items else 0
    items.insert(insert_at, _qa(NARRATIVE_QUESTION, ""))
    return items, True


def normalize_interrogation_blocks(blocks: list[Any] | None) -> tuple[list[dict[str, Any]], bool]:
    normalized: list[dict[str, Any]] = []
    changed = False
    for raw in blocks or []:
        if not isinstance(raw, dict):
            continue
        block = dict(raw)
        qa, qa_changed = ensure_narrative_question(block.get("qa") or [])
        block["qa"] = qa
        changed = changed or qa_changed
        normalized.append(block)
    return normalized, changed


def _role_kind(role: str) -> str:
    text = str(role or "")
    if "شاهد" in text:
        return "witness"
    if "مالك" in text:
        return "owner"
    if "ماش" in text or "دهس" in text:
        return "pedestrian"
    if "مرافق" in text or "راكب" in text:
        return "passenger"
    return "driver"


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
                    f"التأهيل المدون: {license_no or 'يُستكمل عند الاستجواب'}.",
                ),
                _qa(
                    "من مالك المركبة التي كنت تقودها، ومن الذي سلّمك إياها، وبأي صفة؟",
                    f"المالك المدون: {owner or 'يُستكمل عند الاستجواب'} — اللوحة: {plate or 'غير مدونة'}.",
                ),
                _qa(
                    "ما حالة تأمين المركبة، وما اسم شركة التأمين ورقم الوثيقة وتاريخ انتهائها؟",
                    f"حالة التأمين المدونة: {insurance or 'تُستكمل عند الاستجواب'}.",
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
            f"الموقع المدون: {location} — التاريخ: {date or 'غير مدون'} — الوقت: {time or 'غير مدون'}.",
        )
    ]
    if role_kind == "driver":
        items.extend(
            [
                _qa(
                    "ما سرعتك التقديرية لحظة الخطر، وما سرعة الطريق المحددة في الموقع؟",
                    f"سرعة الطريق المدونة: {road_speed or '......'} كم/س.",
                ),
                _qa("على أي مسافة رأيت الخطر لأول مرة، وما الذي قمت به لمحاولة التلافي؟", ""),
                _qa("ما حالة مركبتك الفنية قبل الحادث من فرامل وأنوار وإطارات ومقود؟", ""),
                _qa("هل كنت منشغلاً بالجوال أو بأي شاغل آخر أثناء القيادة؟", ""),
                _qa("هل كنت تربط حزام الأمان، وهل كان الركاب كذلك؟", ""),
            ]
        )
    elif role_kind in {"passenger", "witness"}:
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
    qa = []
    qa.extend(_foundation_questions(party, vehicle, role_kind))
    qa.extend(_occurrence_questions(context, role_kind))
    qa.extend(_scenario_questions(scenario, role_kind, context))
    qa.append(_qa(CLOSING_QUESTION, "ليست لدي أقوال أخرى، وهذه أقوالي وأنا مسؤول عنها."))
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


def generate_interrogations(
    parties: list[dict[str, Any]],
    vehicles: list[dict[str, Any]],
    scenario: str,
    context: dict[str, Any],
) -> list[dict[str, Any]]:
    scenario = scenario if scenario in INVESTIGATION_SCENARIOS else infer_scenario(
        str(context.get("accident_type") or ""),
        int(context.get("injuries") or 0),
        int(context.get("deaths") or 0),
        str(context.get("cause") or ""),
    )
    blocks: list[dict[str, Any]] = []
    for index, party in enumerate(parties):
        vehicle = vehicles[index] if index < len(vehicles) else (vehicles[0] if vehicles else {})
        blocks.append(generate_party_interrogation(party, vehicle, scenario, context, index))
    if scenario == "قيادة مركبة بدون رخصة — استجواب السائق ومالك المركبة":
        owners_present = any(_role_kind(str(p.get("role") or p.get("المشاركة") or "")) == "owner" for p in parties)
        if not owners_present:
            for index, vehicle in enumerate(vehicles):
                owner_name = str(vehicle.get("owner") or vehicle.get("ملكية المركبة") or "").strip()
                if not owner_name:
                    continue
                owner_party = {"name": owner_name, "role": "مالك المركبة", "id_number": ""}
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
    return blocks


def seed_convictions(parties: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for party in parties:
        rows.append(
            empty_conviction_row(
                str(party.get("name") or party.get("الاسم") or ""),
                str(party.get("id_number") or party.get("الهوية") or ""),
                str(party.get("role") or party.get("المشاركة") or ""),
            )
        )
    return rows


def declaration_print_blocks(declarations: dict[str, Any] | None) -> list[dict[str, Any]]:
    data = declarations or empty_declarations()
    blocks: list[dict[str, Any]] = []
    if data.get("conviction_enabled", True):
        for row in data.get("convictions") or []:
            name = str(row.get("party_name") or "المقر")
            status = str(row.get("status") or CONVICTION_OPTIONS[0])
            reason = str(row.get("reason") or "").strip()
            lines = [
                f"إقرار القناعة للطرف / {name}",
                f"الصفة: {row.get('role') or ''} — الهوية: {row.get('party_id') or '............'}",
                f"حالة القناعة: {status}",
            ]
            if status == CONVICTION_OPTIONS[1]:
                lines.append(f"سبب عدم القناعة وطلب الإحالة: {reason or '........................'}")
            lines.append("وعليه جرى التوقيع والبصمة بعد تلاوة هذا الإقرار.")
            capture = normalize_capture(row.get("capture"))
            lines.extend(capture_context_lines(capture))
            blocks.append(
                {
                    "kind": "conviction",
                    "title": f"إقرار القناعة — {name}",
                    "party_name": name,
                    "party_id": str(row.get("party_id") or ""),
                    "lines": lines,
                    "capture": capture,
                }
            )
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
                "capture": capture,
            }
        )
    body = data.get("body_receipt") or {}
    if body.get("enabled"):
        lines = [
            "محضر وإقرار استلام جثمان",
            f"اسم المتوفى: {body.get('deceased_name') or '............'} — الهوية: {body.get('deceased_id') or '............'}",
            f"المستشفى / الثلاجة: {body.get('hospital_morgue') or '............'}",
            (
                f"رقم خطاب التسليم: {body.get('delivery_letter_no') or '............'} — "
                f"تصريح الدفن: {body.get('burial_permit_no') or '............'}"
            ),
            (
                f"المستلم: {body.get('recipient_name') or '............'} — "
                f"الهوية: {body.get('recipient_id') or '............'}"
            ),
            (
                f"صلة القرابة: {body.get('recipient_relation') or '............'} — "
                f"الجوال: {body.get('recipient_phone') or '............'}"
            ),
            str(body.get("receipt_text") or ""),
        ]
        capture = normalize_capture(body.get("capture"))
        lines.extend(capture_context_lines(capture))
        blocks.append(
            {
                "kind": "body_receipt",
                "title": "محضر استلام جثمان",
                "party_name": str(body.get("recipient_name") or "المستلم"),
                "party_id": str(body.get("recipient_id") or ""),
                "lines": lines,
                "capture": capture,
            }
        )
    return blocks


def normalize_declarations(raw: dict[str, Any] | None, parties: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    data = empty_declarations()
    incoming = dict(raw or {})
    data["conviction_enabled"] = bool(incoming.get("conviction_enabled", True))
    convictions = list(incoming.get("convictions") or [])
    if not convictions and parties:
        convictions = seed_convictions(parties)
    data["convictions"] = [_with_capture(item) for item in convictions]
    data["injured_waivers"] = [_with_capture(item) for item in (incoming.get("injured_waivers") or [])]
    heirs = empty_heirs_waiver()
    heirs.update(dict(incoming.get("heirs_waiver") or {}))
    data["heirs_waiver"] = _with_capture(heirs)
    body = empty_body_receipt()
    body.update(dict(incoming.get("body_receipt") or {}))
    data["body_receipt"] = _with_capture(body)
    return data


def _with_capture(row: dict[str, Any] | None) -> dict[str, Any]:
    item = dict(row or {})
    item["capture"] = normalize_capture(item.get("capture"))
    return item


def clone_declarations(data: dict[str, Any] | None) -> dict[str, Any]:
    return deepcopy(normalize_declarations(data))
