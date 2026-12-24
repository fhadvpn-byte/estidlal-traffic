# -*- coding: utf-8 -*-
"""محرك طباعة ملف الاستدلال: 20 وجهاً رسمياً بنسختي A4 المتسلسلة وملزمة A3."""

from __future__ import annotations

import html
from typing import Any

from investigation_engine import (
    FILE_STATUS_APPROVED,
    MODE_PAPER,
    MODE_UNABLE,
    PLACE_HOSPITAL,
    capture_context_lines,
    declaration_print_blocks,
    normalize_capture,
    normalize_interrogation_blocks,
)
from public_security_logo import resolve_print_logo_data_uri

def format_article(article_id: str) -> str:
    return str(article_id or "")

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
    rank = meta.get("investigator_rank") or settings.get("investigator_rank") or ""
    name = meta.get("investigator_name") or settings.get("investigator_name") or "................"
    job = meta.get("investigator_job") or settings.get("investigator_job") or "ضابط الخفر"
    report = case.get("report") or {}
    date = meta.get("opened_date") or report.get("accident_date") or "............"
    time = meta.get("opened_time") or report.get("accident_time") or "........"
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
    rank = meta.get("investigator_rank") or settings.get("investigator_rank") or ""
    name = meta.get("investigator_name") or settings.get("investigator_name") or "................"
    job = meta.get("investigator_job") or settings.get("investigator_job") or "ضابط الخفر"
    date = meta.get("opened_date") or (case.get("report") or {}).get("accident_date") or "............... "
    time = meta.get("opened_time") or (case.get("report") or {}).get("accident_time") or "........"
    place = meta.get("place") or settings.get("department_name") or "قسم المرور"
    mandate = meta.get("mandate") or "مباشرة حادث مروري واستكمال إجراءات الاستدلال"
    text = (
        f"إنه في يوم {date} الساعة {time} وبمقر/موقع {place}، أنا {rank} / {name} "
        f"بصفتي {job}، وبناءً على {mandate}، أفتح هذا المحضر الخاص بـ {title}، وأثبت ما يلي:"
    )
    return prose_piece(text)


def page_auth_lines(case: dict[str, Any], settings: dict[str, Any], extra_signers: list[str] | None = None) -> list[str]:
    meta = case.get("meta") or {}
    rank = meta.get("investigator_rank") or settings.get("investigator_rank") or ""
    name = meta.get("investigator_name") or settings.get("investigator_name") or "................"
    lines = []
    for signer in extra_signers or []:
        lines.append(f"التوقيع / البصمة للمقر ({signer}): ........................")
    lines.append(f"مُعد الإجراء: {rank} / {name}     التوقيع: ........................")
    return lines


def pad_lines(lines: list[str], count: int = LINES_PER_PAGE) -> list[str]:
    filled = [str(item or "") for item in lines]
    while len(filled) < count:
        filled.append("")
    return filled


