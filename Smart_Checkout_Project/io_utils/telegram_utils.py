# io_utils/telegram_utils.py
import cv2 as cv
import requests
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

TG_BASE = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"

def _tg_send_text(text: str):
    try:
        r = requests.post(f"{TG_BASE}/sendMessage",
                          data={"chat_id": TELEGRAM_CHAT_ID, "text": text},
                          timeout=10)
        print("📤 Telegram Text OK" if r.status_code == 200 else f"⚠️ Telegram ERR: {r.text}")
    except Exception as e:
        print("❌ Telegram EXC:", e)

def _tg_send_photo(image_bgr, caption: str):
    try:
        _, buf = cv.imencode(".jpg", image_bgr)
        files = {"photo": ("face.jpg", buf.tobytes(), "image/jpeg")}
        r = requests.post(f"{TG_BASE}/sendPhoto",
                          data={"chat_id": TELEGRAM_CHAT_ID, "caption": caption},
                          files=files, timeout=15)
        print("📷 Telegram Photo OK" if r.status_code == 200 else f"⚠️ Telegram Photo ERR: {r.text}")
    except Exception as e:
        print("❌ Telegram Photo EXC:", e)

def send_human_message(name: str, recognized_time: str, confidence: float,
                       products_counts: dict, unknown_face_image_bgr=None):
    """يرسل رسالة بشرية (وصورة عند Unknown)."""
    if products_counts:
        lines = [f"- {k}: {v}" for k, v in products_counts.items()]
        products_text = "Products:\n" + "\n".join(lines)
    else:
        products_text = "Products:\n- None"

    if name == "Unknown" and unknown_face_image_bgr is not None:
        caption = f"⚠️ Unknown person\n🕒 {recognized_time}\n{products_text}"
        _tg_send_photo(unknown_face_image_bgr, caption)
    else:
        msg = ( "🧾 Face Report\n\n"
                f"👤 Name: {name}\n"
                f"🕒 Time: {recognized_time}\n"
                f"✅ Face Confidence: {confidence:.2f}\n\n"
                f"{products_text}" )
        _tg_send_text(msg)