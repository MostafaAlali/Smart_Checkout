# ai_post_to_django.py
import os
import time
import requests

class DjangoIngestClient:
    """
    يرسل تقارير الفواتير إلى Django عبر /bills/ai/ باستخدام X-AI-SECRET فقط.
    المتغيرات:
      BACKEND_BASE_URL (اختياري) افتراضي: http://127.0.0.1:8000
      AI_INGEST_SECRET (مطلوب) نفس القيمة في settings.py
      AI_INGEST_PATH   (اختياري) افتراضي: /bills/ai/
    """

    def __init__(self, base_url=None, secret=None, path=None, timeout=10):
        self.base_url = (base_url or os.getenv("BACKEND_BASE_URL") or "http://127.0.0.1:8000").rstrip("/")
        self.secret = secret or os.getenv("AI_INGEST_SECRET") or ""
        self.path = path or os.getenv("AI_INGEST_PATH") or "/bills/ai/"
        self.timeout = timeout
        if not self.secret:
            raise RuntimeError("AI_INGEST_SECRET is required.")

    def send_bill(self, payload: dict):
        url = f"{self.base_url}{self.path}"
        headers = {"X-AI-SECRET": self.secret, "Content-Type": "application/json"}
        r = requests.post(url, json=payload, headers=headers, timeout=self.timeout)
        # نعتبر 200/201 نجاح
        if r.status_code not in (200, 201):
            raise RuntimeError(f"Bad status {r.status_code}: {r.text}")
        return r.json()

    def send_bill_with_retry(self, payload: dict, retries=3, backoff=2.0):
        last_exc = None
        for i in range(retries):
            try:
                return self.send_bill(payload)
            except Exception as e:
                last_exc = e
                time.sleep(backoff * (i + 1))
        raise last_exc