def _css() -> str:
    return """
    @page a4 { size: A4 portrait; margin: 0; }
    @page a3 { size: A3 landscape; margin: 0; }
    * { box-sizing: border-box; }
    :root { --line-h: 10.2mm; }
    html, body {
        margin: 0; padding: 0; background: #d9d9d9; color: #111;
        font-family: "Traditional Arabic", "Sakkal Majalla", "Arial", "Tahoma", sans-serif;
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
    .face { width: 210mm; height: 297mm; position: relative; background: #fff; color: #111; overflow: hidden; box-sizing: border-box; }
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
    .cover-title { text-align: center; font-size: 20pt; font-weight: 800; margin: 2mm 0 0; }
    .cover-sub { text-align: center; font-size: 12.5pt; font-weight: 700; margin: 1mm 0 3mm; }
    .sec-labels {
        display: flex; flex-direction: row; direction: rtl;
        justify-content: center; gap: 0; margin-top: 2mm;
    }
    .sec-group { text-align: center; }
    .sec-group .lbl { font-size: 8.5pt; font-weight: 700; min-height: 8mm; display: flex; align-items: flex-end; justify-content: center; }
    .boxes { display: flex; flex-direction: row; direction: ltr; }
    .box {
        width: 7.2mm; height: 8.2mm; border: 1.2px solid #111; border-right: 0;
        display: flex; align-items: center; justify-content: center;
        font-size: 12pt; font-weight: 700; background: #fff; color: #111;
    }
    .boxes .box:last-child { border-right: 1.2px solid #111; }
    .box.sep { width: 6.2mm; font-size: 13pt; }
    .assign { width: 100%; border-collapse: collapse; margin-top: 5mm; font-size: 11pt; }
    .assign th, .assign td { border: 1.2px solid #111; height: 11mm; text-align: center; padding: 1mm; color: #111; background: #fff; }
    .assign th { font-weight: 800; background: #f3f3f3; }
    .case-no-title { text-align: center; font-weight: 800; font-size: 13.5pt; margin-top: 6mm; }
    .case-boxes { display: flex; flex-direction: row; direction: ltr; justify-content: center; margin-top: 2mm; }
    .case-boxes .box { width: 8.4mm; height: 9mm; }
    .instructions { padding: 12mm 14mm; font-size: 12.2pt; line-height: 1.55; }
    .instructions h1 { text-align: center; font-size: 20pt; margin: 0 0 4mm; }
    .instructions h2 { font-size: 14pt; margin: 3.5mm 0 1.5mm; }
    .instructions p { margin: 0 0 2.2mm; text-align: justify; }
    .instructions ol { margin: 1mm 6mm 0 0; padding: 0 6mm 0 0; }
    .instructions li { margin: 0 0 1.4mm; text-align: justify; }
    .lined-page { padding: 8mm 10mm 12mm; }
    .lined-frame {
        border: 1.6px solid #111; height: 268mm; padding: 2mm 0;
        display: flex; flex-direction: column; box-sizing: border-box; overflow: hidden;
    }
    .lined-page-body {
        width: 100% !important;
        max-width: none !important;
        box-sizing: border-box;
        padding: 0 3mm;
        height: calc(24 * var(--line-h));
        overflow: hidden;
        background-image: repeating-linear-gradient(
            to bottom,
            transparent 0,
            transparent calc(var(--line-h) - 0.25mm),
            #222 calc(var(--line-h) - 0.25mm),
            #222 var(--line-h)
        );
        background-size: 100% var(--line-h);
        background-repeat: repeat;
    }
    .lined-title {
        display: block;
        width: 100%;
        height: var(--line-h);
        line-height: var(--line-h);
        margin: 0;
        padding: 0;
        text-align: center;
        font-weight: 800;
        font-size: 12pt;
        color: #000;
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
        line-height: var(--line-h) !important;
        font-size: 11.2pt;
        color: #000000 !important;
        word-break: normal !important;
        overflow-wrap: break-word !important;
        white-space: normal !important;
    }
    .page-foot { display: none; }
    .lined-page-body .auth-wrap { width: 100%; margin-top: 0; }
    .auth-wrap { margin-top: 1.4mm; }
    .auth-caption { font-size: 10pt; font-weight: 800; margin-bottom: 1mm; text-align: right; }
    .auth-table { width: 100%; border-collapse: collapse; table-layout: fixed; }
    .auth-table th, .auth-table td {
        border: 1.3px solid #111; vertical-align: top; text-align: center;
        padding: 1.2mm; font-size: 9.4pt; font-weight: 700; background: #fff; color: #111;
    }
    .auth-table th { background: #f3f3f3; font-weight: 800; }
    .pen-space {
        min-height: 3cm; display: flex; align-items: center; justify-content: center;
    }
    .pen-space img, .thumb-box img {
        width: 100%; height: 2.8cm; object-fit: contain; display: block;
    }
    .thumb-box {
        width: 3.5cm; height: 3cm; margin: 0 auto;
        border: 1.6px solid #111; box-sizing: border-box;
        display: flex; align-items: flex-start; justify-content: center;
        font-size: 9pt; font-weight: 800; padding-top: 1mm; overflow: hidden;
    }
    .thumb-box img { width: 3.3cm; height: 2.7cm; object-fit: contain; padding-top: 0; }
    .sign-row {
        display: flex; flex-direction: row; direction: rtl;
        justify-content: space-between; gap: 4mm;
        margin-top: 1.5mm; min-height: 18mm;
    }
    .sign-cell { flex: 1; text-align: center; font-size: 10pt; font-weight: 700; line-height: 1.35; }
    .page-num { position: absolute; bottom: 4.2mm; font-size: 13pt; font-weight: 800; }
    .page-num.odd { left: 12mm; }
    .page-num.even { right: 12mm; }
    .sketch-page { padding: 8mm 10mm 12mm; }
    .sketch-frame {
        border: 1.6px solid #111; height: 268mm; padding: 3mm;
        display: flex; flex-direction: column; box-sizing: border-box; overflow: hidden;
    }
    .sketch-meta {
        display: flex; flex-wrap: wrap; gap: 3mm 6mm; justify-content: space-between;
        border-bottom: 1.2px solid #111; padding-bottom: 2mm; margin-bottom: 2mm;
        font-size: 10.5pt; font-weight: 700;
    }
    .sketch-box {
        flex: 1; border: 1.2px solid #111; background: #fff;
        display: flex; align-items: center; justify-content: center; overflow: hidden;
        min-height: 0;
    }
    .sketch-box img, .sketch-box svg { max-width: 100%; max-height: 100%; object-fit: contain; }
    .sketch-legend {
        margin-top: 2mm; border-top: 1.2px solid #111; padding-top: 2mm;
        font-size: 10pt; line-height: 1.45;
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
    grayscale = settings.get("logo_grayscale", True)
    if isinstance(grayscale, str):
        grayscale = grayscale.strip().lower() not in {"0", "false", "no", ""}
    css_class = "ps-emblem grayscale" if grayscale else "ps-emblem"
    return f'<img class="{css_class}" src="{esc(data_uri)}" alt="شعار الأمن العام">'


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
        html_parts.append('<div class="boxes">')
        for cell in cells:
            cls = "box sep" if is_sep else "box"
            shown = "-" if is_sep else esc(cell)
            html_parts.append(f'<div class="{cls}">{shown}</div>')
        html_parts.append("</div></div>")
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
            f"<td>{esc(row.get('rank_name'))}</td>"
            f"<td>{esc(row.get('assign_date'))}</td>"
            f"<td>{esc(row.get('assign_sign'))}</td>"
            f"<td>{esc(row.get('complete_date'))}</td>"
            f"<td>{esc(row.get('complete_sign'))}</td>"
            "</tr>"
        )
    accident_cells = _pad_boxes(cover.get("accident_number") or cover.get("criminal_case_number"), 18)
    accident_html = "".join(f'<div class="box">{esc(cell)}</div>' for cell in accident_cells)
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
      <p>يستخدم هذا الملف لاستكمال محاضر إجراءات الاستدلال في الحوادث المرورية، ويحفظ فيه كل إجراء يتم اتخاذه بحسب تسلسله الزمني، مع ترقيم صفحات المتن من (١) إلى (١٦) وإثبات اسم مُعد الإجراء وتوقيعه في ختام كل محضر.</p>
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


def _signer_cells(settings: dict[str, Any], closing: dict[str, Any] | None = None) -> str:
    closing = closing or {}
    cells = []
    specs = [
        (closing.get("show_investigator", True), settings.get("investigator_job") or "ضابط الخفر", settings.get("investigator_rank"), settings.get("investigator_name")),
        (closing.get("show_unit_head", True), settings.get("unit_head_job") or "رئيس الحوادث", settings.get("unit_head_rank"), settings.get("unit_head_name")),
        (closing.get("show_director", True), settings.get("director_job") or "مدير القسم", settings.get("director_rank"), settings.get("director_name")),
    ]
    for show, job, rank, name in specs:
        if not show:
            continue
        cells.append(
            "<div class='sign-cell'>"
            f"{esc(job)}<br>{esc(rank or '................')}<br>"
            f"{esc(name or '................')}<br>التوقيع: ...................."
            "</div>"
        )
    return f"<div class='sign-row'>{''.join(cells)}</div>" if cells else ""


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
    <div class="face lined-page">
      <div class="lined-frame">
        <div class="lined-page-body" data-flow="{esc(flow_id)}" data-flow-role="{esc(role)}" data-flow-order="{page_no}">
          {inner}
        </div>
        {signatures_html}
      </div>
      {marker}
      <div class="page-num {num_class}">{to_arabic_digits(page_no)}</div>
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


def _file_open_prose(case: dict[str, Any], settings: dict[str, Any]) -> str:
    report = case.get("report") or {}
    cover = case.get("cover") or {}
    meta = case.get("meta") or {}
    parties = case.get("parties") or []
    rank = meta.get("investigator_rank") or settings.get("investigator_rank") or ""
    name = meta.get("investigator_name") or settings.get("investigator_name") or "................"
    job = meta.get("investigator_job") or settings.get("investigator_job") or "ضابط الخفر"
    date = meta.get("opened_date") or report.get("accident_date") or "............"
    time = meta.get("opened_time") or report.get("accident_time") or "........"
    if parties:
        party_bits = [
            f"الطرف ({to_arabic_digits(index)}) {party.get('role') or ''} / {party.get('name') or '................'}"
            for index, party in enumerate(parties, start=1)
        ]
        parties_text = "والأطراف لمباشرة إجراءات الاستدلال هم " + "، ".join(party_bits)
    else:
        parties_text = "ولم تُثبت بيانات الأطراف بعد"
    return join_prose(
        f"إنه في يوم {date} الساعة {time} فُتح ملف الاستدلال من قِبل {job} {rank} / {name} وذلك لمباشرة إجراءات الاستدلال في الحادث المروري",
        f"ورقم الحادث المروري {ltr(cover.get('accident_number') or '...............')} ورقم الحالة الأمنية {ltr(_security_number(cover))}",
        (
            f"وموجز البلاغ الأولي أنه ورد البلاغ بتاريخ {ltr(report.get('report_date') or date)} "
            f"الساعة {ltr(report.get('report_time') or time)} ومصدره {report.get('report_source') or 'مباشرة ميدانية'}"
        ),
        (
            f"وموقع الحادث {report.get('city') or ''} / {report.get('road_name') or report.get('location') or ''} "
            f"وتاريخ الوقوع {ltr(report.get('accident_date') or '')} الساعة {ltr(report.get('accident_time') or '')} "
            f"والتصنيف {report.get('accident_class') or ''}"
        ),
        parties_text,
        f"ووصف البلاغ الأولي {report.get('narrative') or report.get('inspection_notes') or ''}",
        f"وتوقيع فاتح الملف ({job}) {rank} / {name}",
    )


def _inspection_prose(case: dict[str, Any], settings: dict[str, Any]) -> str:
    report = case.get("report") or {}
    parties = case.get("parties") or []
    vehicles = case.get("vehicles") or []
    opinion = case.get("technical_opinion") or {}
    party_bits = [
        (
            f"السائق/الطرف ({to_arabic_digits(index)}) {party.get('role') or ''} / {party.get('name') or ''} "
            f"وهويته {ltr(party.get('id_number') or '')} وحالته الصحية {party.get('health_status') or ''}"
        )
        for index, party in enumerate(parties, start=1)
    ]
    vehicle_bits = [
        (
            f"المركبة ({to_arabic_digits(index)}) لوحتها {ltr(vehicle.get('plate') or '')} "
            f"ونوعها {vehicle.get('vehicle_type') or ''} وتلفياتها {vehicle.get('damages') or 'تُثبت حسب المعاينة'}"
        )
        for index, vehicle in enumerate(vehicles, start=1)
    ]
    liability_bits = []
    for item in opinion.get("liability") or []:
        liability_bits.append(
            f"{item.get('party_name') or ''} بنسبة {to_arabic_digits(item.get('percent') or 0)}٪ {item.get('reasons') or ''}"
        )
    return join_prose(
        officer_opening(case, settings, "البلاغ والانتقال والمعاينة"),
        (
            f"البلاغ تاريخ ورود البلاغ {ltr(report.get('report_date') or '')} "
            f"الساعة {ltr(report.get('report_time') or '')} والمصدر {report.get('report_source') or ''}"
        ),
        (
            f"والانتقال وقت الانتقال للموقع {ltr(report.get('accident_time') or report.get('report_time') or '')} "
            f"ومباشرته والموقع الجغرافي {report.get('location') or ''} / {report.get('road_name') or ''}"
        ),
        (
            f"وحالة الطقس {_join_list(report.get('weather'))} والإضاءة {_join_list(report.get('lighting'))} "
            f"وطبيعة الطريق {_join_list(report.get('road_condition')) or report.get('road_surface') or ''} "
            f"وسرعة الطريق المحددة {ltr(report.get('road_speed') or (case.get('sketch') or {}).get('road_speed') or '......')} كم/س"
        ),
        f"والمعاينة الميدانية للموقع والمركبات {report.get('inspection_notes') or report.get('narrative') or ''}",
        "والأطراف " + "، ".join(party_bits) if party_bits else "",
        "والمركبات والتلفيات " + "، ".join(vehicle_bits) if vehicle_bits else "",
        f"وأسباب الحادث {opinion.get('causes') or ''} والمسؤولية " + "، ".join(liability_bits),
        (
            f"ونتائج الحادث الإصابات {to_arabic_digits(report.get('injuries_count') or 0)} "
            f"والوفيات {to_arabic_digits(report.get('deaths_count') or 0)} "
            f"والتلفيات المادية وفق معاينة المركبات والموقع"
        ),
        "وحفظاً للواقع تم إعداد هذا المحضر وعليه جرى التوقيع ،،،",
    )


def _sketch_page_html(case: dict[str, Any], settings: dict[str, Any]) -> str:
    sketch = case.get("sketch") or {}
    report = case.get("report") or {}
    cover = case.get("cover") or {}
    accident_no = sketch.get("accident_number") or cover.get("accident_number") or "............"
    road_name = sketch.get("road_name") or report.get("road_name") or report.get("location") or "............"
    lat = sketch.get("latitude") or ".........."
    lng = sketch.get("longitude") or ".........."
    speed = sketch.get("road_speed") or report.get("road_speed") or "......"
    svg = str(sketch.get("svg_markup") or "").strip()
    image = str(sketch.get("image_data_uri") or "").strip()
    if svg.lower().startswith("<svg") or "<svg" in svg.lower():
        drawing = svg
    elif image.startswith("data:image"):
        drawing = f'<img src="{esc(image)}" alt="الرسم الكروكي الميداني للحادث">'
    else:
        drawing = "<div>يُدرج الرسم الكروكي بعد اعتماده من استوديو الكروكي.</div>"
    legend_items = [str(item).strip() for item in (sketch.get("legend_keys") or []) if str(item).strip()]
    if not legend_items:
        legend_items = [
            "المركبة الأولى (الطرف الأول)",
            "المركبة الثانية (الطرف الثاني)",
            "نقطة الاصطدام والالتقاء",
            "اتجاه سير المركبات قبل الحادث",
        ]
    legend_html = " — ".join(
        f"({to_arabic_digits(index)}) {esc(text)}" for index, text in enumerate(legend_items, start=1)
    )
    return f"""
    <div class="face sketch-page">
      <div class="sketch-frame">
        <div class="sketch-meta">
          <span>رقم الحادث: {esc(ltr(accident_no))}</span>
          <span>اسم الطريق: {esc(road_name)}</span>
          <span>الإحداثيات: {esc(ltr(lat))} / {esc(ltr(lng))}</span>
          <span>سرعة الطريق: {esc(ltr(speed))} كم/س</span>
        </div>
        <div class="sketch-box">{drawing}</div>
        <div class="sketch-legend"><strong>مفتاح الدلالات:</strong> {legend_html}</div>
      </div>
      <div class="page-num even">{to_arabic_digits(2)}</div>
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
    rank = meta.get("investigator_rank") or settings.get("investigator_rank") or "................"
    name = meta.get("investigator_name") or settings.get("investigator_name") or "................"
    job = meta.get("investigator_job") or settings.get("investigator_job") or "ضابط الخفر"
    data = normalize_capture(capture)
    digital = data.get("auth_mode") != MODE_PAPER and data.get("auth_mode") != MODE_UNABLE
    signature = _print_image(data.get("signature_png") if digital else "", "sign-img")
    fingerprint = _print_image(data.get("fingerprint_png") if digital else "", "print-img")
    if data.get("auth_mode") == MODE_UNABLE:
        signature = _print_image(data.get("witness_signature_png") or "", "sign-img")
        fingerprint = ""
    thumb = fingerprint or "بصمة الإبهام"
    pen = signature or ""
    return f"""
    <div class="auth-wrap">
      <div class="auth-caption">{esc(caption)}</div>
      <table class="auth-table">
        <thead>
          <tr>
            <th>اسم المُقر رباعياً ورقم الهوية</th>
            <th>التوقيع الحي (بالقلم)</th>
            <th>بصمة الإبهام</th>
            <th>ضابط الخفر مُجري التحقيق (الرتبة والاسم والتوقيع)</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>{esc(party_name or "................")}<br>{esc(party_id or "................")}</td>
            <td><div class="pen-space">{pen}</div></td>
            <td><div class="thumb-box">{thumb}</div></td>
            <td>{esc(job)}<br>{esc(rank)} / {esc(name)}<br>التوقيع: ....................</td>
          </tr>
        </tbody>
      </table>
    </div>
    """


