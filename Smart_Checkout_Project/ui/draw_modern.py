# ui/draw_modern.py
import cv2 as cv
import numpy as np

FONT = cv.FONT_HERSHEY_SIMPLEX

# لوحة ألوان بسيطة
COLORS = {
    "bg_panel": (255, 255, 255),   # اللون الأساسي (يُمزج شفاف)
    "text":     (240, 240, 240),
    "muted":    (180, 190, 200),
    "accent":   (80, 170, 255),    # الأزرق الفاتح للإبراز
    "ok":       (80, 200, 120),
    "warn":     (255, 190, 0),
    "danger":   (255, 90, 90),
    "chip":     (60, 65, 80)
}

def _rounded_rect_mask(w, h, r):
    """يرجع قناع مستطيل بزوايا دائرية."""
    mask = np.zeros((h, w), dtype=np.uint8)
    cv.rectangle(mask, (r, 0), (w - r, h), 255, -1)
    cv.rectangle(mask, (0, r), (w, h - r), 255, -1)
    cv.circle(mask, (r, r), r, 255, -1)
    cv.circle(mask, (w - r, r), r, 255, -1)
    cv.circle(mask, (r, h - r), r, 255, -1)
    cv.circle(mask, (w - r, h - r), r, 255, -1)
    return mask

def _apply_shadow(canvas, x, y, w, h, radius=18, spread=8, sigma=21, alpha=0.35):
    """ظل ناعم حول لوحة بزوايا دائرية."""
    shadow = np.zeros_like(canvas)
    mask = _rounded_rect_mask(w + spread*2, h + spread*2, radius + spread)
    sx, sy = max(0, x - spread), max(0, y - spread)
    ex, ey = min(canvas.shape[1], x + w + spread), min(canvas.shape[0], y + h + spread)
    sh = ey - sy; sw = ex - sx
    if sw <= 0 or sh <= 0: 
        return
    mask_resized = cv.resize(mask, (sw, sh), interpolation=cv.INTER_AREA)
    shadow[sy:ey, sx:ex, 0] = mask_resized
    shadow[sy:ey, sx:ex, 1] = mask_resized
    shadow[sy:ey, sx:ex, 2] = mask_resized
    shadow = cv.GaussianBlur(shadow, (0, 0), sigma)
    cv.addWeighted(shadow, alpha, canvas, 1.0, 0, dst=canvas)

def _glass_panel(canvas, x, y, w, h, radius=16, glass_alpha=0.45, tint=COLORS["chip"]):
    """لوحة زجاجية: نطمس الخلفية ونطبّق طبقة شفافة ملوّنة."""
    roi = canvas[y:y+h, x:x+w]
    # Blur الخلفية داخل الـ ROI
    blurred = cv.GaussianBlur(roi, (0, 0), 9)
    # طبقة ملوّنة نصف شفافة
    tint_layer = np.full_like(roi, tint)
    glass = cv.addWeighted(blurred, 1.0, tint_layer, 0.22, 0)
    # قناع زوايا دائرية
    mask = _rounded_rect_mask(w, h, radius)
    inv = cv.bitwise_not(mask)
    bg = cv.bitwise_and(roi, roi, mask=inv)
    fg = cv.bitwise_and(glass, glass, mask=mask)
    out = cv.add(bg, fg)
    canvas[y:y+h, x:x+w] = cv.addWeighted(roi, (1.0-glass_alpha), out, glass_alpha, 0)

def _put_text(img, text, org, scale=0.7, color=COLORS["text"], thickness=2):
    cv.putText(img, text, org, FONT, scale, color, thickness, cv.LINE_AA)

