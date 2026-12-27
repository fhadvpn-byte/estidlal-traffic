# -*- coding: utf-8 -*-
"""حقول التاريخ الهجري والوقت بزر داخلي في الزاوية اليسرى."""

from __future__ import annotations

import html
import math
import re
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import streamlit as st

KSA_TZ = timezone(timedelta(hours=3))
HIJRI_MONTHS = {
    1: "محرم",
    2: "صفر",
    3: "ربيع الأول",
    4: "ربيع الآخر",
    5: "جمادى الأولى",
    6: "جمادى الآخرة",
    7: "رجب",
    8: "شعبان",
    9: "رمضان",
    10: "شوال",
    11: "ذو القعدة",
    12: "ذو الحجة",
}
HIJRI_YEAR_MIN = 1430
HIJRI_YEAR_MAX = 1455


def gregorian_to_hijri_str(gregorian_date):
    year = int(gregorian_date.year)
    month = int(gregorian_date.month)
    day = int(gregorian_date.day)
    if month < 3:
        year -= 1
        month += 12
    century = math.floor(year / 100)
    gregorian_shift = 2 - century + math.floor(century / 4)
    julian_day = math.floor(365.25 * (year + 4716)) + math.floor(30.6001 * (month + 1)) + day + gregorian_shift - 1524
    lunar = julian_day - 1948440 + 10632
    cycles = math.floor((lunar - 1) / 10631)
    lunar = lunar - 10631 * cycles + 354
    jump = (math.floor((10985 - lunar) / 5316) * math.floor((50 * lunar) / 17719)) + (math.floor(lunar / 5670) * math.floor((43 * lunar) / 15238))
    lunar = lunar - (math.floor((30 - jump) / 15) * math.floor((17719 * jump) / 50)) - (math.floor(jump / 16) * math.floor((15238 * jump) / 43)) + 29
    hijri_month = math.floor((24 * lunar) / 709)
    hijri_day = lunar - math.floor((709 * hijri_month) / 24)
    hijri_year = 30 * cycles + jump - 30
    return f"{int(hijri_year):04d}/{int(hijri_month):02d}/{int(hijri_day):02d}"


def get_today_hijri():
    return gregorian_to_hijri_str(datetime.now(KSA_TZ).date())


def get_today_hijri_parts() -> tuple[int, int, int]:
    today = datetime.now(KSA_TZ).date()
    try:
        from hijri_converter import Gregorian as ConverterGregorian
        today_hijri = ConverterGregorian(today.year, today.month, today.day).to_hijri()
        return int(today_hijri.year), int(today_hijri.month), int(today_hijri.day)
    except Exception:
        pass
    try:
        from hijridate import Gregorian
        today_hijri = Gregorian(today.year, today.month, today.day).to_hijri()
        return int(today_hijri.year), int(today_hijri.month), int(today_hijri.day)
    except Exception:
        year, month, day = get_today_hijri().split("/")
        return int(year), int(month), int(day)


def parse_hijri_string(raw: str) -> tuple[int, int, int] | None:
    if not raw:
        return None
    digits_trans = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
    cleaned = raw.strip().translate(digits_trans)
    if re.fullmatch(r"\d{8}", cleaned):
        year, month, day = int(cleaned[:4]), int(cleaned[4:6]), int(cleaned[6:8])
        if HIJRI_YEAR_MIN <= year <= HIJRI_YEAR_MAX and 1 <= month <= 12 and 1 <= day <= 30:
            return year, month, day
    parts = [part for part in re.split(r"[/\-\.\s]+", cleaned) if part.isdigit()]
    if len(parts) == 3:
        first, second, third = int(parts[0]), int(parts[1]), int(parts[2])
        if first >= 1400:
            year, month, day = first, second, third
        elif third >= 1400:
            day, month, year = first, second, third
        else:
            return None
        if HIJRI_YEAR_MIN <= year <= HIJRI_YEAR_MAX and 1 <= month <= 12 and 1 <= day <= 30:
            return year, month, day
    return None


PICKER_YEAR_MIN = 1446
PICKER_YEAR_MAX = 1450
HIJRI_DAY_OPTIONS = tuple(f"{day:02d}" for day in range(1, 31))
HIJRI_MONTH_OPTIONS = tuple(f"{month:02d} {HIJRI_MONTHS[month]}" for month in range(1, 13))
HIJRI_YEAR_OPTIONS = tuple(range(PICKER_YEAR_MIN, PICKER_YEAR_MAX + 1))
TIME_HOUR_OPTIONS = tuple(f"{hour:02d}" for hour in range(1, 13))
TIME_MINUTE_OPTIONS = tuple(f"{minute:02d}" for minute in range(0, 60))
TIME_PERIOD_OPTIONS = ("ص", "م")
_ACCIDENT_DATE_KEYS = frozenset({"hijri_date", "p1_acc_date"})
_ACCIDENT_TIME_KEYS = frozenset({"p1_acc_time"})


