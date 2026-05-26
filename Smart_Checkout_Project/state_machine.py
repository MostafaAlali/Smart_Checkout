import cv2 as cv
import time
from collections import defaultdict
from datetime import datetime
import numpy as np

from config import (
    CONFIRM_THRESHOLD, UNKNOWN_WAIT_SEC, FACE_LOSS_GRACE_SEC,
    HANDS_HOLD_SEC, MESSAGE_SHOW_SEC,
    CAMERA_WIDTH, CAMERA_HEIGHT,
    DISPLAY_WIDTH, DISPLAY_HEIGHT, DISPLAY_MODE, SIDEBAR_RATIO
)
from ui.draw import put_text, draw_sidebar
from recognition.face_module import detect_and_recognize, face_present
from recognition.hands_pose import hands_or_forearms_ok, mp_draw, mp_hands
from recognition.product_detection import detect_and_draw, get_yolo
from ui.draw_modern import draw_sidebar_modern
from io_utils.report_utils import build_payload, write_json_report
from io_utils.telegram_utils import send_human_message


def compose_live_and_sidebar(frame_bgr, user_name, counts_dict, names_map,
                             disp_w=DISPLAY_WIDTH, disp_h=DISPLAY_HEIGHT,
                             sidebar_ratio=SIDEBAR_RATIO, bg_color=(0, 0, 0)):
    """
    ينشئ Canvas بالحجم المطلوب، يضع بث الكاميرا على اليسار (3/4)،
    واللوحة الجانبية على اليمين (1/4)، مع الحفاظ على الأبعاد (Aspect Fit).
    """
    # أبعاد المناطق
    live_w = int(disp_w * (1.0 - sidebar_ratio))
    panel_w = disp_w - live_w

    # Canvas أسود
    canvas = np.zeros((disp_h, disp_w, 3), dtype=np.uint8)
    canvas[:] = bg_color

    # === بث الكاميرا في يسار الشاشة (Aspect Fit داخل live_w x disp_h)
    h, w = frame_bgr.shape[:2]
    scale = min(live_w / w, disp_h / h)
    new_w = max(1, int(w * scale))
    new_h = max(1, int(h * scale))
    resized = cv.resize(frame_bgr, (new_w, new_h), interpolation=cv.INTER_AREA)

    off_x = (live_w - new_w) // 2
    off_y = (disp_h - new_h) // 2
    canvas[off_y:off_y + new_h, off_x:off_x + new_w] = resized

    # === اللوحة الجانبية في يمين الشاشة كـ ROI
    panel_x0 = live_w
    panel_roi = canvas[:, panel_x0:panel_x0 + panel_w]

    # نستخدم draw_sidebar على الـ ROI مباشرة
    draw_sidebar_modern(panel_roi, user_name, counts_dict, names_map)

    return canvas


def render_to_display(frame_bgr, disp_w, disp_h, bg_color=(0, 0, 0)):
    """يعيد إطارًا بالحجم المطلوب مع الحفاظ على النسبة (Aspect Fit)."""
    h, w = frame_bgr.shape[:2]
    scale = min(disp_w / w, disp_h / h)
    new_w = max(1, int(w * scale))
    new_h = max(1, int(h * scale))
    resized = cv.resize(frame_bgr, (new_w, new_h), interpolation=cv.INTER_AREA)

    canvas = np.zeros((disp_h, disp_w, 3), dtype=np.uint8)
    canvas[:] = bg_color
    off_x = (disp_w - new_w) // 2
    off_y = (disp_h - new_h) // 2
    canvas[off_y:off_y + new_h, off_x:off_x + new_w] = resized
    return canvas