def _statement_source_html(case: dict[str, Any], settings: dict[str, Any]) -> str:
    parts: list[str] = []
    interrogations, _changed = normalize_interrogation_blocks(case.get("interrogations") or [])
    for block in interrogations:
        name = block.get("party_name") or "المقر"
        role = block.get("role") or "طرف"
        capture = normalize_capture(block.get("capture"))
        opening = join_prose(
            statement_opening(case, settings, name, capture),
            *capture_context_lines(capture),
            f"وسيناريو التحقيق {block.get('scenario')}" if block.get("scenario") else "",
        )
        parts.append(f'<div class="lined-title">{esc(f"محضر تحقيق وسماع أقوال {role} / {name}")}</div>')
        parts.append(f'<div class="continuous-prose">{esc(opening)}</div>')
        for index, item in enumerate(block.get("qa") or [], start=1):
            q_no = to_arabic_digits(index)
            question = prose_piece(item.get("q") or "")
            answer = prose_piece(item.get("a") or "")
            parts.append(f'<div class="continuous-prose qa-line">{esc(f"س{q_no}: {question}")}</div>')
            parts.append(f'<div class="continuous-prose qa-line">{esc(f"ج{q_no}: {answer}")}</div>')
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
    for item in declaration_print_blocks(case.get("declarations") or {}):
        title = str(item.get("title") or "إقرار")
        body = join_prose(*(item.get("lines") or []))
        parts.append(f'<div class="lined-title">{esc(title)}</div>')
        parts.append(f'<div class="continuous-prose">{esc(body)}</div>')
        parts.append(
            live_auth_table(
                str(item.get("party_name") or ""),
                str(item.get("party_id") or ""),
                settings,
                case,
                f"توثيق {title}",
                normalize_capture(item.get("capture")),
            )
        )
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
        f"وتوقيع رئيس الحوادث {settings.get('unit_head_rank') or ''} / {settings.get('unit_head_name') or '................'}",
        f"واعتماد مدير القسم {settings.get('director_rank') or ''} / {settings.get('director_name') or '................'}",
    )