def _ksa_now() -> datetime:
    try:
        return datetime.now(ZoneInfo("Asia/Riyadh"))
    except Exception:
        return datetime.now(KSA_TZ)


def format_hijri_parts(year: int, month: int, day: int) -> str:
    return f"{int(year):04d}/{int(month):02d}/{int(day):02d}"


def today_hijri_text() -> str:
    year, month, day = get_today_hijri_parts()
    return format_hijri_parts(year, month, day)


def now_ksa_time_text() -> str:
    now_ksa = _ksa_now()
    period = "م" if now_ksa.hour >= 12 else "ص"
    hour_12 = now_ksa.hour % 12 or 12
    return f"{hour_12:02d}:{now_ksa.minute:02d} {period}"


def parse_time_string(raw: str) -> tuple[str, str, str] | None:
    if not raw:
        return None
    digits_trans = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
    cleaned = str(raw).strip().translate(digits_trans)
    period = ""
    if "م" in cleaned or cleaned.lower().endswith("pm"):
        period = "م"
    elif "ص" in cleaned or cleaned.lower().endswith("am"):
        period = "ص"
    numbers = re.findall(r"\d+", cleaned)
    if len(numbers) == 1 and len(numbers[0]) in (3, 4):
        packed = numbers[0].zfill(4)
        hour, minute = int(packed[:2]), int(packed[2:])
    elif len(numbers) >= 2:
        hour, minute = int(numbers[0]), int(numbers[1])
    else:
        return None
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None
    if not period:
        period = "م" if hour >= 12 else "ص"
    hour_12 = hour % 12 or 12
    if hour == 0:
        hour_12 = 12
        period = "ص"
    return f"{hour_12:02d}", f"{minute:02d}", period


def accident_date_text() -> str:
    return str(st.session_state.get("hijri_date") or st.session_state.get("p1_acc_date") or "").strip()


def accident_time_text() -> str:
    return str(st.session_state.get("p1_acc_time") or "").strip()


def default_report_date_text() -> str:
    return accident_date_text() or today_hijri_text()


def default_report_time_text() -> str:
    return accident_time_text() or now_ksa_time_text()


def _sync_accident_date_keys(formatted: str) -> None:
    st.session_state["hijri_date"] = formatted
    st.session_state["hijri_manual_date"] = formatted
    st.session_state["p1_acc_date"] = formatted
    parsed = parse_hijri_string(formatted)
    if parsed:
        year, month, day = parsed
        st.session_state["p1_acc_year"] = f"{year:04d}"
        st.session_state["p1_acc_month"] = f"{month:02d}"
        st.session_state["p1_acc_day"] = f"{day:02d}"


def _seed_widget_value(state_key: str, default_val: str) -> None:
    current = str(st.session_state.get(state_key) or "").strip()
    if current:
        return
    seed = str(default_val or "").strip()
    if seed:
        st.session_state[state_key] = seed


def _month_label(month: int) -> str:
    safe_month = month if month in HIJRI_MONTHS else 1
    return f"{safe_month:02d} {HIJRI_MONTHS[safe_month]}"


def _parse_month_label(label: str) -> int:
    digits = re.findall(r"\d+", str(label or ""))
    if digits:
        month = int(digits[0])
        if 1 <= month <= 12:
            return month
    return 1


def _year_options_for(year: int) -> list[int]:
    years = list(HIJRI_YEAR_OPTIONS)
    if year not in years and HIJRI_YEAR_MIN <= year <= HIJRI_YEAR_MAX:
        years.append(year)
        years.sort()
    return years


def _ensure_date_picker_keys(state_key: str) -> None:
    parsed = parse_hijri_string(str(st.session_state.get(state_key) or ""))
    today_y, today_m, today_d = get_today_hijri_parts()
    year, month, day = parsed if parsed else (today_y, today_m, today_d)
    day_key = f"{state_key}_pick_d"
    month_key = f"{state_key}_pick_m"
    year_key = f"{state_key}_pick_y"
    if st.session_state.get(day_key) not in HIJRI_DAY_OPTIONS:
        st.session_state[day_key] = f"{int(day):02d}"
    if st.session_state.get(month_key) not in HIJRI_MONTH_OPTIONS:
        st.session_state[month_key] = _month_label(month)
    years = _year_options_for(int(year))
    try:
        current_year = int(st.session_state.get(year_key))
    except (TypeError, ValueError):
        current_year = 0
    if current_year not in years:
        st.session_state[year_key] = int(year) if int(year) in years else years[0]


