# -*- coding: utf-8 -*-
"""محرك السيناريوهات وأسئلة الاستجواب والمواد النظامية ونسب المسؤولية.

المرحلة الأولى تضم ثلاثة سيناريوهات نموذجية، والسجل جاهز لاستقبال
بقية السيناريوهات في المرحلة الثانية عبر register_scenario.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Callable

from investigation_engine import ensure_narrative_question

LIABILITY_PERCENTS = (0, 25, 50, 75, 100)

LEGAL_ARTICLES: dict[str, dict[str, str]] = {
    "nizam_53": {
        "source": "نظام المرور",
        "article": "المادة الثالثة والخمسون",
        "paragraph": "",
        "text": "جهة السير على الطرق هي الجهة اليمنى.",
    },
    "nizam_55": {
        "source": "نظام المرور",
        "article": "المادة الخامسة والخمسون",
        "paragraph": "",
        "text": "على المشاة السير في الأماكن المخصصة لهم، وفق ما تحدده اللائحة.",
    },
    "nizam_59": {
        "source": "نظام المرور",
        "article": "المادة التاسعة والخمسون",
        "paragraph": "",
        "text": (
            "تنقسم الحوادث المرورية إلى قسمين: أ - الحادث المروري البسيط. "
            "ب - الحادث المروري الجسيم. وتحدد اللائحة تفاصيل ذلك."
        ),
    },
    "nizam_60": {
        "source": "نظام المرور",
        "article": "المادة الستون",
        "paragraph": "",
        "text": (
            "يعد الحادث المروري موجبا للمسئولية إذا نتج من الإهمال، "
            "أو قلة الاحتراز، أو عدم مراعاة الأنظمة."
        ),
    },
    "nizam_61": {
        "source": "نظام المرور",
        "article": "المادة الحادية والستون",
        "paragraph": "",
        "text": (
            "تباشر الإدارة المختصة إجراءات التحقيق في الحادث فور وقوعه، "
            "وتستكمل الإجراءات بأسرع وقت ممكن، وإذا نتج من الحادث وفاة أو إصابة "
            "بدنية جسيمة وجب إيقاف السائق المتسبب مدة لا تتجاوز اثنتين وسبعين ساعة، "
            "وللمحكمة المختصة تمديد هذه المدة، ويتحتم في جميع الأحوال إطلاق سراح "
            "السائق فور تقديم كفالة غرامية أو حضورية أو وثيقة التأمين المطلوبة، "
            "وفي حال الاختلاف يكون الفصل للمحاكم المختصة."
        ),
    },
    "nizam_62": {
        "source": "نظام المرور",
        "article": "المادة الثانية والستون",
        "paragraph": "",
        "text": (
            "كل من أتلف نفس إنسان - كلا أو بعضا - في حادث سير متعديا أو مفرطا، "
            "يعاقب بالسجن مدة لا تزيد على سنة واحدة، وبغرامة مالية لا تزيد على "
            "عشرة آلاف ريال، أو بإحدى هاتين العقوبتين، دون إخلال بما يتقرر للحق الخاص."
        ),
    },
    "nizam_63": {
        "source": "نظام المرور",
        "article": "المادة الثالثة والستون",
        "paragraph": "",
        "text": (
            "مع مراعاة ما ورد في المادتين (الحادية والستين) و(الثانية والستين) من هذا النظام، "
            "على كل سائق يكون طرفاً في حادث مروري أن يوقف المركبة في مكان الحادث، "
            "ويبادر بإبلاغ الإدارة المختصة، وأن يقدم المساعدة الممكنة لمصابي الحادث، "
            "فإن لم يقم بذلك يعاقب بغرامة مالية لا تزيد على (عشرة آلاف) ريال، "
            "أو بالسجن مدة لا تزيد على (ثلاثة) أشهر، أو بهما معاً."
        ),
    },
    "laiha_1_59": {
        "source": "اللائحة التنفيذية لنظام المرور",
        "article": "المادة التاسعة والخمسون",
        "paragraph": "الفقرة 1/59",
        "text": (
            "الحادث المروري: ما نتج من جراء استخدام المركبة أو نتج عن حمولتها دون قصد "
            "وهي في حالة حركة أما ما يحدث على المركبة أو منها وهي واقفة وكذلك حوادث العمد "
            "فيختص بالتحقيق في ذلك أقسام الشرطة وإذا حدث حريق لمركبة وهي واقفة فيختص "
            "بالتحقيق في ذلك الدفاع المدني."
        ),
    },
    "laiha_2_59": {
        "source": "اللائحة التنفيذية لنظام المرور",
        "article": "المادة التاسعة والخمسون",
        "paragraph": "الفقرة 2/59",
        "text": (
            "الحادث المروري البسيط: ما ينتج عنه أضرار وتلفيات بالممتلكات خاصة أو عامة "
            "وينتج عنه إصابة قد تؤدي إلى ألم بالمصاب دون الحاجة إلى نقله للمستشفى."
        ),
    },
    "laiha_3_59": {
        "source": "اللائحة التنفيذية لنظام المرور",
        "article": "المادة التاسعة والخمسون",
        "paragraph": "الفقرة 3/59",
        "text": (
            "الحادث المروري الجسيم وهو ما ينتج عنه: 1/3/59 - حالة وفاة أو أكثر. "
            "2/3/59 - إصابة بليغة: ما نتج عن الحادث من إصابات أو كسور تستوجب نقل المصاب "
            "للمستشفى أو تنويمه. 3/3/59 - تلفيات جسمية: ما نتج عن الحادث من خسائر بليغة "
            "في الأموال الخاصة أو العامة."
        ),
    },
    "laiha_1_60": {
        "source": "اللائحة التنفيذية لنظام المرور",
        "article": "المادة الستون",
        "paragraph": "الفقرة 1/60",
        "text": (
            "تقع المسئولية في الحادث المروري عند وجود علاقة سببية بين الفعل والنتيجة "
            "بصورة مباشرة أو غير مباشرة."
        ),
    },
    "laiha_2_60": {
        "source": "اللائحة التنفيذية لنظام المرور",
        "article": "المادة الستون",
        "paragraph": "الفقرة 2/60",
        "text": (
            "تحدد نسبة الخطأ وفق المعيار النسبي (100% ، 75% ، 50% ، 25%) وفق الأسباب التالية:"
        ),
    },
    "laiha_1_2_60": {
        "source": "اللائحة التنفيذية لنظام المرور",
        "article": "المادة الستون",
        "paragraph": "الفقرة 1/2/60",
        "text": (
            "الإهمال: ترك عمل كان يجب فعله، أو الامتناع عن اتخاذ فعل يوجبه الحذر والاحتياط "
            "ولو اتخذ ذلك الفعل لما وقع الحادث المروري."
        ),
    },
    "laiha_2_2_60": {
        "source": "اللائحة التنفيذية لنظام المرور",
        "article": "المادة الستون",
        "paragraph": "الفقرة 2/2/60",
        "text": "قلة الاحتراز: ارتكاب فعل خاطئ يدل على قلة التبصر وعدم تقدير النتائج.",
    },
    "laiha_3_2_60": {
        "source": "اللائحة التنفيذية لنظام المرور",
        "article": "المادة الستون",
        "paragraph": "الفقرة 3/2/60",
        "text": "عدم مراعاة الأنظمة: ارتكاب فعل يخالف الأنظمة الواجب إتباعها.",
    },
    "laiha_3_60": {
        "source": "اللائحة التنفيذية لنظام المرور",
        "article": "المادة الستون",
        "paragraph": "الفقرة 3/60",
        "text": (
            "يتم تسبيب مسؤولية الحادث المروري بوصف الفعل الذي تم ارتكابه أو تم الامتناع عنه "
            "والذي تسبب في وقوع الحادث المروري، وتصنيف ذلك وفقاً لأسباب المسئولية الواردة "
            "في المادة رقم (2/60) من هذه اللائحة."
        ),
    },
    "laiha_4_60": {
        "source": "اللائحة التنفيذية لنظام المرور",
        "article": "المادة الستون",
        "paragraph": "الفقرة 4/60",
        "text": (
            "يعفى سائق المركبة من الحق العام إذا وقع الحادث بسبب قوة قاهرة خارجة عن إرادته."
        ),
    },
    "laiha_4_61": {
        "source": "اللائحة التنفيذية لنظام المرور",
        "article": "المادة الحادية والستون",
        "paragraph": "الفقرة 4/61",
        "text": "تتم إجراءات الإستدلال في الحوادث المرورية وفق النموذج المعتمد لذلك.",
    },
    "laiha_6_5_61": {
        "source": "اللائحة التنفيذية لنظام المرور",
        "article": "المادة الحادية والستون",
        "paragraph": "الفقرة 6/5/61",
        "text": (
            "بيان موقع الحادث ووقت وقوعه وحالة الطقس والطريق وعدد أطرافه وحالتهم الصحية "
            "وتحديد السائقين ومعلومات المركبات المشتركة في الحادث وأماكن استقرارها بعد الحادث "
            "ومواقع التلفيات بها وتحديد أسباب الحادث وكيفية وقوعه."
        ),
    },
    "laiha_8_5_61": {
        "source": "اللائحة التنفيذية لنظام المرور",
        "article": "المادة الحادية والستون",
        "paragraph": "الفقرة 8/5/61",
        "text": "إعداد رسم كروكي للحادث بالأجهزة والأدوات المساعدة وتوثيقه تقنياً.",
    },
    "laiha_7_61": {
        "source": "اللائحة التنفيذية لنظام المرور",
        "article": "المادة الحادية والستون",
        "paragraph": "الفقرة 7/61",
        "text": (
            "تقوم الإدارة المختصة فور وقوع الحادث المروري الذي ترتب عليه حق عام بإشعار "
            "النيابة العامة وترفع إليها ملف القضية وفقاً لنظام الإجراءات الجزائية ولائحته التنفيذية."
        ),
    },
    "laiha_4_55": {
        "source": "اللائحة التنفيذية لنظام المرور",
        "article": "المادة الخامسة والخمسون",
        "paragraph": "الفقرة 4/55",
        "text": (
            "على سائق المركبة في حالة وجود ممر خاص للمشاة محدد بعلامات على سطح الطريق "
            "ولا يوجد أحد منسوبي الجهة المخولة بتطبيق النظام أو إشارة ضوئية تنظم عملية العبور "
            "مراعاة الاقتراب من الممر بسرعة معتدلة جداً لكيلا يتعرض المشاة الذين باشروا العبور "
            "في الممر للخطر، وعند الضرورة يجب عليه التوقف التام لإفساح الطريق للمشاة."
        ),
    },
    "laiha_7_55": {
        "source": "اللائحة التنفيذية لنظام المرور",
        "article": "المادة الخامسة والخمسون",
        "paragraph": "الفقرة 7/55",
        "text": (
            "على المشاة في حالة عبور الطريق مراعاة ما يأتي: إذا كان ممر العبور مجهزاً بإشارة "
            "ضوئية للمشاة فعليهم مراعاة هذه الإشارة، وعند عبور المشاة للطريق من الممرات غير "
            "المخصصة لهم بواسطة لوحة أو علامات على الأرض فيجب ألا يباشروا العبور إلا بعد التأكد "
            "أولاً من أنهم لا يعيقون حركة المرور."
        ),
    },
    "laiha_10_55": {
        "source": "اللائحة التنفيذية لنظام المرور",
        "article": "المادة الخامسة والخمسون",
        "paragraph": "الفقرة 10/55",
        "text": (
            "على سائق المركبة ألا يعرض المشاة الذين يسيرون على الأرصفة وعلى جوانب الطريق "
            "وكذلك الذين يسيرون في نهر الطريق للخطر."
        ),
    },
}

ScenarioBuilder = Callable[[dict[str, Any]], dict[str, Any]]

_SCENARIOS: dict[str, dict[str, Any]] = {}


def register_scenario(scenario: dict[str, Any]) -> None:
    scenario_id = str(scenario["id"])
    _SCENARIOS[scenario_id] = scenario


def list_scenarios() -> list[dict[str, str]]:
    return [
        {
            "id": item["id"],
            "title": item["title"],
            "summary": item["summary"],
            "accident_class": item["accident_class"],
        }
        for item in _SCENARIOS.values()
    ]


def get_scenario(scenario_id: str) -> dict[str, Any] | None:
    item = _SCENARIOS.get(scenario_id)
    return deepcopy(item) if item else None


def article_label(article_id: str) -> str:
    item = LEGAL_ARTICLES.get(article_id)
    if not item:
        return article_id
    paragraph = f" — {item['paragraph']}" if item.get("paragraph") else ""
    return f"{item['source']} / {item['article']}{paragraph}"


def format_article(article_id: str) -> str:
    item = LEGAL_ARTICLES.get(article_id)
    if not item:
        return article_id
    paragraph = f" {item['paragraph']}" if item.get("paragraph") else ""
    return f"{item['source']}، {item['article']}{paragraph}: {item['text']}"


def _party_name(parties: list[dict[str, Any]], index: int, fallback: str) -> str:
    if 0 <= index < len(parties):
        name = str(parties[index].get("name") or "").strip()
        if name:
            return name
    return fallback


def _vehicle_desc(vehicles: list[dict[str, Any]], index: int, fallback: str) -> str:
    if 0 <= index < len(vehicles):
        vehicle = vehicles[index]
        parts = [
            str(vehicle.get("vehicle_type") or "").strip(),
            str(vehicle.get("make") or "").strip(),
            str(vehicle.get("model") or "").strip(),
            str(vehicle.get("color") or "").strip(),
            f"لوحة {vehicle.get('plate')}" if vehicle.get("plate") else "",
        ]
        text = " ".join(part for part in parts if part)
        if text:
            return text
    return fallback


def _drivers(parties: list[dict[str, Any]]) -> list[tuple[int, dict[str, Any]]]:
    found = [(i, p) for i, p in enumerate(parties) if p.get("role") == "سائق"]
    if found:
        return found
    return [(i, p) for i, p in enumerate(parties)]


def _by_role(parties: list[dict[str, Any]], role: str) -> list[tuple[int, dict[str, Any]]]:
    return [(i, p) for i, p in enumerate(parties) if p.get("role") == role]


def _fill(template: str, mapping: dict[str, str]) -> str:
    text = template
    for key, value in mapping.items():
        text = text.replace("{" + key + "}", value)
    return text


def _qa_block(party_index: int, party_name: str, role: str, pairs: list[tuple[str, str]]) -> dict[str, Any]:
    return {
        "party_index": party_index,
        "party_name": party_name,
        "role": role,
        "qa": [{"q": q, "a": a} for q, a in pairs],
    }


def _context(case: dict[str, Any]) -> dict[str, str]:
    report = case.get("report") or {}
    parties = case.get("parties") or []
    vehicles = case.get("vehicles") or []
    drivers = _drivers(parties)
    d1_i, d1 = drivers[0] if drivers else (0, {})
    d2_i, d2 = drivers[1] if len(drivers) > 1 else (1, {})
    pedestrians = _by_role(parties, "مشاة")
    injured = _by_role(parties, "مصاب")
    p_i, ped = pedestrians[0] if pedestrians else (injured[0] if injured else (0, {}))
    weather = "، ".join(report.get("weather") or []) or "صحو"
    road = "، ".join(report.get("road_condition") or []) or "جاف"
    lighting = "، ".join(report.get("lighting") or []) or "نهار"
    return {
        "d1": str(d1.get("name") or "السائق الأول"),
        "d2": str(d2.get("name") or "السائق الثاني"),
        "ped": str(ped.get("name") or "المشاة"),
        "d1_i": str(d1_i),
        "d2_i": str(d2_i),
        "p_i": str(p_i),
        "v1": _vehicle_desc(vehicles, 0, "المركبة الأولى"),
        "v2": _vehicle_desc(vehicles, 1, "المركبة الثانية"),
        "location": str(report.get("location") or "موقع الحادث"),
        "road": str(report.get("road_name") or "الطريق"),
        "date": str(report.get("accident_date") or "تاريخ الحادث"),
        "time": str(report.get("accident_time") or "وقت الحادث"),
        "weather": weather,
        "road_state": road,
        "lighting": lighting,
        "narrative": str(report.get("narrative") or ""),
    }


def generate_interrogations(case: dict[str, Any]) -> list[dict[str, Any]]:
    scenario = get_scenario(str((case.get("report") or {}).get("scenario_id") or ""))
    if not scenario:
        scenario = get_scenario("damage_deviation")
    assert scenario is not None
    ctx = _context(case)
    parties = case.get("parties") or []
    blocks: list[dict[str, Any]] = []
    templates = scenario["qa_templates"]
    drivers = _drivers(parties)
    for order, (index, party) in enumerate(drivers):
        key = "driver_1" if order == 0 else "driver_2"
        pairs_src = templates.get(key) or templates.get("driver_1") or []
        name = str(party.get("name") or f"السائق {order + 1}")
        mapping = dict(ctx)
        mapping["self"] = name
        mapping["other"] = ctx["d2"] if order == 0 else ctx["d1"]
        mapping["self_v"] = ctx["v1"] if order == 0 else ctx["v2"]
        mapping["other_v"] = ctx["v2"] if order == 0 else ctx["v1"]
        pairs = [(_fill(q, mapping), _fill(a, mapping)) for q, a in pairs_src]
        qa, _changed = ensure_narrative_question([{"q": q, "a": a} for q, a in pairs])
        blocks.append(_qa_block(index, name, str(party.get("role") or "سائق"), [(item["q"], item["a"]) for item in qa]))
    for role, template_key in (("مصاب", "injured"), ("راكب", "passenger"), ("شاهد", "witness"), ("مشاة", "pedestrian")):
        for index, party in _by_role(parties, role):
            pairs_src = templates.get(template_key) or templates.get("witness") or []
            name = str(party.get("name") or role)
            mapping = dict(ctx)
            mapping["self"] = name
            pairs = [(_fill(q, mapping), _fill(a, mapping)) for q, a in pairs_src]
            qa, _changed = ensure_narrative_question([{"q": q, "a": a} for q, a in pairs])
            blocks.append(_qa_block(index, name, role, [(item["q"], item["a"]) for item in qa]))
    return blocks


def suggest_liability(case: dict[str, Any]) -> list[dict[str, Any]]:
    scenario = get_scenario(str((case.get("report") or {}).get("scenario_id") or ""))
    if not scenario:
        scenario = get_scenario("damage_deviation")
    assert scenario is not None
    parties = case.get("parties") or []
    suggestions = scenario["liability_rule"](case)
    result: list[dict[str, Any]] = []
    for item in suggestions:
        index = int(item.get("party_index", 0))
        name = _party_name(parties, index, str(item.get("party_name") or f"طرف {index + 1}"))
        percent = int(item.get("percent", 0))
        if percent not in LIABILITY_PERCENTS:
            percent = min(LIABILITY_PERCENTS, key=lambda p: abs(p - percent))
        result.append(
            {
                "party_index": index,
                "party_name": name,
                "percent": percent,
                "reasons": str(item.get("reasons") or ""),
                "cause_class": str(item.get("cause_class") or "عدم مراعاة الأنظمة"),
            }
        )
    return result


def suggested_article_ids(scenario_id: str) -> list[str]:
    scenario = get_scenario(scenario_id)
    if not scenario:
        return ["nizam_60", "laiha_2_60", "laiha_3_60"]
    return list(scenario.get("article_ids") or [])


def apply_scenario_defaults(case: dict[str, Any]) -> dict[str, Any]:
    scenario_id = str((case.get("report") or {}).get("scenario_id") or "damage_deviation")
    scenario = get_scenario(scenario_id)
    if not scenario:
        return case
    report = case.setdefault("report", {})
    if not report.get("narrative"):
        report["narrative"] = scenario.get("default_narrative", "")
    if not report.get("accident_class"):
        report["accident_class"] = scenario.get("accident_class", "بسيط")
    opinion = case.setdefault("technical_opinion", {})
    if not opinion.get("legal_article_ids"):
        opinion["legal_article_ids"] = suggested_article_ids(scenario_id)
    if not opinion.get("causes"):
        opinion["causes"] = scenario.get("default_causes", "")
    if not opinion.get("how_occurred"):
        opinion["how_occurred"] = scenario.get("default_how", "")
    if not case.get("interrogations"):
        case["interrogations"] = generate_interrogations(case)
    if not opinion.get("liability"):
        opinion["liability"] = suggest_liability(case)
    if not opinion.get("opinion_text"):
        opinion["opinion_text"] = build_opinion_text(case)
    return case


def build_opinion_text(case: dict[str, Any]) -> str:
    opinion = case.get("technical_opinion") or {}
    liability = opinion.get("liability") or suggest_liability(case)
    lines = [
        "بعد الاطلاع على محضر المعاينة والرسم الكروكي وأقوال الأطراف والشهود، "
        "وعلى النصوص النظامية ذات العلاقة، يتقرر تحديد المسؤولية ونسبتها على النحو الآتي:"
    ]
    for item in liability:
        lines.append(
            f"- {item.get('party_name')}: نسبة المسؤولية {item.get('percent')}٪، "
            f"وسببها {item.get('cause_class')}؛ {item.get('reasons')}"
        )
    causes = str(opinion.get("causes") or "").strip()
    if causes:
        lines.append(f"أسباب الحادث: {causes}")
    return "\n".join(lines)


def _liability_damage_deviation(case: dict[str, Any]) -> list[dict[str, Any]]:
    parties = case.get("parties") or []
    drivers = _drivers(parties)
    result = []
    if drivers:
        result.append(
            {
                "party_index": drivers[0][0],
                "percent": 100,
                "cause_class": "عدم مراعاة الأنظمة",
                "reasons": (
                    "انحرافه المفاجئ عن مساره دون التأكد من خلو المسار المجاور، "
                    "مما أدى إلى وقوع التصادم والتلفيات."
                ),
            }
        )
    if len(drivers) > 1:
        result.append(
            {
                "party_index": drivers[1][0],
                "percent": 0,
                "cause_class": "انتفاء العلاقة السببية",
                "reasons": "سيره في مساره النظامي وعدم صدور فعل مؤثر منه في وقوع الحادث.",
            }
        )
    return result


def _liability_injury(case: dict[str, Any]) -> list[dict[str, Any]]:
    parties = case.get("parties") or []
    drivers = _drivers(parties)
    result = []
    if drivers:
        result.append(
            {
                "party_index": drivers[0][0],
                "percent": 75,
                "cause_class": "قلة الاحتراز",
                "reasons": (
                    "عدم اتخاذه الحيطة الكافية عند الاقتراب من موقع التداخل، "
                    "ومساهمته الغالبة في وقوع الإصابة."
                ),
            }
        )
    if len(drivers) > 1:
        result.append(
            {
                "party_index": drivers[1][0],
                "percent": 25,
                "cause_class": "الإهمال",
                "reasons": "تأخره في تقدير المسافة والسرعة بما أسهم جزئياً في وقوع الحادث.",
            }
        )
    for index, party in _by_role(parties, "مصاب"):
        result.append(
            {
                "party_index": index,
                "party_name": party.get("name") or "مصاب",
                "percent": 0,
                "cause_class": "انتفاء العلاقة السببية",
                "reasons": "كونه متضرراً من الحادث دون صدور فعل قيادي منه.",
            }
        )
    return result


def _liability_pedestrian(case: dict[str, Any]) -> list[dict[str, Any]]:
    parties = case.get("parties") or []
    drivers = _drivers(parties)
    pedestrians = _by_role(parties, "مشاة") or _by_role(parties, "مصاب")
    result = []
    if drivers:
        result.append(
            {
                "party_index": drivers[0][0],
                "percent": 75,
                "cause_class": "قلة الاحتراز",
                "reasons": (
                    "عدم خفض السرعة بالقدر الكافي وعدم الانتباه لحركة المشاة على الطريق، "
                    "مع بقاء واجب عدم تعريض المشاة للخطر."
                ),
            }
        )
    if pedestrians:
        result.append(
            {
                "party_index": pedestrians[0][0],
                "percent": 25,
                "cause_class": "عدم مراعاة الأنظمة",
                "reasons": "عبوره الطريق من غير المكان المخصص للمشاة دون التأكد من خلو المسار.",
            }
        )
    return result


def _register_builtin() -> None:
    register_scenario(
        {
            "id": "damage_deviation",
            "title": "حادث تلفيات مع انحراف مفاجئ",
            "summary": "تصادم بين مركبتين نتج عنه تلفيات مادية بسبب انحراف مفاجئ عن المسار.",
            "accident_class": "بسيط",
            "article_ids": [
                "nizam_53",
                "nizam_59",
                "nizam_60",
                "nizam_63",
                "laiha_2_59",
                "laiha_1_60",
                "laiha_2_60",
                "laiha_3_2_60",
                "laiha_3_60",
                "laiha_4_61",
            ],
            "default_narrative": (
                "أثناء سير المركبتين على الطريق وقع تصادم بينهما إثر انحراف مفاجئ "
                "لإحدى المركبتين عن مسارها، ونتج عن ذلك تلفيات مادية دون إصابات تستوجب النقل."
            ),
            "default_causes": (
                "الانحراف المفاجئ عن المسار وعدم الالتزام بحدود المسارات المحددة على الطريق."
            ),
            "default_how": (
                "كانت المركبة الثانية تسير في مسارها النظامي، فانحرفت المركبة الأولى فجأة "
                "نحو مسارها فوقع التصادم واستقرت المركبتان في موقعيهما بعد الحادث."
            ),
            "liability_rule": _liability_damage_deviation,
            "qa_templates": {
                "driver_1": [
                    (
                        "ما اسمك الثلاثي ورقم هويتك وصفتك في هذا الحادث؟",
                        "أنا {self}، وأنا سائق {self_v}.",
                    ),
                    (
                        "أين ومتى وقع الحادث، وما حالة الطقس والطريق والإنارة؟",
                        "وقع الحادث في {location} على {road} بتاريخ {date} الساعة {time}، والطقس {weather} والطريق {road_state} والإنارة {lighting}.",
                    ),
                    (
                        "كيف وقع الحادث وفق مشاهدتك؟",
                        "كنت أسير على {road} ثم حصل انحراف مفاجئ لمركبتي فتصادمت مع {other_v} التي يقودها {other}.",
                    ),
                    (
                        "هل كنت ملتزماً بمسارك قبل وقوع الحادث مباشرة؟",
                        "حصل انحراف مفاجئ من مركبتي عن المسار قبل الاصطدام مباشرة.",
                    ),
                    (
                        "ما التلفيات التي لحقت بالمركبتين، وهل توجد إصابات؟",
                        "نتجت تلفيات مادية في المركبتين، ولم تقع إصابات تستوجب النقل إلى المستشفى.",
                    ),
                    (
                        "هل أوقفت المركبة في مكان الحادث وأبلغت الجهة المختصة؟",
                        "نعم، أوقفت المركبة في مكان الحادث وتم إبلاغ المرور.",
                    ),
                    (
                        "هل لديك أقوال أخرى؟",
                        "هذه أقوالي وأنا مسؤول عنها.",
                    ),
                ],
                "driver_2": [
                    (
                        "ما اسمك وصفتك في هذا الحادث؟",
                        "أنا {self}، وأنا سائق {self_v}.",
                    ),
                    (
                        "صف كيفية وقوع الحادث.",
                        "كنت أسير في مساري النظامي على {road}، فانحرفت {other_v} فجأة نحوي ووقع التصادم.",
                    ),
                    (
                        "هل قمت بأي مناورة قبل الاصطدام؟",
                        "حاولت تخفيف السرعة والمحافظة على مساري، ولم يتيسر تفادي الاصطدام بسبب مفاجأة الانحراف.",
                    ),
                    (
                        "ما الأضرار الناتجة؟",
                        "تلفيات مادية في المركبتين دون إصابات بليغة.",
                    ),
                    (
                        "هل لديك أقوال أخرى؟",
                        "لا يوجد لدي أقوال أخرى.",
                    ),
                ],
                "witness": [
                    (
                        "ما اسمك وصفتك، وهل شاهدت الحادث؟",
                        "أنا {self}، وشاهدت الحادث في {location}.",
                    ),
                    (
                        "ماذا شاهدت وقت وقوع الحادث؟",
                        "شاهدت إحدى المركبتين تنحرف فجأة عن مسارها فتصطدم بالمركبة الأخرى.",
                    ),
                    (
                        "هل لديك أقوال أخرى؟",
                        "هذا ما شاهدته.",
                    ),
                ],
                "passenger": [
                    (
                        "ما اسمك وفي أي مركبة كنت راكباً؟",
                        "أنا {self}، وكنت راكباً وقت الحادث.",
                    ),
                    (
                        "ماذا حدث أثناء السير؟",
                        "شعرت بانحراف مفاجئ ثم وقع الاصطدام وتوقفت المركبة.",
                    ),
                    (
                        "هل أصبت بأذى؟",
                        "لم أصب بإصابة تستوجب النقل.",
                    ),
                ],
                "injured": [
                    (
                        "ما اسمك وما إصابتك؟",
                        "أنا {self}، وأصبت في هذا الحادث.",
                    ),
                    (
                        "كيف وقع الحادث حسب علمك؟",
                        "وقع تصادم بعد انحراف مفاجئ لإحدى المركبتين.",
                    ),
                ],
                "pedestrian": [
                    (
                        "ما اسمك وصفتك؟",
                        "أنا {self}.",
                    ),
                    (
                        "ماذا شاهدت؟",
                        "شاهدت تصادماً بين مركبتين بعد انحراف إحداهما.",
                    ),
                ],
            },
        }
    )
    register_scenario(
        {
            "id": "injury_collision",
            "title": "حادث إصابات",
            "summary": "تصادم نتج عنه إصابات بدنية تستوجب استكمال التقارير الطبية وتحديد المسؤولية.",
            "accident_class": "جسيم",
            "article_ids": [
                "nizam_59",
                "nizam_60",
                "nizam_61",
                "nizam_62",
                "nizam_63",
                "laiha_3_59",
                "laiha_1_60",
                "laiha_2_60",
                "laiha_2_2_60",
                "laiha_3_60",
                "laiha_7_61",
            ],
            "default_narrative": (
                "وقع تصادم بين مركبتين نتج عنه إصابات بدنية، وتم نقل المصابين وتثبيت "
                "الموقع وسماع الأقوال واستكمال التقارير الطبية."
            ),
            "default_causes": (
                "قلة الاحتراز عند الاقتراب من موقع التداخل وعدم تقدير السرعة والمسافة تقديراً كافياً."
            ),
            "default_how": (
                "تقابلت المركبتان في موقع التداخل دون مراعاة الحيطة الكافية، فوقع التصادم "
                "ونتج عنه إصابات وتلفيات، واستقرت المركبتان بعد الارتطام."
            ),
            "liability_rule": _liability_injury,
            "qa_templates": {
                "driver_1": [
                    (
                        "ما اسمك وصفتك وحالتك الصحية بعد الحادث؟",
                        "أنا {self} سائق {self_v}، وحالتي وفق ما أثبته التقرير الطبي.",
                    ),
                    (
                        "متى وأين وقع الحادث؟",
                        "وقع الحادث في {location} على {road} بتاريخ {date} الساعة {time}.",
                    ),
                    (
                        "كيف وقع التصادم؟",
                        "عند الاقتراب من موقع التداخل وقع التصادم مع {other_v} التي يقودها {other}.",
                    ),
                    (
                        "ما سرعتك التقريبية قبل الحادث، وهل استعملت المنبه أو الأنوار؟",
                        "كنت أسير بسرعة مقاربة للحد المقرر، وانتبهت متأخراً لحركة المركبة الأخرى.",
                    ),
                    (
                        "من المصابون، وهل قدمت المساعدة الممكنة؟",
                        "نتجت إصابات عن الحادث، وقدمت المساعدة الممكنة وتم إبلاغ الجهات المختصة.",
                    ),
                    (
                        "هل لديك أقوال أخرى؟",
                        "أطلب ضم التقرير الطبي إلى الملف.",
                    ),
                ],
                "driver_2": [
                    (
                        "ما اسمك وصفتك؟",
                        "أنا {self} سائق {self_v}.",
                    ),
                    (
                        "صف كيفية وقوع الحادث والإصابات.",
                        "وقع التصادم في {location} ونتجت عنه إصابات وتلفيات.",
                    ),
                    (
                        "هل كان الطريق مزدحماً وما حالة الرؤية؟",
                        "الطقس {weather} والإنارة {lighting} والطريق {road_state}.",
                    ),
                    (
                        "هل أوقفت المركبة وأبلغت المرور؟",
                        "نعم، أوقفت المركبة وتم إبلاغ المرور والإسعاف.",
                    ),
                    (
                        "هل لديك أقوال أخرى؟",
                        "لا يوجد لدي أقوال أخرى.",
                    ),
                ],
                "injured": [
                    (
                        "ما اسمك وما طبيعة إصابتك؟",
                        "أنا {self}، وأصبت في هذا الحادث وتم إسعافي.",
                    ),
                    (
                        "أين كنت وقت الحادث؟",
                        "كنت في موقع الحادث وقت وقوع التصادم.",
                    ),
                    (
                        "هل تستطيع وصف ما حدث؟",
                        "وقع تصادم بين المركبتين ثم شعرت بالإصابة وتم نقلي لتلقي العلاج.",
                    ),
                    (
                        "هل لديك أقوال أخرى؟",
                        "أطلب استكمال التقرير الطبي.",
                    ),
                ],
                "witness": [
                    (
                        "ما اسمك وهل شاهدت الواقعة؟",
                        "أنا {self} وشاهدت الحادث.",
                    ),
                    (
                        "ماذا شاهدت؟",
                        "شاهدت تصادماً بين مركبتين في {location} ثم حضرت جهات الإسعاف والمرور.",
                    ),
                ],
                "passenger": [
                    (
                        "ما اسمك وأين كنت جالساً؟",
                        "أنا {self} وكنت راكباً في إحدى المركبتين.",
                    ),
                    (
                        "هل أصبت؟",
                        "حالتي وفق ما يظهره الكشف الطبي.",
                    ),
                ],
                "pedestrian": [
                    (
                        "ما اسمك وما صلتك بالحادث؟",
                        "أنا {self}.",
                    ),
                    (
                        "ماذا شاهدت؟",
                        "شاهدت آثار التصادم والمصابين في الموقع.",
                    ),
                ],
            },
        }
    )
    register_scenario(
        {
            "id": "pedestrian_runover",
            "title": "حادث دهس مشاة",
            "summary": "دهس أحد المشاة أثناء عبور الطريق، مع معاينة الممر وسرعة المركبة وأقوال السائق والمصاب والشهود.",
            "accident_class": "جسيم",
            "article_ids": [
                "nizam_55",
                "nizam_59",
                "nizam_60",
                "nizam_61",
                "nizam_62",
                "nizam_63",
                "laiha_3_59",
                "laiha_4_55",
                "laiha_7_55",
                "laiha_10_55",
                "laiha_1_60",
                "laiha_2_60",
                "laiha_3_60",
                "laiha_7_61",
            ],
            "default_narrative": (
                "أثناء سير المركبة على الطريق جرى دهس أحد المشاة، ونتجت إصابة بدنية، "
                "وتم تثبيت موقع العبور وآثار الفرامل وسماع الأقوال."
            ),
            "default_causes": (
                "عدم خفض السرعة بالقدر الكافي عند موضع عبور المشاة، وعبور المصاب من غير المكان المخصص بعد عدم التأكد من خلو المسار."
            ),
            "default_how": (
                "كانت المركبة تسير على الطريق، وأثناء عبور أحد المشاة لنهر الطريق وقع الدهس، "
                "فاستقرت المركبة بعد موضع الاصطدام ونُقل المصاب لتلقي العلاج."
            ),
            "liability_rule": _liability_pedestrian,
            "qa_templates": {
                "driver_1": [
                    (
                        "ما اسمك وصفتك والمركبة التي كنت تقودها؟",
                        "أنا {self} سائق {self_v}.",
                    ),
                    (
                        "متى وأين وقع الدهس؟",
                        "وقع الحادث في {location} على {road} بتاريخ {date} الساعة {time}.",
                    ),
                    (
                        "متى شاهدت المصاب لأول مرة، وماذا فعلت؟",
                        "شاهدت المصاب أثناء عبوره الطريق، فحاولت التوقف إلا أن المسافة لم تكف لتفادي الدهس.",
                    ),
                    (
                        "ما سرعتك التقريبية، وهل كان هناك ممر مشاة ظاهر؟",
                        "كنت أسير على الطريق، وموضع العبور وفق ما أثبته الرسم الكروكي والمعاينة.",
                    ),
                    (
                        "هل أوقفت المركبة وقدمت المساعدة وأبلغت الجهات المختصة؟",
                        "نعم، أوقفت المركبة وقدمت المساعدة الممكنة وتم إبلاغ المرور والإسعاف.",
                    ),
                    (
                        "هل لديك أقوال أخرى؟",
                        "أطلب معاينة موضع العبور وآثار الفرامل.",
                    ),
                ],
                "driver_2": [
                    (
                        "ما اسمك وصفتك؟",
                        "أنا {self}.",
                    ),
                    (
                        "ماذا تعلم عن الحادث؟",
                        "علمي بالحادث وفق ما شاهدته أو ما أُبلغت به في الموقع.",
                    ),
                ],
                "pedestrian": [
                    (
                        "ما اسمك وحالتك الصحية؟",
                        "أنا {self}، وأصبت جراء الدهس.",
                    ),
                    (
                        "من أين وإلى أين كنت تعبر، وهل استخدمت ممر المشاة؟",
                        "كنت أعبر الطريق في {location}، وموضع العبور وفق المعاينة.",
                    ),
                    (
                        "هل نظرت إلى اتجاه السير قبل العبور؟",
                        "شرعت في العبور ثم وقع الدهس.",
                    ),
                    (
                        "هل لديك أقوال أخرى؟",
                        "أطلب ضم التقرير الطبي.",
                    ),
                ],
                "injured": [
                    (
                        "ما اسمك وما إصابتك؟",
                        "أنا {self} وأصبت في حادث الدهس.",
                    ),
                    (
                        "كيف وقع الحادث؟",
                        "أثناء عبوري الطريق صدمتني مركبة.",
                    ),
                ],
                "witness": [
                    (
                        "ما اسمك وهل شاهدت الدهس؟",
                        "أنا {self} وشاهدت الواقعة.",
                    ),
                    (
                        "أين كان المصاب يعبر، وكيف كانت حركة المركبة؟",
                        "كان المصاب يعبر نهر الطريق في {location} ثم صدمته المركبة.",
                    ),
                    (
                        "هل توقفت المركبة بعد الحادث؟",
                        "توقفت المركبة في الموقع بعد الحادث.",
                    ),
                ],
                "passenger": [
                    (
                        "ما اسمك وأين كنت؟",
                        "أنا {self} وكنت راكباً في المركبة.",
                    ),
                    (
                        "ماذا حدث؟",
                        "شعرت بتوقف مفاجئ بعد اصطدام المركبة بأحد المشاة.",
                    ),
                ],
            },
        }
    )


_register_builtin()
