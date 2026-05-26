import os
import torch

# ========== تيليجرام ==========
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "7973428275:AAENdAxrDuhbpTH-oEuSEOpaZSiWdAucP34")
TELEGRAM_CHAT_ID   = os.getenv("TELEGRAM_CHAT_ID", "1010710361")

# ========== عتبات ==========
CONFIRM_THRESHOLD = 70.0       # عتبة قبول الوجه %
UNKNOWN_WAIT_SEC = 3.0
FACE_LOSS_GRACE_SEC = 0.7

# اليدين/الزندين + المنتجات
HANDS_HOLD_SEC = 1
PRODUCT_HANDS_GRACE_SEC = 0.8
PROD_COUNT_CONF = 0.8       # عتبة احتساب المنتج ضمن العَدّ

# ========== جهاز ==========
DEVICE = 'cuda' if torch.cuda.is_available() else 'cpu'

# ========== مسارات ==========
# عدّل وزن YOLO هنا:
YOLO_WEIGHTS = r"D:\OneDrive\سطح المكتب\backend\checkout_backend\Smart_Checkout_Project\models\yolov11m_20f_adamw_100E.pt"

# (تترك اكتشاف باقي المسارات لموديول paths.py)
EMBEDDINGS_PATH = r"D:\OneDrive\سطح المكتب\backend\checkout_backend\Smart_Checkout_Project\models\faces_embeddings.npz"
SVM_PATH        = r"D:\OneDrive\سطح المكتب\backend\checkout_backend\Smart_Checkout_Project\models\svm_model.pkl"

# حجم نافذة العرض (بالبكسل)
DISPLAY_WIDTH  = 1600
DISPLAY_HEIGHT = 900

# دقّة الكاميرا المطلوبة (قد لا تدعمها كل الكاميرات)
CAMERA_WIDTH  = 1280
CAMERA_HEIGHT = 720

# وضع العرض: "window" = نافذة عادية، "fullscreen" = ملء الشاشة
DISPLAY_MODE = "window"  # أو "fullscreen"

# حدود اعتبار المنتج جديدًا مكانياً
POSITION_DIST_THR_FRAC = 0.08  # نسبة من قطر الصورة (مثلاً 8%)
IOU_MERGE_THR = 0.30           # لو التداخل أعلى من هذا → نفس القطعة

# نسبة اللوحة الجانبية من عرض الشاشة (مثلاً 0.25 = ربع العرض)
SIDEBAR_RATIO = 0.25
# كم ثانية تظل رسائل الترحيب/الاعتذار ظاهرة
MESSAGE_SHOW_SEC = 2.0

REPORTS_DIR = "reports"      # مجلد التخزين المحلي
REPORTS_PREFIX = "session_"  # بادئة اسم الملف

# التحكم بحفظ التقارير
WRITE_PER_SESSION = True   # اكتب ملفًا باسم الجلسة (session_*.json)
WRITE_LATEST      = False  # اكتب latest.json دائماً (أحدث جلسة فقط)