def _ensure_time_picker_keys(state_key: str) -> None:
    parsed = parse_time_string(str(st.session_state.get(state_key) or ""))
    if parsed:
        hour, minute, period = parsed
    else:
        hour, minute, period = parse_time_string(now_ksa_time_text()) or ("12", "00", "ص")
    hour_key = f"{state_key}_pop_h"
    minute_key = f"{state_key}_pop_m"
    period_key = f"{state_key}_pop_p"
    if st.session_state.get(hour_key) not in TIME_HOUR_OPTIONS:
        st.session_state[hour_key] = hour
    if st.session_state.get(minute_key) not in TIME_MINUTE_OPTIONS:
        st.session_state[minute_key] = minute
    if st.session_state.get(period_key) not in TIME_PERIOD_OPTIONS:
        st.session_state[period_key] = period


def _apply_date_value(state_key: str, formatted: str) -> None:
    st.session_state[state_key] = formatted
    parsed = parse_hijri_string(formatted)
    if parsed:
        year, month, day = parsed
        st.session_state[f"{state_key}_pick_d"] = f"{day:02d}"
        st.session_state[f"{state_key}_pick_m"] = _month_label(month)
        st.session_state[f"{state_key}_pick_y"] = year
    if state_key in _ACCIDENT_DATE_KEYS:
        _sync_accident_date_keys(formatted)


def _apply_time_value(state_key: str, formatted: str) -> None:
    st.session_state[state_key] = formatted
    parsed = parse_time_string(formatted)
    if parsed:
        hour, minute, period = parsed
        st.session_state[f"{state_key}_pop_h"] = hour
        st.session_state[f"{state_key}_pop_m"] = minute
        st.session_state[f"{state_key}_pop_p"] = period


def _on_hijri_typed(state_key: str) -> None:
    parsed = parse_hijri_string(str(st.session_state.get(state_key) or ""))
    if parsed:
        _apply_date_value(state_key, format_hijri_parts(*parsed))


def _on_time_typed(state_key: str) -> None:
    parsed = parse_time_string(str(st.session_state.get(state_key) or ""))
    if parsed:
        hour, minute, period = parsed
        _apply_time_value(state_key, f"{hour}:{minute} {period}")


def _confirm_hijri_date(state_key: str) -> None:
    day = str(st.session_state.get(f"{state_key}_pick_d") or "01")
    month = _parse_month_label(str(st.session_state.get(f"{state_key}_pick_m") or "01 محرم"))
    try:
        year = int(st.session_state.get(f"{state_key}_pick_y") or PICKER_YEAR_MIN)
    except (TypeError, ValueError):
        year = PICKER_YEAR_MIN
    try:
        day_num = int(day)
    except (TypeError, ValueError):
        day_num = 1
    _apply_date_value(state_key, format_hijri_parts(year, month, day_num))


def _set_hijri_today(state_key: str) -> None:
    _apply_date_value(state_key, today_hijri_text())


def _match_accident_date(state_key: str) -> None:
    source = accident_date_text() or today_hijri_text()
    parsed = parse_hijri_string(source)
    _apply_date_value(state_key, format_hijri_parts(*parsed) if parsed else source)


def _confirm_time(state_key: str) -> None:
    hour = str(st.session_state.get(f"{state_key}_pop_h") or "12")
    minute = str(st.session_state.get(f"{state_key}_pop_m") or "00")
    period = str(st.session_state.get(f"{state_key}_pop_p") or "ص")
    if hour not in TIME_HOUR_OPTIONS:
        hour = "12"
    if minute not in TIME_MINUTE_OPTIONS:
        minute = "00"
    if period not in TIME_PERIOD_OPTIONS:
        period = "ص"
    _apply_time_value(state_key, f"{hour}:{minute} {period}")


def _set_time_now(state_key: str) -> None:
    _apply_time_value(state_key, now_ksa_time_text())


def _match_accident_time(state_key: str) -> None:
    source = accident_time_text() or now_ksa_time_text()
    parsed = parse_time_string(source)
    if parsed:
        hour, minute, period = parsed
        _apply_time_value(state_key, f"{hour}:{minute} {period}")
    else:
        _apply_time_value(state_key, source)