class SmartCheckoutApp:
    STATE_WAIT_FACE = 0
    STATE_HANDS_PHASE = 1
    STATE_PRODUCT = 2
    STATE_WAIT_FACE_EXIT = 3

    def __init__(self, cam_index=0, on_session_end=None):
        self.cap = cv.VideoCapture(cam_index)
        self.cap.set(cv.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
        self.cap.set(cv.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)

        # إعداد نافذة العرض
        cv.namedWindow("Smart Checkout", cv.WINDOW_NORMAL)
        if DISPLAY_MODE == "fullscreen":
            cv.setWindowProperty("Smart Checkout", cv.WND_PROP_FULLSCREEN, cv.WINDOW_FULLSCREEN)
        else:
            cv.resizeWindow("Smart Checkout", DISPLAY_WIDTH, DISPLAY_HEIGHT)

        if not self.cap.isOpened():
            raise RuntimeError("can not open the camera.")
        print("✅ Smart Checkout pipeline started. 🤓 Press Q to exit.")

        # سياق الجلسة
        self.state = self.STATE_WAIT_FACE
        self.current_name = None
        self.highest_conf = 0.0
        self.recognized_time_str = None
        self.last_face_crop_bgr = None
        self.unknown_timer_started = False
        self.unknown_start_t = 0.0
        self.last_face_seen_t = 0.0
        self.telegram_sent = False

        self.both_hands_first_seen_t = 0.0
        self.product_last_hands_seen_t = 0.0

        self.session_max_counts = defaultdict(int)
        self.session_item_positions = defaultdict(list)  # مواقع أصناف الجلسة (anchors)
        self.session_item_conf = defaultdict(float)      # أعلى ثقة لكل صنف
        self.recognition_locked = False                  # قفل التعرف بعد النجاح/الاعتذار

        self.banner_until = 0.0           # متى ينتهي عرض البانر
        self.banner_lines = []            # [(text, (b,g,r), scale), ...]
        self.hands_gate_until = 0.0  # تأخير بدء فحص اليدين بعد الرسالة
        
        self.on_session_end = on_session_end  # callback اختياري للـ backend
        
    def set_banner(self, lines, duration=MESSAGE_SHOW_SEC):
        """
        lines: قائمة من (نص, لون BGR, scale) أو ممكن اختصار إلى نص فقط.
        """
        norm_lines = []
        for item in lines:
            if isinstance(item, str):
                norm_lines.append((item, (255,255,255), 0.9))
            else:
                # (text, color, scale?) تقبّل 2 أو 3 عناصر
                if len(item) == 2:
                    text, color = item
                    norm_lines.append((text, color, 0.9))
                else:
                    text, color, scale = item
                    norm_lines.append((text, color, scale))
        self.banner_lines = norm_lines
        self.banner_until = time.time() + float(duration)

    def draw_banner(self, frame):
        now = time.time()
        if now >= self.banner_until or not self.banner_lines:
            return
        # خلفية خفيفة للنص (شريط شفاف)
        y0 = 60
        x0 = 16
        line_h = 34
        # ارسم كل سطر
        for i, (text, color, scale) in enumerate(self.banner_lines):
            y = y0 + i*line_h
            put_text(frame, text, (x0, y), color=color, scale=scale)

    def reset_session(self):
        self.state = self.STATE_WAIT_FACE
        self.current_name = None
        self.highest_conf = 0.0
        self.recognized_time_str = None
        self.last_face_crop_bgr = None
        self.unknown_timer_started = False
        self.unknown_start_t = 0.0
        self.last_face_seen_t = 0.0
        self.telegram_sent = False
        self.both_hands_first_seen_t = 0.0
        self.product_last_hands_seen_t = 0.0
        self.session_max_counts.clear()
        self.session_item_positions.clear()
        self.session_item_conf.clear()
        self.recognition_locked = False  # إعادة فتح التعرف للجلسة التالية
        self.banner_until = 0.0
        self.banner_lines = []
        self.hands_gate_until = 0.0

    def products_summary(self, names_map):
        if not self.session_max_counts:
            return "No products detected."
        lines = []
        for cid, cnt in self.session_max_counts.items():
            if cnt > 0:
                nm = names_map.get(int(cid), str(cid)) if names_map else str(cid)
                conf = self.session_item_conf.get(cid, 0.0) * 100.0
                lines.append(f"- {nm}: {int(cnt)} (max conf {conf:.1f}%)")
        return "Products:\n" + "\n".join(lines) if lines else "No products detected."

    def run(self):
        yolo, names_map = get_yolo()

        while True:
            ret, frame = self.cap.read()
            if not ret:
                print("⚠️ لم أستطع قراءة إطار.")
                break

            # انعكاس أفقي لمعاينة مرآة (يمكنك استبداله بإعداد من config إن رغبت)
            frame = cv.flip(frame, 1)

            rgb = cv.cvtColor(frame, cv.COLOR_BGR2RGB)
            now = time.time()

            # ================= WAIT_FACE =================
            if self.state == self.STATE_WAIT_FACE:
                put_text(frame, "Please show your face to the camera", (10, 24), color=(255, 255, 255), scale=0.7)

                # التعرف على الهوية يعمل فقط إذا لم يكن مقفولاً
                if not self.recognition_locked:
                    boxes, best_name, best_conf, best_crop = detect_and_recognize(frame)
                else:
                    boxes, best_name, best_conf, best_crop = [], None, 0.0, None

                if best_conf > self.highest_conf:
                    self.highest_conf = best_conf
                    self.current_name = best_name
                    self.recognized_time_str = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
                    self.last_face_crop_bgr = best_crop

                # قبول مباشرة إذا تخطى العتبة
                if self.current_name and self.current_name != "Unknown" and self.highest_conf >= CONFIRM_THRESHOLD:
                    self.set_banner([
                        (f"✅ Welcome, {self.current_name}!", (0,255,0), 0.9),
                        ("✋ Raise BOTH hands or show both forearms", (0,255,0), 0.9),
                    ])
                    self.state = self.STATE_HANDS_PHASE
                    self.last_face_seen_t = now
                    self.both_hands_first_seen_t = 0.0
                    self.recognition_locked = True
                    self.hands_gate_until = now + MESSAGE_SHOW_SEC

                else:
                    # منطق Unknown المؤقت
                    if (self.current_name == "Unknown"):
                        if not self.unknown_timer_started:
                            self.unknown_timer_started = True
                            self.unknown_start_t = now
                        elif (now - self.unknown_start_t) >= UNKNOWN_WAIT_SEC:
                            self.set_banner([
                                ("Sorry, we couldn't recognize you.", (0,255,255), 0.9),
                                ("Raise BOTH hands or show both forearms", (0,255,255), 0.9),
                            ])
                            self.state = self.STATE_HANDS_PHASE
                            self.last_face_seen_t = now
                            self.both_hands_first_seen_t = 0.0
                            self.recognition_locked = True
                            self.hands_gate_until = now + MESSAGE_SHOW_SEC   # ← نفس الفكرة
                    else:
                        self.unknown_timer_started = False

            # ================= HANDS_PHASE =================
            elif self.state == self.STATE_HANDS_PHASE:
                # لو ما خلصت مدة البانر، لا نبدأ العدّ ولا نعرض رسائل اليدين
                if time.time() < self.hands_gate_until:
                    # فقط نرسم البانر
                    self.draw_banner(frame)
                else:
                    both_ok, hands_count, pose_res, hands_res = hands_or_forearms_ok(rgb)
                    if hands_res and hands_res.multi_hand_landmarks:
                        for hl in hands_res.multi_hand_landmarks:
                            mp_draw.draw_landmarks(frame, hl, mp_hands.HAND_CONNECTIONS)

                    if both_ok:
                        if self.both_hands_first_seen_t == 0.0:
                            self.both_hands_first_seen_t = now
                        elapsed = now - self.both_hands_first_seen_t
                        put_text(frame, f"Hold (hands/forearms) ... {elapsed:.1f}s", (20, 36), color=(0,200,200))
                        if elapsed >= HANDS_HOLD_SEC:
                            self.state = self.STATE_PRODUCT
                            self.product_last_hands_seen_t = now
                    else:
                        self.both_hands_first_seen_t = 0.0
                        put_text(frame, "Show BOTH hands or BOTH forearms clearly", (20, 36), color=(0,0,255))

                # بقاء الوجه
                ok_face = face_present(frame)
                if ok_face:
                    self.last_face_seen_t = now
                elif (now - self.last_face_seen_t) >= FACE_LOSS_GRACE_SEC:
                    self.state = self.STATE_WAIT_FACE_EXIT
            # ================= PRODUCT =================
            elif self.state == self.STATE_PRODUCT:
                both_ok, hands_count, pose_res, hands_res = hands_or_forearms_ok(rgb)
                if hands_res and hands_res.multi_hand_landmarks:
                    for hl in hands_res.multi_hand_landmarks:
                        mp_draw.draw_landmarks(frame, hl, mp_hands.HAND_CONNECTIONS)

                if both_ok:
                    self.product_last_hands_seen_t = now
                    put_text(frame, "Scanning products...", (20, 36), color=(0, 255, 0), scale=0.8)
                    # كشف المنتجات + تحديث العدّ + المواقع + أعلى ثقة
                    detect_and_draw(frame, self.session_max_counts, self.session_item_positions, self.session_item_conf)
                else:
                    missing = now - self.product_last_hands_seen_t
                    put_text(frame, "Hands/forearms missing! Show BOTH to continue", (20, 36), color=(0, 0, 255))
                    # نوقف الكشف فقط؛ لا نخرج من الحالة إلا إذا خرج الوجه

                # خروج الوجه ينهي الجلسة (فحص خفيف)
                ok_face = face_present(frame)
                if ok_face:
                    self.last_face_seen_t = now
                elif (now - self.last_face_seen_t) >= FACE_LOSS_GRACE_SEC:
                    self.state = self.STATE_WAIT_FACE_EXIT

            # ================= WAIT_FACE_EXIT =================
            elif self.state == self.STATE_WAIT_FACE_EXIT:
                if not self.telegram_sent:
                    # 1) جهّز قواميس المنتجات بأسماء الفئات
                    products_counts = {}
                    products_conf   = {}
                    for cid, cnt in self.session_max_counts.items():
                        if cnt > 0:
                            cname = names_map.get(int(cid), str(cid))
                            products_counts[cname] = int(cnt)
                            products_conf[cname]   = float(self.session_item_conf.get(cid, 0.0))

                    # 2) الحقول العامة
                    name  = self.current_name or "Unknown"
                    rtime = self.recognized_time_str or datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
                    conf  = float(self.highest_conf)

                    # 3) تيليجرام (بشري فقط)
                    send_human_message(name, rtime, conf, products_counts,
                                    unknown_face_image_bgr=(self.last_face_crop_bgr if name == "Unknown" else None))

                    # 4) JSON مستقل (ملف)
                    payload = build_payload(name, rtime, conf, products_counts, products_conf)
                    json_path = write_json_report(payload)
                    print(f"🗄️ JSON saved: {json_path}")

                    # 5) callback للباك-إند (اختياري)
                    if callable(self.on_session_end):
                        try:
                            self.on_session_end(payload, json_path)
                        except Exception as e:
                            print("⚠️ on_session_end callback error:", e)

                    self.telegram_sent = True

                put_text(frame, "🔄 Session finished. Please show next face.", (20, 36), color=(200,200,200))
                self.reset_session()
                
            self.draw_banner(frame)

            # ===== تركيب الواجهة (3/4 بث + 1/4 لوحة) والعرض =====
            display_user = self.current_name if self.current_name else "Unknown"
            frame_to_show = compose_live_and_sidebar(
                frame, display_user, self.session_max_counts, names_map,
                disp_w=DISPLAY_WIDTH, disp_h=DISPLAY_HEIGHT, sidebar_ratio=SIDEBAR_RATIO
            )
            

            cv.imshow("Smart Checkout", frame_to_show)
            if cv.waitKey(1) & 0xFF == ord('q'):
                break

        self.cap.release()
        cv.destroyAllWindows()