def draw_badge(img, x, y, text, padding=8, radius=12, bg=(80,80,90), fg=(255,255,255), scale=0.6):
    (tw, th), _ = cv.getTextSize(text, FONT, scale, 2)
    w = tw + padding*2
    h = th + padding
    mask = _rounded_rect_mask(w, h, radius)
    badge = np.zeros((h, w, 3), dtype=np.uint8)
    badge[:] = bg
    # قص للزوايا
    badge = cv.bitwise_and(badge, badge, mask=mask)
    # لصق
    roi = img[y:y+h, x:x+w]
    if roi.shape[0] != h or roi.shape[1] != w:
        return
    # مزج بسيط
    alpha = (mask/255.0)[:, :, None]
    img[y:y+h, x:x+w] = (badge*alpha + roi*(1-alpha)).astype(np.uint8)
    # النص
    cv.putText(img, text, (x + padding, y + h - padding//2), FONT, scale, fg, 2, cv.LINE_AA)

def draw_progress(img, x, y, w, h, progress, bg=(70,70,80), fg=(80,170,255), radius=10):
    """شريط تقدّم بزوايا دائرية."""
    progress = max(0.0, min(1.0, progress))
    # خلفية
    mask_bg = _rounded_rect_mask(w, h, radius)
    bar_bg = np.zeros((h, w, 3), dtype=np.uint8); bar_bg[:] = bg
    roi = img[y:y+h, x:x+w]
    alpha = (mask_bg/255.0)[:, :, None]
    img[y:y+h, x:x+w] = (bar_bg*alpha + roi*(1-alpha)).astype(np.uint8)
    # مقدمة
    fw = max(1, int(w*progress))
    if fw > 0:
        mask_fg = _rounded_rect_mask(fw, h, radius)
        bar_fg = np.zeros((h, fw, 3), dtype=np.uint8); bar_fg[:] = fg
        roi2 = img[y:y+h, x:x+fw]
        alpha2 = (mask_fg/255.0)[:, :, None]
        img[y:y+h, x:x+fw] = (bar_fg*alpha2 + roi2*(1-alpha2)).astype(np.uint8)

def draw_sidebar_modern(canvas_roi, user_name, counts_dict, names_map):
    """
    يرسم لوحة جانبية حديثة داخل ROI مع زجاجية + ظل + شِبّات نص.
    """
    H, W = canvas_roi.shape[:2]
    pad = 16
    panel_x = pad; panel_y = pad
    panel_w = W - pad*2; panel_h = H - pad*2

    # ظل + لوحة زجاجية
    _apply_shadow(canvas_roi, panel_x, panel_y, panel_w, panel_h, radius=18, spread=10, sigma=25, alpha=0.35)
    _glass_panel(canvas_roi, panel_x, panel_y, panel_w, panel_h, radius=16, glass_alpha=0.8)

    # عنوان (الاسم)
    title = f"User: {user_name or 'Unknown'}"
    _put_text(canvas_roi, title, (panel_x + 18, panel_y + 36), scale=0.8)

    # Badge للحالة
    draw_badge(canvas_roi, panel_x + panel_w - 130, panel_y + 14, "LIVE", bg=(255,120,80), fg=(255,255,255), scale=0.55)

    # خط فاصل ناعم
    cv.line(canvas_roi, (panel_x + 12, panel_y + 50), (panel_x + panel_w - 12, panel_y + 50), COLORS["muted"], 1, cv.LINE_AA)

    # إجمالي وعدّ المنتجات
    items = [(int(cid), int(cnt)) for cid, cnt in counts_dict.items() if cnt > 0]
    items.sort(key=lambda t: (-t[1], names_map.get(t[0], str(t[0])) if names_map else str(t[0])))

    y = panel_y + 84
    if not items:
        _put_text(canvas_roi, "No products yet", (panel_x + 18, y), scale=0.7, color=COLORS["muted"])
        return

    # اعرض حتى يمتلئ اللوح
    line_h = 30
    max_lines = max(1, (panel_y + panel_h - y - 14) // line_h)

    for i, (cid, cnt) in enumerate(items[:max_lines]):
        name = names_map.get(cid, str(cid)) if names_map else str(cid)
        # اسم الصنف
        _put_text(canvas_roi, name, (panel_x + 18, y + i*line_h), scale=0.7, color=COLORS["text"])
        # Badge للعدد
        draw_badge(canvas_roi, panel_x + panel_w - 90, y + i*line_h - 20, f"x{cnt}", bg=(70,120,255), fg=(255,255,255), scale=0.55)
