# -*- coding: utf-8 -*-
"""طبقة حفظ ملفات الاستدلال والإعدادات الثابتة في SQLite."""

from __future__ import annotations

import base64
import json
import secrets
import sqlite3
import time
import zlib
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Any

from road_terms import normalize_road_terms

FILE_STATUS_DRAFT = "مسودة — قيد استدلال ضابط الخفر"
FILE_STATUS_REFERRED = "محال إلى رئيس الحوادث — بانتظار الرأي والمسؤولية"
FILE_STATUS_APPROVED = "معتمد ومُقفل — جاهز للرفع"

DB_PATH = Path(__file__).resolve().parent / "estidlal_records.db"
SESSION_TTL_SEC = 60 * 60 * 24 * 45

DEFAULT_SETTINGS: dict[str, Any] = {
    "region_police_1": "",
    "region_police_2": "",
    "region_police_3": "",
    "admin_line": "للمرور / مرور منطقة جازان / قسم مرور العارضة",
    "agency_code": "3501",
    "department_name": "قسم مرور العارضة",
    "investigator_rank": "رقيب",
    "investigator_name": "",
    "investigator_job": "ضابط الخفر",
    "unit_head_rank": "رئيس رقباء",
    "unit_head_name": "",
    "unit_head_job": "رئيس الحوادث",
    "director_rank": "رائد",
    "director_name": "",
    "director_job": "مدير القسم",
    "default_show_investigator": True,
    "default_show_unit_head": True,
    "default_show_director": True,
    "logo_data_uri": "",
    "logo_grayscale": True,
    "chief_approval_pin": "",
}


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS cases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                accident_number TEXT NOT NULL DEFAULT '',
                security_number TEXT NOT NULL DEFAULT '',
                party_names TEXT NOT NULL DEFAULT '',
                title TEXT NOT NULL DEFAULT '',
                payload TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS active_sessions (
                sid TEXT PRIMARY KEY,
                dept TEXT,
                cid TEXT,
                expires_at INTEGER
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS active_drafts (
                draft_key TEXT PRIMARY KEY,
                case_id INTEGER,
                sketch_data_url TEXT NOT NULL DEFAULT '',
                sketch_svg TEXT NOT NULL DEFAULT '',
                kroky_scene_json TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL
            )
            """
        )
        session_columns = {row[1] for row in conn.execute("PRAGMA table_info(active_sessions)").fetchall()}
        if "last_case_id" not in session_columns:
            conn.execute(
                "ALTER TABLE active_sessions ADD COLUMN last_case_id INTEGER"
            )
        columns = {row[1] for row in conn.execute("PRAGMA table_info(cases)").fetchall()}
        if "status" not in columns:
            conn.execute(
                "ALTER TABLE cases ADD COLUMN status TEXT NOT NULL DEFAULT ''"
            )
        if "payload_json" not in columns:
            conn.execute(
                "ALTER TABLE cases ADD COLUMN payload_json TEXT NOT NULL DEFAULT ''"
            )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_cases_accident ON cases(accident_number)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_cases_status ON cases(status)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_cases_security ON cases(security_number)"
        )
        existing = {
            row["key"] for row in conn.execute("SELECT key FROM settings").fetchall()
        }
        legacy_region = {
            "region_police_1": "جازان",
            "region_police_2": "العارضة",
            "region_police_3": "العارضة",
        }
        for key, old_value in legacy_region.items():
            row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
            if row is not None:
                try:
                    current = json.loads(row["value"])
                except json.JSONDecodeError:
                    current = row["value"]
                if current == old_value:
                    conn.execute(
                        "UPDATE settings SET value = ? WHERE key = ?",
                        (json.dumps("", ensure_ascii=False), key),
                    )
        for key, value in DEFAULT_SETTINGS.items():
            if key not in existing:
                conn.execute(
                    "INSERT INTO settings(key, value) VALUES (?, ?)",
                    (key, json.dumps(value, ensure_ascii=False)),
                )
        conn.commit()


def get_settings() -> dict[str, Any]:
    init_db()
    settings = dict(DEFAULT_SETTINGS)
    with _connect() as conn:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
    for row in rows:
        try:
            settings[row["key"]] = json.loads(row["value"])
        except json.JSONDecodeError:
            settings[row["key"]] = row["value"]
    return normalize_road_terms(settings)


def _purge_expired_sessions(conn: sqlite3.Connection) -> None:
    conn.execute(
        "DELETE FROM active_sessions WHERE expires_at < ?",
        (int(time.time()),),
    )


def create_active_session(dept: str, cid: str, ttl_sec: int = SESSION_TTL_SEC) -> str:
    init_db()
    dept_id = str(dept or "").strip()
    browser_cid = str(cid or "").strip()
    expires_at = int(time.time()) + int(ttl_sec)
    with _connect() as conn:
        _purge_expired_sessions(conn)
        for _ in range(8):
            sid = secrets.token_urlsafe(6)
            try:
                conn.execute(
                    """
                    INSERT INTO active_sessions(sid, dept, cid, expires_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (sid, dept_id, browser_cid, expires_at),
                )
                conn.commit()
                return sid
            except sqlite3.IntegrityError:
                continue
    raise RuntimeError("تعذر إنشاء معرّف جلسة قصير.")


def get_active_session(sid: str) -> dict[str, Any] | None:
    token = str(sid or "").strip()
    if not token:
        return None
    init_db()
    now = int(time.time())
    with _connect() as conn:
        _purge_expired_sessions(conn)
        row = conn.execute(
            """
            SELECT sid, dept, cid, expires_at
            FROM active_sessions
            WHERE sid = ?
            """,
            (token,),
        ).fetchone()
        conn.commit()
    if row is None:
        return None
    if int(row["expires_at"] or 0) < now:
        delete_active_session(token)
        return None
    return {
        "sid": str(row["sid"]),
        "dept": str(row["dept"] or ""),
        "cid": str(row["cid"] or ""),
        "expires_at": int(row["expires_at"] or 0),
    }


def remember_session_case(sid: str, case_id: int | None) -> None:
    token = str(sid or "").strip()
    if not token or not case_id:
        return
    init_db()
    with _connect() as conn:
        conn.execute(
            "UPDATE active_sessions SET last_case_id = ? WHERE sid = ?",
            (int(case_id), token),
        )
        conn.commit()


def session_last_case_id(sid: str) -> int | None:
    token = str(sid or "").strip()
    if not token:
        return None
    init_db()
    with _connect() as conn:
        row = conn.execute(
            "SELECT last_case_id FROM active_sessions WHERE sid = ?",
            (token,),
        ).fetchone()
    if row is None or row["last_case_id"] in (None, ""):
        return None
    try:
        return int(row["last_case_id"])
    except (TypeError, ValueError):
        return None


def save_active_draft(
    draft_key: str,
    *,
    case_id: int | None = None,
    sketch_data_url: str = "",
    sketch_svg: str = "",
    kroky_scene_json: str = "",
) -> None:
    key = str(draft_key or "").strip()
    if not key:
        return
    init_db()
    now = datetime.now().isoformat(timespec="seconds")
    image = _compress_data_uri(str(sketch_data_url or "").strip())
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO active_drafts(
                draft_key, case_id, sketch_data_url, sketch_svg, kroky_scene_json, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(draft_key) DO UPDATE SET
                case_id = excluded.case_id,
                sketch_data_url = CASE
                    WHEN excluded.sketch_data_url != '' THEN excluded.sketch_data_url
                    ELSE active_drafts.sketch_data_url
                END,
                sketch_svg = CASE
                    WHEN excluded.sketch_svg != '' THEN excluded.sketch_svg
                    ELSE active_drafts.sketch_svg
                END,
                kroky_scene_json = CASE
                    WHEN excluded.kroky_scene_json != '' THEN excluded.kroky_scene_json
                    ELSE active_drafts.kroky_scene_json
                END,
                updated_at = excluded.updated_at
            """,
            (
                key,
                int(case_id) if case_id else None,
                image,
                str(sketch_svg or ""),
                str(kroky_scene_json or ""),
                now,
            ),
        )
        conn.commit()


def clear_active_draft(draft_key: str) -> None:
    key = str(draft_key or "").strip()
    if not key:
        return
    init_db()
    with _connect() as conn:
        conn.execute("DELETE FROM active_drafts WHERE draft_key = ?", (key,))
        conn.commit()


def get_active_draft(draft_key: str) -> dict[str, Any] | None:
    key = str(draft_key or "").strip()
    if not key:
        return None
    init_db()
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM active_drafts WHERE draft_key = ?",
            (key,),
        ).fetchone()
    if row is None:
        return None
    return {
        "draft_key": str(row["draft_key"]),
        "case_id": row["case_id"],
        "sketch_data_url": str(row["sketch_data_url"] or ""),
        "sketch_svg": str(row["sketch_svg"] or ""),
        "kroky_scene_json": str(row["kroky_scene_json"] or ""),
        "updated_at": str(row["updated_at"] or ""),
    }


def delete_active_session(sid: str) -> None:
    token = str(sid or "").strip()
    if not token:
        return
    init_db()
    with _connect() as conn:
        conn.execute("DELETE FROM active_sessions WHERE sid = ?", (token,))
        conn.commit()


def save_settings(settings: dict[str, Any]) -> None:
    init_db()
    merged = dict(DEFAULT_SETTINGS)
    merged.update(settings)
    with _connect() as conn:
        for key, value in merged.items():
            conn.execute(
                """
                INSERT INTO settings(key, value) VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                (key, json.dumps(value, ensure_ascii=False)),
            )
        conn.commit()


def compose_security_number(cover: dict[str, Any]) -> str:
    registry = "".join(ch for ch in str(cover.get("security_registry", "")) if ch.isdigit())
    agency = "".join(ch for ch in str(cover.get("agency_code", "")) if ch.isdigit())
    day = "".join(ch for ch in str(cover.get("security_day", "")) if ch.isdigit())
    month = "".join(ch for ch in str(cover.get("security_month", "")) if ch.isdigit())
    year = "".join(ch for ch in str(cover.get("security_year", "")) if ch.isdigit())
    parts = [
        registry.zfill(6)[-6:] if registry else "",
        agency.zfill(4)[-4:] if agency else "",
        day.zfill(2)[-2:] if day else "",
        month.zfill(2)[-2:] if month else "",
        year.zfill(2)[-2:] if year else "",
    ]
    if not any(parts):
        return ""
    return "-".join(parts)


def collect_party_names(payload: dict[str, Any]) -> str:
    names: list[str] = []
    for party in payload.get("parties") or []:
        name = str(party.get("name") or "").strip()
        if name:
            names.append(name)
    reporter = str((payload.get("report") or {}).get("reporter_name") or "").strip()
    if reporter:
        names.append(reporter)
    return " | ".join(names)


def case_title(payload: dict[str, Any]) -> str:
    accident = str((payload.get("cover") or {}).get("accident_number") or "").strip()
    location = str((payload.get("report") or {}).get("location") or "").strip()
    if accident and location:
        return f"حادث {accident} — {location}"
    if accident:
        return f"حادث {accident}"
    if location:
        return location
    return "ملف استدلال دون رقم"


def case_status(payload: dict[str, Any]) -> str:
    workflow = payload.get("workflow") or {}
    status = str(workflow.get("status") or payload.get("status") or FILE_STATUS_DRAFT).strip()
    return status or FILE_STATUS_DRAFT


def _compress_data_uri(data_uri: str, max_side: int = 1400) -> str:
    text = str(data_uri or "").strip()
    if not text.startswith("data:image") or "," not in text:
        return text
    header, encoded = text.split(",", 1)
    try:
        raw = base64.b64decode(encoded)
    except Exception:
        return text
    try:
        from PIL import Image
    except Exception:
        return text
    try:
        image = Image.open(BytesIO(raw))
        image.load()
        if image.mode not in {"RGB", "L"}:
            image = image.convert("RGB")
        width, height = image.size
        scale = min(1.0, float(max_side) / float(max(width, height) or 1))
        if scale < 1.0:
            image = image.resize((max(1, int(width * scale)), max(1, int(height * scale))))
        buffer = BytesIO()
        image.save(buffer, format="JPEG", quality=72, optimize=True)
        packed = base64.b64encode(buffer.getvalue()).decode("ascii")
        compressed = f"data:image/jpeg;base64,{packed}"
        return compressed if len(compressed) < len(text) else text
    except Exception:
        return text


def persist_sketch_copy(payload: dict[str, Any]) -> dict[str, Any]:
    data = dict(payload or {})
    sketch = dict(data.get("sketch") or {})
    svg = str(sketch.get("svg_markup") or "").strip()
    if svg:
        sketch["svg_markup"] = svg
        sketch["svg_zlib_b64"] = base64.b64encode(zlib.compress(svg.encode("utf-8"), 9)).decode("ascii")
    image = str(sketch.get("image_data_uri") or "").strip()
    if image.startswith("data:image"):
        sketch["image_data_uri"] = _compress_data_uri(image)
    scene = sketch.get("kroky_scene_json")
    if isinstance(scene, (dict, list)):
        sketch["kroky_scene_json"] = json.dumps(scene, ensure_ascii=False)
    elif scene is not None:
        sketch["kroky_scene_json"] = str(scene)
    uploaded = str(sketch.get("uploaded_image_data_uri") or "").strip()
    if uploaded.startswith("data:image"):
        sketch["uploaded_image_data_uri"] = _compress_data_uri(uploaded)
    data["sketch"] = sketch
    return data


def restore_sketch_copy(payload: dict[str, Any] | None) -> dict[str, Any]:
    data = dict(payload or {})
    sketch = dict(data.get("sketch") or {})
    if not str(sketch.get("svg_markup") or "").strip() and sketch.get("svg_zlib_b64"):
        try:
            sketch["svg_markup"] = zlib.decompress(base64.b64decode(str(sketch.get("svg_zlib_b64")))).decode("utf-8")
        except Exception:
            pass
    data["sketch"] = sketch
    return data


def save_case(payload: dict[str, Any], case_id: int | None = None) -> int:
    init_db()
    now = datetime.now().isoformat(timespec="seconds")
    cover = payload.get("cover") or {}
    accident_number = str(cover.get("accident_number") or "").strip()
    security_number = compose_security_number(cover)
    payload = persist_sketch_copy(normalize_road_terms(dict(payload)))
    cover = payload.get("cover") or {}
    accident_number = str(cover.get("accident_number") or "").strip()
    security_number = compose_security_number(cover)
    party_names = collect_party_names(payload)
    title = case_title(payload)
    status = case_status(payload)
    workflow = dict(payload.get("workflow") or {})
    workflow["status"] = status
    payload["workflow"] = workflow
    blob = json.dumps(payload, ensure_ascii=False)
    with _connect() as conn:
        if case_id:
            conn.execute(
                """
                UPDATE cases
                SET accident_number = ?, security_number = ?, party_names = ?,
                    title = ?, payload = ?, payload_json = ?, status = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    accident_number,
                    security_number,
                    party_names,
                    title,
                    blob,
                    blob,
                    status,
                    now,
                    case_id,
                ),
            )
            conn.commit()
            return int(case_id)
        cursor = conn.execute(
            """
            INSERT INTO cases(
                accident_number, security_number, party_names, title,
                payload, payload_json, created_at, updated_at, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                accident_number,
                security_number,
                party_names,
                title,
                blob,
                blob,
                now,
                now,
                status,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def get_case(case_id: int) -> dict[str, Any] | None:
    init_db()
    with _connect() as conn:
        row = conn.execute("SELECT * FROM cases WHERE id = ?", (case_id,)).fetchone()
    if row is None:
        return None
    raw_blob = ""
    try:
        raw_blob = str(row["payload_json"] or "").strip()
    except (KeyError, IndexError):
        raw_blob = ""
    if not raw_blob:
        raw_blob = str(row["payload"] or "")
    payload = normalize_road_terms(restore_sketch_copy(json.loads(raw_blob)))
    payload["id"] = int(row["id"])
    payload["_meta_db"] = {
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "title": row["title"],
    }
    return payload


def delete_case(case_id: int) -> None:
    init_db()
    with _connect() as conn:
        conn.execute("DELETE FROM cases WHERE id = ?", (case_id,))
        conn.commit()


def list_cases(limit: int = 200) -> list[dict[str, Any]]:
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT id, accident_number, security_number, party_names, title,
                   status, created_at, updated_at
            FROM cases
            ORDER BY updated_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [normalize_road_terms(dict(row)) for row in rows]


def count_cases_by_status(status: str) -> int:
    init_db()
    with _connect() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS total FROM cases WHERE status = ?",
            (status,),
        ).fetchone()
    return int(row["total"] if row else 0)


def list_cases_by_status(status: str, limit: int = 100) -> list[dict[str, Any]]:
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT id, accident_number, security_number, party_names, title,
                   status, created_at, updated_at
            FROM cases
            WHERE status = ?
            ORDER BY updated_at DESC
            LIMIT ?
            """,
            (status, limit),
        ).fetchall()
    return [normalize_road_terms(dict(row)) for row in rows]


def search_cases(query: str, limit: int = 200) -> list[dict[str, Any]]:
    init_db()
    text = (query or "").strip()
    if not text:
        return list_cases(limit=limit)
    like = f"%{text}%"
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT id, accident_number, security_number, party_names, title,
                   status, created_at, updated_at
            FROM cases
            WHERE accident_number LIKE ?
               OR security_number LIKE ?
               OR party_names LIKE ?
               OR title LIKE ?
               OR payload LIKE ?
            ORDER BY updated_at DESC
            LIMIT ?
            """,
            (like, like, like, like, like, limit),
        ).fetchall()
    return [normalize_road_terms(dict(row)) for row in rows]


def empty_assignment_row() -> dict[str, str]:
    return {
        "rank_name": "",
        "assign_date": "",
        "assign_sign": "",
        "complete_date": "",
        "complete_sign": "",
    }


def empty_party() -> dict[str, Any]:
    return {
        "role": "سائق",
        "name": "",
        "id_number": "",
        "nationality": "سعودي",
        "phone": "",
        "license_number": "",
        "license_type": "خاصة",
        "health_status": "سليم",
        "vehicle_index": 0,
        "address": "",
    }


def empty_vehicle() -> dict[str, Any]:
    return {
        "plate": "",
        "vehicle_type": "سيارة خاصة",
        "make": "",
        "model": "",
        "year": "",
        "color": "",
        "owner": "",
        "insurance_company": "",
        "insurance_policy": "",
        "insurance_expiry": "",
        "insurance_status": "ساري",
        "registration_expiry": "",
        "damages": "",
        "driver_name": "",
    }


def empty_letter() -> dict[str, str]:
    return {"title": "", "to": "", "date": "", "body": ""}


def new_case(settings: dict[str, Any] | None = None) -> dict[str, Any]:
    settings = settings or get_settings()
    today = datetime.now()
    return {
        "id": None,
        "cover": {
            "security_registry": "",
            "agency_code": str(settings.get("agency_code") or ""),
            "security_day": f"{today.day:02d}",
            "security_month": f"{today.month:02d}",
            "security_year": f"{today.year % 100:02d}",
            "accident_number": "",
            "criminal_case_number": "",
            "assignments": [empty_assignment_row() for _ in range(5)],
        },
        "report": {
            "report_date": "",
            "report_time": "",
            "report_source": "بلاغ هاتفي",
            "reporter_name": "",
            "reporter_phone": "",
            "location": "",
            "city": "العارضة",
            "road_name": "",
            "accident_date": "",
            "accident_time": "",
            "accident_class": "بسيط",
            "scenario_id": "damage_deviation",
            "weather": ["صحو"],
            "road_condition": ["جاف"],
            "lighting": ["نهار"],
            "road_surface": "مسفلت",
            "injuries_count": 0,
            "deaths_count": 0,
            "narrative": "",
            "inspection_notes": "",
            "results_text": "",
            "cause": "",
            "saher_status": "لا يوجد رصد آلي في موقع الحادث",
            "saher_notes": "",
            "vehicles_moved": False,
            "seized_items": "",
            "safety_measures": "",
            "witnesses_found": "",
        },
        "sketch": {
            "image_data_uri": "",
            "latitude": "",
            "longitude": "",
            "direction_v1": "",
            "direction_v2": "",
            "impact_point": "",
            "notes": "",
        },
        "parties": [empty_party(), empty_party()],
        "vehicles": [empty_vehicle(), empty_vehicle()],
        "interrogations": [],
        "actions": {
            "damage_estimate": False,
            "medical_reports": False,
            "technical_inspection": False,
            "bail": False,
            "temporary_detention": False,
            "waiver": False,
            "letters": [empty_letter()],
            "notes": "",
        },
        "technical_opinion": {
            "causes": "",
            "how_occurred": "",
            "legal_article_ids": [],
            "liability": [],
            "opinion_text": "",
        },
        "closing": {
            "show_investigator": bool(settings.get("default_show_investigator", True)),
            "show_unit_head": bool(settings.get("default_show_unit_head", True)),
            "show_director": bool(settings.get("default_show_director", False)),
            "close_date": "",
            "close_time": "",
            "notes": "",
        },
        "meta": {
            "investigator_rank": str(settings.get("investigator_rank") or ""),
            "investigator_name": str(settings.get("investigator_name") or ""),
            "investigator_job": str(settings.get("investigator_job") or "مباشر الحادث"),
            "opened_date": "",
            "opened_time": "",
            "place": str(settings.get("department_name") or "قسم مرور العارضة"),
            "mandate": "مباشرة حادث مروري واستكمال إجراءات الاستدلال",
        },
    }
