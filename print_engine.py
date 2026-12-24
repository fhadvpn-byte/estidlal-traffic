# -*- coding: utf-8 -*-
"""محرك طباعة ملف الاستدلال: 20 وجهاً رسمياً بنسختي A4 المتسلسلة وملزمة A3."""

from __future__ import annotations

import html
from typing import Any

from public_security_logo import resolve_print_logo_data_uri

def format_article(article_id: str) -> str:
    return str(article_id or "")

ARABIC_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
LINES_PER_PAGE = 24
LINE_WRAP = 74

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


def wrap_text(text: Any, width: int = LINE_WRAP) -> list[str]:
    raw = " ".join(str(text or "").split())
    if not raw:
        return []
    lines: list[str] = []
    remaining = raw
    while remaining:
        if len(remaining) <= width:
            lines.append(remaining)
            break
        cut = remaining.rfind(" ", 0, width + 1)
        if cut <= 0:
            cut = width
        lines.append(remaining[:cut].strip())
        remaining = remaining[cut:].strip()
    return lines


def _join_list(values: Any) -> str:
    if isinstance(values, (list, tuple)):
        return "، ".join(str(v) for v in values if str(v).strip())
    return str(values or "")


def officer_opening(case: dict[str, Any], settings: dict[str, Any], title: str) -> list[str]:
    meta = case.get("meta") or {}
    rank = meta.get("investigator_rank") or settings.get("investigator_rank") or ""
    name = meta.get("investigator_name") or settings.get("investigator_name") or "................"
    job = meta.get("investigator_job") or settings.get("investigator_job") or "مباشر الحادث"
    date = meta.get("opened_date") or (case.get("report") or {}).get("accident_date") or "............... "
    time = meta.get("opened_time") or (case.get("report") or {}).get("accident_time") or "........"
    place = meta.get("place") or settings.get("department_name") or "قسم المرور"
    mandate = meta.get("mandate") or "مباشرة حادث مروري واستكمال إجراءات الاستدلال"
    text = (
        f"إنه في يوم {date} الساعة {time} وبمقر/موقع {place}، أنا {rank} / {name} "
        f"بصفتي {job}، وبناءً على {mandate}، أفتح هذا المحضر الخاص بـ{title}، وأثبت ما يلي:"
    )
    return wrap_text(text)


def page_auth_lines(case: dict[str, Any], settings: dict[str, Any], extra_signers: list[str] | None = None) -> list[str]:
    meta = case.get("meta") or {}
    rank = meta.get("investigator_rank") or settings.get("investigator_rank") or ""
    name = meta.get("investigator_name") or settings.get("investigator_name") or "................"
    lines = []
    for signer in extra_signers or []:
        lines.append(f"التوقيع / البصمة للمقر ({signer}): ........................")
    lines.append(f"مُعد الإجراء: {rank} / {name}     التوقيع: ........................")
    return lines


def close_empty_lines(lines: list[str], closing_phrase: str, follow: bool = False) -> list[str]:
    filled = list(lines[:LINES_PER_PAGE])
    remaining = LINES_PER_PAGE - len(filled)
    if remaining <= 0:
        return filled[:LINES_PER_PAGE]
    mark = "يتبع في الصفحة التالية" if follow else closing_phrase
    bar = "ـ" * 18
    filled.append(f"{bar} {mark} {bar}")
    remaining -= 1
    while remaining > 1:
        filled.append("ـ" * 42)
        remaining -= 1
    if remaining == 1:
        filled.append(closing_phrase if not follow else "يتبع...")
    return filled[:LINES_PER_PAGE]


def paginate_lines(lines: list[str], page_count: int, closing_phrase: str) -> list[list[str]]:
    pages: list[list[str]] = []
    cursor = 0
    total = len(lines)
    for index in range(page_count):
        chunk = lines[cursor : cursor + LINES_PER_PAGE]
        cursor += len(chunk)
        follow = cursor < total and index < page_count - 1
        if len(chunk) < LINES_PER_PAGE:
            chunk = close_empty_lines(chunk, closing_phrase, follow=False)
        elif follow:
            chunk = chunk[: LINES_PER_PAGE - 1] + [f"{'ـ' * 16} يتبع في الصفحة التالية {'ـ' * 16}"]
        pages.append(chunk)
    return pages