def build_inner_pages(case: dict[str, Any], settings: dict[str, Any]) -> list[str]:
    pages_html: list[str] = []
    pages_html.append(
        face_prose(1, "file-open", "محضر فتح ملف الاستدلال", _file_open_prose(case, settings))
    )
    pages_html.append(_sketch_page_html(case, settings))

    pages_html.append(
        face_prose(
            3,
            "inspection",
            "محضر البلاغ والانتقال والمعاينة والأسباب والنتائج",
            _inspection_prose(case, settings),
        )
    )
    pages_html.append(
        face_prose(
            4,
            "inspection",
            "",
            "",
            role="continue",
            signatures_html=_signer_cells(settings, case.get("closing") or {}),
        )
    )

    statement_marker = "<!-- محضر تحقيق إقرار محضر استلام -->"
    pages_html.append(
        face_lined_shell(
            5,
            "statements",
            "source",
            _statement_source_html(case, settings),
            marker=statement_marker,
        )
    )
    for page_no in range(6, 15):
        pages_html.append(
            face_lined_shell(page_no, "statements", "continue", marker=statement_marker)
        )

    workflow = case.get("workflow") or {}
    review = case.get("chief_review") or {}
    chief_ready = bool(review.get("approved")) or workflow.get("status") == FILE_STATUS_APPROVED
    if chief_ready:
        pages_html.append(
            face_prose(
                15,
                "opinion",
                "محضر الرأي الفني وتحديد المسؤولية ونسبتها والإحالة",
                _opinion_referral_prose(case, settings),
            )
        )
        pages_html.append(face_prose(16, "opinion", "", "", role="continue"))
    else:
        pages_html.append(face_blank_lined(15))
        pages_html.append(face_blank_lined(16))
    return pages_html


