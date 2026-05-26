# io_utils/report_utils.py
import os
import json
from datetime import datetime
from config import REPORTS_DIR, REPORTS_PREFIX, WRITE_PER_SESSION, WRITE_LATEST
from ai_post_to_django import DjangoIngestClient


# ====== إعدادات ثابتة ======
BACKEND_BASE_URL = "http://127.0.0.1:8000"   # غيّرها إذا سيرفرك مو على localhost
AI_INGEST_SECRET = "12345"                   # نفس القيمة الموجودة في settings.py
AI_INGEST_PATH = "/bills/ai/"                # المسار الافتراضي


def ensure_reports_dir():
    os.makedirs(REPORTS_DIR, exist_ok=True)


def build_payload(name: str, recognized_time: str, confidence: float,
                  products_counts: dict, products_conf: dict,
                  session_id: str = None) -> dict:
    items = []
    for cname, count in products_counts.items():
        items.append({
            "name": cname,
            "count": int(count),
            "max_confidence": round(float(products_conf.get(cname, 0.0)), 4)
        })
    return {
        "session_id": session_id or recognized_time,
        "user": name,
        "time": recognized_time,
        "face_confidence": round(float(confidence), 4),
        "items": items,
    }


def write_json_report(payload: dict) -> dict:
    """
    يكتب تقرير JSON ويحاول أيضًا إرساله إلى الباك.
    """
    ensure_reports_dir()
    paths = {}

    ts = payload.get("time") or datetime.now().strftime('%Y-%m-%d_%H-%M-%S')

    if WRITE_PER_SESSION:
        fname = f"{REPORTS_PREFIX}{ts}.json"
        path_session = os.path.join(REPORTS_DIR, fname)
        with open(path_session, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        paths["session"] = path_session

    if WRITE_LATEST:
        path_latest = os.path.join(REPORTS_DIR, "latest.json")
        with open(path_latest, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        paths["latest"] = path_latest

    # إرسال إلى الباك فورًا
    try:
        client = DjangoIngestClient(
            base_url=BACKEND_BASE_URL,
            secret=AI_INGEST_SECRET,
            path=AI_INGEST_PATH
        )
        resp = client.send_bill_with_retry(payload)
        print("✅ Report sent to backend:", resp)
    except Exception as e:
        print("⚠️ Failed to send report to backend:", e)

    return paths