def render_hijri_date_input(label, state_key, default_val="") -> str:
    _seed_widget_value(state_key, default_val)
    _ensure_date_picker_keys(state_key)
    st.html(f"<div class='dt-field-label'>{html.escape(str(label or ''))}</div>")
    with st.container(key=f"dt_box_{state_key}"):
        text_col, btn_col = st.columns([1, 0.14], gap="small")
        with text_col:
            st.text_input(
                label,
                key=state_key,
                label_visibility="collapsed",
                persist_state="session",
                on_change=_on_hijri_typed,
                args=(state_key,),
            )
        with btn_col:
            with st.popover(
                " ",
                icon=":material/calendar_month:",
                help="اختيار التاريخ",
                width=36,
                key=f"{state_key}_date_pop",
            ):
                st.selectbox(
                    "اليوم",
                    HIJRI_DAY_OPTIONS,
                    key=f"{state_key}_pick_d",
                    persist_state="session",
                )
                st.selectbox(
                    "الشهر الهجري",
                    HIJRI_MONTH_OPTIONS,
                    key=f"{state_key}_pick_m",
                    persist_state="session",
                )
                st.selectbox(
                    "السنة",
                    _year_options_for(int(st.session_state.get(f"{state_key}_pick_y") or PICKER_YEAR_MIN)),
                    key=f"{state_key}_pick_y",
                    persist_state="session",
                )
                st.button(
                    "📍 تاريخ اليوم (هجري)",
                    key=f"{state_key}_btn_today_h",
                    width="stretch",
                    on_click=_set_hijri_today,
                    args=(state_key,),
                )
                st.button(
                    "🔄 مطابقة مع تاريخ الحادث",
                    key=f"{state_key}_btn_match_h",
                    width="stretch",
                    on_click=_match_accident_date,
                    args=(state_key,),
                )
                st.button(
                    "✅ اعتماد التاريخ",
                    key=f"{state_key}_btn_ok_h",
                    width="stretch",
                    type="primary",
                    on_click=_confirm_hijri_date,
                    args=(state_key,),
                )
    return str(st.session_state.get(state_key, "") or "")


def render_time_input(label, state_key, default_val="") -> str:
    _seed_widget_value(state_key, default_val)
    _ensure_time_picker_keys(state_key)
    st.html(f"<div class='dt-field-label'>{html.escape(str(label or ''))}</div>")
    with st.container(key=f"dt_box_{state_key}"):
        text_col, btn_col = st.columns([1, 0.14], gap="small")
        with text_col:
            st.text_input(
                label,
                key=state_key,
                label_visibility="collapsed",
                persist_state="session",
                on_change=_on_time_typed,
                args=(state_key,),
            )
        with btn_col:
            with st.popover(
                " ",
                icon=":material/schedule:",
                help="اختيار الوقت",
                width=36,
                key=f"{state_key}_time_pop",
            ):
                st.selectbox(
                    "الساعة",
                    TIME_HOUR_OPTIONS,
                    key=f"{state_key}_pop_h",
                    persist_state="session",
                )
                st.selectbox(
                    "الدقائق",
                    TIME_MINUTE_OPTIONS,
                    key=f"{state_key}_pop_m",
                    persist_state="session",
                )
                st.selectbox(
                    "الفترة",
                    TIME_PERIOD_OPTIONS,
                    key=f"{state_key}_pop_p",
                    persist_state="session",
                )
                st.button(
                    "⏱️ الوقت الآن",
                    key=f"{state_key}_btn_now_t",
                    width="stretch",
                    on_click=_set_time_now,
                    args=(state_key,),
                )
                st.button(
                    "🔄 مطابقة مع وقت الحادث",
                    key=f"{state_key}_btn_match_t",
                    width="stretch",
                    on_click=_match_accident_time,
                    args=(state_key,),
                )
                st.button(
                    "✅ اعتماد الوقت",
                    key=f"{state_key}_btn_ok_t",
                    width="stretch",
                    type="primary",
                    on_click=_confirm_time,
                    args=(state_key,),
                )
    return str(st.session_state.get(state_key, "") or "")


def render_luxury_hijri_picker(state_key: str = "hijri_date", label: str = "تاريخ الحادث") -> str:
    return render_hijri_date_input(label, state_key)


def render_smart_time_picker(state_key: str = "p1_acc_time", label: str = "وقت الحادث") -> str:
    return render_time_input(label, state_key)