def build_faces(case: dict[str, Any], settings: dict[str, Any]) -> list[str]:
    inner = build_inner_pages(case, settings)
    faces = [
        face_front_cover(case, settings),
        face_instructions(),
        *inner,
        face_blank(),
        face_back_cover(),
    ]
    if len(faces) != 20:
        raise RuntimeError(f"عدد الأوجه يجب أن يكون 20، والناتج {len(faces)}")
    return faces


def _document(title: str, body: str, page_css_name: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width={"794" if page_css_name == "a4" else "1588"}">
  <title>{esc(title)}</title>
  <style>
    {_css()}
    @page {{ size: {"A4 portrait" if page_css_name == "a4" else "A3 landscape"}; margin: 0; }}
  </style>
</head>
<body>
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
          var bodies = Array.prototype.slice.call(document.querySelectorAll('[data-flow="' + flowId + '"]'));
          bodies.sort(function (a, b) {{
            return Number(a.getAttribute("data-flow-order") || 0) - Number(b.getAttribute("data-flow-order") || 0);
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
          for (var page = 0; page < bodies.length; page++) {{
            var body = bodies[page];
            while (index < queue.length) {{
              var node = queue[index];
              body.appendChild(node);
              if (body.scrollHeight <= body.clientHeight + 1) {{
                index++;
                continue;
              }}
              var isProse = node.classList && node.classList.contains("continuous-prose");
              if (isProse && String(node.textContent || "").trim()) {{
                var original = String(node.textContent || "").replace(/\\s+/g, " ").trim();
                var words = original.split(" ");
                var lo = 0;
                var hi = words.length;
                while (lo < hi) {{
                  var mid = Math.ceil((lo + hi) / 2);
                  node.textContent = words.slice(0, mid).join(" ");
                  if (body.scrollHeight <= body.clientHeight + 1) lo = mid;
                  else hi = mid - 1;
                }}
                if (lo === 0) {{
                  body.removeChild(node);
                  node.textContent = original;
                  break;
                }}
                node.textContent = words.slice(0, lo).join(" ");
                var rest = words.slice(lo).join(" ");
                if (rest) {{
                  var clone = node.cloneNode(false);
                  clone.textContent = rest;
                  queue.splice(index + 1, 0, clone);
                }}
                index++;
                break;
              }}
              body.removeChild(node);
              break;
            }}
          }}
          var last = bodies[bodies.length - 1];
          while (index < queue.length) {{
            last.appendChild(queue[index]);
            index++;
          }}
          if (last.scrollHeight > last.clientHeight + 1) {{
            last.style.overflow = "visible";
            var frame = last.closest(".lined-frame");
            if (frame) frame.style.overflow = "visible";
          }}
        }});
      }}
      function fitPreview() {{
        document.body.style.zoom = "1";
        var sheet = document.querySelector(".sheet-a4, .sheet-a3");
        if (!sheet) return;
        var avail = Math.max(document.documentElement.clientWidth - 12, 320);
        var scale = Math.min(1, avail / sheet.getBoundingClientRect().width);
        document.body.style.zoom = String(scale);
      }}
      function bootPrint() {{
        flowLinedPages();
        fitPreview();
      }}
      window.addEventListener("resize", fitPreview);
      window.addEventListener("beforeprint", function () {{ document.body.style.zoom = "1"; flowLinedPages(); }});
      window.addEventListener("afterprint", fitPreview);
      window.addEventListener("load", bootPrint);
      if (document.readyState === "loading") {{
        document.addEventListener("DOMContentLoaded", bootPrint);
      }} else {{
        bootPrint();
      }}
    }})();
  </script>
