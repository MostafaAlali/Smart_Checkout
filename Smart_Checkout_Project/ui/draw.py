import cv2 as cv

UI_FONT = cv.FONT_HERSHEY_SIMPLEX

def draw_box_with_corners(img, x, y, w, h, color=(0,255,0), thick=2, cl=20):
    cv.line(img, (x, y), (x+cl, y), color, thick)
    cv.line(img, (x, y), (x, y+cl), color, thick)
    cv.line(img, (x+w, y), (x+w-cl, y), color, thick)
    cv.line(img, (x+w, y), (x+w, y+cl), color, thick)
    cv.line(img, (x, y+h), (x+cl, y+h), color, thick)
    cv.line(img, (x, y+h), (x, y+h-cl), color, thick)
    cv.line(img, (x+w, y+h), (x+w-cl, y+h), color, thick)
    cv.line(img, (x+w, y+h), (x+w, y+h-cl), color, thick)

def put_text(img, text, org, color=(255,255,255), scale=0.8, thickness=2):
    cv.putText(img, text, org, UI_FONT, scale, color, thickness)

def draw_sidebar(frame_bgr, user_name, counts_dict, names_map, panel_w=280):
    """
    يرسم لوحة جانبية شفافة على يمين الإطار لعرض اسم المستخدم والمنتجات المكتشفة.
    - frame_bgr: صورة BGR
    - user_name: اسم المستخدم (أو "Unknown")
    - counts_dict: dict لفئات YOLO -> العدد الأقصى خلال الجلسة
    - names_map: خريطة id->name من YOLO
    - panel_w: عرض اللوحة بالبكسل
    """
    h, w, _ = frame_bgr.shape
    x0 = max(0, w - panel_w)
    y0 = 0
    x1 = w
    y1 = h

    # خلفية شفافة (overlay)
    overlay = frame_bgr.copy()
    cv.rectangle(overlay, (x0, y0), (x1, y1), (30, 30, 30), -1)
    alpha = 0.45  # شفافية
    cv.addWeighted(overlay, alpha, frame_bgr, 1 - alpha, 0, frame_bgr)

    # عنوان
    title = "User: " + (user_name if user_name else "Unknown")
    cv.putText(frame_bgr, title, (x0 + 14, 36), UI_FONT, 0.75, (255,255,255), 2)

    # خط فاصل
    cv.line(frame_bgr, (x0 + 10, 46), (x1 - 10, 46), (200,200,200), 1)

    # محتوى المنتجات
    # فرز تنازليًا حسب العدد، ثم الاسم
    items = [(cid, cnt) for cid, cnt in counts_dict.items() if cnt > 0]
    items.sort(key=lambda t: (-t[1], str(names_map.get(int(t[0]), t[0]))))

    y = 76
    line_h = 28
    max_lines = (h - y) // line_h

    if not items:
        cv.putText(frame_bgr, "No products yet", (x0 + 14, y), UI_FONT, 0.7, (220,220,220), 2)
        return

    # عرض حتى max_lines
    for i, (cid, cnt) in enumerate(items[:max_lines]):
        name = names_map.get(int(cid), str(cid)) if names_map else str(cid)
        text = f"{name}: {int(cnt)}"
        cv.putText(frame_bgr, text, (x0 + 14, y + i*line_h), UI_FONT, 0.7, (255,255,255), 2)