def _css() -> str:
    return """
    @page a4 { size: A4 portrait; margin: 0; }
    @page a3 { size: A3 landscape; margin: 0; }
    * { box-sizing: border-box; }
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
        position: relative; overflow: hidden; page-break-after: always; }
    .sheet-a3 { page: a3; width: 420mm; height: 297mm; margin: 8px auto; background: #fff;
        position: relative; overflow: hidden; page-break-after: always; direction: ltr; }
    .sheet-a3 .slot { position: absolute; top: 0; width: 210mm; height: 297mm; overflow: hidden; }
    .sheet-a3 .slot.left { left: 0; }
    .sheet-a3 .slot.right { left: 210mm; }
    .face { width: 210mm; height: 297mm; position: relative; background: #fff; color: #111; overflow: hidden; }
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
    .lined-page { padding: 9mm 11mm 11mm; }
    .lined-frame {
        border: 1.5px solid #111; height: 268mm; padding: 2.2mm 3mm 2mm;
        display: flex; flex-direction: column;
    }
    .lines { flex: 1; display: flex; flex-direction: column; min-height: 0; }
    .ln {
        flex: 1 1 0; border-bottom: 1px dotted #222; display: flex; align-items: flex-end;
        font-size: 11.4pt; line-height: 1; padding: 0 1mm 0.55mm; overflow: hidden;
        white-space: nowrap; color: #111;
    }
    .page-foot {
        min-height: 14mm; padding-top: 1.2mm; font-size: 10.5pt; font-weight: 700;
        display: flex; flex-direction: column; justify-content: flex-end; gap: 0.6mm;
    }
    .page-num { position: absolute; bottom: 4.2mm; font-size: 13pt; font-weight: 800; }
    .page-num.odd { left: 12mm; }
    .page-num.even { right: 12mm; }
    .sketch-box {
        position: absolute; left: 16mm; right: 16mm; top: 78mm; height: 118mm;
        border: 1px solid #111; background: rgba(255,255,255,0.92);
        display: flex; align-items: center; justify-content: center; overflow: hidden;
    }
    .sketch-box img { max-width: 100%; max-height: 100%; object-fit: contain; }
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


def face_lined(
    page_no: int,
    lines: list[str],
    footer_lines: list[str],
    sketch_html: str = "",
) -> str:
    padded = list(lines[:LINES_PER_PAGE])
    while len(padded) < LINES_PER_PAGE:
        padded.append("")
    line_html = "".join(f'<div class="ln">{esc(line)}</div>' for line in padded)
    footer_html = "".join(f"<div>{esc(item)}</div>" for item in footer_lines)
    num_class = "odd" if page_no % 2 else "even"
    return f"""
    <div class="face lined-page">
      <div class="lined-frame">
        <div class="lines">{line_html}</div>
        <div class="page-foot">{footer_html}</div>
      </div>
      {sketch_html}
      <div class="page-num {num_class}">{to_arabic_digits(page_no)}</div>
    </div>
    """


def _opening_and_inspection_lines(case: dict[str, Any], settings: dict[str, Any]) -> list[str]:
    report = case.get("report") or {}
    cover = case.get("cover") or {}
    lines: list[str] = []
    lines.append("محضر فتح ملف الاستدلال والبلاغ الأولي")
    lines.extend(officer_opening(case, settings, "فتح ملف الاستدلال وتلقي البلاغ"))
    lines.extend(
        wrap_text(
            f"رقم الحادث المروري: {ltr(cover.get('accident_number') or '...............')} — "
            f"رقم الحالة الأمنية: {ltr((cover.get('security_registry') or '......') + '-' + (cover.get('agency_code') or '....') + '-' + (cover.get('security_day') or '..') + '-' + (cover.get('security_month') or '..') + '-' + (cover.get('security_year') or '..'))}"
        )
    )
    lines.extend(
        wrap_text(
            f"مصدر البلاغ: {report.get('report_source') or ''} — المبلّغ: {report.get('reporter_name') or ''} — "
            f"الهاتف: {ltr(report.get('reporter_phone') or '')} — تاريخ البلاغ: {ltr(report.get('report_date') or '')} "
            f"الساعة: {ltr(report.get('report_time') or '')}"
        )
    )
    lines.extend(
        wrap_text(
            f"موقع الحادث: {report.get('city') or ''} / {report.get('road_name') or ''} / {report.get('location') or ''} — "
            f"تاريخ الوقوع: {ltr(report.get('accident_date') or '')} الساعة {ltr(report.get('accident_time') or '')} — "
            f"تصنيف الحادث: {report.get('accident_class') or ''}"
        )
    )
    lines.extend(wrap_text(f"وصف البلاغ الأولي وكيفية العلم بالحادث: {report.get('narrative') or ''}"))
    lines.append("محضر الانتقال والمعاينة الميدانية")
    lines.extend(officer_opening(case, settings, "الانتقال والمعاينة الميدانية"))
    lines.extend(
        wrap_text(
            f"حالة الطقس: {_join_list(report.get('weather'))} — حالة الطريق: {_join_list(report.get('road_condition'))} — "
            f"الإنارة: {_join_list(report.get('lighting'))} — سطح الطريق: {report.get('road_surface') or ''}"
        )
    )
    lines.extend(
        wrap_text(
            f"عدد المصابين: {to_arabic_digits(report.get('injuries_count') or 0)} — "
            f"عدد الوفيات: {to_arabic_digits(report.get('deaths_count') or 0)} — "
            f"تحريك المركبات قبل المباشرة: {'نعم' if report.get('vehicles_moved') else 'لا'}"
        )
    )
    lines.extend(wrap_text(f"إجراءات السلامة في الموقع: {report.get('safety_measures') or ''}"))
    lines.extend(wrap_text(f"ما تم العثور عليه من شهود: {report.get('witnesses_found') or ''}"))
    lines.extend(wrap_text(f"المضبوطات: {report.get('seized_items') or 'لا يوجد'}"))
    lines.extend(wrap_text(f"نتيجة المعاينة الميدانية: {report.get('inspection_notes') or ''}"))
    return lines


def _sketch_lines(case: dict[str, Any], settings: dict[str, Any]) -> tuple[list[str], str]:
    sketch = case.get("sketch") or {}
    report = case.get("report") or {}
    lines = ["المخطط الكروكي الميداني للحادث"]
    lines.extend(officer_opening(case, settings, "إعداد الرسم الكروكي"))
    lines.extend(
        wrap_text(
            f"الموقع: {report.get('location') or ''} — الإحداثيات: خط العرض {ltr(sketch.get('latitude') or '..........')} "
            f"/ خط الطول {ltr(sketch.get('longitude') or '..........')}"
        )
    )
    lines.extend(
        wrap_text(
            f"اتجاه سير المركبة الأولى: {sketch.get('direction_v1') or '...............'} — "
            f"اتجاه سير المركبة الثانية: {sketch.get('direction_v2') or '...............'}"
        )
    )
    lines.extend(wrap_text(f"نقطة الالتقاء / الاصطدام: {sketch.get('impact_point') or ''}"))
    lines.extend(wrap_text(f"ملاحظات الرسم الكروكي: {sketch.get('notes') or ''}"))
    image = str(sketch.get("image_data_uri") or "")
    if image.startswith("data:image"):
        sketch_html = f'<div class="sketch-box"><img src="{esc(image)}" alt="الرسم الكروكي للحادث"></div>'
        while len(lines) < 10:
            lines.append("")
        lines.append("موضع الرسم الكروكي موضح في الإطار أدناه وفق المعاينة الميدانية.")
    else:
        sketch_html = '<div class="sketch-box">موضع الرسم الكروكي الميداني</div>'
        while len(lines) < 10:
            lines.append("")
        lines.append("يرفق الرسم الكروكي في الإطار المخصص بعد رفعه من تبويب الكروكي.")
    return lines, sketch_html


def _parties_vehicles_lines(case: dict[str, Any], settings: dict[str, Any]) -> list[str]:
    lines = ["محضر إثبات بيانات الأطراف والمركبات والرخص والتأمين والتلفيات"]
    lines.extend(officer_opening(case, settings, "إثبات بيانات الأطراف والمركبات"))
    parties = case.get("parties") or []
    vehicles = case.get("vehicles") or []
    if not parties:
        lines.append("لم تُثبت بيانات أطراف حتى تاريخه.")
    for i, party in enumerate(parties, start=1):
        lines.extend(
            wrap_text(
                f"الطرف ({to_arabic_digits(i)}): الصفة {party.get('role') or ''} — الاسم {party.get('name') or ''} — "
                f"الهوية {ltr(party.get('id_number') or '')} — الجنسية {party.get('nationality') or ''} — "
                f"الهاتف {ltr(party.get('phone') or '')} — الحالة الصحية {party.get('health_status') or ''}"
            )
        )
        if party.get("role") == "سائق":
            lines.extend(
                wrap_text(
                    f"رخصة القيادة: رقم {ltr(party.get('license_number') or '')} — النوع {party.get('license_type') or ''} — "
                    f"العنوان {party.get('address') or ''}"
                )
            )
    for i, vehicle in enumerate(vehicles, start=1):
        lines.extend(
            wrap_text(
                f"المركبة ({to_arabic_digits(i)}): اللوحة {ltr(vehicle.get('plate') or '')} — "
                f"{vehicle.get('vehicle_type') or ''} {vehicle.get('make') or ''} {vehicle.get('model') or ''} "
                f"{vehicle.get('year') or ''} اللون {vehicle.get('color') or ''} — المالك {vehicle.get('owner') or ''} — "
                f"السائق {vehicle.get('driver_name') or ''}"
            )
        )
        lines.extend(
            wrap_text(
                f"التأمين: {vehicle.get('insurance_company') or ''} وثيقة {ltr(vehicle.get('insurance_policy') or '')} "
                f"الحالة {vehicle.get('insurance_status') or ''} الانتهاء {ltr(vehicle.get('insurance_expiry') or '')} — "
                f"رخصة السير حتى {ltr(vehicle.get('registration_expiry') or '')}"
            )
        )
        lines.extend(wrap_text(f"حصر التلفيات للمركبة ({to_arabic_digits(i)}): {vehicle.get('damages') or ''}"))
    return lines


def _interrogation_lines(case: dict[str, Any], settings: dict[str, Any]) -> list[str]:
    lines = ["محاضر سماع الأقوال والاستجواب"]
    blocks = case.get("interrogations") or []
    if not blocks:
        lines.extend(officer_opening(case, settings, "سماع الأقوال"))
        lines.append("لم تُسمع أقوال حتى تاريخه.")
        return lines
    for block in blocks:
        name = block.get("party_name") or "المقر"
        role = block.get("role") or ""
        lines.append(f"محضر سماع أقوال {role} / {name}")
        lines.extend(officer_opening(case, settings, f"سماع أقوال {name}"))
        for item in block.get("qa") or []:
            lines.extend(wrap_text(f"س: {item.get('q') or ''}"))
            lines.extend(wrap_text(f"ج: {item.get('a') or ''}"))
        lines.append(f"التوقيع / البصمة: ........................ ({name})")
        lines.append("ـ" * 40)
    return lines


def _actions_lines(case: dict[str, Any], settings: dict[str, Any]) -> list[str]:
    actions = case.get("actions") or {}
    lines = ["محضر الإجراءات الملحقة والمخاطبات"]
    lines.extend(officer_opening(case, settings, "الإجراءات الملحقة والمخاطبات"))
    flags = [
        ("damage_estimate", "إحالة لتقدير الخسائر والتلفيات"),
        ("medical_reports", "طلب التقارير الطبية"),
        ("technical_inspection", "طلب الفحص الفني للمركبات"),
        ("bail", "أخذ كفالة حضورية"),
        ("temporary_detention", "توقيف مؤقت وفق المقتضى النظامي"),
        ("waiver", "إثبات تنازل صاحب الحق الخاص"),
    ]
    selected = [label for key, label in flags if actions.get(key)]
    if selected:
        lines.extend(wrap_text("الإجراءات المتخذة: " + "، ".join(selected)))
    else:
        lines.append("لم تُتخذ إجراءات ملحقة إضافية خلاف ما أثبت في المحاضر السابقة.")
    for i, letter in enumerate(actions.get("letters") or [], start=1):
        if not any(str(letter.get(k) or "").strip() for k in ("title", "to", "body")):
            continue
        lines.extend(
            wrap_text(
                f"مخاطبة ({to_arabic_digits(i)}): {letter.get('title') or ''} — إلى {letter.get('to') or ''} — "
                f"التاريخ {letter.get('date') or ''}"
            )
        )
        lines.extend(wrap_text(letter.get("body") or ""))
    lines.extend(wrap_text(f"ملاحظات الإجراءات الملحقة: {actions.get('notes') or ''}"))
    return lines


def _opinion_lines(case: dict[str, Any], settings: dict[str, Any]) -> list[str]:
    opinion = case.get("technical_opinion") or {}
    report = case.get("report") or {}
    lines = ["التقرير الفني النهائي وتحديد المسؤولية ونسبتها"]
    lines.extend(officer_opening(case, settings, "إعداد التقرير الفني النهائي"))
    lines.extend(wrap_text(f"كيفية وقوع الحادث: {opinion.get('how_occurred') or report.get('narrative') or ''}"))
    lines.extend(wrap_text(f"أسباب الحادث: {opinion.get('causes') or ''}"))
    lines.append("النصوص النظامية المستند إليها:")
    legal_texts = opinion.get("legal_texts") or []
    article_ids = opinion.get("legal_article_ids") or []
    if legal_texts:
        for text in legal_texts:
            lines.extend(wrap_text(text))
    elif article_ids:
        for article_id in article_ids:
            lines.extend(wrap_text(format_article(article_id)))
    else:
        lines.append("لم تُحدد مواد نظامية بعد.")
    lines.append("تحديد المسؤولية ونسبتها:")
    liability = opinion.get("liability") or []
    if not liability:
        lines.append("لم تُحدد نسب المسؤولية بعد.")
    for item in liability:
        lines.extend(
            wrap_text(
                f"الطرف {item.get('party_name') or ''}: نسبة المسؤولية {item.get('percent')}٪ — "
                f"التصنيف: {item.get('cause_class') or ''} — التسبيب: {item.get('reasons') or ''}"
            )
        )
    lines.extend(wrap_text(f"الرأي الفني: {opinion.get('opinion_text') or ''}"))
    return lines


def _index_and_close_lines(case: dict[str, Any], settings: dict[str, Any]) -> list[str]:
    closing = case.get("closing") or {}
    actions = case.get("actions") or {}
    lines = ["فهرس محتويات الملف والمرفقات"]
    index_rows = [
        ("محضر فتح الملف والبلاغ والمعاينة", "١ – ٢"),
        ("المخطط الكروكي الميداني", "٣"),
        ("بيانات الأطراف والمركبات والتلفيات", "٤ – ٥"),
        ("محاضر سماع الأقوال والاستجواب", "٦ – ١١"),
        ("الإجراءات الملحقة والمخاطبات", "١٢ – ١٣"),
        ("التقرير الفني وتحديد المسؤولية ونسبتها", "١٤ – ١٥"),
        ("الفهرس ومحضر إقفال الإجراءات", "١٦"),
    ]
    if actions.get("medical_reports"):
        index_rows.append(("التقارير الطبية المرفقة", "١٢ – ١٣"))
    if actions.get("damage_estimate"):
        index_rows.append(("تقدير الخسائر والتلفيات", "١٢ – ١٣"))
    if (case.get("sketch") or {}).get("image_data_uri"):
        index_rows.append(("صورة الرسم الكروكي", "٣"))
    for title, pages in index_rows:
        lines.append(f"{title} ........ صفحة {pages}")
    lines.append("محضر إقفال إجراءات الاستدلال والاعتماد")
    lines.extend(officer_opening(case, settings, "إقفال إجراءات الاستدلال"))
    close_date = closing.get("close_date") or (case.get("meta") or {}).get("opened_date") or "............"
    close_time = closing.get("close_time") or "............"
    lines.extend(
        wrap_text(
            f"أقفل ملف إجراءات الاستدلال في تمام الساعة {close_time} من تاريخ {close_date} "
            f"بعد استكمال المحاضر والمرفقات وتحديد المسؤولية ونسبتها."
        )
    )
    lines.extend(wrap_text(closing.get("notes") or ""))
    signers = []
    if closing.get("show_investigator", True):
        signers.append(
            (
                settings.get("investigator_job") or "مباشر الحادث",
                settings.get("investigator_rank") or "",
                settings.get("investigator_name") or "",
            )
        )
    if closing.get("show_unit_head"):
        signers.append(
            (
                settings.get("unit_head_job") or "رئيس وحدة الحوادث",
                settings.get("unit_head_rank") or "",
                settings.get("unit_head_name") or "",
            )
        )
    if closing.get("show_director"):
        signers.append(
            (
                settings.get("director_job") or "مدير القسم",
                settings.get("director_rank") or "",
                settings.get("director_name") or "",
            )
        )
    for job, rank, name in signers:
        lines.append(f"{job}: {rank} / {name or '................'}     التوقيع: ........................")
    return lines


def build_inner_pages(case: dict[str, Any], settings: dict[str, Any]) -> list[str]:
    close_phrase_open = (
        f"أقفل المحضر في تمام الساعة {(case.get('meta') or {}).get('opened_time') or '......'} "
        f"بتاريخ {(case.get('meta') or {}).get('opened_date') or '..........'} بعد إثبات ما لزم."
    )
    pages_html: list[str] = []

    open_pages = paginate_lines(
        _opening_and_inspection_lines(case, settings),
        2,
        close_phrase_open,
    )
    for i, lines in enumerate(open_pages, start=1):
        pages_html.append(face_lined(i, lines, page_auth_lines(case, settings)))

    sketch_lines, sketch_html = _sketch_lines(case, settings)
    sketch_page = close_empty_lines(sketch_lines, close_phrase_open)
    pages_html.append(face_lined(3, sketch_page, page_auth_lines(case, settings), sketch_html=sketch_html))

    party_pages = paginate_lines(_parties_vehicles_lines(case, settings), 2, close_phrase_open)
    for offset, lines in enumerate(party_pages):
        pages_html.append(face_lined(4 + offset, lines, page_auth_lines(case, settings)))

    interrog_pages = paginate_lines(
        _interrogation_lines(case, settings),
        6,
        (
            f"أقفل محضر سماع الأقوال في تمام الساعة {(case.get('closing') or {}).get('close_time') or (case.get('meta') or {}).get('opened_time') or '......'} "
            f"بتاريخ {(case.get('closing') or {}).get('close_date') or (case.get('meta') or {}).get('opened_date') or '..........'} "
            "بعد تلاوته على المقر بما فيه."
        ),
    )
    party_names = [str(p.get("name") or "") for p in (case.get("parties") or []) if p.get("name")]
    for offset, lines in enumerate(interrog_pages):
        pages_html.append(
            face_lined(6 + offset, lines, page_auth_lines(case, settings, extra_signers=party_names[:2]))
        )

    action_pages = paginate_lines(_actions_lines(case, settings), 2, close_phrase_open)
    for offset, lines in enumerate(action_pages):
        pages_html.append(face_lined(12 + offset, lines, page_auth_lines(case, settings)))

    opinion_pages = paginate_lines(_opinion_lines(case, settings), 2, close_phrase_open)
    for offset, lines in enumerate(opinion_pages):
        pages_html.append(face_lined(14 + offset, lines, page_auth_lines(case, settings)))

    index_page = close_empty_lines(
        _index_and_close_lines(case, settings),
        (
            f"أقفل الملف في تمام الساعة {(case.get('closing') or {}).get('close_time') or '......'} "
            f"بتاريخ {(case.get('closing') or {}).get('close_date') or '..........'}."
        ),
    )
    pages_html.append(face_lined(16, index_page, page_auth_lines(case, settings)))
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
      function fitPreview() {{
        document.body.style.zoom = "1";
        var sheet = document.querySelector(".sheet-a4, .sheet-a3");
        if (!sheet) return;
        var avail = Math.max(document.documentElement.clientWidth - 12, 320);
        var scale = Math.min(1, avail / sheet.getBoundingClientRect().width);
        document.body.style.zoom = String(scale);
      }}
      window.addEventListener("resize", fitPreview);
      window.addEventListener("beforeprint", function () {{ document.body.style.zoom = "1"; }});
      window.addEventListener("afterprint", fitPreview);
      if (document.readyState === "loading") {{
        document.addEventListener("DOMContentLoaded", fitPreview);
      }} else {{
        fitPreview();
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


def build_a3_html(case: dict[str, Any], settings: dict[str, Any]) -> str:
    faces = build_faces(case, settings)
    sheets = []
    for spec in BOOKLET_SHEETS:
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
    if mode == "a3":
        return build_a3_html(case, settings)
    return build_a4_html(case, settings)