</body>
</html>
"""


def build_a4_html(case: dict[str, Any], settings: dict[str, Any]) -> str:
    faces = build_faces(case, settings)
    sheets = "".join(f'<section class="sheet-a4">{face}</section>' for face in faces)
    return _document("طباعة ملف الاستدلال — A4 متسلسلة", sheets, "a4")


# ترتيب الملزمة العربية: كل عنصر (يسار، يمين) كما يُرى على الورقة العرضية.
BOOKLET_SHEETS = [
    {"name": "الورقة ١ خارجي", "left": 0, "right": 19},
    {"name": "الورقة ١ داخلي", "left": 18, "right": 1},
    {"name": "الورقة ٢ خارجي", "left": 2, "right": 17},
    {"name": "الورقة ٢ داخلي", "left": 3, "right": 16},
    {"name": "الورقة ٣ خارجي", "left": 4, "right": 15},
    {"name": "الورقة ٣ داخلي", "left": 5, "right": 14},
    {"name": "الورقة ٤ خارجي", "left": 6, "right": 13},
    {"name": "الورقة ٤ داخلي", "left": 7, "right": 12},
    {"name": "الورقة ٥ خارجي", "left": 8, "right": 11},
    {"name": "الورقة ٥ داخلي", "left": 9, "right": 10},
]


A3_PRINT_GROUPS = {
    "full": None,
    "investigation": ("الورقة ٤ خارجي", "الورقة ٤ داخلي", "الورقة ٥ خارجي", "الورقة ٥ داخلي"),
    "chief": (
        "الورقة ١ خارجي",
        "الورقة ١ داخلي",
        "الورقة ٢ خارجي",
        "الورقة ٢ داخلي",
        "الورقة ٣ خارجي",
        "الورقة ٣ داخلي",
    ),
}


def build_a3_html(case: dict[str, Any], settings: dict[str, Any], group: str = "full") -> str:
    faces = build_faces(case, settings)
    allowed = A3_PRINT_GROUPS.get(group)
    selected = [spec for spec in BOOKLET_SHEETS if allowed is None or spec["name"] in allowed]
    if group == "investigation" and any(
        marker in faces[14] or marker in faces[15]
        for marker in ("محضر تحقيق", "إقرار", "محضر استلام")
    ):
        selected = [
            spec
            for spec in BOOKLET_SHEETS
            if spec["name"].startswith(("الورقة ٣", "الورقة ٤", "الورقة ٥"))
        ]
    sheets = []
    for spec in selected:
        sheets.append(
            "<section class='sheet-a3'>"
            f"<div class='slot left'>{faces[spec['left']]}</div>"
            f"<div class='slot right'>{faces[spec['right']]}</div>"
            "</section>"
        )
    note = (
        "<div class='toolbar' style='position:static;background:#333;'>"
        "<div>للطباعة المزدوجة اختر A3 عرضي وقلب الحافة القصيرة (Short-Edge Flip) ثم التدبيس الوسطي.</div>"
        "</div>"
    )
    return _document("طباعة ملف الاستدلال — ملزمة A3", note + "".join(sheets), "a3")


def build_preview_html(case: dict[str, Any], settings: dict[str, Any], mode: str) -> str:
    if mode == "a3_investigation":
        return build_a3_html(case, settings, group="investigation")
    if mode == "a3_chief":
        return build_a3_html(case, settings, group="chief")
    if mode in {"a3", "a3_full"}:
        return build_a3_html(case, settings, group="full")
    return build_a4_html(case, settings)
